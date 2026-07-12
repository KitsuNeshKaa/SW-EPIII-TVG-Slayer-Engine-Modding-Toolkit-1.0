#!/usr/bin/env python3
"""swe3_unpack.py 1.0 - Star Wars Episode III (Slayer Engine) pak unpacker.

    python3 swe3_unpack.py res_m01_sep_hangar_01.pak out_dir

Unpack every pak into ONE shared folder so cross-pak references resolve:

    for f in res_*.pak; do python3 swe3_unpack.py "$f" game_fs; done

See README.md for the file formats.
"""
import os, sys, struct
import numpy as np

def write_tga(path, rgba):
    H, W = rgba.shape[:2]
    hdr = struct.pack('<BBBHHBHHHHBB', 0,0,2, 0,0,0, 0,0, W,H, 32, 0x28)
    bgra = rgba[:, :, [2,1,0,3]].tobytes()
    with open(path,'wb') as f:
        f.write(hdr); f.write(bgra)

def dxt_decode(blk, W, H, dxt5):
    img = np.zeros((H,W,4), dtype=np.uint8); img[:,:,3]=255
    bs = 16 if dxt5 else 8
    bi = 0
    for by in range(0,H,4):
        for bx in range(0,W,4):
            b = blk[bi:bi+bs]; bi += bs
            if len(b)<bs: return img
            if dxt5:
                a0,a1 = b[0],b[1]
                abits = int.from_bytes(b[2:8],'little')
                if a0>a1: apal=[a0,a1]+[((6-i)*a0+(i+1)*a1)//7 for i in range(6)]
                else: apal=[a0,a1]+[((4-i)*a0+(i+1)*a1)//5 for i in range(4)]+[0,255]
                cb=b[8:16]
            else:
                cb=b
            c0,c1,bits = struct.unpack('<HHI', cb)
            def c565(c): return np.array([(c>>11)<<3,((c>>5)&0x3F)<<2,(c&0x1F)<<3],np.int32)
            p0,p1=c565(c0),c565(c1)
            punch = (not dxt5) and c0<=c1
            pal = [p0,p1,(p0+p1)//2,np.zeros(3,np.int32)] if punch else \
                  [p0,p1,(2*p0+p1)//3,(p0+2*p1)//3]
            for py in range(4):
                for px in range(4):
                    k=(bits>>((py*4+px)*2))&3
                    img[by+py,bx+px,:3]=pal[k]
                    if dxt5: img[by+py,bx+px,3]=apal[(abits>>((py*4+px)*3))&7]
                    elif punch and k==3: img[by+py,bx+px,3]=0
    return img

def _part1by1(n):
    n &= 0xffff
    n = (n | (n << 8)) & 0x00FF00FF
    n = (n | (n << 4)) & 0x0F0F0F0F
    n = (n | (n << 2)) & 0x33333333
    n = (n | (n << 1)) & 0x55555555
    return n

_morton_cache = {}
def morton_map(W, H):
    if (W,H) in _morton_cache: return _morton_cache[(W,H)]
    bw = W.bit_length()-1
    bh = H.bit_length()-1
    b  = min(bw, bh)
    mask = (1<<b)-1
    xs = np.arange(W, dtype=np.int64)
    ys = np.arange(H, dtype=np.int64)
    lo_x = np.array([_part1by1(int(x) & mask) for x in xs], dtype=np.int64)
    lo_y = np.array([_part1by1(int(y) & mask) << 1 for y in ys], dtype=np.int64)
    m = lo_y[:,None] | lo_x[None,:]
    if bw > b:
        m |= (xs[None,:] >> b) << (2*b)
    elif bh > b:
        m |= (ys[:,None] >> b) << (2*b)
    _morton_cache[(W,H)] = m
    return m

def raw32_decode(raw, W, H):
    need = W*H*4
    raw = raw[:need]
    if len(raw) < need:
        raw = raw + b'\x00'*(need-len(raw))
    src = np.frombuffer(raw, dtype=np.uint8).reshape(-1,4)
    m = np.clip(morton_map(W,H), 0, len(src)-1)
    img = src[m]
    return img[:, :, [2,1,0,3]].copy()

def stx_to_tga(d, magic_off, out_path):
    code = struct.unpack_from('<I', d, magic_off+8)[0]
    W = struct.unpack_from('<I', d, magic_off+0x0C)[0]
    H = struct.unpack_from('<I', d, magic_off+0x10)[0]
    if not (0<W<=4096 and 0<H<=4096): return None
    data = magic_off + 0x184
    if data >= len(d): return None
    if code==3: img = dxt_decode(d[data:data+W*H//2], W, H, False)
    elif code==4: img = dxt_decode(d[data:data+W*H], W, H, True)
    elif code==0: img = raw32_decode(d[data:data+W*H*4], W, H)
    else: return None
    if img is None: return None
    write_tga(out_path, img)
    return (W,H,code)

def find_first_record(d):
    o = 0
    while o < len(d)-24:
        i = d.find(b'\x01\x00\x00\x00', o)
        if i == -1: return None
        ptr = struct.unpack_from('<I', d, i+4)[0]
        if ptr == i:
            plen = struct.unpack_from('<I', d, i+20)[0]
            if 4 <= plen <= 128:
                return i
        o = i+1
    return None

def record_ok(d, o):
    if o+24 > len(d): return False
    if struct.unpack_from('<I', d, o)[0] != 1: return False
    if struct.unpack_from('<I', d, o+4)[0] != o: return False
    plen = struct.unpack_from('<I', d, o+20)[0]
    return 1 <= plen <= 200

def unpack_typeB(d, outdir):
    o = find_first_record(d)
    stats = {}
    n_bad = 0
    anim_base = struct.unpack_from('<I', d, 0x14)[0]
    anim_size = struct.unpack_from('<I', d, 0x18)[0]
    anim_ok = 0 < anim_base < len(d) and 0 < anim_size <= len(d)-anim_base
    while o is not None and o < len(d)-24:
        if not record_ok(d, o):
            nxt = None
            p = o+1
            while p < len(d)-24:
                i = d.find(b'\x01\x00\x00\x00', p)
                if i == -1: break
                if record_ok(d, i): nxt = i; break
                p = i+1
            if nxt is None: break
            n_bad += 1
            o = nxt
            continue
        rec_size  = struct.unpack_from('<I', d, o+8)[0]
        data_size = struct.unpack_from('<I', d, o+12)[0]
        plen      = struct.unpack_from('<I', d, o+20)[0]
        path = d[o+24:o+24+plen].decode('ascii','replace')
        data_start = o+24+plen+1
        if 0 < data_size <= len(d)-data_start:
            payload = d[data_start:data_start+data_size]
        else:
            end = o+rec_size if 0 < rec_size <= len(d)-o else len(d)
            payload = d[data_start:end]
        rel = path.replace('\\','/').lstrip('./')
        rel = os.path.normpath(rel).replace('..','__')
        full = os.path.join(outdir, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        ext = os.path.splitext(rel)[1].lower()
        if ext == '.bnm' and anim_ok and len(payload) >= 23 and \
           struct.unpack_from('<I', payload, 7)[0] == 10:
            aoff = struct.unpack_from('<I', payload, 15)[0]
            asz  = struct.unpack_from('<I', payload, 19)[0]
            if 0 < asz and aoff + asz <= anim_size:
                payload = d[anim_base+aoff : anim_base+aoff+asz]
                stats['.bnm(anim)'] = stats.get('.bnm(anim)',0)+1
                open(full,'wb').write(payload)
                o = o + rec_size if rec_size>24 else None
                continue
        if ext == '.st2':
            ok = st2_to_tga(payload, os.path.splitext(full)[0]+'.tga')
            k = '.st2->tga' if ok else '.st2(raw)'
            stats[k] = stats.get(k,0)+1
            if not ok: open(full,'wb').write(payload)
            o = o + rec_size if rec_size>24 else None
            continue
        if ext == '.stx':
            m = payload.find(b'STX\x00')
            ok = stx_to_tga(payload, m, os.path.splitext(full)[0]+'.tga') if m!=-1 else None
            stats['.stx->tga' if ok else '.stx(raw)'] = stats.get('.stx->tga' if ok else '.stx(raw)',0)+1
            if not ok:
                open(full,'wb').write(payload)
        else:
            open(full,'wb').write(payload)
            stats[ext or '(none)'] = stats.get(ext or '(none)',0)+1
        o = o + rec_size if rec_size>24 else None
    return stats, n_bad

_INTERLACE=(0,0x10,2,0x12,0x11,1,0x13,3); _MATRIX=(0,1,-1,0); _TILE=(4,-4)
_st2_maps={}
def _st2_map(W,H):
    if (W,H) in _st2_maps: return _st2_maps[(W,H)]
    perm=np.zeros(W*H,np.int64)
    for y in range(H):
        odd=y&1; num1=(y//4)&1; yy=y+_MATRIX[y%4]; num7=(y-1)*W if odd else y*W
        for x in range(W):
            i=_INTERLACE[(x//4)%4+(4 if odd else 0)]+(x*4)%16+(x//16)*32+num7
            perm[yy*W+x+num1*_TILE[(x//4)&1]]=i
    _st2_maps[(W,H)]=perm
    return perm

def st2_to_tga(payload, out_path):
    d=payload
    if d[:4]!=b'ST2\x00': return None
    W=struct.unpack_from('<I',d,0x0C)[0]; H=struct.unpack_from('<I',d,0x10)[0]
    bpp=struct.unpack_from('<I',d,0x68)[0]
    if bpp!=4 or not (0<W<=2048 and 0<H<=2048): return None
    def col(o):
        r,g,b,a=d[o:o+4]; return (r,g,b,255 if a>=0x80 else a*2)
    pal=np.array([col(0xB4+i*4) for i in range(8)]+[col(0xF4+i*4) for i in range(8)],np.uint8)
    raw=d[0x4B4:0x4B4+W*H//2]
    if len(raw)<W*H//2: return None
    a=np.frombuffer(raw,np.uint8)
    px=np.empty(W*H,np.uint8); px[0::2]=a&0xF; px[1::2]=a>>4
    img=pal[px[_st2_map(W,H)].reshape(H,W)]
    write_tga(out_path,img)
    return (W,H,4)

def world_section(d):
    if len(d) < 0x20:
        return None
    a_off, a_len = struct.unpack_from('<I', d, 4)[0], struct.unpack_from('<I', d, 0x0C)[0]
    b_off, b_len = struct.unpack_from('<I', d, 8)[0], struct.unpack_from('<I', d, 0x10)[0]
    if not (0 < a_off < b_off <= len(d)):
        return None
    if a_off + a_len != b_off or b_off + b_len != len(d):
        return None
    return b_off, b_len, a_off


def unpack_typeA(d, outdir, pakname='level'):
    stats={}
    ws = world_section(d)
    limit = ws[2] if ws else len(d)
    if ws:
        b_off, b_len, _a = ws
        os.makedirs(os.path.join(outdir, 'levels'), exist_ok=True)
        p = os.path.join(outdir, 'levels', pakname + '_world.geo')
        open(p, 'wb').write(d[b_off:b_off+b_len])
        stats['_world.geo'] = 1
        tex = []
        off = 0x800
        while off < ws[2]-0x40:
            nm = d[off:off+0x20].split(b'\x00',1)[0].decode('ascii','replace')
            size = struct.unpack_from('<I', d, off+0x28)[0]
            if d[off+0x30:off+0x34] == b'STX\x00':
                tex.append(nm)
            if not (0 < size <= len(d)-off):
                break
            off += (size+0x7FF)&~0x7FF
        open(os.path.join(outdir,'levels',pakname+'_world.txt'),'w').write('\n'.join(tex))
        stats['_world.txt'] = 1
    off=0x800
    while off < limit-0x40:
        nmb = d[off:off+0x20].split(b'\x00',1)[0]
        try: nm = nmb.decode('ascii')
        except: nm=''
        size = struct.unpack_from('<I', d, off+0x28)[0]
        if not (0<size<=len(d)-off): size=0x800
        if nm and all(32<=ord(c)<127 for c in nm):
            if d[off+0x30:off+0x34]==b'STX\x00':
                ok = stx_to_tga(d, off+0x30, os.path.join(outdir, nm+'.tga'))
                stats['.stx->tga' if ok else '.stx(err)'] = stats.get('.stx->tga' if ok else '.stx(err)',0)+1
            else:
                open(os.path.join(outdir, nm+'.msh'),'wb').write(d[off:off+size])
                stats['.msh'] = stats.get('.msh',0)+1
        off += (size+0x7FF)&~0x7FF
    return stats, 0

def main(pak, outdir):
    d = open(pak,'rb').read()
    os.makedirs(outdir, exist_ok=True)
    if find_first_record(d) is not None and struct.unpack_from('<I',d,0)[0]==0xA0042:
        print("type B (streaming) - unpacking by path")
        stats, bad = unpack_typeB(d, outdir)
    elif find_first_record(d) is not None:
        print("path records found - unpacking by path")
        stats, bad = unpack_typeB(d, outdir)
    else:
        print("type A (level) - unpacking by resource name")
        stats, bad = unpack_typeA(d, outdir, os.path.splitext(os.path.basename(pak))[0])
    total = sum(stats.values())
    print(f"files extracted: {total}" + (f", resyncs: {bad}" if bad else ""))
    for k,v in sorted(stats.items()): print(f"  {k}: {v}")

if __name__=='__main__':
    if len(sys.argv)<2: print(__doc__); sys.exit(1)
    out = sys.argv[2] if len(sys.argv)>2 else os.path.splitext(sys.argv[1])[0]+'_unpacked'
    main(sys.argv[1], out)

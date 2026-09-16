bl_info = {
    "name": "Star Wars Episode III (Slayer Engine) importer",
    "author": "reverse-engineered",
    "version": (1, 1, 0),
    "blender": (3, 0, 0),
    "location": "File > Import > Star Wars Ep3 Mesh (.msh) / Level (.slp)",
    "description": "Imports SW Episode III meshes, skeletons, animations and whole levels (.slp)",
    "category": "Import-Export",
}

import base64
import os
import struct
import zlib
from math import degrees, sqrt

import bpy
from bpy.props import (BoolProperty, CollectionProperty, EnumProperty, FloatProperty,
                       IntProperty, StringProperty)
from bpy_extras.io_utils import ImportHelper
from mathutils import Matrix, Quaternion, Vector

IMAGE_EXTS = ('.tga', '.png', '.dds')
VERTEX_COLOR_LAYER = 'SWE3_Color'
LIGHTMAP_UV_LAYER = 'LightmapUV'
ROT_STRIDE = (0, 0, 2, 3, 4, 0, 6, 7, 8, 0, 0x0A, 0x0B, 0, 9, 5, 0x12, 0, 0)
TRANS_STRIDE = (0, 0, 2, 3, 0, 5, 0, 0, 8, 9, 0, 0, 0, 0, 0, 0x0E, 0, 0)

MSH_MAGIC = b'\xa1\x03\xc2\xf8'

_BONE_BLOB = (
    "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"
    "l3KTGbvc2M2MHU0OGIt4JZIYlUHo2baLiNKAkFJgeuyk3ZD2BPuumtWKWkVdXuqyUpfXdXldl9d1qm6MSM1c4UTxzDfxsKG9"
    "H7WbifIOE7jLi11e7PLablbb5bXj9vV8nibe01IY00EsD2F5AMvDVxa8Truupd2DoX4JQl1GXV7qVCn+5R92IYtGq5oZx5Hd"
    "jpIREkCN796P7CMjk+7V6L4gp+n6LRQmRm8O9iL9OEJdRl1eGh4ntBjaClt73eTpQ93kGUTtZuUuL9/M6m9m9Tez+sFb2VXo"
    "hCOY/wgvYyZjtrhfmK59nOB0+bBvw4Ey14U/P/yl2vxabeE4MgyUa/DVIEekgCkfwfuLJgCKS30/hJkQcNIbpc/uD2t9o1nr"
    "68RaX3DWcTY8dNs4FxA7uXfN7iHq/Kq11neTtb4trfVVZa0vT+NmrvZytZWrnTw8EV+e1uo2l9v4b6Ym9P8JeGsjRLEaP3px"
    "DCcUdo24jCLBEnWtIiy/dwElXR6+yWVOdsEDRN/mRCpXPcBdqOR0JdemG/eAHeFwNc+IdXFPcmlDcq0P7eZ3aa4NV/iM6M3Q"
    "xEPHd5QpI5p2/nyapCdWuqTEfvJdloJekxU5XQTkX9LygQ8="
)

_REGISTRY_CACHE = {}


def load_bone_registries(start_dir):
    out = []
    if 'embedded' not in _REGISTRY_CACHE:
        txt = zlib.decompress(base64.b64decode(_BONE_BLOB)).decode('latin-1')
        _REGISTRY_CACHE['embedded'] = [s for s in txt.split('\n') if s]

    p = start_dir
    for _ in range(8):
        for fn in ('bonename.txt', 'BoneName.txt'):
            cand = os.path.join(p, 'gameinfo', fn)
            if os.path.isfile(cand):
                if cand not in _REGISTRY_CACHE:
                    raw = open(cand, 'rb').read().decode('latin-1')
                    names = []
                    for line in raw.replace('\r', '').split('\n'):
                        s = line.strip()
                        if len(s) >= 2 and s.startswith('"') and s.endswith('"'):
                            s = s[1:-1]
                        if s:
                            names.append(s)
                    _REGISTRY_CACHE[cand] = names
                if _REGISTRY_CACHE[cand]:
                    out.append(("disk(%d)" % len(_REGISTRY_CACHE[cand]), _REGISTRY_CACHE[cand]))
                break
        if out:
            break
        nxt = os.path.dirname(p)
        if not nxt or nxt == p:
            break
        p = nxt

    out.append(("embedded(%d)" % len(_REGISTRY_CACHE['embedded']), _REGISTRY_CACHE['embedded']))
    return out


def bind_strip_slot(strip, act):
    if not hasattr(strip, "action_slot"):
        return
    try:
        if strip.action_slot is None:
            slots = list(getattr(act, "slots", []))
            if slots:
                strip.action_slot = slots[0]
    except Exception as e:
        _log("strip slot binding failed: %s" % e)


def assign_action(ad, act, id_obj):
    ad.action = act
    if not hasattr(ad, "action_slot"):
        return
    try:
        if ad.action_slot is not None:
            return
        slots = list(getattr(act, "slots", []))
        if slots:
            ad.action_slot = slots[0]
            return
        slot = act.slots.new(id_type=id_obj.id_type if hasattr(id_obj, 'id_type') else 'OBJECT',
                             name=id_obj.name)
        ad.action_slot = slot
    except Exception as e:
        _log("slot binding failed: %s" % e)


class Reader:
    def __init__(self, data):
        self.d = data
        self.p = 0

    def skip(self, n):
        self.p += n

    def u8(self):
        v = self.d[self.p]
        self.p += 1
        return v

    def u16(self):
        v = struct.unpack_from('<H', self.d, self.p)[0]
        self.p += 2
        return v

    def i16(self):
        v = struct.unpack_from('<h', self.d, self.p)[0]
        self.p += 2
        return v

    def u32(self):
        v = struct.unpack_from('<I', self.d, self.p)[0]
        self.p += 4
        return v

    def raw(self, n):
        v = self.d[self.p:self.p + n]
        self.p += n
        return v

    def floats(self, n):
        v = struct.unpack_from('<%df' % n, self.d, self.p)
        self.p += 4 * n
        return v

    def cstr(self):
        e = self.d.index(b'\x00', self.p)
        s = self.d[self.p:e].decode('ascii', 'replace')
        self.p = e + 1
        return s


def read_string_block(r):
    r.skip(8)
    buf_len = r.u32()
    r.skip(4)
    count = r.u32()
    if count > 4096 or buf_len > (1 << 24):
        return []
    offs = [r.u32() for _ in range(count)]
    buf = r.raw(buf_len)
    out = []
    for o in offs:
        if o >= len(buf):
            out.append("")
            continue
        e = buf.find(b'\x00', o)
        if e < 0:
            e = len(buf)
        out.append(buf[o:e].decode('ascii', 'replace'))
    return out


def is_shared_ref(s):
    return 'sharedmaps' in s.lower()


def tex_key(s):
    s = s.replace('\\', '/').split('/')[-1]
    if '.' in s:
        s = s.rsplit('.', 1)[0]
    return s.lower()


def sibling_on_off(tex_path):
    """If tex_path's filename ends with _on/_off (case-insensitive), and a
    sibling file with the opposite suffix exists in the same folder, return
    (state, other_path) -- state is True if tex_path is the "_on" variant.

    Several interactive props (console displays, unlock switches -- see
    m_console_powerswitch.msh / m_console_unlockswitch.msh) ship as a pair
    of fully-baked textures for their two states (S_UVScroll01_ON /
    S_UVScroll01_OFF, plus matching icon pairs) rather than a continuously
    time-driven UV scroll. Detecting the pair by filename on disk works
    regardless of which .msh format (or whether a "SharedMaps" reference)
    the object actually used to point at it.
    """
    d, fn = os.path.split(tex_path)
    stem, ext = os.path.splitext(fn)
    low = stem.lower()
    for suf, other_suf, state in (('_on', '_off', True), ('_off', '_on', False)):
        if low.endswith(suf):
            other_stem = stem[:-len(suf)] + other_suf
            if not os.path.isdir(d):
                return None
            for cand in os.listdir(d):
                cs, ce = os.path.splitext(cand)
                if cs.lower() == other_stem.lower() and ce.lower() == ext.lower():
                    return (state, os.path.join(d, cand))
    return None


def add_uv_scroll(nt, mat, tex_nodes):
    """Wire a Mapping node in front of tex_nodes (ShaderNodeTexImage) whose
    UV offset is driven by mat["scroll_speed_u"]/["scroll_speed_v"] (repeats
    per second, default 0.0 -- i.e. off).

    The continuous scroll on decorative world objects (force fields, energy
    shields -- see e.g. m14_force_fields01.msh's Shield_Door_Blend/Added
    materials) turned out to accumulate a per-frame UV delta in a sibling
    Maya plug-in for this game, wrapped with a fixed-point trick that exists
    only because MEL expressions have no native modulo. Blender's Mapping
    node output already wraps via the image texture's REPEAT extension, so
    the same idea reduces to: offset = speed * (time in seconds), no manual
    wrap needed.

    We could not recover the *authored* per-material speed values from the
    files we inspected (object-header floats at the candidate offset were
    all zero across every sampled object, and the one material record that
    should have held them had its relevant bytes overwritten by leftover
    exporter buffer garbage in that particular export). Defaulting to 0.0
    keeps this a no-op until you dial in a speed by hand once you've
    confirmed visually which materials actually scroll.
    """
    if 'scroll_speed_u' not in mat:
        mat['scroll_speed_u'] = 0.0
    if 'scroll_speed_v' not in mat:
        mat['scroll_speed_v'] = 0.0

    coord = nt.nodes.new('ShaderNodeTexCoord')
    coord.location = (-700, 100)
    mapping = nt.nodes.new('ShaderNodeMapping')
    mapping.location = (-550, 100)
    nt.links.new(coord.outputs['UV'], mapping.inputs['Vector'])
    for tn in tex_nodes:
        nt.links.new(mapping.outputs['Vector'], tn.inputs['Vector'])

    for axis, prop in ((0, 'scroll_speed_u'), (1, 'scroll_speed_v')):
        fcurve = mapping.inputs['Location'].driver_add('default_value', axis)
        drv = fcurve.driver
        drv.type = 'SCRIPTED'
        drv.expression = 'speed * frame / fps'
        v_speed = drv.variables.new()
        v_speed.name = 'speed'
        v_speed.type = 'SINGLE_PROP'
        t_speed = v_speed.targets[0]
        t_speed.id_type = 'MATERIAL'
        t_speed.id = mat
        t_speed.data_path = '["%s"]' % prop
        v_frame = drv.variables.new()
        v_frame.name = 'frame'
        v_frame.type = 'SINGLE_PROP'
        t_frame = v_frame.targets[0]
        t_frame.id_type = 'SCENE'
        t_frame.id = bpy.context.scene
        t_frame.data_path = 'frame_current'
        v_fps = drv.variables.new()
        v_fps.name = 'fps'
        v_fps.type = 'SINGLE_PROP'
        t_fps = v_fps.targets[0]
        t_fps.id_type = 'SCENE'
        t_fps.id = bpy.context.scene
        t_fps.data_path = 'render.fps'


class Submesh:
    __slots__ = ('verts', 'stride', 'attrs', 'indices', 'is_strip', 'bone_refs',
                 'obj_index', 'bone_base', 'rigid')


def parse_msh(data):
    start = data.find(MSH_MAGIC)
    if start < 0:
        return None
    r = Reader(data)
    r.p = start
    r.skip(4)
    flag = r.u32()
    r.skip(4)
    chunk_count = r.u32()
    if not (0 <= chunk_count <= 1024):
        return None

    group_num = []
    for _ in range(chunk_count):
        ln = r.u32()
        r.skip(ln + 4)
        cnt = r.u32()
        if cnt > 4096:
            return None
        for _ in range(cnt):
            sub = r.u32()
            r.skip(sub)
        group_num.append(cnt)
    r.skip(8)

    submeshes = []
    bones = []
    materials = []

    for ci in range(chunk_count):
        bone_base = len(bones)
        ln = r.u32()
        r.skip(ln + 8)
        for _g in range(group_num[ci]):
            r.skip(0x5C + 4)
            object_num = r.u32()
            if object_num > 4096:
                return None
            pending = []
            obj_flags = []
            obj_mati = []
            for oi in range(object_num):
                hdr_at = r.p
                obj_flags.append(r.u32() & 0xFF)
                r.skip(0x49)
                r.skip(0xB * 2)
                obj_mati.append(r.d[hdr_at + 17])
                attrs = list(r.raw(0xB))
                r.u8()
                stride = r.u8()
                vcnt = r.u32()
                vdata = r.raw(vcnt * stride)
                r.skip(4)
                sub_count = r.u32()
                if sub_count > 4096:
                    return None
                subs = []
                for _k in range(sub_count):
                    r.skip(4)
                    nrefs = r.u32()
                    if nrefs > 4096:
                        return None
                    refs = [r.i16() for _ in range(nrefs)]
                    r.skip(4)
                    icnt = r.u32()
                    if icnt > (1 << 20):
                        return None
                    idata = r.raw(icnt * 2)
                    is_strip = r.u32()
                    r.skip(4)
                    r.u16()
                    if flag == 0x90019:
                        r.skip(4)
                    elif flag < 0x90012 or flag > 0x90014:
                        r.skip(6)
                    subs.append((refs, idata, icnt, is_strip))
                if vcnt == 0 or attrs[3] == 0xFF:
                    continue
                for refs, idata, icnt, is_strip in subs:
                    sm = Submesh()
                    sm.verts = vdata
                    sm.stride = stride
                    sm.attrs = attrs
                    sm.indices = idata
                    sm.is_strip = (is_strip != 0)
                    sm.bone_refs = refs
                    sm.obj_index = oi
                    sm.bone_base = bone_base
                    sm.rigid = (attrs[6] == 0xFF)
                    pending.append(sm)

            block0 = read_string_block(r)
            block1 = read_string_block(r)
            r.skip(0xC)
            mat_num = r.u32()
            if mat_num > 4096:
                return None
            techs = []
            for _ in range(mat_num):
                rec = r.raw(0x38)
                techs.append((rec[0], rec[15]))
            r.skip(0x20)

            segs = []
            for s in block0:
                if not is_shared_ref(s):
                    segs.append([s])
                elif segs:
                    segs[-1].append(s)
            obj_mat = []
            for oi in range(object_num):
                sg = block1[oi] if oi < len(block1) else 'material'
                seg = segs[oi] if oi < len(segs) else ['']
                fl = obj_flags[oi] if oi < len(obj_flags) else 0
                mi = obj_mati[oi] if oi < len(obj_mati) else 0
                tc, pr = techs[mi] if mi < len(techs) else (0, 1)
                obj_mat.append((sg, seg[0], seg[1:], tc, pr))
            base = len(materials)
            materials.extend(obj_mat)
            for sm in pending:
                sm.obj_index += base
                submeshes.append(sm)

        r.skip(8)
        bone_count = r.u32()
        if bone_count > 4096:
            return None
        for _ in range(bone_count):
            name_pos = r.p
            name = r.cstr()
            r.p = name_pos + 0x20
            m12 = r.floats(12)
            parent = r.i16()
            bones.append((name, -1 if parent < 0 else bone_base + parent, m12))
        r.skip(0x68)

    return {'submeshes': submeshes, 'bones': bones, 'materials': materials}


def bind_matrix(m12):
    R = Matrix((m12[0:3], m12[3:6], m12[6:9]))
    t = Vector(m12[9:12])
    M = R.to_4x4()
    M.translation = -(R @ t)
    return M


def strip_to_tris(idx, count):
    tris = []
    for t in range(count - 2):
        a, b, c = idx[t], idx[t + 1], idx[t + 2]
        if a == b or b == c or a == c:
            continue
        tris.append((a, b, c) if t % 2 else (a, c, b))
    return tris


def bits_be(d, base, bitoff, n):
    v = 0
    for i in range(n):
        b = bitoff + i
        v = (v << 1) | ((d[base + (b >> 3)] >> (7 - (b & 7))) & 1)
    return v


def key_time(d, sb, fmt):
    if fmt == 0x0F:
        return d[sb + 0x0C] | (d[sb + 0x0D] << 8)
    hi = d[sb + fmt - 2]
    lo = d[sb + fmt - 1]
    if fmt not in (0x0B, 0x09):
        hi &= 0x03
    return (hi << 8) | lo


def _remap(v, qmin, qspan):
    return (qspan * 0.007843138) * (v + 1.0) * 0.5 + (qmin * 0.007843138 - 1.0)


def dec_quat(d, sb, mode, bb):
    if mode == 0x02:
        b0 = d[sb]
        x = (b0 >> 6) * 0.6666667 - 1
        y = ((b0 >> 4) & 3) * 0.6666667 - 1
        z = ((b0 >> 2) & 3) * 0.6666667 - 1
    elif mode == 0x03:
        b0, b1 = d[sb], d[sb + 1]
        x = (b0 >> 4) * 0.13333334 - 1
        y = (((b0 & 0xF) << 1) | (b1 >> 7)) * 0.06451613 - 1
        z = ((b1 >> 2) & 0x1F) * 0.06451613 - 1
    elif mode == 0x04:
        b0, b1, b2 = d[sb], d[sb + 1], d[sb + 2]
        x = (b0 >> 1) * 0.015748031 - 1
        y = (((b0 & 1) * 0x40) + (b1 >> 2)) * 0.015748031 - 1
        z = (((b1 & 3) * 0x40) + (b2 >> 2)) * 0.007843138 - 1
    elif mode == 0x06:
        b0, b1, b2, b3, b4 = d[sb:sb + 5]
        x = ((b0 << 4) + (b1 >> 4)) * 0.0004884005 - 1
        y = ((b3 >> 7) + ((((b1 & 0xF) << 8) + b2) * 2)) * 0.00024417043 - 1
        z = (((b3 & 0x7F) * 0x40) + (b4 >> 2)) * 0.00024417043 - 1
    elif mode == 0x07:
        b0, b1, b2, b3, b4, b5 = d[sb:sb + 6]
        x = ((b0 * 0x80) + (b1 >> 1)) * 6.103702e-05 - 1
        y = ((((b1 & 1) * 0x100) + b2) * 0x40 + (b3 >> 2)) * 6.103702e-05 - 1
        z = ((((b3 & 3) * 0x100) + b4) * 0x40 + (b5 >> 2)) * 3.0518044e-05 - 1
    elif mode == 0x08:
        b0, b1, b2, b3, b4, b5, b6 = d[sb:sb + 7]
        x = ((b2 >> 6) + (((b0 << 8) | b1) * 4)) * 7.629424e-06 - 1
        y = (((b2 & 0x3F) * 0x100 + b3) * 0x10 + (b4 >> 4)) * 7.629424e-06 - 1
        z = (((b4 & 0x0F) * 0x100 + b5) * 0x40 + (b6 >> 2)) * 7.629424e-06 - 1
    elif mode == 0x0A:
        b0, b1, b2, b3, b4, b5, b6, b7, b8 = d[sb:sb + 9]
        xb = (((b0 << 8) | b1) << 7) | (b2 >> 1)
        yb = (((((b2 & 1) << 8) | b3) << 8 | b4) << 6) | (b5 >> 2)
        zb = (((((b5 & 3) << 8) | b6) << 8 | b7) << 6) | (b8 >> 2)
        x = xb * 2.384186e-07 - 1
        y = yb * 2.384186e-07 - 1
        z = zb * 1.192093e-07 - 1
    elif mode == 0x0B:
        x = ((d[sb] << 16) | (d[sb + 1] << 8) | d[sb + 2]) * 1.192093e-07 - 1
        y = ((d[sb + 3] << 16) | (d[sb + 4] << 8) | d[sb + 5]) * 1.192093e-07 - 1
        z = ((d[sb + 6] << 16) | (d[sb + 7] << 8) | d[sb + 8]) * 1.192093e-07 - 1
    elif mode == 0x0D:
        x = bits_be(d, sb, 0, 24) * 1.192093e-07 - 1
        y = bits_be(d, sb, 24, 24) * 1.192093e-07 - 1
        z = bits_be(d, sb, 48, 24) * 1.192093e-07 - 1
    elif mode == 0x0E:
        x = bits_be(d, sb, 0, 13) * 0.00024417043 - 1
        y = bits_be(d, sb, 13, 13) * 0.00024417043 - 1
        z = bits_be(d, sb, 26, 14) * 0.00012207776 - 1
    elif mode == 0x0F:
        x, y, z = struct.unpack_from('<3f', d, sb)
        w2 = 1 - x * x - y * y - z * z
        return (x, y, z, sqrt(w2) if w2 > 0 else 0.0)
    else:
        return (0.0, 0.0, 0.0, 1.0)
    qx = _remap(x, bb[0], bb[1])
    qy = _remap(y, bb[2], bb[3])
    qz = _remap(z, bb[4], bb[5])
    w2 = 1 - qx * qx - qy * qy - qz * qz
    return (qx, qy, qz, sqrt(w2) if w2 > 0 else 0.0)


def dec_vec3(d, sb, mode, mm):
    if mode == 0x02:
        b0 = d[sb]
        tx = (b0 >> 6) * 0.33333334
        ty = ((b0 >> 4) & 3) * 0.33333334
        tz = ((b0 >> 2) & 3) * 0.33333334
    elif mode == 0x03:
        b0, b1 = d[sb], d[sb + 1]
        tx = (b0 >> 4) * 0.06666667
        ty = (((b0 & 0xF) << 1) | (b1 >> 7)) * 0.032258064
        tz = ((b1 >> 2) & 0x1F) * 0.032258064
    elif mode == 0x05:
        b0, b1, b2, b3 = d[sb:sb + 4]
        tx = ((b1 >> 6) + b0 * 4) * 0.0009775171
        ty = (((b1 & 0x3F) * 0x10) + (b2 >> 4)) * 0.0009775171
        tz = (((b2 & 0xF) * 0x40) + (b3 >> 2)) * 0.0009775171
    elif mode == 0x08:
        b0, b1, b2, b3, b4, b5, b6 = d[sb:sb + 7]
        tx = ((b2 >> 6) + ((b0 << 8) | b1) * 4) * 3.814712e-06
        ty = (((b2 & 0x3F) * 0x100 + b3) * 0x10 + (b4 >> 4)) * 3.814712e-06
        tz = (((b4 & 0x0F) * 0x100 + b5) * 0x40 + (b6 >> 2)) * 3.814712e-06
    elif mode == 0x09:
        b0, b1, b2, b3, b4, b5, b6 = d[sb:sb + 7]
        tx = ((b2 >> 5) + ((b0 << 8) | b1) * 8) * 1.9073523e-06
        ty = (((b2 & 0x1F) * 0x100 + b3) * 0x40 + (b4 >> 2)) * 1.9073523e-06
        tz = (((b4 & 3) * 0x100 + b5) * 0x100 + b6) * 3.814712e-06
    elif mode == 0x0E:
        tx = bits_be(d, sb, 0, 0x13) * 1.9073523e-06
        ty = bits_be(d, sb, 0x13, 0x13) * 1.9073523e-06
        tz = bits_be(d, sb, 0x26, 0x12) * 3.814712e-06
    elif mode == 0x0F:
        return struct.unpack_from('<3f', d, sb)
    else:
        return (0.0, 0.0, 0.0)
    return ((1 - tx) * mm[0] + tx * mm[3],
            (1 - ty) * mm[1] + ty * mm[4],
            (1 - tz) * mm[2] + tz * mm[5])


def parse_bnm(data):
    d = data
    if len(d) < 0x84:
        return None
    shift = -4 if (chr(d[0]).isalpha() and chr(d[1]).isalpha()) else 0

    def A(o):
        return o + shift

    name = d[A(4):A(4) + 32].split(b'\x00')[0].decode('ascii', 'replace')
    fps = struct.unpack_from('<f', d, A(0x24))[0]
    frames = struct.unpack_from('<I', d, A(0x28))[0] & 0xFFFF
    ntr = struct.unpack_from('<I', d, A(0x2C))[0]
    if not (1 <= ntr <= 1024) or not (1.0 <= fps <= 240.0):
        return None
    tbl = struct.unpack_from('<I', d, A(0x30))[0] + shift
    mm_a = list(struct.unpack_from('<6f', d, A(0x4C)))
    mm_b = list(struct.unpack_from('<6f', d, A(0x64)))

    hdrs = []
    for i in range(ntr):
        th = struct.unpack_from('<I', d, tbl + i * 4)[0] + shift
        if th < 0 or th + 0x20 > len(d):
            return None
        rk, tk = struct.unpack_from('<2H', d, th + 4)
        mmptr = struct.unpack_from('<I', d, th + 8)[0] + shift
        bb = d[th + 0x0C:th + 0x12]
        fmt = d[th + 0x12]
        rrel, trel = struct.unpack_from('<2i', d, th + 0x14)
        cid = struct.unpack_from('<H', d, th + 0x1C)[0]
        hdrs.append((th, rk, tk, mmptr, bb, fmt, rrel, trel, cid))

    ptrs = sorted(set(h[3] for h in hdrs))
    tracks = []
    for th, rk, tk, mmptr, bb, fmt, rrel, trel, cid in hdrs:
        rmode = fmt & 0x0F
        tmode = (fmt >> 4) & 0x0F
        mm = mm_a if (len(ptrs) <= 1 or mmptr == ptrs[0]) else mm_b
        rot, trn = [], []
        if rk and 0 < rmode < 16 and ROT_STRIDE[rmode]:
            st = ROT_STRIDE[rmode]
            for k in range(rk):
                sb = th + rrel + k * st
                if sb < 0 or sb + st > len(d):
                    break
                rot.append((key_time(d, sb, rmode), dec_quat(d, sb, rmode, bb)))
            for k in range(1, len(rot)):
                p = rot[k - 1][1]
                c = rot[k][1]
                if sum(p[i] * c[i] for i in range(4)) < 0:
                    rot[k] = (rot[k][0], tuple(-v for v in c))
        if tk and 0 < tmode < 16 and TRANS_STRIDE[tmode]:
            st = TRANS_STRIDE[tmode]
            for k in range(tk):
                sb = th + trel + k * st
                if sb < 0 or sb + st > len(d):
                    break
                trn.append((key_time(d, sb, tmode), dec_vec3(d, sb, tmode, mm)))
        if rot or trn:
            tracks.append({'cid': cid, 'rot': rot, 'trans': trn})
    if not tracks:
        return None
    return {'name': name, 'fps': fps, 'frames': frames, 'tracks': tracks}


def eval_rot(keys, tm):
    if tm <= keys[0][0]:
        return keys[0][1]
    if tm >= keys[-1][0]:
        return keys[-1][1]
    for i in range(1, len(keys)):
        if keys[i][0] == tm:
            return keys[i][1]
        if keys[i][0] > tm:
            a_t, a_q = keys[i - 1]
            b_t, b_q = keys[i]
            f = (tm - a_t) / float(b_t - a_t)
            out = tuple(a_q[k] * (1 - f) + b_q[k] * f for k in range(4))
            n = sqrt(sum(c * c for c in out)) or 1.0
            return tuple(c / n for c in out)
    return keys[-1][1]


def eval_trans(keys, tm):
    if tm <= keys[0][0]:
        return keys[0][1]
    if tm >= keys[-1][0]:
        return keys[-1][1]
    for i in range(1, len(keys)):
        if keys[i][0] == tm:
            return keys[i][1]
        if keys[i][0] > tm:
            a_t, a_v = keys[i - 1]
            b_t, b_v = keys[i]
            f = (tm - a_t) / float(b_t - a_t)
            return tuple(a_v[k] * (1 - f) + b_v[k] * f for k in range(3))
    return keys[-1][1]


def build_texture_index(msh_path):
    index = {}
    roots = []
    base = os.path.dirname(os.path.abspath(msh_path))
    roots.append(base)
    p = base
    for _ in range(6):
        p = os.path.dirname(p)
        if not p or p == os.path.dirname(p):
            break
        if os.path.isdir(os.path.join(p, 'textures')) or os.path.isdir(os.path.join(p, 'meshes')):
            roots.append(p)
            break
    for root in roots:
        for dirpath, _dn, files in os.walk(root):
            for f in files:
                stem, ext = os.path.splitext(f)
                if ext.lower() in IMAGE_EXTS:
                    index.setdefault(stem.lower(), os.path.join(dirpath, f))
    return index


def set_blended(mat, shadows=False):
    for attr, val in (('blend_method', 'BLEND'),
                      ('surface_render_method', 'BLENDED'),
                      ('shadow_method', 'NONE' if not shadows else 'HASHED')):
        try:
            setattr(mat, attr, val)
        except (AttributeError, TypeError):
            pass
    try:
        mat.use_transparent_shadow = shadows
    except AttributeError:
        pass
    try:
        mat.use_backface_culling = False
    except AttributeError:
        pass


def is_skybox_name(name):
    """True for names the game itself treats as the skybox/skydome.

    Found in the sibling Maya plug-in for this game: a name-matching pass
    over the scene's object names checks for an exact match on "skybox" or
    "skydome", or a "_skybox"/"_skydome" suffix, and that's the only thing
    that decides whether the scene has a sky at all -- there is no
    dedicated per-object flag for it anywhere in the mesh data. Maya's own
    check is a case-sensitive byte memcmp; we match case-insensitively here
    since asset naming casing isn't consistent across this game's files and
    there's no reason a Blender-side check needs to be stricter.
    """
    n = name.lower()
    return n in ('skybox', 'skydome') or n.endswith('_skybox') or n.endswith('_skydome')


def make_unlit(mat):
    """Rebuild mat as a plain unlit emission shader from its first image
    texture node, and turn off shadow interaction.

    The Maya plug-in installs a whole custom two-pass viewport render
    override to guarantee the sky draws behind everything else
    (RotsSkyFirstOverride / SkySceneRender, "sky first" then "ordinary
    level after sky depth clear") -- Blender doesn't need any of that
    machinery, since the World background is already always drawn behind
    regular geometry. The only things actually worth carrying over are:
    the skybox shouldn't react to scene lighting (it's a painted backdrop,
    not a lit surface) and shouldn't cast or receive shadows.
    """
    nt = mat.node_tree
    tex_node = None
    out_node = None
    for n in nt.nodes:
        if tex_node is None and n.bl_idname == 'ShaderNodeTexImage':
            tex_node = n
        if n.bl_idname == 'ShaderNodeOutputMaterial':
            out_node = n
    if tex_node is None or out_node is None:
        return
    for n in list(nt.nodes):
        if n not in (tex_node, out_node):
            nt.nodes.remove(n)
    em = nt.nodes.new('ShaderNodeEmission')
    em.location = (200, 0)
    em.inputs['Strength'].default_value = 1.0
    nt.links.new(tex_node.outputs['Color'], em.inputs['Color'])
    nt.links.new(em.outputs['Emission'], out_node.inputs['Surface'])
    try:
        mat.shadow_method = 'NONE'
    except (AttributeError, TypeError):
        pass


def shader_mode(name):
    n = (name or '').lower()
    if 'heathaze' in n or 'heat_haze' in n:
        return 'HEATHAZE'
    if '_added' in n or n.endswith('added') or '_add_' in n:
        return 'ADDITIVE'
    if '_blend' in n or n.endswith('blend'):
        return 'TRANSPARENCY'
    return None


def has_alpha(img):
    try:
        px = list(img.pixels)
    except Exception:
        return False
    if not px:
        return False
    a = px[3::4]
    step = max(1, len(a) // 4096)
    return min(a[::step]) < 0.98


def alpha_range(img):
    """(min, max) of the sampled alpha channel. (1.0, 1.0) if the image has
    no usable alpha data at all -- callers treat that the same as a texture
    whose alpha is uniformly opaque.

    This mirrors a check found in a sibling Maya importer for the same game
    (reverse-engineered from its compiled plug-in): before trusting a
    material's technique byte, it samples the *actual decoded* alpha of the
    material's texture(s) and, if min==max==255 (no real alpha variance),
    downgrades the material to opaque regardless of what the technique byte
    says. A DXT1 texture's alpha is always a synthetic solid 255 (see the
    STX/DXT1 note below), and other formats can end up alpha=255 too -- in
    both cases 'blend/cutout enabled' from the technique byte is misleading
    and should not be trusted on its own.
    """
    try:
        px = list(img.pixels)
    except Exception:
        return (1.0, 1.0)
    if not px:
        return (1.0, 1.0)
    a = px[3::4]
    step = max(1, len(a) // 4096)
    sample = a[::step]
    if not sample:
        return (1.0, 1.0)
    return (min(sample), max(sample))


def alpha_is_real(img, threshold=0.98):
    """True if the image's alpha channel carries real variance (i.e. is not
    just a uniformly-opaque texture masquerading as having alpha, e.g. a
    DXT1 texture's synthetic solid-255 alpha plane)."""
    lo, _hi = alpha_range(img)
    return lo < threshold


def classify_alpha(img):
    try:
        px = list(img.pixels)
    except Exception:
        return 'IGNORE'
    if not px:
        return 'IGNORE'
    alpha = px[3::4]
    step = max(1, len(alpha) // 4096)
    sample = alpha[::step]
    total = len(sample)
    if not total:
        return 'IGNORE'
    lo = sum(1 for a in sample if a < 0.04)
    hi = sum(1 for a in sample if a > 0.96)
    if hi == total:
        return 'IGNORE'
    if (lo + hi) / total > 0.92:
        return 'TRANSPARENCY'
    return 'SPECULAR'


TECHNIQUE = {
    0x0D: 'GLOW',
    0x0E: 'TRANSPARENCY',
    0x0F: 'ADDITIVE',
    # Found only on m07_smsinkhole.msh's HangingVeg01 object so far (obj
    # header flag 0x80 set, soft-edged foliage-style alpha). Not in the
    # README's original technique table -- treat this as a working
    # hypothesis, not a confirmed id. If it shows up on non-foliage objects
    # elsewhere, re-check per README section 10.
    0x01: 'TRANSPARENCY',
    0x14: 'HEATHAZE',
}

# Opaque-family technique ids (README section 5): the object is opaque, and
# if its own texture carries real alpha variance, that alpha IS a
# reflection/gloss mask -- unconditionally, not just when a separate
# SharedMaps\Specular* texture is present. m07_rooftopcontour.msh (tech
# 0x0B) has no shared map at all and was falling through to classify_alpha's
# statistical guess, which misreads a sparse-highlight gloss mask as a hard
# cutout because both produce a similarly bimodal alpha histogram.
OPAQUE_GLOSS_TECHNIQUES = (0x00, 0x03, 0x0B)


def resolve_lightmap(refs, tex_index):
    for ref in refs or []:
        low = (ref or '').replace('\\', '/').lower()
        if 'lightmap' not in low and 'light_map' not in low:
            continue
        p = tex_index.get(tex_key(ref))
        if p:
            return p
    return None


def _set_uv_layer(me, name, values):
    if not me.polygons or not values:
        return False
    try:
        uvl = me.uv_layers.get(name) or me.uv_layers.new(name=name)
        flat = [0.0] * (len(me.loops) * 2)
        for li, loop in enumerate(me.loops):
            u, v = values[loop.vertex_index]
            flat[li * 2] = u
            flat[li * 2 + 1] = v
        uvl.data.foreach_set("uv", flat)
        return True
    except Exception as e:
        _log("  UV layer '%s' failed: %s" % (name, e))
        return False


def _set_vertex_colors(me, values):
    if not values or not hasattr(me, 'color_attributes'):
        return False
    try:
        attr = me.color_attributes.get(VERTEX_COLOR_LAYER)
        if attr is None:
            attr = me.color_attributes.new(
                name=VERTEX_COLOR_LAYER, type='BYTE_COLOR', domain='CORNER')
        for li, loop in enumerate(me.loops):
            attr.data[li].color = values[loop.vertex_index]
        return True
    except Exception as e:
        _log("  vertex color layer failed: %s" % e)
        return False


def _make_vertex_color_mix(nt, source_socket):
    try:
        vc = nt.nodes.new('ShaderNodeVertexColor')
        vc.layer = VERTEX_COLOR_LAYER
        vc.location = (-500, -180)
        mix = nt.nodes.new('ShaderNodeMixRGB')
        mix.blend_type = 'MULTIPLY'
        mix.inputs['Fac'].default_value = 1.0
        mix.location = (-80, 60)
        nt.links.new(source_socket, mix.inputs['Color1'])
        nt.links.new(vc.outputs['Color'], mix.inputs['Color2'])
        return mix.outputs['Color']
    except Exception:
        return source_socket


def _make_lightmap_mix(nt, source_socket, lightmap_path):
    if not lightmap_path or not os.path.exists(lightmap_path):
        return source_socket
    try:
        limg = bpy.data.images.load(lightmap_path, check_existing=True)
        limg.colorspace_settings.name = 'Non-Color'
        luv = nt.nodes.new('ShaderNodeUVMap')
        luv.uv_map = LIGHTMAP_UV_LAYER
        luv.location = (-700, -360)
        ltex = nt.nodes.new('ShaderNodeTexImage')
        ltex.image = limg
        ltex.interpolation = 'Linear'
        ltex.extension = 'REPEAT'
        ltex.location = (-500, -360)
        nt.links.new(luv.outputs['UV'], ltex.inputs['Vector'])
        mix = nt.nodes.new('ShaderNodeMixRGB')
        mix.blend_type = 'MULTIPLY'
        mix.inputs['Fac'].default_value = 1.0
        mix.location = (0, 40)
        nt.links.new(source_socket, mix.inputs['Color1'])
        nt.links.new(ltex.outputs['Color'], mix.inputs['Color2'])
        return mix.outputs['Color']
    except Exception as e:
        _log("  lightmap node failed: %s" % e)
        return source_socket


def make_material(name, tex_path, spec_path=None, tech=0, world=False,
                  glow_power=2.0, haze_strength=0.06, shader='', preset=None,
                  force_alpha=None, use_vertex_colors=False, lightmap_path=None):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (500, 0)
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (200, 0)
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    spec_input = None
    for key in ('Specular IOR Level', 'Specular'):
        if key in bsdf.inputs:
            spec_input = key
            break
    if spec_input:
        bsdf.inputs[spec_input].default_value = 0.05
    if 'Roughness' in bsdf.inputs:
        bsdf.inputs['Roughness'].default_value = 0.85
    if not tex_path or not os.path.exists(tex_path):
        return mat

    img = bpy.data.images.load(tex_path, check_existing=True)
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.interpolation = 'Linear'
    tex.extension = 'REPEAT'
    tex.location = (-350, 100)
    base_color = tex.outputs['Color']

    pair = sibling_on_off(tex_path)
    if pair:
        cur_state, other_path = pair
        oimg = bpy.data.images.load(other_path, check_existing=True)
        otex = nt.nodes.new('ShaderNodeTexImage')
        otex.image = oimg
        otex.interpolation = 'Linear'
        otex.extension = 'REPEAT'
        otex.location = (-350, 260)
        mix = nt.nodes.new('ShaderNodeMixRGB')
        mix.location = (-60, 160)
        mix.blend_type = 'MIX'
        on_tex, off_tex = (tex, otex) if cur_state else (otex, tex)
        nt.links.new(off_tex.outputs['Color'], mix.inputs['Color1'])
        nt.links.new(on_tex.outputs['Color'], mix.inputs['Color2'])
        # Fac 0 -> Color1 (off), Fac 1 -> Color2 (on). Default matches
        # whichever state this object was actually referencing on import,
        # so the default render doesn't change -- the driver just makes it
        # flippable afterwards.
        mat['power_state'] = 1.0 if cur_state else 0.0
        base_color = mix.outputs['Color']
        fcurve = mix.inputs['Fac'].driver_add('default_value')
        drv = fcurve.driver
        drv.type = 'AVERAGE'
        var = drv.variables.new()
        var.name = 'p'
        var.type = 'SINGLE_PROP'
        tgt = var.targets[0]
        tgt.id_type = 'MATERIAL'
        tgt.id = mat
        tgt.data_path = '["power_state"]'

    if use_vertex_colors:
        base_color = _make_vertex_color_mix(nt, base_color)
        mat['uses_vertex_colors'] = True
    if lightmap_path:
        base_color = _make_lightmap_mix(nt, base_color, lightmap_path)
        mat['lightmap_texture'] = os.path.basename(lightmap_path)
    nt.links.new(base_color, bsdf.inputs['Base Color'])

    mode = force_alpha
    if mode is None and tech in OPAQUE_GLOSS_TECHNIQUES and alpha_is_real(img):
        # Own-texture alpha is the gloss/reflection mask for this technique
        # family, regardless of whether a separate shared specular map is
        # present. Deciding this from the technique id first means we never
        # fall through to classify_alpha()'s shape-based guess, which
        # cannot tell a sparse-highlight gloss mask from a hard alpha
        # cutout -- both are bimodal.
        mode = 'SPECULAR'
    if mode is None:
        tech_mode = TECHNIQUE.get(tech)
        # GLOW and ADDITIVE/HEATHAZE don't read the base texture's alpha as
        # a transparency signal (GLOW uses it as an emission mask and stays
        # opaque-blended; ADDITIVE/HEATHAZE mix at a fixed strength), so a
        # uniformly-opaque alpha channel doesn't misrepresent them. Only
        # TRANSPARENCY actually keys the material's visibility off alpha,
        # so it's the one that needs the empirical check: if the decoded
        # texture has no real alpha variance, the technique byte's "blend
        # on" is the ltrim_01-style trap (see README, "technique id is the
        # field that is right every time" -- true for the *kind* of
        # surface, but a synthetic solid-255 alpha still means there is no
        # per-pixel transparency to draw).
        if tech_mode == 'TRANSPARENCY' and not alpha_is_real(img):
            tech_mode = None
        mode = tech_mode
    if mode is None:
        if spec_path and os.path.exists(spec_path):
            simg = bpy.data.images.load(spec_path, check_existing=True)
            # A shared specular/gloss map with a flat alpha channel carries
            # no real gloss variation either -- forcing SPECULAR from it
            # just paints the whole surface uniformly shiny or uniformly
            # dull, which reads as "alpha applied wrong" rather than as a
            # deliberate look.
            mode = 'SPECULAR' if alpha_is_real(simg) else 'IGNORE'
        elif world:
            mode = 'GLOW' if has_alpha(img) else 'IGNORE'
        else:
            mode = classify_alpha(img)

    if mode == 'HEATHAZE':
        nt.nodes.remove(bsdf)
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        tr.location = (200, 0)
        gl = nt.nodes.new('ShaderNodeBsdfGlossy')
        gl.location = (200, -220)
        gl.inputs['Roughness'].default_value = 0.35
        mix = nt.nodes.new('ShaderNodeMixShader')
        mix.location = (360, 0)
        mix.inputs['Fac'].default_value = max(0.0, min(haze_strength, 1.0))
        nt.links.new(tr.outputs['BSDF'], mix.inputs[1])
        nt.links.new(gl.outputs['BSDF'], mix.inputs[2])
        nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
        set_blended(mat)
        return mat

    if mode == 'GLOW':
        nt.links.new(base_color, bsdf.inputs['Base Color'])
        emc = 'Emission Color' if 'Emission Color' in bsdf.inputs else 'Emission'
        if emc in bsdf.inputs:
            nt.links.new(base_color, bsdf.inputs[emc])
        if 'Emission Strength' in bsdf.inputs:
            mul = nt.nodes.new('ShaderNodeMath')
            mul.operation = 'MULTIPLY'
            mul.location = (-60, -300)
            mul.inputs[1].default_value = glow_power
            nt.links.new(tex.outputs['Alpha'], mul.inputs[0])
            nt.links.new(mul.outputs['Value'], bsdf.inputs['Emission Strength'])
        return mat

    if mode == 'ADDITIVE':
        em = nt.nodes.new('ShaderNodeEmission')
        em.location = (200, -260)
        em.inputs['Strength'].default_value = max(glow_power, 1.0)
        add = nt.nodes.new('ShaderNodeAddShader')
        add.location = (360, -100)
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        tr.location = (200, -400)
        nt.links.new(base_color, em.inputs['Color'])
        nt.links.new(tr.outputs['BSDF'], add.inputs[0])
        nt.links.new(em.outputs['Emission'], add.inputs[1])
        nt.links.new(add.outputs['Shader'], out.inputs['Surface'])
        nt.nodes.remove(bsdf)
        set_blended(mat)
        add_uv_scroll(nt, mat, [tex])
        return mat

    if mode == 'TRANSPARENCY':
        nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
        set_blended(mat, shadows=True)
        add_uv_scroll(nt, mat, [tex])
    elif mode == 'SPECULAR':
        rough = nt.nodes.new('ShaderNodeMapRange')
        rough.location = (-60, -380)
        rough.inputs['To Min'].default_value = 0.9
        rough.inputs['To Max'].default_value = 0.25
        nt.links.new(tex.outputs['Alpha'], rough.inputs['Value'])
        nt.links.new(rough.outputs['Result'], bsdf.inputs['Roughness'])
        if spec_input:
            nt.links.new(tex.outputs['Alpha'], bsdf.inputs[spec_input])

    if spec_path and os.path.exists(spec_path):
        simg = bpy.data.images.load(spec_path, check_existing=True)
        simg.colorspace_settings.name = 'Non-Color'
        stex = nt.nodes.new('ShaderNodeTexImage')
        stex.image = simg
        stex.location = (-350, -420)
        inv = nt.nodes.new('ShaderNodeInvert')
        inv.location = (-60, -520)
        nt.links.new(stex.outputs['Color'], inv.inputs['Color'])
        nt.links.new(inv.outputs['Color'], bsdf.inputs['Roughness'])
        if spec_input:
            nt.links.new(stex.outputs['Color'], bsdf.inputs[spec_input])
    return mat


def resolve_spec(specs, tex_index):
    for s in specs:
        p = tex_index.get(tex_key(s))
        if p:
            return p
    return None


def _log(msg):
    print("[SWE3] %s" % msg)


def is_facial_clip(path):
    low = path.replace('\\', '/').lower()
    return ('facial' in low) or ('meshanim' in low)


def find_anim_files(msh_path):
    base = os.path.dirname(os.path.abspath(msh_path))
    char = os.path.basename(base).lower()

    root = None
    p = base
    for _ in range(8):
        nxt = os.path.dirname(p)
        if not nxt or nxt == p:
            break
        p = nxt
        try:
            entries = set(e.lower() for e in os.listdir(p))
        except OSError:
            continue
        if 'meshes' in entries:
            root = p
            break
    if root is None:
        root = os.path.dirname(base) or base

    all_bnm = []
    for dp, _dn, fs in os.walk(root):
        for f in fs:
            if f.lower().endswith('.bnm'):
                all_bnm.append(os.path.join(dp, f))
    if not all_bnm:
        _log("no .bnm anywhere under '%s'" % root)
        return []

    preferred = []
    for f in all_bnm:
        parts = [c.lower() for c in os.path.dirname(f).replace('\\', '/').split('/')]
        if char in parts:
            preferred.append(f)
    out = preferred or all_bnm
    out.sort(key=lambda f: (is_facial_clip(f), f.lower()))
    _log("root '%s': %d .bnm total, %d matching character '%s'"
         % (root, len(all_bnm), len(preferred), char))
    folders = {}
    for f in out:
        folders[os.path.dirname(f)] = folders.get(os.path.dirname(f), 0) + 1
    for dp in sorted(folders):
        _log("    %3d clips in %s" % (folders[dp], dp))
    return out


def import_msh(context, filepath, opts):
    data = open(filepath, 'rb').read()
    parsed = parse_msh(data)
    if not parsed or not parsed['submeshes']:
        return None, "could not parse MSH"

    raw_bones = parsed['bones']
    mats = parsed['materials']
    mirror = opts['mirror_x']
    scale = opts['scale']
    base_name = os.path.splitext(os.path.basename(filepath))[0]
    yup = Matrix.Rotation(1.5707963267948966, 4, 'X') if opts['y_up'] else Matrix.Identity(4)
    S = Matrix.Diagonal((-1.0, 1.0, 1.0)) if mirror else None

    tex_index = build_texture_index(filepath)

    names = [b[0] for b in raw_bones]
    parents = [b[1] for b in raw_bones]
    world = []
    for _n, _p, m12 in raw_bones:
        M = bind_matrix(m12)
        if S is not None:
            M2 = (S @ M.to_3x3() @ S).to_4x4()
            M2.translation = S @ M.translation
        else:
            M2 = M.copy()
        world.append(M2)

    origin_idx = -1
    if opts['origin_bone'] and world:
        have = [i for i, n in enumerate(names) if n.lower() == 'origin']
        if have:
            origin_idx = have[0]
        else:
            roots = [i for i, p in enumerate(parents) if p < 0]
            if roots:
                O = Matrix.Identity(4)
                O.translation = world[roots[0]].translation.copy()
                origin_idx = len(names)
                names.append('origin')
                parents.append(-1)
                world.append(O)
                for i in roots:
                    parents[i] = origin_idx

    arm_obj = None
    bl_names = list(names)
    if world and opts['import_skeleton']:
        arm = bpy.data.armatures.new(base_name + "_skel")
        arm_obj = bpy.data.objects.new(base_name + "_skel", arm)
        context.collection.objects.link(arm_obj)
        context.view_layer.objects.active = arm_obj
        bpy.ops.object.mode_set(mode='EDIT')
        ebs = []
        for i, nm in enumerate(names):
            eb = arm.edit_bones.new(nm)
            bl_names[i] = eb.name
            head = world[i].translation * scale
            kids = [j for j, p in enumerate(parents) if p == i]
            if kids:
                tail = world[kids[0]].translation * scale
            else:
                axis = world[i].to_3x3().col[1]
                if axis.length < 1e-6:
                    axis = Vector((0.0, 0.0, 1.0))
                tail = head + axis.normalized() * max(scale * 2.0, 1e-3)
            if (tail - head).length < 1e-4:
                tail = head + Vector((0.0, 0.0, max(scale * 2.0, 1e-3)))
            eb.head = head
            eb.tail = tail
            ebs.append(eb)
        for i, p in enumerate(parents):
            if 0 <= p < len(ebs):
                ebs[i].parent = ebs[p]
        bpy.ops.object.mode_set(mode='OBJECT')
        arm_obj.matrix_world = yup

    created = []
    for si, sm in enumerate(parsed['submeshes']):
        a = sm.attrs
        stride = sm.stride
        vcnt = len(sm.verts) // stride if stride else 0
        if vcnt == 0:
            continue
        n_off = a[1] if a[1] != 0xFF else None
        color_off = a[2] if a[2] != 0xFF else None
        uv_off = a[3] if a[3] != 0xFF else None
        lm_uv_off = a[4] if a[4] != 0xFF else None
        w_off = a[6] if a[6] != 0xFF else None
        b_off = a[7] if a[7] != 0xFF else None

        idx = struct.unpack_from('<%dH' % (len(sm.indices) // 2), sm.indices, 0)
        used = sorted(set(idx))
        if not used or max(used) >= vcnt:
            continue
        remap = {v: i for i, v in enumerate(used)}

        verts, norms, uvs, lm_uvs, vcols, skin = [], [], [], [], [], []
        sx = -1.0 if mirror else 1.0
        for v in used:
            o = v * stride
            x, y, z = struct.unpack_from('<3f', sm.verts, o)
            verts.append(Vector((x * sx, y, z)) * scale)
            if n_off is not None:
                nx = (sm.verts[o + n_off] - 128) / 127.0
                ny = (sm.verts[o + n_off + 1] - 128) / 127.0
                nz = (sm.verts[o + n_off + 2] - 128) / 127.0
                norms.append(Vector((nx * sx, ny, nz)))
            else:
                norms.append(Vector((0.0, 0.0, 1.0)))
            if color_off is not None and color_off + 4 <= stride:
                r8, g8, b8, a8 = sm.verts[o + color_off:o + color_off + 4]
                vcols.append((r8 / 255.0, g8 / 255.0, b8 / 255.0, a8 / 255.0))
            else:
                vcols.append((1.0, 1.0, 1.0, 1.0))
            if uv_off is not None:
                u, vv = struct.unpack_from('<2f', sm.verts, o + uv_off)
                uvs.append((u, 1.0 - vv))
            else:
                uvs.append((0.0, 0.0))
            if lm_uv_off is not None and lm_uv_off + 8 <= stride:
                lu, lv = struct.unpack_from('<2f', sm.verts, o + lm_uv_off)
                lm_uvs.append((lu, 1.0 - lv))
            else:
                lm_uvs.append((0.0, 0.0))
            if sm.rigid or w_off is None or b_off is None or not sm.bone_refs:
                skin.append([])
            else:
                links = []
                for k in range(4):
                    w = sm.verts[o + w_off + k]
                    if not w:
                        continue
                    ri = sm.verts[o + b_off + k] // 3
                    bi = (sm.bone_base + sm.bone_refs[ri]) if ri < len(sm.bone_refs) else sm.bone_base
                    links.append((bi, w / 255.0))
                skin.append(links or [(sm.bone_base, 1.0)])

        if sm.is_strip:
            tris = strip_to_tris(idx, len(idx))
        else:
            tris = [(idx[i], idx[i + 1], idx[i + 2]) for i in range(0, len(idx) - 2, 3)]
        faces = [(remap[a_], remap[b_], remap[c_]) for a_, b_, c_ in tris
                 if a_ in remap and b_ in remap and c_ in remap]
        if not faces:
            continue

        agree = total = 0
        for f in faces[:200]:
            e1 = verts[f[1]] - verts[f[0]]
            e2 = verts[f[2]] - verts[f[0]]
            fn = e1.cross(e2)
            vn = norms[f[0]] + norms[f[1]] + norms[f[2]]
            if fn.length < 1e-9 or vn.length < 1e-9:
                continue
            total += 1
            if fn.normalized().dot(vn.normalized()) > 0:
                agree += 1
        if total and agree < total / 2:
            faces = [(f[0], f[2], f[1]) for f in faces]

        oname = "%s_%d" % (base_name, si)
        me = bpy.data.meshes.new(oname)
        obj = bpy.data.objects.new(oname, me)
        context.collection.objects.link(obj)
        me.from_pydata(verts, [], faces)
        me.validate(verbose=False, clean_customdata=False)
        me.update()

        if uv_off is not None and me.polygons:
            _set_uv_layer(me, "UVMap", uvs)
        has_vcols = bool(color_off is not None and opts.get('import_vertex_colors', True))
        if has_vcols:
            has_vcols = _set_vertex_colors(me, vcols)
        has_lm_uv = bool(lm_uv_off is not None and opts.get('import_lightmap_uv', True))
        if has_lm_uv:
            has_lm_uv = _set_uv_layer(me, LIGHTMAP_UV_LAYER, lm_uvs)

        if n_off is not None:
            try:
                me.normals_split_custom_set_from_vertices(
                    [n.normalized() if n.length > 1e-6 else Vector((0, 0, 1)) for n in norms])
                if hasattr(me, 'use_auto_smooth'):
                    me.use_auto_smooth = True
            except Exception:
                pass
        me.update()

        sg, tex, specs, tc, pr = mats[sm.obj_index] if sm.obj_index < len(mats) \
            else ('material', '', [], 0, 1)
        tpath = tex_index.get(tex_key(tex)) if tex else None
        lmpath = resolve_lightmap(specs, tex_index) if has_lm_uv else None
        mat = make_material("%s_%s" % (oname, tex or sg), tpath,
                            resolve_spec(specs, tex_index), tc,
                            shader=sg, preset=pr,
                            glow_power=opts.get('glow_power', 2.0),
                            haze_strength=opts.get('haze_strength', 0.06),
                            use_vertex_colors=(has_vcols and opts.get('use_vertex_colors', False)),
                            lightmap_path=lmpath)
        me['swe3_vertex_colors'] = bool(has_vcols)
        me['swe3_lightmap_uv'] = bool(has_lm_uv)
        if lmpath:
            me['swe3_lightmap_texture'] = os.path.basename(lmpath)
        me.materials.append(mat)

        if arm_obj and any(skin):
            vgs = {}
            for vi, links in enumerate(skin):
                for bi, w in links:
                    if not (0 <= bi < len(bl_names)):
                        continue
                    bn = bl_names[bi]
                    if bn not in vgs:
                        vgs[bn] = obj.vertex_groups.new(name=bn)
                    vgs[bn].add([vi], w, 'REPLACE')
            mod = obj.modifiers.new(name="Armature", type='ARMATURE')
            mod.object = arm_obj
            obj.parent = arm_obj
        else:
            obj.matrix_world = yup
        created.append(obj)

    n_anim = 0
    if arm_obj and opts['import_anims']:
        n_anim = apply_animations(context, arm_obj, names, parents, world, bl_names,
                                  filepath, mirror, scale, opts, origin_idx)

    tail = ""
    if opts['import_anims']:
        tail = ", %d animations" % n_anim
    msg = ("%s: %d meshes, %d bones, %d materials%s"
           % (base_name, len(created), len(world), len(mats), tail))
    _log(msg)
    return created, msg


def apply_animations(context, arm_obj, names, parents, world, bl_names,
                     msh_path, mirror, scale, opts, origin_idx):
    files = find_anim_files(msh_path)
    if not files:
        _log("no .bnm files found -> 0 animations")
        return 0

    limit = opts['anim_limit'] or len(files)
    conj = opts['anim_conjugate']

    name_to_index = {}
    for i, nm in enumerate(names):
        name_to_index.setdefault(nm.lower(), i)

    candidates = load_bone_registries(os.path.dirname(os.path.abspath(msh_path)))
    probe = None
    for path in files[:limit]:
        try:
            probe = parse_bnm(open(path, 'rb').read())
        except Exception:
            probe = None
        if probe:
            break
    registry, reg_label, best = None, "", -1
    for label, reg in candidates:
        if probe:
            hits = 0
            for t in probe['tracks']:
                cid = t['cid']
                if cid < len(reg) and reg[cid].lower() in name_to_index:
                    hits += 1
            score = hits
        else:
            score = len(reg)
        _log("registry %s: resolves %d/%d tracks" % (label, score,
                                                     len(probe['tracks']) if probe else 0))
        if score > best:
            registry, reg_label, best = reg, label, score
    if not registry:
        _log("bone registry empty -> 0 animations")
        return 0
    _log("using registry %s" % reg_label)

    nb = len(names)
    WBs = []
    for i in range(nb):
        M = world[i].copy()
        M.translation = world[i].translation * scale
        WBs.append(M)

    BLs = []
    BL_raw_t = []
    for i in range(nb):
        p = parents[i]
        BLs.append(WBs[i] if p < 0 else WBs[p].inverted() @ WBs[i])
        Mraw = world[i] if p < 0 else world[p].inverted() @ world[i]
        BL_raw_t.append(Mraw.translation.copy())

    entity_roots = set()
    for i in range(nb):
        if parents[i] < 0 or parents[i] == origin_idx:
            entity_roots.add(i)

    bone_depth = []
    for i in range(nb):
        d, j = 0, i
        while parents[j] >= 0:
            j = parents[j]
            d += 1
            if d > nb:
                break
        bone_depth.append(d)

    pbones, PRE, POST = [], [], []
    for i in range(nb):
        pb = arm_obj.pose.bones.get(bl_names[i])
        pbones.append(pb)
        if pb is None:
            PRE.append(Matrix.Identity(4))
            POST.append(Matrix.Identity(4))
            continue
        L = pb.bone.matrix_local
        p = parents[i]
        WBp = Matrix.Identity(4) if p < 0 else WBs[p]
        PRE.append(L.inverted() @ WBp)
        POST.append(BLs[i].inverted() @ WBp.inverted() @ L)
        pb.rotation_mode = 'QUATERNION'

    if not arm_obj.animation_data:
        arm_obj.animation_data_create()
    ad = arm_obj.animation_data

    made = 0
    first_act = None
    max_end = 1
    seen_names = set()
    n_bad_parse = 0
    n_unmatched = 0
    best_match = 0
    clip_index = []

    for path in files[:limit]:
        try:
            clip = parse_bnm(open(path, 'rb').read())
        except Exception as e:
            _log("parse error %s: %s" % (os.path.basename(path), e))
            n_bad_parse += 1
            continue
        if not clip:
            n_bad_parse += 1
            continue

        by_bone = {}
        for t in clip['tracks']:
            cid = t['cid']
            if cid >= len(registry):
                continue
            bi = name_to_index.get(registry[cid].lower())
            if bi is None or pbones[bi] is None:
                continue
            if bi == origin_idx and not opts['root_motion']:
                continue
            by_bone[bi] = t
        best_match = max(best_match, len(by_bone))
        if not by_bone:
            n_unmatched += 1
            continue

        real = [b for b in by_bone if b != origin_idx]
        if real:
            top = min(real, key=lambda b: bone_depth[b])
            if top not in entity_roots:
                _log("  %s: '%s' is an anchor, not animation - dropped"
                     % (os.path.basename(path), names[top]))
                del by_bone[top]
                if not by_bone:
                    n_unmatched += 1
                    continue

        nframes = (clip['frames'] + 1) // 2
        if nframes <= 0:
            tmax = 0
            for t in by_bone.values():
                for tm, _ in t['rot']:
                    tmax = max(tmax, tm)
                for tm, _ in t['trans']:
                    tmax = max(tmax, tm)
            nframes = tmax // 2 + 1
        nframes = max(1, nframes)

        cname = clip['name'] or os.path.splitext(os.path.basename(path))[0]
        if cname in seen_names:
            cname = "%s.%s" % (cname, os.path.splitext(os.path.basename(path))[0])
        seen_names.add(cname)

        act = bpy.data.actions.new(name=cname)
        act.use_fake_user = True
        assign_action(ad, act, arm_obj)

        for bi, t in by_bone.items():
            pb = pbones[bi]
            pre = PRE[bi]
            post = POST[bi]
            bind_rot = BLs[bi].to_3x3().to_4x4()
            bind_t = BL_raw_t[bi]
            is_root = parents[bi] < 0

            locs = []
            quats = []
            prev = None
            for f in range(nframes):
                tm = f * 2

                if t['rot']:
                    q = eval_rot(t['rot'], tm)
                    if mirror:
                        qq = Quaternion((q[3], q[0], -q[1], -q[2]))
                    else:
                        qq = Quaternion((q[3], q[0], q[1], q[2]))
                    if conj:
                        qq = qq.conjugated()
                    rot = qq.to_matrix().to_4x4()
                else:
                    rot = bind_rot.copy()

                if t['trans']:
                    v = eval_trans(t['trans'], tm)
                    tv = Vector((-v[0] if mirror else v[0], v[1], v[2]))
                    pos = tv if is_root else (bind_t + tv)
                else:
                    pos = bind_t

                anim_local = rot
                anim_local.translation = pos * scale

                basis = pre @ anim_local @ post
                loc, quat, _s = basis.decompose()
                if prev is not None and quat.dot(prev) < 0.0:
                    quat = Quaternion((-quat.w, -quat.x, -quat.y, -quat.z))
                prev = quat
                locs.append(loc)
                quats.append(quat)

            grp = act.groups.new(name=pb.name)

            def write_curves(prop, count, values):
                base = pb.path_from_id(prop)
                for ci in range(count):
                    fc = act.fcurves.new(base, index=ci, action_group=grp.name)
                    fc.keyframe_points.add(count=nframes)
                    flat = []
                    for f in range(nframes):
                        flat.append(float(f))
                        flat.append(values[f][ci])
                    fc.keyframe_points.foreach_set("co", flat)
                    try:
                        for kp in fc.keyframe_points:
                            kp.interpolation = 'LINEAR'
                    except Exception:
                        pass
                    fc.update()

            write_curves("location", 3, locs)
            write_curves("rotation_quaternion", 4, quats)

        if first_act is None:
            first_act = act
            try:
                context.scene.render.fps = max(1, int(round(clip['fps'])))
            except Exception:
                pass
        clip_index.append((cname, act, nframes))
        max_end = max(max_end, nframes)
        made += 1

    _log("clips imported: %d | bnm files: %d | unparsable: %d | no bone match: %d "
         "| best track->bone match: %d of %d bones | registry: %d"
         % (made, len(files), n_bad_parse, n_unmatched, best_match, nb, len(registry)))
    if not clip_index:
        return 0

    scn = context.scene

    if opts['anim_layout'] == 'SEQUENCE':
        ad.action = None
        track = ad.nla_tracks.new()
        track.name = "SWE3 clips"
        f = 0
        placed = 0
        for cname, act, nframes in clip_index:
            try:
                strip = track.strips.new(cname, int(f), act)
                strip.frame_start = f
                strip.frame_end = f + max(1, nframes - 1)
                strip.blend_type = 'REPLACE'
                strip.extrapolation = 'NOTHING'
                bind_strip_slot(strip, act)
                placed += 1
            except Exception as e:
                _log("could not place strip '%s' at %d: %s" % (cname, f, e))
            f += max(1, nframes)
        end = f
        _log("laid %d/%d clips end to end on one NLA track, %d frames total"
             % (placed, len(clip_index), end))
    else:
        for cname, act, nframes in clip_index:
            try:
                tr = ad.nla_tracks.new()
                tr.name = cname
                st = tr.strips.new(cname, 0, act)
                st.blend_type = 'REPLACE'
                bind_strip_slot(st, act)
                tr.mute = True
            except Exception as e:
                _log("NLA stash failed for '%s': %s" % (cname, e))
        assign_action(ad, first_act, arm_obj)
        end = max_end
        _log("stashed %d clips; active action '%s'" % (len(clip_index), first_act.name))

    if opts['clip_markers']:
        f = 0
        for cname, _act, nframes in clip_index:
            try:
                mk = scn.timeline_markers.new(cname, frame=int(f))
                mk.select = False
            except Exception:
                break
            f += max(1, nframes)

    scn.frame_start = 0
    scn.frame_end = max(1, int(end) - 1)
    scn.frame_set(0)
    return made


class IMPORT_OT_swe3_msh(bpy.types.Operator, ImportHelper):
    bl_idname = "import_scene.swe3_msh"
    bl_label = "Import SW Ep3 Mesh"
    bl_options = {'REGISTER', 'UNDO'}

    filename_ext = ".msh"
    filter_glob: StringProperty(default="*.msh", options={'HIDDEN'})
    files: CollectionProperty(type=bpy.types.OperatorFileListElement, options={'HIDDEN'})
    directory: StringProperty(subtype='DIR_PATH', options={'HIDDEN'})

    scale: FloatProperty(name="Scale", default=0.05, min=0.0001, max=100.0)
    y_up: BoolProperty(name="Y-up to Z-up", default=True)
    mirror_x: BoolProperty(name="Mirror X (console handedness)", default=True)
    import_skeleton: BoolProperty(name="Skeleton and skinning", default=True)
    import_anims: BoolProperty(name="Import animations (.bnm)", default=True)
    anim_limit: IntProperty(name="Max animations (0 = all)", default=0, min=0, max=5000)
    anim_layout: EnumProperty(
        name="Clip layout",
        items=(
            ('SEQUENCE', "Sequential on timeline",
             "All clips end to end on one NLA track: press play and every animation "
             "runs in order, each named by its marker"),
            ('STASH', "One muted track each",
             "Each clip in its own muted NLA track; the first is the active action"),
        ),
        default='SEQUENCE',
    )
    origin_bone: BoolProperty(name="Add 'origin' root bone", default=True,
                              description="The engine's entity root. Required for correct "
                                          "root translation, as in the reference plugin")
    root_motion: BoolProperty(name="Root motion on origin", default=True)
    clip_markers: BoolProperty(name="Name each clip with a timeline marker", default=True,
                               description="Lays one named marker per clip along the timeline "
                                           "so you can see what was imported")
    anim_conjugate: BoolProperty(name="Conjugate animation rotation", default=True,
                                 description="Correct for Ep III assets (verified numerically on "
                                             "serra: core bones sit 17 deg from bind in idle, vs "
                                             "44 deg unconjugated). Turn off only to A/B test")

    def execute(self, context):
        opts = {
            'scale': self.scale,
            'y_up': self.y_up,
            'mirror_x': self.mirror_x,
            'import_skeleton': self.import_skeleton,
            'import_anims': self.import_anims,
            'anim_limit': self.anim_limit,
            'anim_layout': self.anim_layout,
            'origin_bone': self.origin_bone,
            'root_motion': self.root_motion,
            'clip_markers': self.clip_markers,
            'anim_conjugate': self.anim_conjugate,
        }
        paths = ([os.path.join(self.directory, f.name) for f in self.files]
                 if self.files else [self.filepath])
        total = 0
        for p in paths:
            try:
                objs, msg = import_msh(context, p, opts)
            except Exception as e:
                self.report({'ERROR'}, "%s: %s" % (os.path.basename(p), e))
                continue
            if objs is None:
                self.report({'WARNING'}, msg)
                continue
            total += len(objs)
            self.report({'INFO'}, msg)
        return {'FINISHED'} if total else {'CANCELLED'}


import re as _re

_SLP_KEY = _re.compile(rb'^[A-Za-z_][ -~]*$')


def _u32(b, p):
    return struct.unpack_from('<I', b, p)[0]


def _slp_str(v):
    if len(v) < 4:
        return ""
    n = _u32(v, 0)
    if n > len(v) - 4:
        return ""
    return v[4:4 + n].decode('ascii', 'replace').rstrip('\x00')


def _slp_props(b, p, n, end):
    out = {}
    for _ in range(n):
        if p + 4 > end:
            return None, p
        kl = _u32(b, p)
        if not (1 <= kl <= 64) or p + 8 + kl > end:
            return None, p
        key = b[p + 4:p + 4 + kl]
        if not _SLP_KEY.match(key):
            return None, p
        size = _u32(b, p + 4 + kl)
        if size < 4 or p + 4 + kl + size > end:
            return None, p
        out[key.decode()] = b[p + 8 + kl:p + 4 + kl + size]
        p += 4 + kl + size
    return out, p


def slp_scan(d):
    recs = []
    p, n = 0, len(d)
    while p < n - 12:
        cl = _u32(d, p)
        if 3 <= cl <= 48 and p + 12 + cl <= n:
            name = d[p + 4:p + 4 + cl]
            if _SLP_KEY.match(name):
                size = _u32(d, p + 4 + cl)
                nprops = _u32(d, p + 8 + cl)
                if 1 <= nprops <= 64 and 8 <= size <= (1 << 20) and p + size < n:
                    props, endp = _slp_props(d, p + 12 + cl, nprops,
                                             min(n, p + 12 + cl + size))
                    if props is not None:
                        recs.append((name.decode(), props))
                        p = endp
                        continue
        p += 1
    return recs


def slp_placements(data):
    recs = slp_scan(data)
    out = []

    for cls, pr in recs:
        if cls != 'IStaticManager':
            continue
        lst = pr.get('MGR_StrippedStaticsList')
        mmd = pr.get('MGR_ManagedMeshData')
        if not lst or not mmd:
            continue

        meshes = []
        p = 8
        while p + 4 <= len(mmd):
            n1 = _u32(mmd, p)
            if not (1 <= n1 <= 128) or p + 4 + n1 > len(mmd):
                break
            a = mmd[p + 4:p + 4 + n1].decode('ascii', 'replace').rstrip('\x00')
            p += 4 + n1
            if p + 4 > len(mmd):
                break
            n2 = _u32(mmd, p)
            if not (1 <= n2 <= 200) or p + 4 + n2 > len(mmd):
                break
            b = mmd[p + 4:p + 4 + n2].decode('ascii', 'replace').rstrip('\x00')
            p += 4 + n2
            meshes.append((a, b))

        count = _u32(lst, 0)
        _hdr, p = _slp_props(lst, 8, _u32(lst, 4), len(lst))
        if _hdr is None:
            continue
        for _ in range(count):
            if p + 4 > len(lst):
                break
            n = _u32(lst, p)
            if not (1 <= n <= 64):
                break
            e, p = _slp_props(lst, p + 4, n, len(lst))
            if e is None:
                break
            if 'MGR_WorldPosition' not in e or len(e['MGR_WorldPosition']) != 48:
                continue
            mid = _u32(e.get('MGR_ManagedMeshID', b'\0\0\0\0'), 0)
            if mid >= len(meshes):
                continue
            nm, fold = meshes[mid]
            sc = struct.unpack('<f', e['MGR_ScalingFactor'])[0] \
                if len(e.get('MGR_ScalingFactor', b'')) == 4 else 1.0
            out.append((fold + nm, struct.unpack('<12f', e['MGR_WorldPosition']), sc))

    for cls, pr in recs:
        if 'MeshName' not in pr:
            continue
        if 'Transform' not in pr or len(pr['Transform']) != 48:
            continue
        ref = _slp_str(pr['MeshName'])
        if not ref:
            continue
        sc = struct.unpack('<f', pr['Uniform scale'])[0] \
            if len(pr.get('Uniform scale', b'')) == 4 else 1.0
        out.append((ref, struct.unpack('<12f', pr['Transform']), sc))

    return out


def slp_lights(data):
    out = []
    for cls, pr in slp_scan(data):
        if cls != 'ILightManager' or '__lights' not in pr:
            continue
        L = pr['__lights']
        count = _u32(L, 0)
        first, p = _slp_props(L, 8, _u32(L, 4), len(L))
        if first is None:
            continue
        entries = [first]
        for _ in range(count - 1):
            if p + 4 > len(L):
                break
            n = _u32(L, p)
            if not (1 <= n <= 32):
                break
            e, p = _slp_props(L, p + 4, n, len(L))
            if e is None:
                break
            entries.append(e)
        for e in entries:
            try:
                pos = (struct.unpack('<f', e['__x'])[0],
                       struct.unpack('<f', e['__y'])[0],
                       struct.unpack('<f', e['__z'])[0])
                rgb = struct.unpack('<3f', e['__clr'])
                rng = _u32(e['__rng'], 0)
                itn = struct.unpack('<f', e['__intn'])[0]
            except Exception:
                continue
            out.append((pos, rgb, rng, itn))
    return out


def find_level_root(slp_path):
    p = os.path.dirname(os.path.abspath(slp_path))
    for _ in range(8):
        nxt = os.path.dirname(p)
        if not nxt or nxt == p:
            break
        p = nxt
        try:
            if 'meshes' in set(e.lower() for e in os.listdir(p)):
                return p
        except OSError:
            continue
    return os.path.dirname(os.path.abspath(slp_path))


def level_search_roots(root):
    roots = [root]
    parent = os.path.dirname(root)
    base = os.path.basename(root).lower()
    stem = base[:-9] if base.endswith('_unpacked') else base
    stem = stem.split('_seg')[0]
    try:
        for e in os.listdir(parent):
            full = os.path.join(parent, e)
            if not os.path.isdir(full) or os.path.normcase(full) == os.path.normcase(root):
                continue
            el = e.lower()
            if el.startswith(stem) and ('_seg' in el or el.startswith(stem + '_')):
                roots.append(full)
    except OSError:
        pass
    return roots


def msh_has_geometry(path):
    try:
        with open(path, 'rb') as fh:
            return fh.read().find(MSH_MAGIC) >= 0
    except Exception:
        return False


def build_msh_index(roots):
    by_rel, by_base = {}, {}
    n = 0
    for root in roots:
        for dp, _dn, fs in os.walk(root):
            for f in fs:
                if not f.lower().endswith('.msh'):
                    continue
                full = os.path.join(dp, f)
                n += 1
                rel = os.path.relpath(full, root).replace('\\', '/').lower()[:-4]
                by_rel.setdefault(rel, []).append(full)
                by_base.setdefault(os.path.splitext(f)[0].lower(), []).append(full)
    return by_rel, by_base, n


def resolve_mesh(ref, by_rel, by_base):
    r = ref.replace('\\', '/').lower().strip('/')
    if r.endswith('.msh'):
        r = r[:-4]
    while r.startswith('meshes/meshes/'):
        r = r[7:]
    cands = []
    for key in (r, 'meshes/' + r):
        for c in by_rel.get(key, []):
            if c not in cands:
                cands.append(c)
    for c in by_base.get(r.split('/')[-1], []):
        if c not in cands:
            cands.append(c)
    real = [c for c in cands if msh_has_geometry(c)]
    return real if real else []


def msh_static_meshdata(filepath, opts, tex_index, cache):
    if filepath in cache:
        return cache[filepath]
    try:
        raw = open(filepath, 'rb').read()
    except Exception as e:
        _log("  read failed %s: %s" % (os.path.basename(filepath), e))
        cache[filepath] = []
        return []
    try:
        parsed = parse_msh(raw)
    except Exception as e:
        _log("  parse EXCEPTION %s (%d bytes): %s"
             % (os.path.basename(filepath), len(raw), e))
        cache[filepath] = []
        return []
    if parsed is None:
        has_magic = raw.find(MSH_MAGIC)
        _log("  parse REJECTED %s (%d bytes, magic at %s)"
             % (os.path.basename(filepath), len(raw),
                ("0x%X" % has_magic) if has_magic >= 0 else "NOT FOUND"))
        cache[filepath] = []
        return []
    if not parsed['submeshes']:
        _log("  no submeshes in %s (%d bones, %d materials)"
             % (os.path.basename(filepath), len(parsed['bones']), len(parsed['materials'])))
        cache[filepath] = []
        return []

    mats = parsed['materials']
    mirror = opts['mirror_x']
    scale = opts['scale']
    base_name = os.path.splitext(os.path.basename(filepath))[0]
    sx = -1.0 if mirror else 1.0
    built = []

    for si, sm in enumerate(parsed['submeshes']):
        a, stride = sm.attrs, sm.stride
        vcnt = len(sm.verts) // stride if stride else 0
        if vcnt == 0:
            continue
        n_off = a[1] if a[1] != 0xFF else None
        color_off = a[2] if a[2] != 0xFF else None
        uv_off = a[3] if a[3] != 0xFF else None
        lm_uv_off = a[4] if a[4] != 0xFF else None
        idx = struct.unpack_from('<%dH' % (len(sm.indices) // 2), sm.indices, 0)
        used = sorted(set(idx))
        if not used or max(used) >= vcnt:
            continue
        remap = {v: i for i, v in enumerate(used)}

        verts, norms, uvs, lm_uvs, vcols = [], [], [], [], []
        for v in used:
            o = v * stride
            x, y, z = struct.unpack_from('<3f', sm.verts, o)
            verts.append(Vector((x * sx, y, z)) * scale)
            if n_off is not None:
                norms.append(Vector((((sm.verts[o + n_off] - 128) / 127.0) * sx,
                                     (sm.verts[o + n_off + 1] - 128) / 127.0,
                                     (sm.verts[o + n_off + 2] - 128) / 127.0)))
            else:
                norms.append(Vector((0.0, 0.0, 1.0)))
            if color_off is not None and color_off + 4 <= stride:
                r8, g8, b8, a8 = sm.verts[o + color_off:o + color_off + 4]
                vcols.append((r8 / 255.0, g8 / 255.0, b8 / 255.0, a8 / 255.0))
            else:
                vcols.append((1.0, 1.0, 1.0, 1.0))
            if uv_off is not None:
                u, vv = struct.unpack_from('<2f', sm.verts, o + uv_off)
                uvs.append((u, 1.0 - vv))
            else:
                uvs.append((0.0, 0.0))
            if lm_uv_off is not None and lm_uv_off + 8 <= stride:
                lu, lv = struct.unpack_from('<2f', sm.verts, o + lm_uv_off)
                lm_uvs.append((lu, 1.0 - lv))
            else:
                lm_uvs.append((0.0, 0.0))

        if sm.is_strip:
            tris = strip_to_tris(idx, len(idx))
        else:
            tris = [(idx[i], idx[i + 1], idx[i + 2]) for i in range(0, len(idx) - 2, 3)]
        faces = [(remap[x], remap[y], remap[z]) for x, y, z in tris
                 if x in remap and y in remap and z in remap]
        if not faces:
            continue

        agree = total = 0
        for f in faces[:200]:
            fn = (verts[f[1]] - verts[f[0]]).cross(verts[f[2]] - verts[f[0]])
            vn = norms[f[0]] + norms[f[1]] + norms[f[2]]
            if fn.length < 1e-9 or vn.length < 1e-9:
                continue
            total += 1
            if fn.normalized().dot(vn.normalized()) > 0:
                agree += 1
        if total and agree < total / 2:
            faces = [(f[0], f[2], f[1]) for f in faces]

        me = bpy.data.meshes.new("%s_%d" % (base_name, si))
        me.from_pydata(verts, [], faces)
        me.validate(verbose=False, clean_customdata=False)
        me.update()
        if uv_off is not None and me.polygons:
            _set_uv_layer(me, "UVMap", uvs)
        has_vcols = bool(color_off is not None and opts.get('import_vertex_colors', True))
        if has_vcols:
            has_vcols = _set_vertex_colors(me, vcols)
        has_lm_uv = bool(lm_uv_off is not None and opts.get('import_lightmap_uv', True))
        if has_lm_uv:
            has_lm_uv = _set_uv_layer(me, LIGHTMAP_UV_LAYER, lm_uvs)
        if n_off is not None:
            try:
                me.normals_split_custom_set_from_vertices(
                    [n.normalized() if n.length > 1e-6 else Vector((0, 0, 1)) for n in norms])
                if hasattr(me, 'use_auto_smooth'):
                    me.use_auto_smooth = True
            except Exception:
                pass
        sg, tex, specs, tc, pr = mats[sm.obj_index] if sm.obj_index < len(mats) \
            else ('material', '', [], 0, 1)
        tpath = tex_index.get(tex_key(tex)) if tex else None
        lmpath = resolve_lightmap(specs, tex_index) if has_lm_uv else None
        mat = make_material("%s_%s" % (base_name, tex or sg), tpath,
                            resolve_spec(specs, tex_index), tc,
                            shader=sg, preset=pr,
                            glow_power=opts.get('glow_power', 2.0),
                            haze_strength=opts.get('haze_strength', 0.06),
                            use_vertex_colors=(has_vcols and opts.get('use_vertex_colors', False)),
                            lightmap_path=lmpath)
        me['swe3_vertex_colors'] = bool(has_vcols)
        me['swe3_lightmap_uv'] = bool(has_lm_uv)
        if lmpath:
            me['swe3_lightmap_texture'] = os.path.basename(lmpath)
        me.materials.append(mat)
        built.append(me)

    cache[filepath] = built
    return built


def _wu32(d, p):
    return struct.unpack_from('<I', d, p)[0]

def _read_string_block(d, p, end):
    if p + 20 > end: return None, p
    buf_len = _wu32(d, p + 8)
    cnt = _wu32(d, p + 16)
    if cnt > 4096 or buf_len > (1 << 22): return None, p
    q = p + 20
    if q + 4*cnt + buf_len > end: return None, p
    offs = struct.unpack_from('<%dI' % cnt, d, q) if cnt else ()
    buf = d[q + 4*cnt: q + 4*cnt + buf_len]
    out = []
    for o in offs:
        if o >= len(buf): out.append(""); continue
        e = buf.find(b'\x00', o)
        out.append(buf[o:e if e >= 0 else len(buf)].decode('ascii', 'replace'))
    return out, q + 4*cnt + buf_len

def _read_object(d, p, end):
    a = list(d[p:p+11])
    stride = d[p+12]
    if a[0] != 0 or a[1] != 12 or a[3] != 16: return None
    if a[7:11] != [255]*4: return None
    if stride not in (28, 36) or not (2 < a[2] < stride): return None
    vcnt = _wu32(d, p+13)
    if not (0 < vcnt <= 65535): return None
    vs = p + 17
    q = vs + vcnt*stride
    if q + 8 > end: return None
    q += 4
    nsub = _wu32(d, q); q += 4
    if not (0 < nsub <= 64): return None
    subs = []
    for _ in range(nsub):
        if q + 8 > end: return None
        q += 4
        nref = _wu32(d, q); q += 4
        if nref > 4096 or q + 2*nref + 8 > end: return None
        q += 2*nref + 4
        icnt = _wu32(d, q); q += 4
        if not (0 < icnt <= 200000) or q + 2*icnt + 4 > end: return None
        idx = struct.unpack_from('<%dH' % icnt, d, q); q += 2*icnt
        if max(idx) >= vcnt: return None
        strip = _wu32(d, q); q += 4
        if strip not in (0, 1): return None
        q += 12
        subs.append((idx, strip != 0))
    return {'attrs': a, 'stride': stride, 'vcnt': vcnt,
            'vdata': d[vs:vs+vcnt*stride], 'subs': subs}, q

MAT_REC = 99
MAT_TEXIDX = 30


def parse_world_geometry(d, start, end):
    objs, p = [], start
    while p < end - 40:
        r = _read_object(d, p, end)
        if r is None:
            p += 1
            continue
        obj, q = r
        ti = -1
        rs = p - MAT_REC
        if rs >= start and rs + MAT_TEXIDX + 2 <= end:
            ti = struct.unpack_from('<H', d, rs + MAT_TEXIDX)[0] - 1
        obj['tex_index'] = ti
        obj['blend'] = struct.unpack_from('<I', d, rs)[0] & 0xFF if rs >= start else 0
        objs.append(obj)
        p = q
    return objs


def import_world_geo(path, opts, tex_index):
    d = open(path, 'rb').read()
    objs = parse_world_geometry(d, 0, len(d))
    if not objs:
        return []
    side = os.path.splitext(path)[0] + '.txt'
    tex = []
    if os.path.isfile(side):
        tex = [l.strip() for l in open(side).read().split('\n') if l.strip()]
    scale = opts['scale']
    sx = -1.0 if opts['mirror_x'] else 1.0
    stem = os.path.splitext(os.path.basename(path))[0]
    out = []

    for oi, o in enumerate(objs):
        stride, vdata = o['stride'], o['vdata']
        n_off = o['attrs'][1]
        color_off = o['attrs'][2]
        uv_off = o['attrs'][3]
        lm_uv_off = o['attrs'][4]
        for si, (idx, is_strip) in enumerate(o['subs']):
            used = sorted(set(idx))
            if not used:
                continue
            remap = {v: i for i, v in enumerate(used)}
            verts, norms, uvs, lm_uvs, vcols = [], [], [], [], []
            for v in used:
                b = v * stride
                x, y, z = struct.unpack_from('<3f', vdata, b)
                verts.append(Vector((x * sx, y, z)) * scale)
                norms.append(Vector((((vdata[b+n_off] - 128) / 127.0) * sx,
                                     (vdata[b+n_off+1] - 128) / 127.0,
                                     (vdata[b+n_off+2] - 128) / 127.0)))
                if color_off != 0xFF and color_off + 4 <= stride:
                    r8, g8, b8, a8 = vdata[b + color_off:b + color_off + 4]
                    vcols.append((r8 / 255.0, g8 / 255.0, b8 / 255.0, a8 / 255.0))
                else:
                    vcols.append((1.0, 1.0, 1.0, 1.0))
                u, vv = struct.unpack_from('<2f', vdata, b + uv_off)
                uvs.append((u, 1.0 - vv))
                if lm_uv_off != 0xFF and lm_uv_off + 8 <= stride:
                    lu, lv = struct.unpack_from('<2f', vdata, b + lm_uv_off)
                    lm_uvs.append((lu, 1.0 - lv))
                else:
                    lm_uvs.append((0.0, 0.0))
            tris = strip_to_tris(idx, len(idx)) if is_strip else \
                [(idx[i], idx[i+1], idx[i+2]) for i in range(0, len(idx) - 2, 3)]
            faces = [(remap[a], remap[b], remap[c]) for a, b, c in tris]
            if not faces:
                continue

            agree = total = 0
            for f in faces[:200]:
                fn = (verts[f[1]] - verts[f[0]]).cross(verts[f[2]] - verts[f[0]])
                vn = norms[f[0]] + norms[f[1]] + norms[f[2]]
                if fn.length < 1e-9 or vn.length < 1e-9:
                    continue
                total += 1
                if fn.normalized().dot(vn.normalized()) > 0:
                    agree += 1
            if total and agree < total / 2:
                faces = [(f[0], f[2], f[1]) for f in faces]

            me = bpy.data.meshes.new("%s_%03d_%d" % (stem, oi, si))
            me.from_pydata(verts, [], faces)
            me.validate(verbose=False, clean_customdata=False)
            _set_uv_layer(me, "UVMap", uvs)
            has_vcols = bool(color_off != 0xFF and opts.get('import_vertex_colors', True))
            if has_vcols:
                has_vcols = _set_vertex_colors(me, vcols)
            has_lm_uv = bool(lm_uv_off != 0xFF and opts.get('import_lightmap_uv', True))
            if has_lm_uv:
                has_lm_uv = _set_uv_layer(me, LIGHTMAP_UV_LAYER, lm_uvs)
            try:
                me.normals_split_custom_set_from_vertices(
                    [n.normalized() if n.length > 1e-6 else Vector((0, 0, 1)) for n in norms])
                if hasattr(me, 'use_auto_smooth'):
                    me.use_auto_smooth = True
            except Exception:
                pass
            me.update()

            ti = o.get('tex_index', -1)
            tname = tex[ti] if 0 <= ti < len(tex) else ''
            tpath = tex_index.get(tex_key(tname)) if tname else None
            lmpath = None
            if has_lm_uv and opts.get('import_lightmap_uv', True):
                for k, candidate in tex_index.items():
                    if 'lightmap' in k:
                        lmpath = candidate
                        break
            mat = make_material("%s_%s" % (stem, tex_key(tname) or 'mat'),
                                tpath, None, 0,
                                world=True, glow_power=opts['glow_power'],
                                force_alpha=('TRANSPARENCY'
                                             if o.get('blend', 0) & 0x80 else None),
                                use_vertex_colors=(has_vcols and opts.get('use_vertex_colors', False)),
                                lightmap_path=lmpath)
            me['swe3_vertex_colors'] = bool(has_vcols)
            me['swe3_lightmap_uv'] = bool(has_lm_uv)
            if lmpath:
                me['swe3_lightmap_texture'] = os.path.basename(lmpath)
            me.materials.append(mat)
            out.append(me)
    return out


def import_slp(context, filepath, opts):
    data = open(filepath, 'rb').read()
    places = slp_placements(data)
    if not places:
        return None, "no placements found in SLP"

    root = find_level_root(filepath)
    roots = level_search_roots(root)
    by_rel, by_base, nmsh = build_msh_index(roots)
    _log("level root '%s'" % root)
    for r in roots[1:]:
        _log("   also searching %s" % os.path.basename(r))
    _log("%d .msh files across %d folders, %d placements" % (nmsh, len(roots), len(places)))

    tex_index = {}
    for r in roots:
        for dp, _dn, fs in os.walk(r):
            for f in fs:
                stem, ext = os.path.splitext(f)
                if ext.lower() in IMAGE_EXTS:
                    tex_index.setdefault(stem.lower(), os.path.join(dp, f))
    _log("%d textures indexed" % len(tex_index))

    scale = opts['scale']
    yup = Matrix.Rotation(1.5707963267948966, 4, 'X') if opts['y_up'] else Matrix.Identity(4)
    S = Matrix.Diagonal((-1.0, 1.0, 1.0)) if opts['mirror_x'] else None

    name = os.path.splitext(os.path.basename(filepath))[0]
    coll = bpy.data.collections.new(name)
    context.collection.children.link(coll)

    cache = {}
    missing = set()
    built = []

    for ref, f, usc in places:
        meshdata, path = [], None
        for cand in resolve_mesh(ref, by_rel, by_base):
            meshdata = msh_static_meshdata(cand, opts, tex_index, cache)
            if meshdata:
                path = cand
                break
        if not meshdata:
            missing.add(ref)
            continue

        R = Matrix((f[0:3], f[3:6], f[6:9]))
        if opts['transpose_rot']:
            R = R.transposed()
        if usc not in (0.0, 1.0):
            R = R * usc
        pos = Vector(f[9:12])
        if S is not None:
            R = S @ R @ S
            pos = S @ pos
        M = R.to_4x4()
        M.translation = pos * scale
        built.append((yup @ M, meshdata, os.path.splitext(os.path.basename(path))[0]))

    n_shell = 0
    if opts['import_shell']:
        for r in roots:
            for dp, _dn, fs in os.walk(r):
                for f in sorted(fs):
                    if not f.lower().endswith('_world.geo'):
                        continue
                    md = import_world_geo(os.path.join(dp, f), opts, tex_index)
                    if not md:
                        continue
                    I = Matrix.Identity(4)
                    built.append((yup @ I, md, os.path.splitext(f)[0]))
                    n_shell += len(md)
                    _log("world geometry '%s': %d meshes" % (f, len(md)))

        placed = set(os.path.normcase(p) for p in cache if cache[p])
        shell_files = []
        for r in roots:
            for dp, _dn, fs in os.walk(r):
                for f in fs:
                    if not f.lower().endswith('.msh'):
                        continue
                    full = os.path.join(dp, f)
                    if os.path.normcase(full) in placed:
                        continue
                    if msh_has_geometry(full):
                        shell_files.append(full)
        seen_stem = set()
        for full in sorted(shell_files):
            stem = os.path.splitext(os.path.basename(full))[0].lower()
            if stem in seen_stem:
                continue
            seen_stem.add(stem)
            md = msh_static_meshdata(full, opts, tex_index, cache)
            if not md:
                continue
            I = Matrix.Identity(4)
            if S is not None:
                I = (S @ I.to_3x3() @ S).to_4x4()
            built.append((yup @ I, md, os.path.splitext(os.path.basename(full))[0]))
            n_shell += 1
        _log("unreferenced geometry imported at world origin: %d meshes" % n_shell)

    if not built:
        if missing:
            _log("%d mesh references could not be resolved, e.g. %s"
                 % (len(missing), list(sorted(missing))[:5]))
        return None, "%s: nothing could be built (%d unresolved refs)" % (name, len(missing))

    offset = Vector((0.0, 0.0, 0.0))
    if opts['recenter']:
        P = [M.translation for M, _md, _s in built]
        lo = Vector((min(p.x for p in P), min(p.y for p in P), min(p.z for p in P)))
        hi = Vector((max(p.x for p in P), max(p.y for p in P), max(p.z for p in P)))
        offset = -(lo + hi) * 0.5
        if opts['drop_to_floor']:
            offset.z = -lo.z

    root_obj = None
    if opts['parent_empty']:
        root_obj = bpy.data.objects.new(name + "_root", None)
        root_obj.empty_display_type = 'PLAIN_AXES'
        root_obj.empty_display_size = 5.0
        coll.objects.link(root_obj)

    made = 0
    for M, meshdata, stem in built:
        M = M.copy()
        M.translation = M.translation + offset
        for me in meshdata:
            ob = bpy.data.objects.new(stem, me)
            coll.objects.link(ob)
            ob.matrix_world = M
            if is_skybox_name(stem):
                for mat in me.materials:
                    if mat is not None:
                        make_unlit(mat)
                try:
                    ob.visible_shadow = False
                except AttributeError:
                    pass
            if root_obj is not None:
                ob.parent = root_obj
                ob.matrix_parent_inverse = Matrix.Identity(4)
                ob.matrix_world = M
            made += 1

    n_lights = 0
    if opts['import_lights']:
        S3 = Matrix.Diagonal((-1.0, 1.0, 1.0)) if opts['mirror_x'] else Matrix.Identity(3)
        for pos, rgb, rng, itn in slp_lights(data):
            r_bl = max(rng * scale, 1e-3)
            lamp = bpy.data.lights.new(name="light", type='POINT')
            lamp.color = rgb
            lamp.energy = max(itn, 0.0) * (r_bl ** 2) * opts['light_power']
            lamp.shadow_soft_size = r_bl * 0.1
            if hasattr(lamp, 'use_custom_distance'):
                lamp.use_custom_distance = True
                lamp.cutoff_distance = r_bl
            ob = bpy.data.objects.new("light", lamp)
            coll.objects.link(ob)
            p3 = S3 @ Vector(pos)
            M = Matrix.Translation(offset) @ yup @ Matrix.Translation(p3 * scale)
            ob.matrix_world = M
            if root_obj is not None:
                ob.parent = root_obj
                ob.matrix_parent_inverse = Matrix.Identity(4)
                ob.matrix_world = M
            n_lights += 1
        _log("lights: %d" % n_lights)

    if missing:
        _log("%d mesh references could not be resolved, e.g. %s"
             % (len(missing), list(sorted(missing))[:5]))
    P = [M.translation for M, _md, _s in built]
    size = (Vector((max(p.x for p in P), max(p.y for p in P), max(p.z for p in P)))
            - Vector((min(p.x for p in P), min(p.y for p in P), min(p.z for p in P))))
    _log("level spans %.0f x %.0f x %.0f blender units; shifted by (%.0f, %.0f, %.0f)"
         % (size.x, size.y, size.z, offset.x, offset.y, offset.z))
    msg = ("%s: %d objects, %d placements, %d shell meshes, %d lights%s"
           % (name, made, len(places), n_shell, n_lights,
              ", %d unresolved" % len(missing) if missing else ""))
    _log(msg)
    return [1] * made, msg


class IMPORT_OT_swe3_slp(bpy.types.Operator, ImportHelper):
    bl_idname = "import_scene.swe3_slp"
    bl_label = "Import SW Ep3 Level"
    bl_options = {'REGISTER', 'UNDO'}

    filename_ext = ".slp"
    filter_glob: StringProperty(default="*.slp", options={'HIDDEN'})

    scale: FloatProperty(name="Scale", default=0.05, min=0.0001, max=100.0,
                         description="Must match the scale used for .msh imports")
    y_up: BoolProperty(name="Y-up to Z-up", default=True)
    mirror_x: BoolProperty(name="Mirror X (console handedness)", default=True)
    transpose_rot: BoolProperty(name="Transpose instance rotation", default=True,
                                description="The level stores 3x3 bases row-major. Flip only "
                                            "if props end up rotated the wrong way")
    recenter: BoolProperty(name="Centre level on origin", default=True,
                           description="A level is authored tens of thousands of units away "
                                       "from the origin; this brings it to you")
    drop_to_floor: BoolProperty(name="Sit on the ground plane", default=True,
                                description="Put the level's lowest point at Z=0 instead of "
                                            "centring it vertically")
    import_lights: BoolProperty(name="Import lights", default=True,
                               description="The level ships 416 point lights with colour, "
                                           "reach and intensity; they rebuild the lighting")
    light_power: FloatProperty(name="Light power", default=1.0, min=0.0, max=100.0,
                               description="Multiplier on the imported light energy")
    haze_strength: FloatProperty(name="Heat haze visibility", default=0.06, min=0.0, max=1.0,
                                 description="HeatHaze layers distort the framebuffer in the "
                                             "engine; Blender cannot, so they are drawn as an "
                                             "almost invisible film. 0 hides them entirely")
    glow_power: FloatProperty(name="Glow strength", default=2.0, min=0.0, max=50.0,
                              description="On an opaque world surface the alpha channel is a "
                                          "glow mask (the lamps along a balcony edge); this "
                                          "scales how hard it emits")
    import_shell: BoolProperty(name="Import unplaced geometry (level shell)", default=True,
                               description="Floor, walls and ceiling are not listed as "
                                           "placements - they are authored in world space "
                                           "and shipped as geometry nothing refers to")
    parent_empty: BoolProperty(name="Parent everything to one empty", default=True,
                               description="Lets you move, rotate or hide the whole level "
                                           "by grabbing a single object")
    import_vertex_colors: BoolProperty(name="Import vertex colors", default=True)
    use_vertex_colors: BoolProperty(name="Use vertex colors in materials", default=False)
    import_lightmap_uv: BoolProperty(name="Import lightmap UV", default=True)

    def execute(self, context):
        opts = {
            'scale': self.scale,
            'y_up': self.y_up,
            'mirror_x': self.mirror_x,
            'transpose_rot': self.transpose_rot,
            'import_lights': self.import_lights,
            'light_power': self.light_power,
            'glow_power': self.glow_power,
            'haze_strength': self.haze_strength,
            'import_shell': self.import_shell,
            'recenter': self.recenter,
            'drop_to_floor': self.drop_to_floor,
            'parent_empty': self.parent_empty,
            'import_vertex_colors': self.import_vertex_colors,
            'use_vertex_colors': self.use_vertex_colors,
            'import_lightmap_uv': self.import_lightmap_uv,
        }
        try:
            objs, msg = import_slp(context, self.filepath, opts)
        except Exception as e:
            self.report({'ERROR'}, "%s: %s" % (os.path.basename(self.filepath), e))
            return {'CANCELLED'}
        if objs is None:
            self.report({'WARNING'}, msg)
            return {'CANCELLED'}
        self.report({'INFO'}, msg)
        return {'FINISHED'}


def menu_func_import_slp(self, context):
    self.layout.operator(IMPORT_OT_swe3_slp.bl_idname, text="Star Wars Ep3 Level (.slp)")


def menu_func_import(self, context):
    self.layout.operator(IMPORT_OT_swe3_msh.bl_idname, text="Star Wars Ep3 Mesh (.msh)")


def register():
    bpy.utils.register_class(IMPORT_OT_swe3_msh)
    bpy.utils.register_class(IMPORT_OT_swe3_slp)
    bpy.types.TOPBAR_MT_file_import.append(menu_func_import)
    bpy.types.TOPBAR_MT_file_import.append(menu_func_import_slp)


def unregister():
    bpy.types.TOPBAR_MT_file_import.remove(menu_func_import_slp)
    bpy.types.TOPBAR_MT_file_import.remove(menu_func_import)
    bpy.utils.unregister_class(IMPORT_OT_swe3_slp)
    bpy.utils.unregister_class(IMPORT_OT_swe3_msh)


if __name__ == "__main__":
    register()

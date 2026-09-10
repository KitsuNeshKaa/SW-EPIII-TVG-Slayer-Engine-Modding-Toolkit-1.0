# Star Wars Episode III (Slayer Engine) — Modding Toolkit 1.0

Reverse-engineered tools for *Star Wars Episode III: Revenge of the Sith* (2005,
The Collective / Slayer Engine). Xbox assets.

The engine's internal codename was **Vader** — level files still carry authoring
paths like `C:\Projects\Vader\Assets\engine\Levels\M01_SEP_Hangar_01.SLS`.

Two tools:

| file | what it does |
|---|---|
| `swe3_unpack.py` | unpacks `res_*.pak` into a browsable file tree Requires NUMPY lib |
| `io_import_swe3_msh.py` | Blender 3.0+ addon: meshes, skeletons, animations, whole levels |

Everything below was derived from the files themselves and validated against
ground truth (a 3ds Max export of M01, and in-game screenshots). Where a rule was
confirmed by measurement, the measurement is quoted — if you change that code,
re-run the check.

---

## 1. Unpacking

```
python3 swe3_unpack.py res_u113_cor_yoda.pak yoda_fs
```

### Unpack every pak into ONE shared folder

Each pak only ships what its level needs. Skyboxes, shared props and animations
live in *other* paks, so no single pak is self-contained:

```
for f in res_*.pak; do python3 swe3_unpack.py "$f" game_fs; done
```

Identical paths carry identical data, so the merged tree is safe.

### Segment paks are not optional

A level ships as `res_<level>.pak` **plus** `res_<level>_seg00..seg03.pak`.

- The main pak has the level layout (`.slp`) and *material-only* `.msh` stubs.
- The **geometry lives in the segment paks** — both the props and the level shell.

Unpack all of them, side by side, or the level will import as an empty shell.

---

## 2. Blender addon

Install via `Edit > Preferences > Add-ons > Install`, then:

- `File > Import > Star Wars Ep3 Mesh (.msh)` — characters and props
- `File > Import > Star Wars Ep3 Level (.slp)` — a whole level

Import **in place**, from the unpacked tree: the addon walks up to the pak root
and resolves textures, animations and segment geometry relative to it.

### Mesh / character import options

| option | default | notes |
|---|---|---|
| Scale | 0.05 | game units are large |
| Y-up to Z-up | on | the game is Y-up |
| Mirror X | on | consoles store the model left-handed |
| Skeleton and skinning | on | |
| Import animations (.bnm) | on | |
| Max animations | 0 (all) | |
| Clip layout | Sequential | all clips end to end on one NLA track |
| Add 'origin' root bone | on | required for correct root translation |
| Root motion on origin | on | |
| Name each clip with a timeline marker | on | |
| Conjugate animation rotation | on | verified; see §5 |

### Level import options

| option | default | notes |
|---|---|---|
| Scale | 0.05 | **must match** the scale used for `.msh` imports |
| Transpose instance rotation | on | the level stores 3x3 bases row-major |
| Import lights | on | 416 point lights in M01 |
| Light power | 1.0 | multiplier |
| Heat haze visibility | 0.06 | see §7 |
| Glow strength | 2.0 | see §7 |
| Import unplaced geometry | on | the level shell |
| Centre level on origin | on | a level sits ±28000 units from the origin |
| Sit on the ground plane | on | |
| Parent everything to one empty | on | |

Diagnostics go to the system console (`Window > Toggle System Console`), prefixed
`[SWE3]`. If something imports empty, read that first.

---

## 3. Containers

All little-endian.

### Streaming pak (type B)

Records:

```
u32 = 1 | u32 self_ptr | u32 rec_size | u32 data_size | u32 = 0 |
u32 pathlen | char path[] \0 | data[data_size] | padding
```

`self_ptr` equals the record's own offset — that is how the first record is
found. Payload is exactly `data_size` bytes; `rec_size` includes padding.

Header `+0x14` / `+0x18` hold the base and size of the animation blob.

`.bnm` files inside are 23-byte **stubs**, not animation data:

```
+0x07  u32 version (= 10)
+0x0F  u32 offset into the animation blob
+0x13  u32 size
```

The unpacker resolves them and writes the real animation.

### Level pak (type A)

Named resources on 0x800 boundaries:

```
name[32] | +0x24 next_offset | +0x28 size | +0x30 data
```

The header then points at two **unnamed trailing sections**:

```
+0x04  section A offset      +0x0C  section A size   (visibility data)
+0x08  section B offset      +0x10  section B size   (world geometry)
```

Sanity check that must hold: `A_off + A_len == B_off` and `B_off + B_len == filesize`.

> **This was the bug that hid the level shell for a long time.** The old resource
> walk ran straight into these sections and emitted junk files (`3@.msh`,
> `UF.msh`, `sF.msh` — the bytes `33 40` read as a 32-byte name). The unpacker now
> stops the walk at section A and writes section B to
> `levels/<pakname>_world.geo`, plus `levels/<pakname>_world.txt` listing the
> pak's texture resources **in order** (the geometry references them by index).

---

## 4. Textures

### STX (Xbox)

```
+0x08  format  (0 = A8R8G8B8 Morton-swizzled, 3 = DXT1, 4 = DXT5)
+0x0C  width
+0x10  height
+0x40  name[32]
+0x184 pixels   (from the magic)
```

For non-square textures the Morton swizzle interleaves only the low bits; the
excess bits of the longer side go on top.

### ST2 (PS2)

4bpp CLUT at 0xB4 (alpha: 0x80 = opaque; 16 colours occupy slots 0–7 and
16–23), pixels at 0x4B4, Dageron swizzle.

Both are converted to 32-bit TGA with alpha preserved.

**A DXT1 texture has no alpha, and it is written out as a solid 255.** That
matters: "every pixel opaque" means "no alpha channel", not "deliberately
opaque". The addon relies on this (`has_alpha`).

---

## 5. MSH — meshes, skeletons, materials

Magic `A1 03 C2 F8`. A file is chunks → groups → objects.

### Object

Every object is preceded by a **99-byte material header** (`0x4D + 0xB*2`), which
older tooling simply skipped. It is not padding:

```
+0x00  u8   blend flag   -- bit 0x80: alpha blending is ON for this object
+0x11  u8   material index into the material array below
+0x1E  u16  texture index (1-based) into block0
```

Then:

```
attrs[11] | u8 | u8 stride | u32 vertex_count | vertex data | submeshes
```

`attrs` are byte offsets into the vertex, `0xFF` = absent:

| index | meaning |
|---|---|
| 0 | position (float3) |
| 1 | normal (`u8[4]`, decode `(b - 128) / 127`) |
| 2 | colour |
| 3 | uv (float2, V flipped relative to Blender) |
| 4 | second uv (lightmap) |
| 6 | bone weights (`u8[4]`) |
| 7 | bone indices |

Known strides: 16 (pos + colour, shadow/collision), 20, 28, 36 (+lightmap uv), 44.

### Submesh

```
u32 | u32 nrefs | i16 bone_palette[nrefs] | u32 | u32 index_count |
u16 indices[] | u32 is_strip | u32 | u16 | (4 or 6 bytes, depending on file flag)
```

Indices are a triangle strip stitched with degenerate triangles; winding
alternates. Drop the degenerates.

**Bone palette.** A vertex's bone byte is a *palette* index times 3, not a global
bone index:

```
global_bone = chunk_bone_base + palette[raw_byte // 3]
```

Missing this drags a forearm onto the head. `chunk_bone_base` matters when a file
has more than one chunk.

### Skeleton

0x52-byte records:

```
name[16] | +0x20 3x3 matrix (column-major) | +0x44 position | +0x50 parent i16
```

The stored matrix is the **inverse bind pose**. Reading the first 9 floats as
rows gives the world rotation `R` directly, and the world position is `-R @ t`.

> The Noesis reference plugin does `transpose → invert`, which looks like it
> should differ but collapses to the same thing because `modelMatrix_t` stores
> rows. Do not "fix" this to a transpose-and-invert; it was tried and it exploded
> the skeleton.

### Materials

After a group's objects come two string blocks and a material array.

**block0** lists, per object, its diffuse texture name followed by any shared maps
it uses. Objects are recovered by segmenting on the non-shared entries:

```
[CloneAssassin, SharedMaps\SpecularMap], [CloneAssassin], [CloneAssassin, SharedMaps\SpecularMap], ...
```

The segment count matched the object count in every group of every mesh tested.

An object that carries a `SharedMaps\Specular*` entry uses its diffuse alpha as a
**gloss mask**; one that carries none does not.

**block1** is a shader-group name per object. Mostly it is a Maya shader name
(`serraClothSG`, `SlayerMayaShader4SG`) and says nothing — but the FX materials
name their technique outright, which is how the blend presets were found:

```
Shield_Door_Blend_S01   Shield_Door_Added_S02   SH_Shield01_White_S03   HeatHaze_S04
```

**Material array**: `u32 count`, then `count` records of `0x38` bytes, then 0x20
bytes. Two fields matter.

**Byte `+0` is the technique id — this is the authority.**

| `+0` | technique |
|---|---|
| `0x00`, `0x03`, `0x0B` | opaque; the alpha is a reflection / gloss mask |
| `0x0D` | glow — emissive panels, engine exhaust, light strips |
| `0x0E` | alpha blend |
| `0x0F` | additive |
| `0x14` | heat haze |

**Byte `+15` is the blend equation** used by the blending techniques:

| preset | equation |
|---|---|
| 0 | `SRC_ALPHA / INV_SRC_ALPHA` |
| 1 | `ONE / ZERO` |
| 2 | `SRC_ALPHA / ONE` |

Almost every material carries preset 0, walls included, so **the preset alone
means nothing** — read the technique id.

### How a surface is drawn

```
technique 0x0E -> TRANSPARENCY
technique 0x0F -> ADDITIVE
technique 0x0D -> GLOW        (colour also drives emission)
technique 0x14 -> HEATHAZE
otherwise:
    object has a shared specular map -> SPECULAR   (alpha drives gloss)
    world geometry, alpha present     -> GLOW      (alpha is an emission mask)
    alpha is a hard cutout            -> TRANSPARENCY
    alpha is a gradient               -> SPECULAR
    no alpha                          -> opaque
```

Verified across the M01 asset set:

| mesh / texture | technique | result |
|---|---|---|
| `m01_wallstrutlarge`, `landgrid_door`, hull panels | `0x00` | opaque, alpha = reflection |
| `Cruiser_PanelTrim` | `0x00` | opaque |
| `Cruiser_ExhaustBlast`, `BattleshipLights`, `LightPanels` | `0x0D` | glow |
| `Shield_Door_static1` layer 1, `mBlack` shadow, skybox planes | `0x0E` | transparent |
| `Shield_Door_static1` layer 2, `SH_Shield01_White` | `0x0F` | additive |
| `E_ARCH_Glass_gen02` | `0x14` | heat haze |
| `destroyerdroid` see-through panels | `0x00` | cutout alpha |
| `cloneassassin` | `0x03` | gloss alpha (78% midtones) |

> **Do not use the object header's `0x80` bit for this.** It looks like a blend
> switch and it separates the shield door from the walls, but `Cruiser_PanelTrim`
> carries it while being perfectly opaque — trusting it turns whole cruisers
> see-through. The technique id is the field that is right every time.

`ltrim_01` is the trap: its alpha is 96% zero, yet its flag says opaque. The alpha
is a **glow mask** marking the little lamps along a balcony edge — draw it as
opacity and you get lamps floating in mid-air with no balcony.

---

## 6. BNM — animation

```
+0x00  u32   size
+0x04  char  name[32]
+0x24  float fps
+0x28  u16   frame_count
+0x2C  u32   track_count
+0x30  u32   track table offset
+0x4C  float trans_minmax_A[6]
+0x64  float trans_minmax_B[6]
```

If the first two bytes are letters, every offset shifts by −4.

### Track header (from the table)

```
+0x04  u16  rotation key count
+0x06  u16  translation key count
+0x08  u32  pointer to the min/max block (selects A or B)
+0x0C  u8   quat bounds[6]
+0x12  u8   format: low nibble = rotation mode, high nibble = translation mode
+0x14  i32  rotation keys, relative to the track header
+0x18  i32  translation keys, relative to the track header
+0x1C  u16  channel id
```

### Keys

Both rotation and translation are quantised, with a per-mode stride:

```
rot   modes 2,3,4,6,7,8,0x0A,0x0B,0x0D,0x0E,0x0F  ->  strides 2,3,4,6,7,8,0x0A,0x0B,9,5,0x12
trans modes 2,3,5,8,9,0x0E,0x0F                   ->  strides 2,3,5,8,9,0x0E,0x0F
```

The last bytes of a key hold its time (mode-dependent; mode `0x0F` reads a u16 at
+0x0C). **Key times run 0, 2, 4 …** — twice the logical frame index, so a clip has
`(frame_count + 1) / 2` frames.

Quaternions store x, y, z remapped through the per-track bounds; `w = sqrt(1 - x² - y² - z²)`.

### Channel id → bone

`cid` is a **line index into `gameinfo/BoneName.txt`**, a global registry of 1237
bone names. The addon embeds a copy, and if a `BoneName.txt` is present on disk it
scores both against a real clip and uses whichever resolves more tracks — a
registry off by a single line silently maps every track onto a neighbouring bone.

### Building the pose — the part that is easy to get wrong

A clip stores **parent-local** transforms:

- rotation: mirror the quaternion `(w, x, −y, −z)`, then **conjugate it**
- translation: the clip's root gets an absolute value; every other bone gets
  `bind_local_translation + delta`

Measured on `serra_nav_idle` (core bones, average angle from bind pose):

| convention | core bones | `root_g` |
|---|---|---|
| `q` | 23.4° | 120.5° |
| `q` mirrored | 40.4° | 118.6° |
| `q*` | 44.1° | 179.0° |
| **`q*` mirrored** | **16.8°** | **7.3°** |

Translation, by bone-length preservation (a rigid skeleton must give a ratio of 1):

| | ratio |
|---|---|
| `bind + delta` | 1.02 |
| absolute | 0.85–0.92 |

**A Blender bone always points down its own +Y**, so the file's local matrix cannot
be fed into `pose_bone.matrix_basis` directly. The correct conversion is a
conjugation:

```
basis_i = L_i⁻¹ · WB_p · AnimLocal_i · BindLocal_i⁻¹ · WB_p⁻¹ · L_i

L_i          Blender rest matrix (bone.matrix_local)
WB_p         parent's world bind matrix from the MSH (identity for roots)
BindLocal_i  parent-relative bind matrix from the MSH
AnimLocal_i  parent-relative animated matrix from the BNM
```

At rest (`AnimLocal == BindLocal`) this collapses to identity, as it must. Feeding
`rest_local⁻¹ · anim_local` instead — the obvious-looking form — mangles even
unanimated bones.

### The `origin` bone

The engine has an entity-level root called `origin` (cid 513) that is **not in the
MSH**. The addon synthesises it and re-parents the skeleton's roots onto it, or
root motion is lost and the real root gets absolute translation where it should
get relative.

### Anchor tracks

A clip's topmost track is an **anchor**: it holds that bone's absolute,
entity-space transform, not a parent-local one. For a body clip the anchor is the
skeleton root, where absolute is exactly what is wanted. A **facial clip** is an
overlay anchored on `head_g` — fed in as a local matrix, it tears the head off the
neck (measured: 120° of rotation and 18× the bind translation, while every real
facial bone sits 1.1° from bind).

The addon drops an anchor whose bone is not a skeleton root. **Search for the
anchor among the real bones only** — facial clips also carry an `origin` track,
and since `origin` is synthesised at the top of the hierarchy it will otherwise
mask `head_g` and hide the anchor completely.

Facial clips (`*facial*`, `*meshanim*`) are sorted to the end of the timeline.

### Blender 4.4+ action slots

An action built through the legacy fcurve API has no **slot** bound, so it appears
in the editors with all its keyframes and drives nothing. Assign the action to the
armature *before* creating the fcurves, and bind `animation_data.action_slot`
explicitly. NLA strips need `strip.action_slot` too.

---

## 7. SLP — level layout

A self-describing property stream:

```
record   : [u32 len][class name][u32 size][u32 nprops][properties]
property : [u32 len][key][u32 size][value]        size counts itself
```

M01 has 75 classes: `IStatic`, `ITriggerMulti`, `ICameraControl`, `IBattleDroid`,
`ILight`, `ISectorInfo`, `IBrushManager`, …

### Placements

**Anything with a `MeshName` and a 48-byte `Transform` is a placement**, whatever
its class. Restricting this to `IStatic` silently drops the scripted props —
`ISwitchConsole`, `IMovingProp`, `IAnimatedMesh`, `IBackgroundVehicle`,
`IForceField`, the explosive canisters.

Two sources:

- **`IStatic`** — `Transform` (3x3 rows + position), `Uniform scale`, `MeshName`
- **`IStaticManager` → `MGR_StrippedStaticsList`** — the props the editor
  collapsed into a compact table at build time. Each entry has
  `MGR_WorldPosition` (3x3 + position), `MGR_ScalingFactor` and
  `MGR_ManagedMeshID`, an index into `MGR_ManagedMeshData` (mesh name + folder).

M01: 370 placements, 70 unique meshes, bounds ±28000 game units.

Mesh references are inconsistent — some carry a `meshes\` prefix, some carry it
twice, some are a bare name — so resolve by full relative path *and* by basename,
and prefer a candidate that actually contains the MSH magic (the main pak's stubs
do not).

### Lights

`ILightManager.__lights` — same property stream: `__x`, `__y`, `__z`, `__clr`
(three floats), `__rng` (game units), `__intn`, `Flags`. M01 parses **416 lights
in exactly 68228 bytes**, nothing left over.

Blender wants power, not intensity: `energy = intensity × (range × scale)²`.

The recentring offset is a **world-space** shift — apply it *outside* the Y-up
rotation, exactly as for meshes, or the whole light rig slides off diagonally.

### Collision

`IBrushManager.__handledetails` holds 110 brushes, but they carry only flags
(`COLLIDES_WITH_PLAYER`, `COLLIDES_WITH_SABER`, …) and ids. Their volumes are
stored as separate boxes elsewhere in the SLP (8–12 vertices plus an edge list).
Not yet extracted.

---

## 8. World geometry (`_world.geo`)

The level shell — floors, walls, ceilings — is **not a placement**. It is authored
directly in world space and shipped as section B of each segment pak.

Same object layout as a `.msh` (99-byte header, attrs, stride, count, vertices,
submeshes), but with **no file header**, so objects are found by signature:

```
attrs[0] == 0 and attrs[1] == 12 and attrs[3] == 16 and attrs[7..10] == 0xFF
stride in (28, 36)
```

The submesh record's tail is **12 bytes** — with any other value only a subset of
objects parses. Vertices are already in world space, so each object is placed at
identity (with the same X mirror as everything else).

Textures: the 99-byte header's `u16 at +30` is a **1-based index into the pak's
texture resource list**, which the unpacker writes to `<pak>_world.txt`.

Validated against a 3ds Max export of M01:

| segment | submeshes | triangles | texture names correct |
|---|---|---|---|
| seg00 | 212 / 212 | 6694 / 6694 | 212 / 212 |
| seg02 | 119 / 119 | 4395 / 4395 | 119 / 119 |
| seg03 | 139 / 139 | 4742 / 4676 | 139 / 139 |
| seg01 | 201 / 222 | — | 72 / 222 |

---

## 9. Known gaps

- **seg01 world geometry.** The gap between objects is normally 99 bytes, but
  seg01 also shows 422, 505 and 561. Some objects therefore fail to parse and the
  texture indices drift after them. The other three segments are exact. Start by
  dumping the bytes between two objects in seg01 and diffing against seg00.
- **Collision volumes.** Brush flags are parsed; the geometry is not (§7).
- **Heat haze** is faked as a nearly invisible film. No opacity value for it was
  found in the file — the `Heat haze visibility` slider exists because of that,
  not because the engine has one.
- **Animated textures.** `shield_door_static1` scrolls in-game;
  `S_UVScroll01_ON/OFF` shader names suggest a UV-scroll technique. Not
  implemented.
- **Skybox.** Imports as geometry with the normal material rules. Whether the sun
  and star planes should be unlit has not been verified.

---

## 10. If you change something, re-run the check

Every non-obvious rule in this document came from a measurement, and each one has
a cheap way to re-verify:

| rule | check |
|---|---|
| bone bind matrix | the skeleton must sit inside the mesh in rest pose |
| animation rotation | on an idle clip, core bones must sit ~17° from bind, not ~44° |
| animation translation | animated bone length ÷ bind bone length must be ~1.00 |
| registry choice | count how many tracks each registry resolves on a real clip |
| world geometry | submesh and triangle counts must match the 3ds Max export |
| texture index | texture names must match the export, per submesh |
| blend flag | walls must be opaque; the shield door and `mBlack` must not be |

A plausible-looking rule that has not been measured is how this project went wrong
several times. Measure it.

Special thanks to Vriff and Ryan Hank

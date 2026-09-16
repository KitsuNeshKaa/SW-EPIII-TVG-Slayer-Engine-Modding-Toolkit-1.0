# Star Wars Episode III (Slayer Engine) — Modding Toolkit 1.1

Blender add-on for working with assets from **Star Wars: Episode III — Revenge of the Sith** using the Slayer Engine formats.

The toolkit is intended for workflows where game archives are unpacked first and the extracted game files are then imported into Blender.

## What's new in 1.1

Version 1.1 extends the existing 1.0 importer while keeping the original MSH, BNM and SLP workflow intact.

### MSH

- Import of mesh geometry, UVs, skeletons, skinning and animations remains available.
- Source vertex colors can now be imported from the mesh data.
- Vertex colors are stored in a Blender color attribute named `SWE3_Color`.
- A second UV channel can be imported as `LightmapUV`.
- Vertex colors can optionally be used by the generated material.
- Lightmap textures can be connected automatically when a matching texture can be resolved.

### Level / SLP

- Existing level geometry, object placement, sky and light import behavior is preserved.
- Source vertex colors can be imported for level/world geometry.
- A dedicated `LightmapUV` channel can be created where the source data provides it.
- Mesh metadata records whether vertex colors and lightmap UVs were found.
- Lightmap information is preserved on the imported mesh when a matching texture is resolved.

### Compatibility

The new material features that can change the final appearance are optional.

By default:

- vertex colors are **imported** but are not forced into the material;
- lightmap UVs are **imported** when available;
- existing 1.0 material behavior remains unchanged unless the new options are enabled.

This makes 1.1 suitable for opening existing projects while giving you additional source data for more accurate material and lighting reconstruction.

## Installation

In Blender:

1. Open **Edit → Preferences → Add-ons**.
2. Choose **Install...**.
3. Select the `SW-EPIII-TVG-Slayer-Engine-Modding-Toolkit-1.1.zip` archive.
4. Enable the add-on.

## Workflow

1. Unpack the game's archives with the provided unpacking utility.
2. Keep the extracted directory structure intact where possible.
3. Use the MSH importer for meshes and characters.
4. Use the BNM animation importer for animation data.
5. Use the SLP level importer for scenery and level data.
6. Enable the new vertex-color / lightmap options only when you want the additional source data represented in Blender.

## Files

- `io_import_swe3_msh.py` — Blender importer and material/scene handling.
- `swe3_unpack.py` — archive unpacking utility.

## Notes

This project is intended for research, asset inspection and modding workflows for the original game data.

Always keep backups of your extracted assets and Blender projects before testing experimental importer options.

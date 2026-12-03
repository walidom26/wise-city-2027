# WISE CITY RP — Asset Batch 04

## Scope
- Two CC0 rigged human base meshes (male and female), 163-bone skeletons with skin weights. Development bases only; do not ship unclothed. Fit civilian and faction clothing, hair, face variants, and mobile LODs before gameplay integration.
- Preserve all original model source pages and license records.
- Include the normalized seven static CC0 vehicle GLBs in version control; these are visual donor meshes, not drive-ready vehicles until wheel separation, collision, suspension, and vehicle authority are implemented.

## Quality gates
1. Validate GLB magic header and non-trivial file size.
2. Confirm skeleton and skin weights in Blender before animation retargeting.
3. Confirm all imported textures and PBR maps.
4. Produce clothed variants and LODs before public gameplay.
5. Inspect in Godot on Android; no model is declared production-ready from file presence alone.

# Poly Haven realistic-model intake

This directory is the destination for a reviewed intake of CC0 3D models. The
download script is deliberately separate from the runtime vehicle registry:
downloaded models are **not** automatically used by gameplay.

## Download a batch

Run from the repository root in Termux or another Python 3 environment:

```sh
python tools/assets/download_polyhaven_batch.py --limit 60 --dry-run
python tools/assets/download_polyhaven_batch.py --limit 60
```

The script reads the public Poly Haven model catalogue, ranks useful city,
interior, office, industrial, medical and street-prop models, and downloads
available glTF source files plus their referenced dependencies. It prefers 2K
files and falls back to another available resolution. Each asset is saved in
its own folder under this directory, with an `intake_manifest.json`.

Poly Haven models are CC0. The public API terms separately ask applications
that use the live API to display a clear "Powered by Poly Haven" credit.
See https://polyhaven.com/our-api and https://polyhaven.com/license.

## Important quality gate

- This source is strongest for realistic props, furniture, architectural
  details, materials and environment objects. It is **not** a complete source
  for realistic modern cars, police fleets, military vehicles or rigged people.
- A model is marked `pending_visual_review` until a developer opens it in
  Godot/Blender and checks appearance, scale, orientation, materials, collision,
  mobile performance and import warnings.
- Do not connect an intake model to a production scene or vehicle catalog
  merely because its download succeeded.
- Prefer glTF/GLB. If a model arrives as a multi-file glTF, keep its .bin and
  texture dependencies beside the .gltf file.
- Keep the original downloaded source and manifest. If a model fails review,
  mark it rejected in the manifest and exclude it from gameplay; do not delete
  unrelated project assets.
- The script does not claim that 60 models are guaranteed to be available for
  every keyword set. If fewer than 60 pass the relevance threshold, inspect the
  catalogue and broaden the criteria rather than lowering the quality bar.

## Next integration stage

After downloading, inspect the manifest and preview each candidate. Then make
purpose-specific Godot scenes/material overrides and register only accepted
assets. Mobile LODs, texture compression, collision simplification and draw-call
budgets are required before a large batch is shipped on Android.

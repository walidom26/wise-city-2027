# WISE CITY RP — Asset Production Batch 01

This branch is isolated from `main` and based on `racing-championship-v52`.

## Batch 01: urban street furniture
The Blender generator creates eight separate GLB assets:
- Modern LED streetlight
- Cast-iron fire hydrant
- Hardwood public bench
- Three-aspect traffic signal
- Stainless street litter bin
- Reflective road bollard
- Louvered utility cabinet
- Glass bus-stop shelter

## Build
Requires Blender 3.6+ with glTF 2.0 exporter enabled.

```bash
blender --background --python tools/assets/generate_urban_batch_01.py
```

The script writes GLBs to `assets/models/generated/urban/`.

## Quality and integration gate
These are a first-pass generated batch, not a claim of final AAA quality. Before production use:
1. Import into the target Godot 4.7 project.
2. Check scale, pivots, collision, material response and mobile GPU cost.
3. Add collision resources and LODs where needed.
4. Compare visual style against existing city assets.
5. Keep the generated sources and license/provenance records.

No paid services or paid assets are required for this batch. The script itself is project-owned; generated geometry is newly created for WISE CITY RP.

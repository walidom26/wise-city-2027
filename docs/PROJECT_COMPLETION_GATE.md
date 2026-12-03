# WISE CITY RP — Verified Completion Gate

Audit baseline: branch `ai-development` (Godot project metadata V51)  
Audit date: 2026-12-03  
Purpose: prevent unverified features, duplicate assets, and prototype systems from being labelled production-complete.

## Non-negotiable product constraints

- Independent WISE CITY RP identity; do not copy OneState source, maps, logos, or proprietary assets.
- Godot 4.7 target, Android-first, Compatibility renderer.
- Arabic-first RTL interface; English may be offered as a secondary language.
- Zero-budget delivery: use original work or assets with explicit compatible free licences.
- No primitive cube art, low-poly placeholder buildings, repeated procedural building shells, fake/inert buttons, or unverified asset counts.
- Preserve the agreed OneState feature scope plus the agreed WISE CITY additions: Republican Guard, car racing (instead of fish-selling), and vehicle dealerships.
- Keep work in reviewable branches; do not overwrite the user's main branch with untested work.

## What this audit actually verified

| Area | Verified evidence | Current classification |
|---|---|---|
| Engine/project | `project.godot` declares Godot 4.7 and `gl_compatibility` | Configured; device build not verified |
| Main scene | `scenes/main.tscn` loads `scripts/main.gd` | Entry point exists; runtime not verified |
| Core profile/economy | `game_core.gd` saves local JSON and exposes cash/bank/job/faction/property/inventory operations | Local prototype; not authoritative multiplayer economy |
| Vehicle catalogue | `vehicle_registry.gd` declares vehicle classes and local ownership records | Local prototype; server authority and complete catalogue not verified |
| Networking | `network_session.gd` creates ENet host/client sessions and maintains a roster | Connection scaffold; hardened production service not verified |
| Backend bridge | `api_client.gd` exposes account, profile, job, faction and world API calls | Client bridge exists; deployed HTTPS endpoint not verified |
| Backend persistence | `backend/app/main.py` defines SQLAlchemy account/profile/wallet/player-state/vehicle models and FastAPI routes | Backend source exists; production database deployment and load testing not verified |
| Factions | Main script preloads Police, Army, Republican Guard and EMS facility modules | Integration references exist; every interior, rank permission and interaction needs runtime validation |
| Racing | A branch named `racing-championship-v52` exists, but its project metadata still identifies V51 | Feature completion not verified |
| Asset production | Asset-related branches exist, including `asset-production-batch-01` and `asset-production-v1` | No final merged, deduplicated, licence-audited asset inventory verified |
| Visual remediation | `visual-material-audit` and `visual-quality-remediation` branches exist | Remediation merge and before/after runtime validation not verified |
| Android release | No verified signed APK, install test, or device performance report in this audit | Not complete |

## Required completion gates

### Gate A — Project integrity
- Import the complete project in the target Godot 4.7 editor.
- Resolve every missing resource, parse error, invalid UID, broken preload, and scene reference.
- Confirm the actual startup scene and all autoloads.
- Run a clean Android export and install it on a physical Android device.

### Gate B — Assets and visual quality
- Build a machine-readable inventory of every mesh, texture, material, animation, audio file, and licence.
- Deduplicate by file hash and visual/model identity; do not count import sidecars as unique assets.
- Reject cubes, primitive placeholder geometry, visibly repeated building shells, broken UVs, missing textures, and incompatible rigs.
- Validate PBR maps (base colour, normal, roughness/metallic as applicable), scale, collision, LODs, and mobile memory cost.
- Confirm each imported asset is actually referenced by a scene or catalogue before marking it integrated.
- Never invent an asset count or claim an external asset was downloaded/imported unless the file exists in the repository and its licence is recorded.

### Gate C — World and interiors
- Validate road/sidewalk continuity, building placement, district transitions, collision, navigation, lighting, weather, and day/night.
- Validate complete usable interiors for Police, Army, Republican Guard, EMS hospital, mechanic/taxi, and vehicle dealerships.
- Check all faction-specific doors, elevators, garages, storage, duty points, equipment access, and rank restrictions in-game.

### Gate D — Gameplay and economy
- Verify registration/login, character creation, persistence after relaunch, inventory, bank transfers, properties, jobs, faction applications, ranks, vehicles, garages, fuel, damage, and admin actions.
- Verify the agreed racing format: maximum 100 participants and the approved prize ladder; server-authoritative entry, timing, finishing order, and rewards.
- Vehicle purchase must happen before ordinary test driving; no free pre-purchase test-drive flow.
- Ensure every visible control has a real action, loading/error feedback, and permission checks.

### Gate E — Multiplayer/backend security
- Replace local-only authority for money, ownership, rank, wanted status, jail, race results, and rewards with server-authoritative transactions.
- Configure production PostgreSQL, secrets, HTTPS/WSS, backups, migrations, rate limits, logging, and account recovery.
- Test reconnects, duplicate requests, race-condition protection, cheating resistance, latency, disconnect recovery, and concurrent player load.
- Do not describe a local ENet scaffold or a development SQLite database as a live production multiplayer service.

### Gate F — Android performance and release
- Test on the target class of Android phone with thermal and memory monitoring.
- Profile draw calls, texture memory, CPU/GPU frame time, streaming, LOD, occlusion, and network traffic.
- Verify touch controls, Arabic RTL layouts, safe areas, low/medium/high graphics settings, and suspend/resume.
- Produce a signed APK/AAB only after repeatable clean builds and gameplay smoke tests.

## Branch integration policy

1. Keep `main` protected as the stable reference.
2. Review `asset-production-v1`, `asset-realism-v49`, `visual-material-audit`, `visual-quality-remediation`, `racing-championship-v52`, and `ai-development` by commit and file diff before merging.
3. Merge only non-conflicting, validated work; do not assume branch names prove feature completion.
4. Keep this audit updated with exact commit IDs, test outputs, asset manifests, and device evidence.

## Current release decision

**NOT RELEASE-READY.** The repository contains substantial Godot and backend source, but this audit has not verified a clean Godot import, a physical Android build, complete unique licensed assets, deployed production services, or end-to-end multiplayer gameplay. The next engineering action is a full file/resource inventory and import-error pass on the complete project checkout, followed by small tested integration changes.

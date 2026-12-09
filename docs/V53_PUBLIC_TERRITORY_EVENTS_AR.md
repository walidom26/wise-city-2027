# V53 — Public Territory Events and Visible Capture Zones

**Purpose:** implement the approved WISE CITY RP rule that capture events are open to civilians and every registered faction, rather than being gang-only.
**Scope:** Godot world registration and eligibility contract. Server-side scoring, event scheduling, rewards, and persistent ownership remain separate acceptance gates and must not be represented as complete by this document.

## Participation policy

Eligible participant identities currently defined in the client policy:
- civilian
- police
- army
- republican_guard
- ems
- mechanic
- taxi
- media
- government
- gang

Every eligible identity has the same base contribution weight. Rank does not increase capture contribution. Gang teams must be distinguished by their actual gang identifier; an unspecified gang identifier is invalid. The public event's team and scoring rules must be reconciled with the server before awarding territory.

## In-world territory presentation

Five capture locations are registered in the world catalog. Each is represented by a square perimeter made of four visible red boundary edges and an Area3D volume used for spatial queries. Territory volumes remain registered while district visuals stream in and out. The public labels must not describe these events as gang-exclusive.

## Files changed

- `scripts/systems/territory_participation_rules.gd`: shared eligibility and team-key rules.
- `scripts/world_expansion.gd`: marks all five capture zones as public events and renders square boundaries.
- `data/world_catalog.json`: registers the five territory locations.
- `tests/test_territory_participation_rules.gd`: policy checks.
- `tests/test_world_expansion_runtime.gd`: verifies five persistent zones and four-sided boundaries.

## Required completion gates still outstanding

1. Wire eligibility to authenticated server-side faction/gang membership; never trust a client-supplied faction.
2. Implement server-owned event lifecycle, registration, presence validation, scoring, anti-abuse checks, cooldowns, and idempotent rewards.
3. Persist territory owner, event history, contribution ledger, and payout records in the production database.
4. Add multiplayer integration tests for civilians, all factions, gang-vs-gang, disconnect/reconnect, simultaneous joins, and replayed requests.
5. Run Godot headless runtime tests and the Android export workflow; inspect the APK artifact and install/test on a physical Android device.

A client-side participation rule or visible boundary alone is not a functioning territory-control system.

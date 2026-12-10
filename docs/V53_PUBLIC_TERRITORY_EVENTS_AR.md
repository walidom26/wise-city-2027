# V53 — Gang-Owned PvP Territories

**Design rule:** these five marked areas are gang territories, not public faction capture events.

## Gameplay

- Any player may enter the territory, including civilians and members of Police, Army, Republican Guard, EMS, and other factions.
- Combat and player-versus-player damage are allowed inside the territory, subject to the game's normal anti-cheat and server validation.
- Only authenticated members of a registered gang may capture the territory.
- Each gang is a separate ownership team. The server must verify the player's current gang membership and rank/permissions before capture.
- The gang that owns a territory receives recurring cash income and a recurring gift/supply reward while ownership remains valid.
- When another gang captures it, future owner payouts transfer to the new owner. Previous owners cannot claim new payouts.
- Territory ownership, capture progress, reward schedules, payout ledgers, and gift inventory must be stored server-side and survive reconnects/restarts.
- Payout processing must be idempotent: retries or duplicated requests must never pay twice for the same territory and interval.

## Current client-side implementation contract

- Five territories are registered with square visible boundaries.
- Territory volumes carry gang ownership mode, open-entry/PvP metadata, and an owner payout policy.
- The current default policy is one payout interval per hour, $25,000 cash, and one `territory_supply_crate` gift per owned territory per interval. These values are balance configuration, not proof that the server economy payout is wired.
- Client-side rules explicitly distinguish entering/fighting from capturing/owning.

## Required server completion gates

1. Implement the authoritative gang capture lifecycle and contest rules in the backend.
2. Validate player identity, gang membership, territory presence, combat state, cooldown, and capture eligibility on the server.
3. Persist owner, capture history, and per-player contribution records.
4. Pay the current owner gang exactly once per interval, and deposit cash and gift items into the gang treasury/inventory.
5. Transfer payout eligibility atomically when territory ownership changes.
6. Add multiplayer tests for civilian/faction entry, PvP, gang-vs-gang capture, owner transfer, reconnect, server restart, and duplicate payout attempts.
7. Run Godot runtime tests, backend tests, Android export, and physical-device verification.

Do not describe the territory system as production-complete until these server and runtime gates pass.

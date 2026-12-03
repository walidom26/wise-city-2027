# V64 — Vehicle Legal Documents and Periodic Inspection

## Delivered
- Added a dedicated vehicle document record: registration issue/expiry, inspection validity and inspection status.
- Added owner-only document lookup, with a first-issuance timestamp created at first lookup for legacy vehicles (no fabricated historical registration).
- Registration renewal costs $800 from the bank, extends validity by 30 days, and requires the vehicle to be stored and not impounded.
- Inspection request costs $300 from the bank, requires the vehicle to be stored, not impounded and at least 70% condition.
- Inspection requests are persistent and pending until an administrator reviews them. Approval grants 30 days of inspection validity; rejection records the review note.
- Added admin audit entries for inspection decisions.
- Added Arabic garage controls and document status display. Insurance validity reuses the existing `OwnedVehicle.insurance_until` field and existing insurance API; no duplicate insurance system was created.

## API
- `GET /vehicles/{vehicle_id}/documents`
- `POST /vehicles/{vehicle_id}/documents/renew-registration`
- `POST /vehicles/{vehicle_id}/documents/request-inspection`
- `POST /admin/vehicles/inspection-requests/{request_id}/review`

## Limits / verification
- This is an in-game RP document system, not real-world legal advice or regulatory compliance.
- Existing traffic fines remain in the established player-fines system and are not yet linked to individual vehicle records in V64.
- Static source checks only; no live database migration, backend integration, Godot parser, or Android runtime test was run.

extends RefCounted
class_name WiseTerritoryRules
## Client-side participation contract for gang-owned PvP territories.
## Ownership, capture progress and payouts must still be confirmed by the server.

const CAPTURE_ELIGIBLE_FACTION := "gang"
const COMBAT_ALLOWED := true
const ENTRY_SCOPE := "all_players"
const CAPTURE_MODE := "gang_vs_gang"
const OWNER_PAYOUT_INTERVAL_SECONDS := 3600
const OWNER_PAYOUT_CURRENCY := "cash"
const OWNER_PAYOUT_CASH := 25000
const OWNER_PAYOUT_GIFT_ID := "territory_supply_crate"
const OWNER_PAYOUT_GIFT_QUANTITY := 1

static func can_enter(_faction_id: String) -> bool:
    return true

static func combat_is_allowed() -> bool:
    return COMBAT_ALLOWED

static func can_capture(faction_id: String, gang_id: String, authenticated: bool) -> bool:
    return authenticated and faction_id.strip_edges().to_lower() == CAPTURE_ELIGIBLE_FACTION and not gang_id.strip_edges().is_empty()

static func gang_team_key(faction_id: String, gang_id: String, authenticated: bool) -> String:
    if not can_capture(faction_id, gang_id, authenticated):
        return ""
    return "gang:" + gang_id.strip_edges().to_lower()

static func can_receive_owner_payout(gang_id: String, is_current_owner: bool, authenticated: bool) -> bool:
    return authenticated and is_current_owner and not gang_id.strip_edges().is_empty()

static func owner_payout() -> Dictionary:
    return {
        "interval_seconds": OWNER_PAYOUT_INTERVAL_SECONDS,
        "currency": OWNER_PAYOUT_CURRENCY,
        "cash": OWNER_PAYOUT_CASH,
        "gift_id": OWNER_PAYOUT_GIFT_ID,
        "gift_quantity": OWNER_PAYOUT_GIFT_QUANTITY
    }

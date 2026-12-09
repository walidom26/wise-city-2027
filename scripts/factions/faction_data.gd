extends Resource
class_name FactionData
## Shared faction identifiers and rank-gated action policy. Server remains authoritative.

const FACTIONS := {
    "civilian": {"name":"مواطن","color":Color("#AAB2BD")},
    "police": {"name":"الشرطة","color":Color("#0088FF")},
    "guard": {"name":"الحرس الجمهوري","color":Color("#2B303A")},
    "army": {"name":"الجيش","color":Color("#00C853")},
    "ems": {"name":"الطب والإسعاف","color":Color("#FF1744")},
    "gang": {"name":"العصابات","color":Color("#FF6D00")}
}
const MAX_RANK := 14
const PERMISSION_MIN_RANK := {
    "police_hq": 1, "police_vehicle": 2, "police_armory": 3, "police_custody": 4,
    "guard_site": 1, "guard_vehicle": 3, "guard_armory": 4, "guard_checkpoint": 2,
    "army_base": 1, "army_vehicle": 2, "army_armory": 3,
    "ems_duty": 1, "ems_ambulance": 2, "ems_treatment": 1,
    "gang_hq": 1, "gang_garage": 2, "gang_turf": 3
}

static func faction_name(faction_id: String) -> String:
    var data: Dictionary = FACTIONS.get(faction_id, FACTIONS["civilian"])
    return str(data.get("name", "مواطن"))

static func minimum_rank(permission_key: String) -> int:
    return int(PERMISSION_MIN_RANK.get(permission_key, 1))

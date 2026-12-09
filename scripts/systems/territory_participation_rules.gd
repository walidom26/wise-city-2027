extends RefCounted
class_name WiseTerritoryRules
## Public territory events are open to civilians and every registered faction.
## This is shared eligibility policy; authoritative capture scoring must be enforced by the server.

const PARTICIPATING_FACTIONS: Array[String] = [
	"civilian",
	"police",
	"army",
	"republican_guard",
	"ems",
	"mechanic",
	"taxi",
	"media",
	"government",
	"gang"
]

static func can_participate(faction_id: String) -> bool:
	return faction_id.strip_edges().to_lower() in PARTICIPATING_FACTIONS

static func participation_label_ar(faction_id: String) -> String:
	if not can_participate(faction_id):
		return "غير مؤهل"
	if faction_id == "civilian":
		return "مشاركة مدنية"
	return "مشاركة الفصيل"

static func contribution_weight(_faction_id: String) -> float:
	# Equal contribution for every eligible participant; rank does not create a combat advantage.
	return 1.0 if can_participate(_faction_id) else 0.0

static func capture_side_key(faction_id: String, gang_id: String = "") -> String:
	var normalized := faction_id.strip_edges().to_lower()
	if not can_participate(normalized):
		return ""
	if normalized == "gang":
		return "gang:" + gang_id.strip_edges().to_lower() if not gang_id.strip_edges().is_empty() else ""
	return normalized

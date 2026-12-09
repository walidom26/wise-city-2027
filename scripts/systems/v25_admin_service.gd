extends Node
## V25 admin bridge. All authorization, confirmation and audit decisions are server-side.
signal admin_result(operation: String, success: bool, payload: Dictionary)
func dashboard() -> Error: return ApiClient._send("v25_dashboard", "/v25/admin/dashboard", HTTPClient.METHOD_GET, {}, true)
func permissions() -> Error: return ApiClient._send("v25_permissions", "/v25/admin/permissions", HTTPClient.METHOD_GET, {}, true)
func players(search := "", limit := 50) -> Error: return ApiClient._send("v25_players", "/v25/admin/players?search=" + search.uri_encode() + "&limit=" + str(clampi(limit, 1, 200)), HTTPClient.METHOD_GET, {}, true)
func player_detail(account_id: int) -> Error: return ApiClient._send("v25_player_detail", "/v25/admin/players/" + str(account_id), HTTPClient.METHOD_GET, {}, true)
func prepare_confirmation(action: String, target_id := 0) -> Error: return ApiClient._send("v25_confirm", "/v25/admin/confirm", HTTPClient.METHOD_POST, {"action":action,"target_id":target_id}, true)
func player_action(account_id: int, action: String, reason: String, token := "", duration_seconds := 0, position := Vector3.ZERO) -> Error:
    return ApiClient._send("v25_player_action", "/v25/admin/players/" + str(account_id) + "/action", HTTPClient.METHOD_POST, {"action":action,"reason":reason,"confirmation_token":token,"duration_seconds":duration_seconds,"x":position.x,"y":position.y,"z":position.z}, true)
func player_history(account_id: int) -> Error: return ApiClient._send("v25_player_history", "/v25/admin/players/" + str(account_id) + "/history", HTTPClient.METHOD_GET, {}, true)
func admin_roles() -> Error: return ApiClient._send("v29_admin_roles", "/v25/admin/roles", HTTPClient.METHOD_GET, {}, true)
func set_admin_role(account_id: int, level: String, reason: String) -> Error:
    return ApiClient._send("v29_set_admin_role", "/v25/admin/roles", HTTPClient.METHOD_POST, {"account_id":account_id,"level":level,"reason":reason}, true)
func admin_audit(limit := 200) -> Error: return ApiClient._send("v25_admin_audit", "/v25/admin/audit?limit=" + str(clampi(limit, 1, 500)), HTTPClient.METHOD_GET, {}, true)
func create_ticket(category: String, subject: String, body: String) -> Error: return ApiClient._send("v25_ticket_create", "/v25/tickets", HTTPClient.METHOD_POST, {"category":category,"subject":subject,"body":body}, true)
func tickets() -> Error: return ApiClient._send("v25_tickets", "/v25/tickets", HTTPClient.METHOD_GET, {}, true)
func ticket(ticket_id: int) -> Error: return ApiClient._send("v25_ticket", "/v25/tickets/" + str(ticket_id), HTTPClient.METHOD_GET, {}, true)
func ticket_message(ticket_id: int, body: String) -> Error: return ApiClient._send("v25_ticket_message", "/v25/tickets/" + str(ticket_id) + "/messages", HTTPClient.METHOD_POST, {"body":body}, true)
func ticket_assign(ticket_id: int, admin_id: int) -> Error: return ApiClient._send("v25_ticket_assign", "/v25/tickets/" + str(ticket_id) + "/assign", HTTPClient.METHOD_PATCH, {"admin_id":admin_id}, true)
func ticket_status(ticket_id: int, status: String) -> Error: return ApiClient._send("v25_ticket_status", "/v25/tickets/" + str(ticket_id) + "/status", HTTPClient.METHOD_PATCH, {"status":status}, true)
func ticket_rating(ticket_id: int, rating: int) -> Error: return ApiClient._send("v25_ticket_rating", "/v25/tickets/" + str(ticket_id) + "/rating", HTTPClient.METHOD_POST, {"rating":clampi(rating, 1, 5)}, true)
func reports() -> Error: return ApiClient._send("v25_reports", "/v25/admin/tools/summary", HTTPClient.METHOD_GET, {}, true)
func announcements(title: String, body: String, audience := "all") -> Error: return ApiClient._send("v25_announcement", "/v25/admin/announcements", HTTPClient.METHOD_POST, {"title":title,"body":body,"audience":audience}, true)
func events(title: String, details: String, starts_at: int, ends_at: int) -> Error: return ApiClient._send("v25_event", "/v25/admin/events", HTTPClient.METHOD_POST, {"title":title,"details":details,"starts_at":starts_at,"ends_at":ends_at}, true)
func economy_adjust(target_id: int, amount: int, reason: String) -> Error: return ApiClient._send("v25_economy", "/v25/admin/economy/adjust", HTTPClient.METHOD_POST, {"target_id":target_id,"amount":amount,"reason":reason}, true)
func tools_summary() -> Error: return ApiClient._send("v25_tools", "/v25/admin/tools/summary", HTTPClient.METHOD_GET, {}, true)
func faction_applications() -> Error: return ApiClient._send("v25_faction_apps", "/v25/admin/factions/applications", HTTPClient.METHOD_GET, {}, true)
func review_faction_application(application_id: int, status: String, reason := "") -> Error: return ApiClient._send("v25_faction_review", "/v25/admin/factions/applications/" + str(application_id), HTTPClient.METHOD_PATCH, {"status":status,"reason":reason}, true)
func admin_reports() -> Error: return ApiClient._send("v25_admin_reports", "/v25/admin/reports", HTTPClient.METHOD_GET, {}, true)
func review_report(report_id: int, status: String, reason := "") -> Error: return ApiClient._send("v25_report_review", "/v25/admin/reports/" + str(report_id), HTTPClient.METHOD_PATCH, {"status":status,"reason":reason}, true)
func assets() -> Error: return ApiClient._send("v25_assets", "/v25/admin/assets", HTTPClient.METHOD_GET, {}, true)
func auctions() -> Error: return ApiClient._send("v25_auctions", "/v25/admin/auctions", HTTPClient.METHOD_GET, {}, true)
func review_auction(listing_id: int, status: String, reason := "") -> Error: return ApiClient._send("v25_auction_review", "/v25/admin/auctions/" + str(listing_id), HTTPClient.METHOD_PATCH, {"status":status,"reason":reason}, true)
func send_notification(title: String, body: String, target_id := 0) -> Error: return ApiClient._send("v25_notification", "/v25/admin/notifications", HTTPClient.METHOD_POST, {"title":title,"body":body,"target_id":target_id if target_id > 0 else null}, true)
func notifications() -> Error: return ApiClient._send("v25_notifications", "/v25/notifications", HTTPClient.METHOD_GET, {}, true)

func staff_discipline(target_account_id: int, action: String, reason: String, duration_seconds: int = 0) -> Error:
    return ApiClient._send("v27_staff_discipline", "/v27/admin/discipline", HTTPClient.METHOD_POST, {"target_account_id":target_account_id,"action":action,"reason":reason,"duration_seconds":duration_seconds}, true)
func staff_discipline_cases(target_account_id: int = 0) -> Error:
    return ApiClient._send("v27_staff_discipline_list", "/v27/admin/discipline" + ("?target_account_id=" + str(target_account_id) if target_account_id > 0 else ""), HTTPClient.METHOD_GET, {}, true)
func create_staff_discipline_appeal(case_id: int, reason: String) -> Error:
    return ApiClient._send("v27_staff_discipline_appeal", "/v27/admin/discipline/appeals", HTTPClient.METHOD_POST, {"case_id":case_id,"reason":reason}, true)
func staff_discipline_appeals() -> Error:
    return ApiClient._send("v27_staff_discipline_appeals", "/v27/admin/discipline/appeals", HTTPClient.METHOD_GET, {}, true)
func review_staff_discipline_appeal(appeal_id: int, status: String, reason: String) -> Error:
    return ApiClient._send("v27_staff_discipline_appeal_review", "/v27/admin/discipline/appeals/" + str(appeal_id), HTTPClient.METHOD_PATCH, {"status":status,"reason":reason}, true)
func duty_start() -> Error: return ApiClient._send("v27_duty_start", "/v27/admin/duty/start", HTTPClient.METHOD_POST, {}, true)
func duty_heartbeat() -> Error: return ApiClient._send("v27_duty_heartbeat", "/v27/admin/duty/heartbeat", HTTPClient.METHOD_POST, {}, true)
func duty_stop() -> Error: return ApiClient._send("v27_duty_stop", "/v27/admin/duty/stop", HTTPClient.METHOD_POST, {}, true)
func rateable_tickets() -> Error:
    return ApiClient._send("v27_rating_eligible", "/v27/admin/rating-eligible", HTTPClient.METHOD_GET, {}, true)

func rate_admin(admin_id: int, ticket_id: int, service_score: int, performance_score: int, discipline_score: int, note: String) -> Error:
    return ApiClient._send("v27_admin_rating", "/v27/admin/ratings", HTTPClient.METHOD_POST, {"admin_id":admin_id,"ticket_id":ticket_id,"service":clampi(service_score,1,5),"performance":clampi(performance_score,1,5),"discipline":clampi(discipline_score,1,5),"note":note}, true)
func monthly_metrics(month := "") -> Error: return ApiClient._send("v27_admin_monthly", "/v27/admin/monthly" + ("?month=" + month.uri_encode() if not month.is_empty() else ""), HTTPClient.METHOD_GET, {}, true)
func archive_month(month := "") -> Error: return ApiClient._send("v27_admin_archive", "/v27/admin/archive-month" + ("?month=" + month.uri_encode() if not month.is_empty() else ""), HTTPClient.METHOD_POST, {}, true)
func archived_months(month := "") -> Error: return ApiClient._send("v27_admin_archives", "/v27/admin/archive" + ("?month=" + month.uri_encode() if not month.is_empty() else ""), HTTPClient.METHOD_GET, {}, true)

# V28: faction supervisor and commander management (server-scoped).
func assign_faction_supervisor(account_id: int, faction_id: String, reason: String) -> Error:
    return ApiClient._send("v28_assign_supervisor", "/v28/faction-supervision/assign-supervisor", HTTPClient.METHOD_POST, {"account_id":account_id,"faction_id":faction_id,"reason":reason}, true)
func appoint_faction_leader(account_id: int, reason: String) -> Error:
    return ApiClient._send("v28_appoint_faction_leader", "/v28/faction-supervision/leader", HTTPClient.METHOD_POST, {"account_id":account_id,"reason":reason}, true)
func remove_faction_leader(account_id: int, reason: String) -> Error:
    return ApiClient._send("v28_remove_faction_leader", "/v28/faction-supervision/leader", HTTPClient.METHOD_DELETE, {"account_id":account_id,"reason":reason}, true)
func faction_supervision_scope() -> Error:
    return ApiClient._send("v28_faction_scope", "/v28/faction-supervision/my-faction", HTTPClient.METHOD_GET, {}, true)

func remove_faction_supervisor(account_id: int, reason: String) -> Error:
    return ApiClient._send("v28_remove_supervisor", "/v28/faction-supervision/remove-supervisor", HTTPClient.METHOD_POST, {"account_id":account_id,"reason":reason}, true)

func ticket_claim(ticket_id: int) -> Error: return ApiClient._send("v25_ticket_claim", "/v25/tickets/" + str(ticket_id) + "/assign", HTTPClient.METHOD_PATCH, {"admin_id":0}, true)

func faction_supervisors() -> Error: return ApiClient._send("v28_supervisor_roster", "/v28/faction-supervision/supervisors", HTTPClient.METHOD_GET, {}, true)

# V29: player punishment appeals and staff review queue.
func my_punishments() -> Error:
    return ApiClient._send("v29_my_punishments", "/v25/my/punishments", HTTPClient.METHOD_GET, {}, true)

func create_appeal(punishment_id: int, reason: String) -> Error:
    return ApiClient._send("v29_appeal_create", "/v25/appeals", HTTPClient.METHOD_POST, {"punishment_id":punishment_id,"reason":reason}, true)
func appeals() -> Error:
    return ApiClient._send("v29_appeals", "/v25/appeals", HTTPClient.METHOD_GET, {}, true)
func review_appeal(appeal_id: int, status: String, reason: String) -> Error:
    return ApiClient._send("v29_appeal_review", "/v25/admin/appeals/" + str(appeal_id), HTTPClient.METHOD_PATCH, {"status":status,"reason":reason}, true)


func create_staff_complaint(subject_account_id: int, category: String, description: String) -> Error:
    return ApiClient._send("v27_staff_complaint_create", "/v27/admin/complaints", HTTPClient.METHOD_POST, {"subject_account_id":subject_account_id,"category":category,"description":description}, true)
func staff_complaints() -> Error:
    return ApiClient._send("v27_staff_complaints", "/v27/admin/complaints", HTTPClient.METHOD_GET, {}, true)
func review_staff_complaint(complaint_id: int, status: String, reason: String) -> Error:
    return ApiClient._send("v27_staff_complaint_review", "/v27/admin/complaints/" + str(complaint_id), HTTPClient.METHOD_PATCH, {"status":status,"reason":reason}, true)

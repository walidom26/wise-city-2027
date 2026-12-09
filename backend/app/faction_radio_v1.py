"""Server-authoritative private faction and gang radio access.

Radio room names are derived only from server-side membership records. Clients
never choose a room name, faction, or gang identity when requesting a token.
"""
from __future__ import annotations

import os
import time
from fastapi import Depends, HTTPException


def register_radio_v1(app, deps: dict) -> None:
    Account = deps["Account"]
    Profile = deps["Profile"]
    FactionMembership = deps["FactionMembership"]
    current_account = deps["current_account"]
    db_dep = deps["db_dep"]
    configured_livekit_public_url = deps["configured_livekit_public_url"]
    make_hs256_jwt = deps["make_hs256_jwt"]
    voice_room_name = deps["voice_room_name"]

    allowed_factions = {"police", "ems", "army", "republican_guard"}

    def _radio_room(account, db) -> tuple[str, str, dict]:
        membership = db.get(FactionMembership, account.id)
        if membership and str(membership.faction_id).lower() in allowed_factions:
            faction_id = str(membership.faction_id).lower()
            return "faction", faction_id, {
                "channel_id": faction_id,
                "channel_name": {
                    "police": "لاسلكي الشرطة",
                    "ems": "لاسلكي الإسعاف",
                    "army": "لاسلكي الجيش",
                    "republican_guard": "لاسلكي الحرس الجمهوري",
                }[faction_id],
                "channel_type": "faction",
            }

        gang = db.execute(
            __import__("sqlalchemy").text(
                "SELECT g.id AS gang_id, g.name AS gang_name "
                "FROM v24_gang_members m JOIN v24_gangs g ON g.id=m.gang_id "
                "WHERE m.account_id=:aid AND m.active=1 LIMIT 1"
            ),
            {"aid": account.id},
        ).mappings().first()
        if gang:
            gang_id = int(gang["gang_id"])
            return "gang", str(gang_id), {
                "channel_id": "gang:" + str(gang_id),
                "channel_name": "لاسلكي العصابة",
                "channel_type": "gang",
                "gang_name": str(gang["gang_name"]),
            }
        raise HTTPException(403, "يجب أن تكون عضواً مقبولاً في فصيل أو عصابة لاستخدام اللاسلكي.")


    @app.post("/voice/proximity/token")
    def proximity_voice_token(account=Depends(current_account), db=Depends(db_dep)):
        public_url = configured_livekit_public_url()
        key = os.getenv("LIVEKIT_API_KEY", "").strip()
        secret = os.getenv("LIVEKIT_API_SECRET", "").strip()
        if not public_url or not key or not secret or key.startswith("CHANGE_THIS") or secret.startswith("CHANGE_THIS"):
            raise HTTPException(503, "خدمة الصوت LiveKit غير مهيأة؛ لم يتم فتح صوت وهمي.")
        profile = db.execute(__import__("sqlalchemy").select(Profile).where(Profile.account_id == account.id)).scalar_one_or_none()
        display_name = (profile.display_name if profile else "") or f"Player {account.id}"
        room = voice_room_name("proximity-city-main")
        now = int(time.time())
        token = make_hs256_jwt({
            "iss": key,
            "sub": str(account.id),
            "name": display_name,
            "nbf": now - 5,
            "exp": now + 600,
            "video": {
                "roomJoin": True,
                "room": room,
                "canPublish": True,
                "canSubscribe": True,
                "canPublishData": True,
            },
        }, secret)
        return {
            "success": True,
            "account_id": account.id,
            "room": room,
            "url": public_url,
            "token": token,
            "transport": "LiveKit WebRTC",
            "expires_in": 600,
            "voice_mode": "proximity",
        }

    @app.get("/voice/radio/access")
    def radio_access(account=Depends(current_account), db=Depends(db_dep)):
        kind, identity, channel = _radio_room(account, db)
        return {"success": True, **channel, "radio_open": True, "microphone_mode": "push_to_talk"}

    @app.post("/voice/radio/token")
    def radio_token(account=Depends(current_account), db=Depends(db_dep)):
        kind, identity, channel = _radio_room(account, db)
        public_url = configured_livekit_public_url()
        key = os.getenv("LIVEKIT_API_KEY", "").strip()
        secret = os.getenv("LIVEKIT_API_SECRET", "").strip()
        if not public_url or not key or not secret or key.startswith("CHANGE_THIS") or secret.startswith("CHANGE_THIS"):
            raise HTTPException(503, "خدمة الصوت LiveKit غير مهيأة؛ لم يتم فتح قناة وهمية.")
        # A short token lifetime limits the window after a membership change.
        room = voice_room_name("radio-" + kind + "-" + identity)
        now = int(time.time())
        token = make_hs256_jwt({
            "iss": key,
            "sub": str(account.id),
            "nbf": now - 5,
            "exp": now + 180,
            "video": {
                "roomJoin": True,
                "room": room,
                "canPublish": True,
                "canSubscribe": True,
                "canPublishData": True,
            },
        }, secret)
        return {
            "success": True,
            **channel,
            "room": room,
            "url": public_url,
            "token": token,
            "transport": "LiveKit WebRTC",
            "expires_in": 180,
            "microphone_mode": "push_to_talk",
        }

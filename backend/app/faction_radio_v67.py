from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text


FACTION_LABELS = {
    "police": "الشرطة",
    "ems": "الطب والإسعاف",
    "army": "الجيش",
    "republican_guard": "الحرس الجمهوري",
}


def register_v67_radio(
    app: FastAPI,
    current_account,
    db_dep,
    FactionMembership,
    livekit_access_token,
    configured_livekit_public_url,
) -> None:
    def _gang_membership(db, account_id: int):
        return db.execute(text(
            "SELECT g.id AS gang_id, g.name AS gang_name, m.rank AS rank "
            "FROM v24_gang_members m "
            "JOIN v24_gangs g ON g.id=m.gang_id "
            "WHERE m.account_id=:aid AND m.active=1 LIMIT 1"
        ), {"aid": account_id}).mappings().first()

    def _available_channels(account, db) -> list[dict]:
        channels: list[dict] = []
        member = db.get(FactionMembership, account.id)
        if member and member.faction_id in FACTION_LABELS:
            channels.append({
                "id": "faction:" + member.faction_id,
                "label": "لاسلكي " + FACTION_LABELS[member.faction_id],
                "kind": "faction",
                "on_duty": bool(member.on_duty),
                "available": bool(member.on_duty),
            })
            if member.on_duty:
                channels.append({
                    "id": "joint:operations",
                    "label": "تردد العمليات المشترك",
                    "kind": "joint",
                    "on_duty": True,
                    "available": True,
                })
        gang = _gang_membership(db, account.id)
        if gang:
            channels.append({
                "id": "gang:" + str(int(gang["gang_id"])),
                "label": "لاسلكي العصابة " + str(gang["gang_name"])[:40],
                "kind": "gang",
                "on_duty": True,
                "available": True,
            })
            channels.append({
                "id": "joint:operations",
                "label": "تردد العمليات المشترك",
                "kind": "joint",
                "on_duty": True,
                "available": True,
            })
        # Keep the shared operations frequency unique when a player has both memberships.
        unique: dict[str, dict] = {item["id"]: item for item in channels}
        return list(unique.values())

    def _authorize_channel(account, db, channel_id: str) -> tuple[str, str]:
        member = db.get(FactionMembership, account.id)
        if channel_id.startswith("faction:"):
            faction_id = channel_id.split(":", 1)[1]
            if faction_id not in FACTION_LABELS or not member or member.faction_id != faction_id:
                raise HTTPException(403, "هذا التردد مخصص لأعضاء الفصيل فقط.")
            if not bool(member.on_duty):
                raise HTTPException(403, "فعّل حالة العمل قبل استخدام لاسلكي الفصيل.")
            return "wise-faction-" + faction_id, "faction"
        if channel_id == "joint:operations":
            if member and member.faction_id in FACTION_LABELS and bool(member.on_duty):
                return "wise-joint-operations", "joint"
            gang = _gang_membership(db, account.id)
            if gang:
                return "wise-joint-operations", "joint"
            raise HTTPException(403, "التردد المشترك متاح لأعضاء الفصائل أثناء العمل وأعضاء العصابات النشطين.")
        if channel_id.startswith("gang:"):
            try:
                gang_id = int(channel_id.split(":", 1)[1])
            except (TypeError, ValueError):
                raise HTTPException(400, "معرّف تردد العصابة غير صالح.")
            gang = _gang_membership(db, account.id)
            if not gang or int(gang["gang_id"]) != gang_id:
                raise HTTPException(403, "هذا التردد مخصص لأعضاء العصابة النشطين فقط.")
            return "wise-gang-" + str(gang_id), "gang"
        raise HTTPException(400, "التردد اللاسلكي غير معروف.")

    @app.get("/v67/radio/channels")
    def radio_channels(account=Depends(current_account), db=Depends(db_dep)):
        channels = _available_channels(account, db)
        return {
            "channels": channels,
            "voice_ready": bool(configured_livekit_public_url()),
            "provider": "LiveKit WebRTC",
            "note": "الترددات خاصة بعضوية الخادم ولا يمكن اختيار قناة غير مصرح بها.",
        }

    @app.post("/v67/radio/token")
    def radio_token(data: dict, account=Depends(current_account), db=Depends(db_dep)):
        channel_id = str(data.get("channel_id", "")).strip()
        room_name, channel_kind = _authorize_channel(account, db, channel_id)
        public_url = configured_livekit_public_url()
        if not public_url:
            raise HTTPException(503, "خدمة اللاسلكي غير مهيأة حالياً على الخادم.")
        token = livekit_access_token(account.id, room_name)
        return {
            "channel_id": channel_id,
            "room": room_name,
            "url": public_url,
            "token": token,
            "kind": channel_kind,
            "transport": "LiveKit WebRTC",
            "expires_in": 3600,
        }

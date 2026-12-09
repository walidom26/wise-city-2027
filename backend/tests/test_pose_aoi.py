import asyncio
import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("JWT_SECRET", "test-only-secret-for-pose-aoi-0123456789")

from app.main import LiveWorld  # noqa: E402


class FakeWebSocket:
    def __init__(self):
        self.messages = []

    async def send_text(self, raw):
        self.messages.append(raw)


def test_pose_aoi_delivers_to_nearby_only():
    async def scenario():
        world = LiveWorld()
        near = FakeWebSocket()
        far = FakeWebSocket()
        sender = FakeWebSocket()
        world.rooms["test"] = {
            1: {"ws": sender, "state": {"x": 0.0, "y": 0.0, "z": 0.0}},
            2: {"ws": near, "state": {"x": 20.0, "y": 0.0, "z": 0.0}},
            3: {"ws": far, "state": {"x": world.POSE_INTEREST_RADIUS * 2.0 + 10.0, "y": 0.0, "z": 0.0}},
        }
        for ws in (sender, near, far):
            world.send_locks[id(ws)] = asyncio.Lock()
        for account_id, entry in world.rooms["test"].items():
            world._index_pose("test", account_id, entry, entry["state"])
        world._set_visible("test", 3, 1, True)

        event = {"type": "player_position", "account_id": 1, "seq": 7, "x": 1.0, "y": 0.0, "z": 0.0}
        await world.broadcast_pose("test", 1, event)

        assert len(near.messages) == 1
        assert event["type"] in near.messages[0]
        assert len(far.messages) == 1
        assert '"type":"player_left"' in far.messages[0]
        assert '"type":"player_position"' not in far.messages[0]
        assert sender.messages == []
        assert world.metrics["fanout_deliveries"] == 2
        assert world.metrics["aoi_filtered"] == 1

    asyncio.run(scenario())


def test_authoritative_input_rejects_replayed_and_stale_sequences():
    world = LiveWorld()
    ws = FakeWebSocket()
    entry = {
        "ws": ws,
        "last_seq": -1,
        "last_input_at": __import__("time").monotonic() - 0.10,
        "state": {"x": 0.0, "y": 0.15, "z": 0.0, "heading": 0.0},
    }
    world.rooms["test"] = {1: entry}
    world.by_account[1] = ("test", ws)

    first = world.apply_input(1, 1.0, 0.0, False, 1, "walk")
    assert first is not None
    accepted_state = dict(entry["state"])
    assert entry["last_seq"] == 1

    # The same packet and an older packet must not move the player again.
    assert world.apply_input(1, 1.0, 0.0, False, 1, "walk") is None
    assert world.apply_input(1, 1.0, 0.0, False, 0, "walk") is None
    assert entry["state"] == accepted_state
    assert entry["last_seq"] == 1

    # A corrupted/far-future sequence must not poison the session counter.
    assert world.apply_input(1, 1.0, 0.0, False, 5000, "walk") is None
    assert entry["last_seq"] == 1

    entry["last_input_at"] = __import__("time").monotonic() - 0.10
    second = world.apply_input(1, 1.0, 0.0, False, 2, "walk")
    assert second is not None
    assert entry["last_seq"] == 2
    assert entry["state"]["x"] > accepted_state["x"]

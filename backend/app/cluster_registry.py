"""Shared session/presence registry for multi-server deployments.

Development may use process-local presence. Production requires a healthy,
shared Redis registry and fails closed rather than silently splitting presence.
"""
from __future__ import annotations

import json
import os
import time
from typing import Any

try:
    import redis
except ImportError:  # pragma: no cover - dependency is pinned in production
    redis = None


class ClusterRegistry:
    def __init__(self) -> None:
        self.server_id = os.getenv("GAME_SERVER_ID", "main").strip() or "main"
        self.ttl_seconds = max(15, min(300, int(os.getenv("CLUSTER_SESSION_TTL_SECONDS", "45"))))
        self.production = os.getenv("APP_ENV", "development").strip().lower() == "production"
        self.redis_url = os.getenv("REDIS_URL", "").strip()
        self._redis = None
        self._local: dict[int, dict[str, Any]] = {}

        if self.production and not self.redis_url:
            raise RuntimeError("Production requires REDIS_URL; process-local presence is development-only")
        if self.production and redis is None:
            raise RuntimeError("Production requires the redis Python package")
        if self.redis_url and redis is not None:
            self._redis = redis.Redis.from_url(
                self.redis_url,
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
                health_check_interval=15,
            )
        if self.production:
            try:
                self._redis.ping()
            except Exception as exc:
                raise RuntimeError("Production Redis is unavailable; refusing split-brain presence") from exc

    @property
    def mode(self) -> str:
        return "redis" if self._redis is not None else "process_local"

    def _require_redis(self) -> None:
        if self.production and self._redis is None:
            raise RuntimeError("Shared Redis presence is unavailable in production")

    def _redis_failed(self, exc: Exception) -> None:
        if self.production:
            raise RuntimeError("Shared Redis operation failed; production presence is fail-closed") from exc
        self._redis = None

    def _session_key(self, account_id: int) -> str:
        return f"wise:session:{int(account_id)}"

    def _presence_key(self) -> str:
        return f"wise:presence:{self.server_id}"

    def register(self, account_id: int, room: str) -> None:
        now = time.time()
        payload = {"account_id": int(account_id), "server_id": self.server_id, "room": room[:40], "last_seen": now}
        if self._redis is not None:
            try:
                data = json.dumps(payload, separators=(",", ":"))
                self._redis.set(self._session_key(account_id), data, ex=self.ttl_seconds)
                self._redis.zadd(self._presence_key(), {str(account_id): now})
                return
            except Exception as exc:
                self._redis_failed(exc)
        self._require_redis()
        self._local[int(account_id)] = payload

    def touch(self, account_id: int, room: str) -> None:
        self.register(account_id, room)

    def remove(self, account_id: int) -> None:
        if self._redis is not None:
            try:
                self._redis.delete(self._session_key(account_id))
                self._redis.zrem(self._presence_key(), str(account_id))
                return
            except Exception as exc:
                self._redis_failed(exc)
        self._require_redis()
        self._local.pop(int(account_id), None)

    def online_count(self) -> int:
        cutoff = time.time() - self.ttl_seconds
        if self._redis is not None:
            try:
                self._redis.zremrangebyscore(self._presence_key(), 0, cutoff)
                return int(self._redis.zcard(self._presence_key()))
            except Exception as exc:
                self._redis_failed(exc)
        self._require_redis()
        stale = [aid for aid, item in self._local.items() if float(item.get("last_seen", 0)) < cutoff]
        for aid in stale:
            self._local.pop(aid, None)
        return len(self._local)

    def health(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "mode": self.mode,
            "server_id": self.server_id,
            "ttl_seconds": self.ttl_seconds,
            "shared": False,
        }
        if self._redis is None:
            return result
        try:
            result["shared"] = bool(self._redis.ping())
            if result["shared"]:
                result["online"] = self.online_count()
        except Exception as exc:
            result["shared"] = False
            result["error"] = type(exc).__name__
        return result

"""
Session Memory — Redis-ready session state management.
Stores ephemeral conversation state: current intent, selected doctor,
pending confirmations, detected language.

Uses Redis when available, falls back to in-memory dict for local dev.
Supports TTL-based auto-expiry for session cleanup.
"""
import json
import time
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger("voice-agent.session-memory")

# Session TTL: 30 minutes
SESSION_TTL_SECONDS = 1800


class SessionMemory:
    """
    Session memory with Redis backend (graceful fallback to in-memory).

    Stores per-session:
    - current_intent (e.g., "book_appointment")
    - selected_doctor
    - pending_confirmations
    - detected_language
    - conversation context length
    """

    def __init__(self, redis_url: str = None):
        self._redis = None
        self._local_store: Dict[str, Dict[str, Any]] = {}
        self._timestamps: Dict[str, float] = {}

        if redis_url:
            try:
                import redis
                self._redis = redis.from_url(redis_url, decode_responses=True)
                self._redis.ping()
                logger.info("Session memory connected to Redis")
            except Exception as e:
                logger.warning(f"Redis unavailable, using in-memory fallback: {e}")
                self._redis = None

        if not self._redis:
            logger.info("Session memory using in-memory store")

    def get(self, session_id: str) -> Dict[str, Any]:
        """Retrieve full session state."""
        if self._redis:
            try:
                data = self._redis.get(f"session:{session_id}")
                return json.loads(data) if data else {}
            except Exception:
                pass

        self._cleanup_expired()
        return self._local_store.get(session_id, {})

    def get_field(self, session_id: str, field: str) -> Optional[Any]:
        """Retrieve a single field from session state."""
        state = self.get(session_id)
        return state.get(field)

    def update(self, session_id: str, data: Dict[str, Any]):
        """Update session state (merge with existing)."""
        if self._redis:
            try:
                existing = self.get(session_id)
                existing.update(data)
                self._redis.setex(
                    f"session:{session_id}",
                    SESSION_TTL_SECONDS,
                    json.dumps(existing),
                )
                return
            except Exception:
                pass

        if session_id not in self._local_store:
            self._local_store[session_id] = {}
        self._local_store[session_id].update(data)
        self._timestamps[session_id] = time.time()

    def cleanup(self, session_id: str):
        """Remove session state (on disconnect)."""
        if self._redis:
            try:
                self._redis.delete(f"session:{session_id}")
                return
            except Exception:
                pass

        self._local_store.pop(session_id, None)
        self._timestamps.pop(session_id, None)

    def _cleanup_expired(self):
        """Remove expired sessions from local store."""
        now = time.time()
        expired = [
            sid for sid, ts in self._timestamps.items()
            if now - ts > SESSION_TTL_SECONDS
        ]
        for sid in expired:
            self._local_store.pop(sid, None)
            self._timestamps.pop(sid, None)
        if expired:
            logger.debug(f"Cleaned up {len(expired)} expired sessions")

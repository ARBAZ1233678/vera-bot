"""
ContextStore — thread-safe in-memory store with versioned upsert.
Scope: merchant | customer | trigger | category
"""

import threading
from typing import Optional, Dict, Any, List
from datetime import datetime, timezone


class ContextStore:
    def __init__(self):
        self._lock = threading.Lock()
        # { scope: { context_id: { version, payload, stored_at } } }
        self._data: Dict[str, Dict[str, Any]] = {}
        # { merchant_id: [ { role, message, timestamp } ] }
        self._history: Dict[str, List[Dict[str, Any]]] = {}

    def upsert(self, scope: str, context_id: str, version: int, payload: Dict[str, Any]) -> str:
        """
        Idempotent upsert.
        Returns 'stored' | 'no_op' | 'upgraded'
        """
        with self._lock:
            ns = self._data.setdefault(scope, {})
            existing = ns.get(context_id)

            if existing:
                if existing["version"] == version:
                    return "no_op"
                if existing["version"] > version:
                    return "no_op"  # stale write rejected

            ns[context_id] = {
                "version": version,
                "payload": payload,
                "stored_at": datetime.now(timezone.utc).isoformat()
            }
            return "stored" if not existing else "upgraded"

    def get(self, scope: str, context_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            return self._data.get(scope, {}).get(context_id)

    def append_history(self, merchant_id: str, turn: Dict[str, Any]):
        with self._lock:
            history = self._history.setdefault(merchant_id, [])
            history.append(turn)
            # Keep last 50 turns to avoid unbounded growth
            if len(history) > 50:
                self._history[merchant_id] = history[-50:]

    def get_history(self, merchant_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._history.get(merchant_id, []))

    def all_merchant_ids(self) -> List[str]:
        with self._lock:
            return list(self._data.get("merchant", {}).keys())

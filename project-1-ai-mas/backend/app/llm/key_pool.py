from __future__ import annotations

import threading
import time
from dataclasses import dataclass


def mask_key(api_key: str) -> str:
    cleaned = api_key.strip()
    if len(cleaned) <= 8:
        return "***"
    return f"{cleaned[:4]}...{cleaned[-4:]}"


@dataclass
class KeySlot:
    key: str
    masked_id: str
    requests: int = 0
    tokens: int = 0
    errors: int = 0
    rate_limit_hits: int = 0
    cooldown_until: float = 0.0


class ProviderKeyPool:
    """Thread-safe multi-key pool with per-key usage tracking and rate-limit cooldown."""

    def __init__(self, provider_name: str, default_cooldown_seconds: float = 60.0):
        self.provider_name = provider_name
        self.default_cooldown_seconds = default_cooldown_seconds
        self._lock = threading.Lock()
        self._slots: dict[str, KeySlot] = {}
        self._cursor = 0

    def sync_keys(self, keys: list[str]) -> list[KeySlot]:
        with self._lock:
            ordered: list[KeySlot] = []
            for idx, raw in enumerate(keys, start=1):
                k = raw.strip()
                if not k:
                    continue
                slot = self._slots.get(k)
                if slot is None:
                    slot = KeySlot(key=k, masked_id=f"{self.provider_name}_k{idx}({mask_key(k)})")
                    self._slots[k] = slot
                ordered.append(slot)
            return ordered

    def candidate_slots(self, keys: list[str]) -> list[KeySlot]:
        """Return ordered non-cooldown slots starting from round-robin cursor."""
        slots = self.sync_keys(keys)
        if not slots:
            return []
        now = time.monotonic()
        with self._lock:
            n = len(slots)
            rotated = [slots[(self._cursor + i) % n] for i in range(n)]
            self._cursor = (self._cursor + 1) % n
            healthy = [s for s in rotated if s.cooldown_until <= now]
            return healthy

    def mark_success(self, key: str, total_tokens: int = 0) -> None:
        with self._lock:
            slot = self._slots.get(key)
            if slot:
                slot.requests += 1
                slot.tokens += max(0, total_tokens)
                slot.cooldown_until = 0.0

    def mark_rate_limited(self, key: str, retry_after_seconds: float | None = None) -> None:
        cooldown = retry_after_seconds if (retry_after_seconds and retry_after_seconds > 0) else self.default_cooldown_seconds
        with self._lock:
            slot = self._slots.get(key)
            if slot:
                slot.errors += 1
                slot.rate_limit_hits += 1
                slot.cooldown_until = time.monotonic() + cooldown

    def mark_error(self, key: str) -> None:
        with self._lock:
            slot = self._slots.get(key)
            if slot:
                slot.errors += 1

    def status_summary(self, keys: list[str]) -> list[dict[str, object]]:
        slots = self.sync_keys(keys)
        now = time.monotonic()
        with self._lock:
            return [
                {
                    "masked_id": s.masked_id,
                    "requests": s.requests,
                    "tokens": s.tokens,
                    "errors": s.errors,
                    "rate_limit_hits": s.rate_limit_hits,
                    "in_cooldown": s.cooldown_until > now,
                }
                for s in slots
            ]

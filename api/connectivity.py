"""Verificação leve de internet e cache curto para o roteamento online/offline."""

from __future__ import annotations

import asyncio
import socket
import time
from collections.abc import Callable

DEFAULT_TIMEOUT_S = 1.5
DEFAULT_TTL_S = 15.0


def has_internet(
    timeout_s: float = DEFAULT_TIMEOUT_S, host: str = "1.1.1.1", port: int = 443
) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout_s):
            return True
    except OSError:
        return False


class ConnectivityMonitor:
    def __init__(self, ttl_s: float = DEFAULT_TTL_S, probe: Callable[[], bool] = has_internet):
        self._ttl_s = ttl_s
        self._probe = probe
        self._online: bool | None = None
        self._checked_at = 0.0

    def is_online(self, force: bool = False) -> bool:
        now = time.monotonic()
        if force or self._online is None or now - self._checked_at >= self._ttl_s:
            self._online = bool(self._probe())
            self._checked_at = now
        return bool(self._online)

    def cached_online(self) -> bool:
        return True if self._online is None else self._online

    async def check_online(self, force: bool = False) -> bool:
        return await asyncio.to_thread(self.is_online, force)

    def mark_offline(self) -> None:
        self._online = False
        self._checked_at = time.monotonic()

    def mark_online(self) -> None:
        self._online = True
        self._checked_at = time.monotonic()

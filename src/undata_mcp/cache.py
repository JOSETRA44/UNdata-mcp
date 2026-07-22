"""Pluggable cache backends.

The MCP server is a long-lived process, so an in-memory dict is ideal there.
The CLI runs as a fresh short-lived process every invocation, so it needs a
disk-backed cache to make repeated research queries instant across runs.

Both backends implement the same ``CacheBackend`` Protocol, so ``UNdataClient``
neither knows nor cares which one it was handed.
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class CacheBackend(Protocol):
    """Minimal contract every cache backend must satisfy."""

    def get(self, key: str) -> Any | None:
        """Return the cached value for ``key``, or ``None`` if missing/expired."""
        ...

    def set(self, key: str, value: Any, ttl: int) -> None:
        """Store ``value`` under ``key`` for ``ttl`` seconds (no-op if ttl <= 0)."""
        ...


class MemoryCache:
    """In-process cache. Fast, ephemeral — used by the long-lived MCP server."""

    def __init__(self) -> None:
        self._store: dict[str, dict] = {}

    def get(self, key: str) -> Any | None:
        entry = self._store.get(key)
        if entry and time.time() < entry["expires"]:
            return entry["data"]
        return None

    def set(self, key: str, value: Any, ttl: int) -> None:
        if ttl > 0:
            self._store[key] = {"data": value, "expires": time.time() + ttl}


class DiskCache:
    """Filesystem cache. Persists between processes — used by the CLI.

    Each entry is a small JSON file named by the SHA-256 of its key, holding the
    value plus an absolute expiry timestamp. Only JSON-serializable values are
    supported (SDMX responses are CSV text or JSON dicts, so this is fine).
    """

    def __init__(self, cache_dir: str | Path) -> None:
        self._dir = Path(cache_dir)
        self._dir.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
        return self._dir / f"{digest}.json"

    def get(self, key: str) -> Any | None:
        path = self._path(key)
        if not path.exists():
            return None
        try:
            entry = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None
        if time.time() >= entry.get("expires", 0):
            # Expired — clean it up opportunistically.
            path.unlink(missing_ok=True)
            return None
        return entry.get("data")

    def set(self, key: str, value: Any, ttl: int) -> None:
        if ttl <= 0:
            return
        entry = {"data": value, "expires": time.time() + ttl}
        try:
            self._path(key).write_text(
                json.dumps(entry, ensure_ascii=False), encoding="utf-8"
            )
        except (OSError, TypeError):
            # Caching is best-effort; never let a cache write break a query.
            pass


def build_cache(backend: str, cache_dir: str | Path) -> CacheBackend:
    """Factory: return the cache backend named by ``backend``."""
    if backend == "disk":
        return DiskCache(cache_dir)
    return MemoryCache()

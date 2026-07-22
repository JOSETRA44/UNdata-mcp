import asyncio

import httpx

from .cache import CacheBackend, MemoryCache, build_cache
from .config import UNdataSettings
from .exceptions import UNdataAPIError, UNdataTimeoutError


class UNdataClient:
    """Async HTTP client for the UNdata SDMX REST API.

    Caching is delegated to an injected ``CacheBackend`` so the same client
    works with an in-memory cache (MCP server) or a disk cache (CLI) unchanged.
    """

    def __init__(
        self,
        settings: UNdataSettings,
        cache: CacheBackend | None = None,
    ) -> None:
        self._settings = settings
        self._http: httpx.AsyncClient | None = None
        self._cache: CacheBackend = cache or MemoryCache()

    @classmethod
    def from_settings(cls, settings: UNdataSettings) -> "UNdataClient":
        """Build a client with the cache backend named in ``settings``."""
        cache = build_cache(settings.cache_backend, settings.cache_dir)
        return cls(settings, cache)

    async def __aenter__(self) -> "UNdataClient":
        self._http = httpx.AsyncClient(
            base_url=self._settings.base_url,
            timeout=self._settings.timeout,
            follow_redirects=True,
        )
        return self

    async def __aexit__(self, *_) -> None:
        if self._http:
            await self._http.aclose()

    # ------------------------------------------------------------------
    # API methods
    # ------------------------------------------------------------------

    async def get_dataflows(self) -> dict:
        """GET /dataflow → raw JSON with all available dataflows."""
        cache_key = "dataflows"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        for attempt in range(self._settings.max_retries + 1):
            try:
                resp = await self._http.get(
                    "/dataflow",
                    headers={"Accept": "application/json"},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    self._cache.set(cache_key, data, self._settings.cache_ttl)
                    return data
                raise UNdataAPIError(
                    f"HTTP {resp.status_code}: {resp.text[:200]}", resp.status_code
                )
            except httpx.TimeoutException:
                if attempt == self._settings.max_retries:
                    raise UNdataTimeoutError("Dataflow request timed out")
                await asyncio.sleep(2 ** attempt)

        return {}

    async def query_data(
        self,
        flow_ref: str,
        key: str,
        start_period: str | None = None,
        end_period: str | None = None,
    ) -> str:
        """GET /data/{flowRef}/{key}/ → CSV text.

        Returns empty string on HTTP 500 (SDMX returns 500 for empty/unknown queries).
        """
        params: dict[str, str] = {}
        if start_period:
            params["startPeriod"] = start_period
        if end_period:
            params["endPeriod"] = end_period

        cache_key = f"data:{flow_ref}:{key}:{start_period}:{end_period}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        url = f"/data/{flow_ref}/{key}/"

        for attempt in range(self._settings.max_retries + 1):
            try:
                resp = await self._http.get(
                    url,
                    params=params,
                    headers={"Accept": "text/csv"},
                )
                if resp.status_code == 200:
                    text = resp.text
                    self._cache.set(cache_key, text, self._settings.cache_ttl)
                    return text
                if resp.status_code == 500:
                    # SDMX returns 500 for no-data or unsupported key patterns
                    return ""
                raise UNdataAPIError(
                    f"HTTP {resp.status_code} for {flow_ref}/{key}: {resp.text[:200]}",
                    resp.status_code,
                )
            except httpx.TimeoutException:
                if attempt == self._settings.max_retries:
                    raise UNdataTimeoutError(f"Query timed out: {url}")
                await asyncio.sleep(2 ** attempt)

        return ""

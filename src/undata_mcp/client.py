"""Async HTTP client for the UNdata SDMX REST API.

How UNdata answers, measured against the live API on 2026-12-11:

* ``200`` with CSV/JSON: data.
* ``404`` with body ``NoRecordsFound``: the query is valid but matches no
  observations (SDMX "no results"). We return empty data.
* ``404`` with any other body (for example "Could not find Dataflow and/or
  DSD related with this data request" for an unknown dataflow id): the thing
  asked for does not exist -> ``UNdataNotFoundError``. UNdata sends both 404s
  as ``text/plain`` with no SDMX error code, whatever ``Accept`` says, so the
  exact ``NoRecordsFound`` body is the only signal that separates them.
* ``422`` for a malformed key (for example too few dimensions) and other 4xx:
  the request itself is wrong -> ``UNdataAPIError``.
* ``500`` ("Error executing generated SQL ..."): a server-side failure. It was
  returned for valid *and* invalid countries alike, after about 16 s each, so
  it says nothing about the input and retrying it only adds latency. We raise
  ``UNdataServerError`` straight away instead of pretending there is no data.
* ``502``/``503``/``504``, timeouts and connection errors are the transient
  cases, so only those are retried with exponential backoff.

Cookies are never stored. UNdata's load balancer sets a NetScaler affinity
cookie (``NSC_...``) on every answer, and any request that sends it back hung
until the timeout, while the same request without it answered in about 2 s
(measured 2026-12-11). Because the MCP server keeps one client for the whole
session, keeping that cookie made every call after the first one time out. The
SDMX API is stateless, so dropping cookies costs nothing.
"""

from __future__ import annotations

import asyncio
from http.cookiejar import CookieJar, DefaultCookiePolicy

import httpx

from .cache import CacheBackend, MemoryCache, build_cache
from .config import UNdataSettings
from .exceptions import (
    UNdataAPIError,
    UNdataConnectionError,
    UNdataNotFoundError,
    UNdataServerError,
    UNdataTimeoutError,
)

_RETRY_STATUSES = frozenset({502, 503, 504})
# Exact body of UNdata's "valid query, zero observations" answer (HTTP 404).
_NO_RECORDS_BODY = "NoRecordsFound"


def cookie_free_jar() -> CookieJar:
    """A cookie jar that refuses every cookie (see the module docstring)."""
    return CookieJar(policy=DefaultCookiePolicy(allowed_domains=[]))


class UNdataClient:
    """Async HTTP client for the UNdata SDMX REST API.

    Caching is delegated to an injected ``CacheBackend`` so the same client
    works with an in-memory cache (MCP server) or a disk cache (CLI) unchanged.
    Use it as an async context manager (``async with client:``).
    """

    def __init__(
        self,
        settings: UNdataSettings,
        cache: CacheBackend | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings
        self._http: httpx.AsyncClient | None = None
        self._cache: CacheBackend = cache if cache is not None else MemoryCache()
        # Injectable so tests can replay recorded UNdata responses offline.
        self._transport = transport

    @classmethod
    def from_settings(cls, settings: UNdataSettings) -> UNdataClient:
        """Build a client with the cache backend named in ``settings``."""
        cache = build_cache(settings.cache_backend, settings.cache_dir)
        return cls(settings, cache)

    async def __aenter__(self) -> UNdataClient:
        self._http = httpx.AsyncClient(
            base_url=self._settings.base_url,
            timeout=self._settings.timeout,
            follow_redirects=True,
            cookies=cookie_free_jar(),
            transport=self._transport,
        )
        return self

    async def __aexit__(self, *_: object) -> None:
        if self._http:
            await self._http.aclose()
            self._http = None

    # ------------------------------------------------------------------
    # API methods
    # ------------------------------------------------------------------

    async def get_dataflows(self) -> dict:
        """GET /dataflow -> raw JSON with all available dataflows."""
        cache_key = "dataflows"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        resp = await self._get("/dataflow", {}, "application/json", "dataflow list")
        if resp is None:
            # The dataflow catalogue is never legitimately empty.
            raise UNdataNotFoundError("UNdata returned no dataflows (HTTP 404).", 404)
        data = resp.json()
        self._cache.set(cache_key, data, self._settings.cache_ttl)
        return data

    async def query_data(
        self,
        flow_ref: str,
        key: str,
        start_period: str | None = None,
        end_period: str | None = None,
    ) -> str:
        """GET /data/{flowRef}/{key}/ -> CSV text ("" when nothing matches)."""
        params: dict[str, str] = {}
        if start_period:
            params["startPeriod"] = start_period
        if end_period:
            params["endPeriod"] = end_period

        cache_key = f"data:{flow_ref}:{key}:{start_period}:{end_period}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        resp = await self._get(
            f"/data/{flow_ref}/{key}/", params, "text/csv", f"{flow_ref}/{key}"
        )
        # ``None`` means 404 NoRecordsFound: a valid, cacheable "no observations".
        text = "" if resp is None else resp.text
        self._cache.set(cache_key, text, self._settings.cache_ttl)
        return text

    # ------------------------------------------------------------------
    # Transport
    # ------------------------------------------------------------------

    async def _get(
        self, url: str, params: dict[str, str], accept: str, label: str
    ) -> httpx.Response | None:
        """GET with retries.

        Returns the 200 response, or ``None`` when UNdata says the query matched
        no observations. Every other outcome raises a typed ``UNdataError``.
        """
        if self._http is None:
            raise RuntimeError("UNdataClient must be used inside 'async with'.")

        attempts = self._settings.max_retries + 1
        for attempt in range(attempts):
            last = attempt == attempts - 1
            try:
                resp = await self._http.get(
                    url, params=params, headers={"Accept": accept}
                )
            except httpx.TimeoutException as exc:
                if last:
                    raise UNdataTimeoutError(
                        f"UNdata did not answer in time for {label} "
                        f"(timeout {self._settings.timeout:g}s, {attempts} attempts)."
                    ) from exc
            except httpx.TransportError as exc:
                if last:
                    raise UNdataConnectionError(
                        f"Could not reach UNdata at {self._settings.base_url} "
                        f"for {label}: {exc}"
                    ) from exc
            else:
                if resp.status_code == 200:
                    return resp
                if resp.status_code == 404 and resp.text.strip() == _NO_RECORDS_BODY:
                    return None
                if resp.status_code not in _RETRY_STATUSES or last:
                    raise _status_error(resp, label)
            await asyncio.sleep(2**attempt)

        raise AssertionError("unreachable")  # pragma: no cover


def _status_error(resp: httpx.Response, label: str) -> UNdataAPIError:
    detail = resp.text[:200].strip()
    status = resp.status_code
    if status == 404:
        return UNdataNotFoundError(f"Not found on UNdata ({label}): {detail}", status)
    if status >= 500:
        return UNdataServerError(
            f"UNdata server error (HTTP {status}) for {label}: {detail}. "
            "This is a failure on the UNdata side, not an empty result; "
            "try again later.",
            status,
        )
    return UNdataAPIError(f"HTTP {status} for {label}: {detail}", status)

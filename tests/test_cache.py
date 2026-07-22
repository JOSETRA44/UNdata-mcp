import time

from undata_mcp.cache import DiskCache, MemoryCache, build_cache


class TestMemoryCache:
    def test_set_get_roundtrip(self):
        c = MemoryCache()
        c.set("k", {"a": 1}, ttl=60)
        assert c.get("k") == {"a": 1}

    def test_missing_returns_none(self):
        assert MemoryCache().get("nope") is None

    def test_zero_ttl_not_stored(self):
        c = MemoryCache()
        c.set("k", "v", ttl=0)
        assert c.get("k") is None

    def test_expired_returns_none(self):
        c = MemoryCache()
        c.set("k", "v", ttl=1)
        # Force expiry by rewriting the stored timestamp into the past.
        c._store["k"]["expires"] = time.time() - 1
        assert c.get("k") is None


class TestDiskCache:
    def test_set_get_roundtrip(self, tmp_path):
        c = DiskCache(tmp_path)
        c.set("data:wdi:PER", "csv,text", ttl=60)
        assert c.get("data:wdi:PER") == "csv,text"

    def test_persists_across_instances(self, tmp_path):
        DiskCache(tmp_path).set("k", [1, 2, 3], ttl=60)
        # A fresh instance over the same dir must see it (this is the whole point
        # for the CLI, which spawns a new process every invocation).
        assert DiskCache(tmp_path).get("k") == [1, 2, 3]

    def test_missing_returns_none(self, tmp_path):
        assert DiskCache(tmp_path).get("absent") is None

    def test_zero_ttl_not_written(self, tmp_path):
        c = DiskCache(tmp_path)
        c.set("k", "v", ttl=0)
        assert c.get("k") is None
        assert list(tmp_path.glob("*.json")) == []

    def test_expired_is_evicted(self, tmp_path):
        c = DiskCache(tmp_path)
        c.set("k", "v", ttl=60)
        # Rewrite the file with a past expiry.
        path = next(tmp_path.glob("*.json"))
        path.write_text('{"data": "v", "expires": 1}', encoding="utf-8")
        assert c.get("k") is None
        assert not path.exists()


class TestBuildCache:
    def test_disk_backend(self, tmp_path):
        assert isinstance(build_cache("disk", tmp_path), DiskCache)

    def test_memory_backend(self, tmp_path):
        assert isinstance(build_cache("memory", tmp_path), MemoryCache)

    def test_unknown_defaults_to_memory(self, tmp_path):
        assert isinstance(build_cache("whatever", tmp_path), MemoryCache)

"""Public directory discovery (merged from the 2026-11-25 patch): approved URL only, robots fail-closed, name parsing."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import discover as d  # noqa: E402

DIR_URL = "https://tgfind.io/fa/catalog/algeria"


def no_wait():
    return d.Throttle(interval=0.0, jitter=0.0, clock=lambda: 0.0, sleep=lambda s: None)


def test_directory_urls_only_approved_and_enabled(tmp_path):
    p = tmp_path / "seeds.json"
    p.write_text(json.dumps({"telegram": [], "directories": [
        {"id": "ok", "url": DIR_URL, "enabled": True},
        {"id": "off", "url": DIR_URL, "enabled": False},
        {"id": "evil", "url": "https://evil.example/catalog", "enabled": True},
    ]}), encoding="utf8")
    assert d.load_directory_urls(p) == [DIR_URL]
    assert d.load_directory_urls(tmp_path / "missing.json") == []


def test_repo_seeds_file_has_the_algeria_directory():
    seeds = Path(__file__).resolve().parents[1] / "discovery_seeds.json"
    assert d.load_directory_urls(seeds) == [DIR_URL]


def test_directory_channel_names_keeps_valid_unique_names():
    page = ('{"tg_link":"https://t.me/EmploiAlger_2026"} \\"tg_link\\":\\"https://t.me/emploialger_2026\\" '
            '"tg_link": "https://t.me/abc" "other":"https://t.me/NotATgLink99"')
    assert d.directory_channel_names(page) == ["EmploiAlger_2026"]


def test_directory_fetch_refuses_unapproved_url():
    with pytest.raises(ValueError):
        d.http_get_directory("https://evil.example/", no_wait())


class _Resp:
    def __init__(self, status, body=b""):
        self.status_code, self._body = status, body

    def iter_content(self, chunk_size=8192):
        yield self._body

    def close(self):
        pass


class _Session:
    def __init__(self, robots):
        self.robots, self.calls = robots, []

    def get(self, url, **kw):
        self.calls.append(url)
        if url.endswith("robots.txt"):
            return _Resp(200, self.robots.encode())
        return _Resp(200, b'"tg_link":"https://t.me/EventJobsDz"')


def test_directory_fetch_fails_closed_without_search_signal():
    s = _Session("User-agent: *\nAllow: /\n")
    with pytest.raises(d.FetchError):
        d.http_get_directory(DIR_URL, no_wait(), s)
    assert s.calls == ["https://tgfind.io/robots.txt"]


def test_directory_fetch_reads_page_when_search_allowed():
    s = _Session("User-agent: *\nContent-Signal: search=yes, ai-train=no\nAllow: /\n")
    page = d.http_get_directory(DIR_URL, no_wait(), s)
    assert d.directory_channel_names(page) == ["EventJobsDz"]


def test_seed_window_rotates_hourly():
    names = [f"Channel_{i:03d}" for i in range(d.MAX_SEED_PAGES * 2)]
    sources = {"telegram": [{"id": f"tg_{n.lower()}", "channel": n} for n in names]}
    seen = []

    def runner(hour):
        asked = []

        def fetch(url):
            asked.append(url)
            return None
        now = datetime(2026, 12, 1, hour, 0, tzinfo=timezone.utc)
        d.discover(now, fetch, {"min_score": 1}, sources, [], {}, 0, [], expired=lambda: False)
        return {u for u in asked}

    seen.append(runner(1))
    seen.append(runner(2))
    assert seen[0] and seen[1] and seen[0] != seen[1]

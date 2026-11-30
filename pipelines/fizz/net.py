"""Polite HTTP client with on-disk caching into the Bronze layer.

Every download is stored once under data/raw/<source>/ together with a
sidecar JSON recording the URL, retrieval time (UTC) and SHA-256 hash.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"


def contact_header() -> str:
    """SEC and BLS ask automated users to identify themselves."""
    email = os.environ.get("FIZZ_CONTACT_EMAIL")
    if not email:
        raise RuntimeError(
            "Set FIZZ_CONTACT_EMAIL (e.g. export FIZZ_CONTACT_EMAIL=you@example.org). "
            "SEC fair-access rules require a declared User-Agent with contact details."
        )
    return f"Fizzonomics research pipeline {email}"


@dataclass
class Fetched:
    path: Path
    url: str
    sha256: str
    retrieved_utc: str
    from_cache: bool


class PoliteClient:
    """Rate-limited client. Default 5 requests/second, under SEC's 10/s ceiling."""

    def __init__(self, max_per_second: float = 5.0, timeout: float = 60.0):
        self.min_interval = 1.0 / max_per_second
        self._last = 0.0
        self.client = httpx.Client(
            headers={"User-Agent": contact_header(), "Accept-Encoding": "gzip, deflate"},
            timeout=timeout,
            follow_redirects=True,
        )

    def _wait(self) -> None:
        gap = time.monotonic() - self._last
        if gap < self.min_interval:
            time.sleep(self.min_interval - gap)
        self._last = time.monotonic()

    def request(self, method: str, url: str, retries: int = 3, **kw) -> httpx.Response:
        for attempt in range(retries):
            self._wait()
            try:
                r = self.client.request(method, url, **kw)
            except httpx.TransportError:
                if attempt == retries - 1:
                    raise
                time.sleep(2 ** attempt)
                continue
            if r.status_code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                time.sleep(2 ** (attempt + 1))
                continue
            r.raise_for_status()
            return r
        raise RuntimeError(f"unreachable: {url}")

    def fetch(self, url: str, source: str, name: str, refresh: bool = False,
              method: str = "GET", **kw) -> Fetched:
        """Download `url` to data/raw/<source>/<name> unless already cached."""
        target = RAW / source / name
        meta = target.with_suffix(target.suffix + ".meta.json")
        if target.exists() and meta.exists() and not refresh:
            m = json.loads(meta.read_text(encoding="utf-8"))
            return Fetched(target, m["url"], m["sha256"], m["retrieved_utc"], True)
        r = self.request(method, url, **kw)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(r.content)
        digest = hashlib.sha256(r.content).hexdigest()
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        meta.write_text(json.dumps({"url": url, "sha256": digest, "retrieved_utc": stamp,
                                    "bytes": len(r.content)}, indent=2), encoding="utf-8")
        return Fetched(target, url, digest, stamp, False)

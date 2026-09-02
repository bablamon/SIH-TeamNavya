"""One HTTP helper for every adapter.

Escalation ladder, in order. Stay on the lowest rung that works for a source:
  1. plain request via curl_cffi (Chrome TLS fingerprint) -- no cookies, no session
  2. same + a warmed session (cookies harvested by GETting the site's own page)
  3. token/cookie minting against the source's own auth endpoint
Browser automation is deliberately absent: it is slow and it fails. If a source
ever needs it, it harvests a cookie into SESSION_CACHE out-of-band; the fetch
path stays raw HTTP.
"""
from __future__ import annotations

import hashlib
import json
import random
import threading
import time as _time

from curl_cffi import requests

from . import robots

IMPERSONATE = "chrome"
TIMEOUT = 60

# Indian point-of-sale. Fares are geo-priced; these travel on every request.
POS_HEADERS = {
    "accept-language": "en-IN,en;q=0.9",
    "accept": "application/json, text/plain, */*",
}

# ponytail: one global min-interval per host, not a real token bucket.
# Swap for a token bucket when >1 worker process hits the same host.
_MIN_INTERVAL = 1.5
_last_hit: dict[str, float] = {}
_lock = threading.Lock()


def _throttle(host: str) -> None:
    with _lock:
        wait = _MIN_INTERVAL - (_time.monotonic() - _last_hit.get(host, 0.0))
        if wait > 0:
            _time.sleep(wait)
        _last_hit[host] = _time.monotonic()


def _host(url: str) -> str:
    return url.split("/", 3)[2]


def request(
    method: str,
    url: str,
    *,
    session: requests.Session | None = None,
    headers: dict | None = None,
    retries: int = 3,
    **kw,
):
    """Throttled, retried request with a Chrome TLS fingerprint."""
    h = {**POS_HEADERS, **(headers or {})}
    robots.check(url)  # logs every decision; blocks only when APIX_ROBOTS_ENFORCE=1
    caller = session or requests
    last = None
    for attempt in range(retries):
        _throttle(_host(url))
        try:
            r = caller.request(
                method, url, headers=h, impersonate=IMPERSONATE, timeout=TIMEOUT, **kw
            )
            if r.status_code < 400:
                return r
            last = RuntimeError(f"{r.status_code} from {url}: {r.text[:200]}")
            if r.status_code in (400, 401, 403, 404, 422):
                break  # not transient; a retry just burns reputation
        except Exception as e:  # noqa: BLE001 - network layer, any failure retries
            last = e
        _time.sleep((2**attempt) + random.random())  # backoff with jitter
    raise last


def post_json(url: str, payload: dict, **kw):
    return request("POST", url, json=payload, **kw)


def get(url: str, **kw):
    return request("GET", url, **kw)


def payload_hash(obj) -> str:
    """Stable hash of a response, stored on every quote for audit and replay."""
    blob = obj if isinstance(obj, (bytes, str)) else json.dumps(obj, sort_keys=True, default=str)
    if isinstance(blob, str):
        blob = blob.encode()
    return hashlib.sha256(blob).hexdigest()

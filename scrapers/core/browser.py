"""Rung 4 of the ladder: a real browser, used ONLY where raw HTTP cannot work.

Right now that means exactly one source (SpiceJet), whose WAF returns a bare
403 to curl_cffi no matter the payload, headers or TLS fingerprint -- 8
impersonation profiles were tried, plus a warmed session and the byte-identical
request captured off their own site. The same request from a real browser
succeeds, so the difference is below the layer curl_cffi can reach.

Design, so this stays fast instead of becoming the thing that makes the
collector slow and flaky:

  * ONE browser process for the whole run, launched lazily and reused. Launching
    per request is what makes browser scraping unusable.
  * WebKit, not Chromium. Headless Chromium is rejected outright by Akamai on
    several of these sites (net::ERR_HTTP2_PROTOCOL_ERROR before the page even
    loads); WebKit -- the Safari engine -- gets through.
  * No clicking. We load a deep link and intercept the JSON response the page
    fetches for itself. No selectors to rot, no UI timing to lose races with.
  * Indian locale and timezone, matching the point-of-sale requirement.

If a source ever stops needing this, delete its use and drop back to rung 1.
"""
from __future__ import annotations

import atexit
import concurrent.futures as _cf

# Playwright's sync API is bound to the thread that created it, and the collection
# runner is a thread pool -- so every browser call is marshalled onto ONE dedicated
# worker thread. Callers just call fetch_json() and never think about it.
_pool = _cf.ThreadPoolExecutor(max_workers=1, thread_name_prefix="apix-browser")
_pw = None
_browser = None
_context = None

LOCALE = "en-IN"
TZ = "Asia/Kolkata"


def _ensure():
    """Lazily start one WebKit instance and one context, reused across calls."""
    global _pw, _browser, _context
    if _context is not None:
        return _context
    from playwright.sync_api import sync_playwright

    _pw = sync_playwright().start()
    _browser = _pw.webkit.launch(headless=True)
    _context = _browser.new_context(
        locale=LOCALE, timezone_id=TZ, viewport={"width": 1280, "height": 800},
        extra_http_headers={"accept-language": "en-IN,en;q=0.9"},
    )
    atexit.register(shutdown)
    return _context


def shutdown() -> None:
    """Tear down the browser. Runs on the browser thread so Playwright stays happy."""
    try:
        _pool.submit(_shutdown).result(timeout=30)
    except Exception:  # noqa: BLE001 - teardown must never raise
        pass


def _shutdown() -> None:
    global _pw, _browser, _context
    for obj in (_context, _browser, _pw):
        try:
            (obj.stop if hasattr(obj, "stop") else obj.close)()
        except Exception:  # noqa: BLE001 - teardown must never raise
            pass
    _pw = _browser = _context = None


def fetch_json(url: str, match: str, timeout: int = 60, *, accept=None, settle: float = 6.0,
               fresh: bool = False) -> dict:
    """Open `url` in the browser and return the JSON body of a matching response.

    Several of these SPAs fire an empty prefetch on the same endpoint before the
    real one (SpiceJet returns {"trips": []} with no faresAvailable, then the
    populated payload). So we do not take the first match: we collect every
    matching response, keep listening for `settle` seconds after the first, and
    return the best -- the largest body that satisfies `accept`, falling back to
    the largest seen. `accept` is a predicate on the decoded JSON.

    `fresh=True` runs the load in a throwaway context with its own cookie jar.
    Yatra needs it: its async poll never fires in a context that has already been
    used for other searches. Costs a little startup, so it is opt-in per source.

    Safe to call from any thread: the work runs on the browser's own thread."""
    return _pool.submit(_fetch_json, url, match, timeout, accept, settle, fresh).result(
        timeout=timeout + 60)


def _fetch_json(url: str, match: str, timeout: int, accept, settle: float, fresh: bool = False) -> dict:
    import json as _json

    _ensure()
    if fresh:
        ctx = _browser.new_context(
            locale=LOCALE, timezone_id=TZ, viewport={"width": 1440, "height": 900},
            extra_http_headers={"accept-language": "en-IN,en;q=0.9"})
    else:
        ctx = _context
    page = ctx.new_page()
    seen: list[tuple[int, dict]] = []   # (body size, decoded json)
    try:
        def on_response(r):
            if match not in r.url or r.status != 200:
                return
            # read as text then parse: r.json() chokes on some streamed bodies, and
            # a few of these endpoints return a JSON-encoded *string* rather than an
            # object (Yatra's /cache does), which needs a second decode.
            try:
                raw = r.text()
            except Exception:  # noqa: BLE001 - body already discarded
                return
            try:
                body = _json.loads(raw)
            except ValueError:
                return
            if isinstance(body, str):
                try:
                    body = _json.loads(body)
                except ValueError:
                    return
            if isinstance(body, dict):
                seen.append((len(raw), body))

        page.on("response", on_response)
        page.goto(url, wait_until="domcontentloaded", timeout=timeout * 1000)

        # Wait for the first matching response, then `settle` more so a populated
        # payload can overtake an empty prefetch. Bounded either way: a route with
        # genuinely no fares costs first_response + settle, not the full timeout.
        waited, first_at = 0.0, None
        while waited < timeout * 1000:
            if seen and first_at is None:
                first_at = waited
            if first_at is not None and waited - first_at >= settle * 1000:
                break
            page.wait_for_timeout(500)
            waited += 500

        if not seen:
            raise TimeoutError(f"no {match!r} response within {timeout}s at {url}")
        good = [(n, b) for n, b in seen if accept is None or accept(b)]
        pool = good or seen
        return max(pool, key=lambda t: t[0])[1]
    finally:
        for obj in ((page, ctx) if fresh else (page,)):
            try:
                obj.close()
            except Exception:  # noqa: BLE001
                pass

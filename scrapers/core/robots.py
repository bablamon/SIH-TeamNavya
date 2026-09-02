"""robots.txt gate. Every request passes through it; every decision is logged.

The brief is blunt about this: several of these sites disallow their search
paths, and you cannot claim compliance while scraping them. So we do not
pretend. This module makes the position auditable instead of invisible:

  * every request is checked against the live robots.txt for its host
  * every allow/deny is appended to data/robots_audit.jsonl with a timestamp
  * ENFORCE=False (default) logs and proceeds; ENFORCE=True refuses denied URLs

Default is log-only because whether to collect from a disallowed path is a
policy decision for the team to make and defend, not one to bury in a library.
Flip ENFORCE (or set APIX_ROBOTS_ENFORCE=1) and the collectors obey robots.txt
literally. Either way the audit log is the artifact you show a judge.
"""
from __future__ import annotations

import json
import os
import pathlib
import threading
import urllib.request
import urllib.robotparser
from datetime import datetime, timezone
from urllib.parse import urlsplit

# Identifiable agent with a contact address, as the compliance plan requires.
USER_AGENT = os.environ.get(
    "APIX_USER_AGENT",
    "APIx-Research/0.1 (MoSPI airfare price index prototype; contact: apix@example.org)",
)
ENFORCE = os.environ.get("APIX_ROBOTS_ENFORCE", "") == "1"
AUDIT_LOG = pathlib.Path(os.environ.get("APIX_ROBOTS_LOG", "data/robots_audit.jsonl"))
ROBOTS_TIMEOUT = 8  # seconds; a slow robots.txt must not stall a collection run

_parsers: dict[str, urllib.robotparser.RobotFileParser | None] = {}
_lock = threading.Lock()


class RobotsDenied(RuntimeError):
    """Raised only when ENFORCE is on."""


def _parser_for(scheme: str, host: str):
    with _lock:
        if host in _parsers:
            return _parsers[host]
    rp = urllib.robotparser.RobotFileParser()
    url = f"{scheme}://{host}/robots.txt"
    rp.set_url(url)
    try:
        # Not rp.read(): urllib has no default timeout, so a slow host would hang
        # the whole collector on the very first request to it.
        with urllib.request.urlopen(
            urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), timeout=ROBOTS_TIMEOUT
        ) as resp:
            body = resp.read().decode("utf-8", "replace")
        rp.parse(body.splitlines())
    except Exception:  # noqa: BLE001 - unreachable robots.txt must not stop a run
        rp = None
    with _lock:
        _parsers[host] = rp
    return rp


def _log(record: dict) -> None:
    try:
        AUDIT_LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(AUDIT_LOG, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")
    except OSError:
        pass  # auditing must never take the collector down


def check(url: str, user_agent: str = USER_AGENT) -> bool:
    """Log the robots decision for `url`. Returns True if allowed."""
    parts = urlsplit(url)
    rp = _parser_for(parts.scheme or "https", parts.netloc)
    if rp is None:
        allowed, basis = True, "robots.txt unreachable"
    else:
        allowed, basis = rp.can_fetch(user_agent, url), "robots.txt"

    _log({
        "ts_utc": datetime.now(timezone.utc).isoformat(),
        "url": url, "host": parts.netloc, "path": parts.path,
        "user_agent": user_agent,
        "decision": "allow" if allowed else "deny",
        "basis": basis, "enforced": ENFORCE,
    })

    if not allowed and ENFORCE:
        raise RobotsDenied(f"robots.txt disallows {url}")
    return allowed

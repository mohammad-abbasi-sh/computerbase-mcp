"""HTTP layer for computerbase_mcp — plain httpx GETs against
computerbase.de.

Endpoints, all public, no key, no login:
- the official Atom feeds: https://www.computerbase.de/rss/news.xml
  (50 news items) and https://www.computerbase.de/rss/downloads.xml
  (50 software-download items). There are NO per-topic news feeds
  (/rss/news/prozessoren.xml, /rss/prozessoren.xml,
  /rss/news/grafikkarten.xml and /rss/tests.xml all 404).
- article pages: https://www.computerbase.de/news/<topic>/….<id>/
  and test pages /artikel/<topic>/….<id>/ — the full text is
  read from the server-rendered <article> paragraphs (see
  domain.parse_article); ComputerBase pages carry no JSON-LD
  articleBody.

Only computerbase.de is ever fetched. Feed items that link
off-site are never fetched: fetch_article only accepts
www.computerbase.de news/test article URLs.
"""
from __future__ import annotations

import os
import ssl
import time
from urllib.parse import urlparse

import httpx

from . import domain as _dom

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
TIMEOUT = 25.0
ALLOWED_HOSTS = ("www.computerbase.de", "computerbase.de")
HEALTH_URL = "https://www.computerbase.de/rss/news.xml"


class ComputerBaseError(RuntimeError):
    pass


def _verify():
    """TLS trust store: the OS bundle when present, else httpx/certifi.

    The OS bundle matters behind MITM egress proxies (their CA is in the
    system store, not in certifi) and is the right default on Linux
    anyway; on systems without it we fall back to certifi.
    """
    for path in (
        "/etc/ssl/certs/ca-certificates.crt",
        ssl.get_default_verify_paths().openssl_cafile,
    ):
        if path and os.path.exists(path):
            return ssl.create_default_context(cafile=path)
    return True


def _client(accept: str) -> httpx.Client:
    # NOTE: we read the proxy URL from the environment but never log it.
    # trust_env=False because httpx fails to parse bracketed IPv6 entries
    # (e.g. [::1]) that some environments put in no_proxy.
    proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
    return httpx.Client(
        headers={"User-Agent": UA, "Accept": accept},
        timeout=TIMEOUT,
        proxy=proxy or None,
        trust_env=False,
        verify=_verify(),
        follow_redirects=True,
    )


def _check_host(url: str) -> None:
    host = (urlparse(url).netloc or "").lower()
    if host not in ALLOWED_HOSTS:
        raise ComputerBaseError(
            f"only {', '.join(ALLOWED_HOSTS)} pages are fetched "
            f"(got {host or url!r})"
        )


def _get(url: str, accept: str) -> str:
    """GET with one retry on 429/5xx and on transient network errors."""
    _check_host(url)
    last_exc: Exception | None = None
    r: httpx.Response | None = None
    for attempt in range(2):
        try:
            with _client(accept) as c:
                r = c.get(url)
        except httpx.HTTPError as e:
            last_exc = e
            if attempt == 0:
                time.sleep(1.0)
                continue
            raise ComputerBaseError(f"network error fetching {url}: {e}") from e
        if r.status_code in (429, 500, 502, 503):
            if attempt == 0:
                time.sleep(1.0)
                continue
        break
    assert r is not None  # loop always assigns r or raises
    if r.status_code == 403:
        raise ComputerBaseError(
            f"computerbase.de returned HTTP 403 for {url} (bot wall) — try again later"
        )
    if r.status_code == 429:
        raise ComputerBaseError(
            "computerbase.de rate-limited the request (HTTP 429) — try again later"
        )
    if r.status_code != 200:
        raise ComputerBaseError(f"computerbase.de returned HTTP {r.status_code} for {url}")
    return r.text


def fetch_feed(url: str) -> str:
    """GET one official ComputerBase Atom feed; returns the raw XML text."""
    parsed = urlparse(url)
    host = (parsed.netloc or "").lower()
    ok = host in ALLOWED_HOSTS and parsed.path in (
        "/rss/news.xml",
        "/rss/downloads.xml",
    )
    if not ok:
        raise ComputerBaseError(
            f"only the ComputerBase Atom feed URLs are fetched (got {url!r})"
        )
    return _get(url, "application/atom+xml, application/xml, text/xml, */*")


def fetch_article(url: str) -> str:
    """GET one computerbase.de news/test article page; returns the raw HTML.

    Article URLs are /news/<topic>/….<id>/ and /artikel/<topic>/….<id>/.
    Feed URLs (/rss/…), the home page and any other host are refused.
    """
    parsed = urlparse(url)
    if parsed.fragment:
        raise ComputerBaseError(
            "URLs with a fragment are not articles (got {url!r})".format(url=url)
        )
    path = parsed.path
    if path.startswith("/rss/") or path.endswith((".xml", ".rss")):
        raise ComputerBaseError(
            "only computerbase.de article URLs are fetched — feed URLs are "
            f"not articles (got {url!r})"
        )
    if path in ("", "/"):
        raise ComputerBaseError(
            "only computerbase.de article URLs are fetched — the home page "
            f"is not an article (got {url!r})"
        )
    if not (path.startswith("/news/") or path.startswith("/artikel/")):
        raise ComputerBaseError(
            "only computerbase.de news/test article URLs are fetched "
            f"(got {url!r})"
        )
    return _get(url, "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8")


def health_check() -> dict:
    """One polite probe of the source feed.

    Returns {"status": "ok"|"blocked"|"error", "http_status": int|None,
    "url": ..., "detail": ...}. Used by the `computerbase_health` tool
    and the daily smoke CI.
    """
    url = HEALTH_URL
    try:
        fetch_feed(url)
    except ComputerBaseError as e:
        msg = str(e)
        if "403" in msg:
            return {"status": "blocked", "http_status": 403, "url": url, "detail": msg}
        if "429" in msg:
            return {"status": "blocked", "http_status": 429, "url": url, "detail": msg}
        return {"status": "error", "http_status": None, "url": url, "detail": msg}
    return {"status": "ok", "http_status": 200, "url": url}

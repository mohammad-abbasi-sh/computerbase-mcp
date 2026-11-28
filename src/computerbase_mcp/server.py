"""MCP server: unofficial read-only access to ComputerBase
(computerbase.de), one of Germany's biggest tech sites — via its
official Atom feeds (the news feed /rss/news.xml, 50 items, and
the downloads feed /rss/downloads.xml, 50 items) and article
pages (full text from the server-rendered <article> paragraphs;
ComputerBase pages carry no JSON-LD articleBody). No key, no
login."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone

from mcp.server.fastmcp import FastMCP

from . import domain as _dom
from . import http as _http

INSTRUCTIONS = """\
Unofficial read-only MCP server for ComputerBase
(computerbase.de), one of Germany's biggest tech sites — via its
official Atom feeds (no key, no login) and article pages. The
latest tech news (the main feed, 50 items, newest first),
keyword search across the main feed (title + teaser + author),
stories by topic (the feed's <category> tags: Wirtschaft,
Gaming, Apps, Internet, Prozessoren, Grafikkarten, Storage,
Smartphones, Smart Home, Betriebssysteme, Kühlung, Wearables,
Arbeitsspeicher), the topics and authors in today's main feed,
the latest software downloads (the downloads feed, 50 items:
version in the title, description, download page link), and full
article text (the server-rendered <article> paragraphs —
ComputerBase pages carry no JSON-LD articleBody; a news article
sampled ~2,500 characters, a test article 45 paragraphs plus
<h2> subheadings). There are no per-topic news feeds (all
/rss/news/<topic>.xml variants 404), so topics are filtered from
the main feed. A ComputerBase Plus page is reported as
paywalled=true with the teaser only, never fabricated text —
note the paywall branch is defensive: no paywalled article could
be sampled (both sampled articles were free, the feed carries no
premium flag).
Built by Mohammad Abbasi (mohammad-abbasi-sh) — https://almanibama.ir · \
https://mabbasi.ir — Germany MCP factory.\
"""


_SOURCE = "computerbase.de"
_DISCLAIMER = "Unofficial read-only data from ComputerBase's public Atom feeds and article pages; verify on the site before acting on it."


def _envelope() -> dict:
    return {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source": _SOURCE,
        "disclaimer": _DISCLAIMER,
    }


def _ok(payload: dict) -> str:
    return json.dumps({**_envelope(), **payload}, ensure_ascii=False)


def _err(e: Exception) -> str:
    return _ok({"error": str(e)})


mcp = FastMCP("computerbase-mcp", instructions=INSTRUCTIONS)


def _main_feed(limit: int) -> dict:
    """Fetch the main ComputerBase news feed (/rss/news.xml, ~50
    items), newest first, capped."""
    parsed = _dom.parse_atom(_http.fetch_feed(_dom.MAIN_FEED))
    merged = _dom.dedupe_sort(parsed["items"])
    return {
        "feed_title": parsed["feed_title"],
        "total_results": len(merged),
        "count": min(limit, len(merged)),
        "items": merged[:limit],
    }


@mcp.tool()
def computerbase_latest(limit: int = 10) -> str:
    """Top ComputerBase tech news (the official main Atom feed, ~50
    items), newest first. limit: 1..50 (default 10). Every item
    carries a title, a per-article link for
    computerbase_get_article, a teaser (description), author (when
    the feed carries one), topic (the feed's <category> tag),
    section, image URL and publish time."""
    try:
        lim = _dom.validate_limit(limit)
        out = _main_feed(lim)
    except (_http.ComputerBaseError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def computerbase_search_news(query: str, limit: int = 10) -> str:
    """Search ComputerBase news by keyword (title + teaser + author)
    across the official main Atom feed (~50 items). query: free
    text, e.g. "Grafikkarten" or "ChatGPT". limit: 1..50 (default
    10). Newest first, de-duplicated by link."""
    try:
        if not (query or "").strip():
            return _ok({"error": "query must not be empty"})
        lim = _dom.validate_limit(limit)
        parsed = _dom.parse_atom(_http.fetch_feed(_dom.MAIN_FEED))
        found = _dom.search_items(
            _dom.dedupe_sort(parsed["items"]), query.strip()
        )
        out = {
            "query": query.strip(),
            "total_results": len(found),
            "count": min(lim, len(found)),
            "items": found[:lim],
        }
    except (_http.ComputerBaseError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def computerbase_by_topic(topic: str, limit: int = 10) -> str:
    """Newest ComputerBase stories on one topic (the feed's
    <category> tag, e.g. "Gaming", "Prozessoren", "Grafikkarten",
    "Smartphones", "Wirtschaft", "Apps"). topic: matched exactly,
    case-insensitively. limit: 1..50 (default 10). Items carry
    title, link (a per-article URL for computerbase_get_article),
    teaser, author, topic, section, image URL and publish time."""
    try:
        if not (topic or "").strip():
            return _ok({"error": "topic must not be empty"})
        lim = _dom.validate_limit(limit)
        parsed = _dom.parse_atom(_http.fetch_feed(_dom.MAIN_FEED))
        found = _dom.items_by_topic(
            _dom.dedupe_sort(parsed["items"]), topic.strip()
        )
        out = {
            "topic": topic.strip(),
            "total_results": len(found),
            "count": min(lim, len(found)),
            "items": found[:lim],
        }
    except (_http.ComputerBaseError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def computerbase_topics() -> str:
    """The topics in today's ComputerBase main feed, with how many
    stories each carries — most stories first. Use
    computerbase_by_topic to read one topic's stories."""
    try:
        parsed = _dom.parse_atom(_http.fetch_feed(_dom.MAIN_FEED))
        topics = _dom.topics_with_counts(
            _dom.dedupe_sort(parsed["items"])
        )
        out = {
            "total_results": len(topics),
            "count": len(topics),
            "topics": topics,
        }
    except (_http.ComputerBaseError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def computerbase_by_author(author: str, limit: int = 10) -> str:
    """Newest ComputerBase stories by one author (the feed's
    author/name, e.g. "Frank Hüber" — matched case-insensitively
    as a substring, so a surname is enough). author: free text.
    limit: 1..50 (default 10). Items carry title, link (a
    per-article URL for computerbase_get_article), teaser, author,
    topic, section, image URL and publish time."""
    try:
        if not (author or "").strip():
            return _ok({"error": "author must not be empty"})
        lim = _dom.validate_limit(limit)
        parsed = _dom.parse_atom(_http.fetch_feed(_dom.MAIN_FEED))
        found = _dom.items_by_author(
            _dom.dedupe_sort(parsed["items"]), author.strip()
        )
        out = {
            "author": author.strip(),
            "total_results": len(found),
            "count": min(lim, len(found)),
            "items": found[:lim],
        }
    except (_http.ComputerBaseError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def computerbase_authors() -> str:
    """The authors in today's ComputerBase main feed, with how many
    stories each wrote — most stories first. Use
    computerbase_by_author to read one author's stories."""
    try:
        parsed = _dom.parse_atom(_http.fetch_feed(_dom.MAIN_FEED))
        authors = _dom.authors_with_counts(
            _dom.dedupe_sort(parsed["items"])
        )
        out = {
            "total_results": len(authors),
            "count": len(authors),
            "authors": authors,
        }
    except (_http.ComputerBaseError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def computerbase_downloads(limit: int = 10) -> str:
    """Latest software downloads from ComputerBase (the official
    downloads Atom feed, ~50 items), newest first. limit: 1..50
    (default 10). Every item carries the software name and
    version in the title (e.g. "Wine 11.23 Beta (Linux)"), a
    description and the download page link. These are download
    pages, not files — use computerbase_get_article only for
    news/test article URLs, not for download pages."""
    try:
        lim = _dom.validate_limit(limit)
        parsed = _dom.parse_atom(_http.fetch_feed(_dom.DOWNLOADS_FEED))
        merged = _dom.dedupe_sort(parsed["items"])
        out = {
            "feed_title": parsed["feed_title"],
            "total_results": len(merged),
            "count": min(lim, len(merged)),
            "items": merged[:lim],
        }
    except (_http.ComputerBaseError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def computerbase_get_article(url: str) -> str:
    """Full text of one ComputerBase article page (the
    server-rendered <article> paragraphs — ComputerBase pages
    carry no JSON-LD articleBody). url: a computerbase.de article
    URL, e.g. from computerbase_latest
    (/news/<topic>/….<id>/ or /artikel/<topic>/….<id>/).
    Returns title, author, publish time, the topic/section from
    the link path, the body text and its word count. A
    ComputerBase Plus page returns paywalled=true with only the
    teaser as body — the full text needs a subscription. Feed
    URLs, download pages, the home page and off-site links are
    refused. Nothing is ever fabricated."""
    try:
        if not (url or "").strip():
            return _ok({"error": "url must not be empty"})
        url = url.strip()
        article = _dom.parse_article(_http.fetch_article(url), url)
        paywalled = article["paywalled"]
        note = ""
        if paywalled:
            note = (
                "This article is paywalled (ComputerBase Plus): only the "
                "teaser is available; the full text needs a subscription."
            )
        elif article["teaser_only"]:
            note = (
                "Only the teaser is available for this item; the teaser "
                "is the whole freely available text."
            )
        out = {
            "url": url,
            "title": article["title"],
            "author": article["author"],
            "published": article["published"],
            "section": article["section"],
            "kind": article["kind"],
            "paywalled": paywalled,
            "teaser_only": article["teaser_only"],
            "word_count": article["word_count"],
            "body": article["body"],
            "description": article["description"],
            "note": note,
        }
    except (_http.ComputerBaseError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def computerbase_health() -> str:
    """Check whether the ComputerBase news feed is reachable right
    now.

    Returns status ok (HTTP 200), blocked (HTTP 403/429 — bot wall
    or rate limit) or error, plus the HTTP status and the probed
    URL. One polite request; it does not fetch any listings."""
    return _ok(_http.health_check())


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    sys.exit(main())

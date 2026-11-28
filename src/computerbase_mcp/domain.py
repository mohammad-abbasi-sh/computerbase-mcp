"""Domain logic: shape ComputerBase's official Atom feeds and
article pages into compact dicts (stdlib only).

Data sources: the official ComputerBase Atom feeds (no key, no
login) — https://www.computerbase.de/rss/news.xml (50 news items,
newest first) and https://www.computerbase.de/rss/downloads.xml
(50 software-download items) — plus article pages, whose full
text lives in the server-rendered <article> paragraphs
(ComputerBase pages carry NO JSON-LD articleBody — verified live
2026-11-28: 0 JSON-LD blocks on a news article and on a test
article).

Honest limitations (verified live 2026-11-28):
- There are NO per-topic news feeds: /rss/news/prozessoren.xml,
  /rss/prozessoren.xml and /rss/news/grafikkarten.xml all 404,
  /rss/tests.xml 404. Topics come from the <category> term on
  each feed entry (Wirtschaft 15, Gaming 9, Apps 4, Internet 4,
  …), so computerbase_by_topic filters the main feed in memory.
- Feed pubDates are ISO 8601 with +01:00 offsets. The feed
  summary is "<img …><p>teaser</p>" — the image URL is kept as
  image_url, the teaser as description. The feed carries an
  author (author/name) on news entries; the downloads feed has
  no author and no categories.
- Article body: the first <article> paragraph is a
  breadcrumb+headline blob ("News / Smartphones / <headline> …
  28.11.2026 11:00 Uhr <author> 3 Kommentare" + the teaser)
  and is dropped by the date+comments header filter; the
  remaining paragraphs are the real body (news article: 8
  paragraphs, ~2,500 chars; test article: 45 paragraphs plus
  <h2> subheadings, which are kept as section lines). Spec
  tables in test articles are not paragraphs and are not
  returned.
- PAYWALL (defensive, unverified): no "ComputerBase Plus"
  marker appeared on either sampled article (both free) and the
  feed carries no premium flag, so no paywalled article could be
  sampled. If a page carries a Plus/members-only marker AND its
  <article> body is empty after filtering, get_article returns
  paywalled=true with only the teaser — never fabricated text.
  The branch is implemented and unit-tested with a synthetic
  fixture, and the README says so.
- Feed links are canonical already (no tracking params); article
  URLs are /news/<topic>/….<id>/ and test URLs are
  /artikel/<topic>/….<id>/ — both accepted by get_article.
- The downloads feed links to download pages
  (/downloads/<area>/<tool>/), not to files; the version is in
  the entry title (e.g. "Wine 11.23 Beta (Linux)").
"""
from __future__ import annotations

import html
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from urllib.parse import urlparse

BASE = "https://www.computerbase.de"
MAIN_FEED = f"{BASE}/rss/news.xml"
DOWNLOADS_FEED = f"{BASE}/rss/downloads.xml"
FEEDS = (MAIN_FEED, DOWNLOADS_FEED)

_ATOM_NS = "http://www.w3.org/2005/Atom"


def validate_limit(limit: int) -> int:
    """Clamp/validate the page size (each feed carries ~50 items)."""
    if not 1 <= limit <= 50:
        raise ValueError(f"limit out of range: {limit} (expected 1..50)")
    return limit


def _text(elem, tag: str) -> str:
    child = elem.find(f"{{{_ATOM_NS}}}{tag}")
    if child is None or child.text is None:
        return ""
    return html.unescape(child.text).strip()


def _iso(date_text: str) -> str | None:
    if not date_text:
        return None
    text = date_text.strip()
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except ValueError:
        return None


_TAG_RE = re.compile(r"<[^>]+>")
_IMG_SRC_RE = re.compile(r'<img[^>]+src="([^"]+)"', re.I)


def _strip_tags(raw: str) -> str:
    text = _TAG_RE.sub("", raw)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def canonical_link(link: str) -> str:
    """Strip tracking query params from a feed link."""
    parsed = urlparse(link)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"


def topic_from_link(link: str) -> str:
    """Topic slug from a ComputerBase link path.

    /news/<topic>/… → <topic>; /artikel/<topic>/… → <topic>;
    /downloads/<area>/… → "downloads".
    """
    path = urlparse(link).path
    parts = [p for p in path.split("/") if p]
    if len(parts) >= 2 and parts[0] in ("news", "artikel"):
        return parts[1]
    if parts and parts[0] == "downloads":
        return "downloads"
    return parts[0] if parts else ""


def compact_entry(entry: ET.Element) -> dict | None:
    """One Atom <entry>: title, canonical link, teaser, publish
    time, author (author/name, when the feed carries one), topic
    (first <category term>, when present), section (from the link
    path) and image URL (the <img> in the summary, when present).

    Returns None for off-site links.
    """
    link = ""
    for child in entry:
        if _local(child.tag) == "link" and child.get("rel", "alternate") == "alternate":
            link = canonical_link(child.get("href") or "")
            break
    if not link:
        for child in entry:
            if _local(child.tag) == "link":
                link = canonical_link(child.get("href") or "")
                break
    if not link.startswith("https://www.computerbase.de/"):
        return None
    title = _text(entry, "title")
    summary = _text(entry, "summary")
    image_url = None
    img = _IMG_SRC_RE.search(summary)
    if img:
        image_url = html.unescape(img.group(1))
    description = _strip_tags(summary)
    if not title:
        title = description
    author = ""
    author_elem = entry.find(f"{{{_ATOM_NS}}}author/{{{_ATOM_NS}}}name")
    if author_elem is not None and author_elem.text:
        author = html.unescape(author_elem.text).strip()
    topics = [
        (cat.get("term") or "").strip()
        for cat in entry.findall(f"{{{_ATOM_NS}}}category")
        if (cat.get("term") or "").strip()
    ]
    return {
        "title": title,
        "link": link,
        "description": description,
        "published": _iso(_text(entry, "published") or _text(entry, "updated")),
        "author": author,
        "topic": topics[0] if topics else "",
        "topics": topics,
        "section": topic_from_link(link),
        "image_url": image_url,
    }


def parse_atom(xml_text: str) -> dict:
    """Parse one ComputerBase Atom feed into {feed_title, count,
    items}. Raises ValueError on malformed XML or a non-Atom
    document."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise ValueError(f"invalid Atom XML: {e}") from e
    if _local(root.tag) != "feed":
        raise ValueError("unexpected feed shape: no <feed> element")
    items = []
    for entry in root.findall(f"{{{_ATOM_NS}}}entry"):
        compacted = compact_entry(entry)
        if compacted is not None:
            items.append(compacted)
    return {
        "feed_title": _text(root, "title"),
        "count": len(items),
        "items": items,
    }


_ARTICLE_RE = re.compile(r"<article[^>]*>(.*?)</article>", re.S | re.I)
_BLOCK_RE = re.compile(r"<(p|h2)[^>]*>(.*?)</\1>", re.S | re.I)
_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.S | re.I)
_OG_DESC_RE = re.compile(
    r'<meta[^>]+property="og:description"[^>]+content="([^"]*)"',
    re.S | re.I,
)
_META_AUTHOR_RE = re.compile(
    r'<meta[^>]+name="author"[^>]+content="([^"]*)"',
    re.S | re.I,
)
# The first <article> paragraph is a header blob: breadcrumb +
# headline + "28.11.2026 11:00 Uhr <author> 3 Kommentare" + the
# teaser (verified on a news article and a test article, both
# 2026-11-28). It is not body text.
_HEADER_RE = re.compile(r"\d{2}\.\d{2}\.\d{4} \d{2}:\d{2} Uhr .* \d+ Kommentare")
_PLUS_MARKERS = (
    "ComputerBase Plus",
    "nur für Mitglieder",
    "plus.computerbase.de",
)


def _page_title(html_text: str) -> str:
    match = _TITLE_RE.search(html_text)
    if not match:
        return ""
    title = _strip_tags(match.group(1))
    return re.sub(r"\s*-\s*ComputerBase\s*$", "", title, flags=re.I)


def _ssr_body(html_text: str, title: str, description: str, author: str = "") -> str:
    """Body text from the server-rendered <article> blocks, in
    document order: <p> paragraphs plus <h2> subheadings (kept as
    their own lines so test articles keep their structure).

    Filters out the breadcrumb+headline paragraph (it contains
    the headline), photo captions ("Foto:"), byline fragments
    (bare author-name tokens), repeats of the title /
    description, and de-duplicates identical paragraphs. Raises
    ValueError when no usable body paragraphs are found.
    """
    match = _ARTICLE_RE.search(html_text)
    if not match:
        raise ValueError(
            "no article text found on this page (no <article> body) — "
            "the page may be JS-rendered or an error page"
        )
    author_tokens = {
        t.casefold() for t in re.split(r"[^A-Za-zÀ-ÿ-]+", author) if t
    }
    paras: list[str] = []
    seen: set[str] = set()
    for tag, raw in _BLOCK_RE.findall(match.group(1)):
        text = _strip_tags(raw)
        if not text:
            continue
        if tag.lower() == "h2":
            if text in seen:
                continue
            seen.add(text)
            paras.append(text)
            continue
        if text.startswith("Foto:"):
            continue  # photo caption, not article text
        if _HEADER_RE.search(text):
            continue  # header blob: breadcrumb + headline + date + comments
        if title and title in text:
            continue  # breadcrumb+headline paragraph
        if " " not in text and text.casefold() in author_tokens:
            continue  # byline fragment: a bare author-name token
        if description and text == description:
            continue  # teaser paragraph: the description again
        if description and description in text:
            continue  # caption merged with the teaser text
        if text in seen:
            continue  # repeated paragraph (teaser echo)
        seen.add(text)
        paras.append(text)
    body = "\n\n".join(paras).strip()
    if not body:
        raise ValueError(
            "no article text found on this page (the <article> body is "
            "empty after filtering)"
        )
    return body


def parse_article(html_text: str, url: str = "") -> dict:
    """Extract the article from a computerbase.de page.

    Metadata comes from the page itself: <title> (minus the
    " - ComputerBase" suffix), the meta author tag,
    og:description as the teaser; the section comes from the
    link path (/news/<topic>/… or /artikel/<topic>/…). The body
    comes from the server-rendered <article> paragraphs (there
    is no JSON-LD articleBody on ComputerBase pages). A page
    carrying a ComputerBase Plus / members-only marker whose
    body is empty after filtering returns paywalled=true with
    only the teaser as body — never fabricated text. Returns
    {title, description, body, author, published, section,
    word_count, teaser_only, paywalled, kind}. Raises ValueError
    when no usable text is found.
    """
    title = _page_title(html_text)
    # NOTE: the <h1> is NOT used — on test articles it is a styled
    # variant headline ("Bose Open Earbuds im Test: Ultra und Sport
    # klingen der Konkurrenz davon") while <title> carries the plain
    # headline ("Bose Ultra Open Earbuds und Sport Open Earbuds im
    # Test").
    description = ""
    og = _OG_DESC_RE.search(html_text)
    if og:
        description = html.unescape(og.group(1)).strip()
    author = ""
    meta_author = _META_AUTHOR_RE.search(html_text)
    if meta_author:
        author = html.unescape(meta_author.group(1)).strip()

    section = topic_from_link(url) if url else ""
    paywalled = any(marker in html_text for marker in _PLUS_MARKERS)

    try:
        body = _ssr_body(html_text, title, description, author)
    except ValueError:
        if paywalled and description:
            return {
                "title": title,
                "description": description,
                "body": description,
                "author": author,
                "published": None,
                "section": section,
                "word_count": len(description.split()),
                "teaser_only": True,
                "paywalled": True,
                "kind": "article",
            }
        raise

    teaser_only = bool(body) and body == description
    return {
        "title": title,
        "description": description,
        "body": body,
        "author": author,
        "published": None,
        "section": section,
        "word_count": len(body.split()),
        "teaser_only": teaser_only,
        "paywalled": False,
        "kind": "article",
    }


def search_items(items: list, query: str) -> list:
    """Case-insensitive substring match over title + description + author."""
    q = (query or "").strip().casefold()
    if not q:
        raise ValueError("query must not be empty")
    return [
        it for it in items
        if q in (it.get("title") or "").casefold()
        or q in (it.get("description") or "").casefold()
        or q in (it.get("author") or "").casefold()
    ]


def items_by_topic(items: list, topic: str) -> list:
    """Newest items whose topic (feed <category> term) matches
    exactly, case-insensitively."""
    q = (topic or "").strip().casefold()
    if not q:
        raise ValueError("topic must not be empty")
    return [
        it for it in items
        if (it.get("topic") or "").casefold() == q
        or q in [t.casefold() for t in it.get("topics") or []]
    ]


def items_by_author(items: list, author: str) -> list:
    """Case-insensitive substring match over the feed author name."""
    q = (author or "").strip().casefold()
    if not q:
        raise ValueError("author must not be empty")
    return [
        it for it in items
        if q in (it.get("author") or "").casefold()
    ]


def topics_with_counts(items: list) -> list:
    """Distinct topics in the feed, with their story counts, most
    stories first."""
    counts: dict[str, int] = {}
    for it in items:
        name = (it.get("topic") or "").strip()
        if name:
            counts[name] = counts.get(name, 0) + 1
    return [
        {"topic": name, "count": n}
        for name, n in sorted(
            counts.items(), key=lambda kv: (-kv[1], kv[0])
        )
    ]


def authors_with_counts(items: list) -> list:
    """Distinct authors in the feed, with their story counts, most
    stories first (items without an author are skipped)."""
    counts: dict[str, int] = {}
    for it in items:
        name = (it.get("author") or "").strip()
        if name:
            counts[name] = counts.get(name, 0) + 1
    return [
        {"author": name, "count": n}
        for name, n in sorted(
            counts.items(), key=lambda kv: (-kv[1], kv[0])
        )
    ]


def dedupe_sort(items: list) -> list:
    """De-duplicate by canonical link, newest first (empty publish
    time sorts last)."""
    seen: dict[str, dict] = {}
    order: list[dict] = []
    for it in items:
        if it["link"] not in seen:
            seen[it["link"]] = it
            order.append(it)
    order.sort(key=lambda it: it.get("published") or "", reverse=True)
    return order

# computerbase-mcp 💻

mcp-name: io.github.mohammad-abbasi-sh/computerbase-mcp

Unofficial **read-only** MCP server for **[ComputerBase](https://www.computerbase.de)** — one of Germany's biggest tech sites — via its official Atom feeds (the news feed /rss/news.xml, 50 items, and the downloads feed /rss/downloads.xml, 50 items) and article pages, whose full text is read from the server-rendered `<article>` paragraphs (ComputerBase pages carry no JSON-LD `articleBody`). Latest tech news, keyword search, stories by topic and by author, the topics and authors in today's feed, the latest software downloads, and full article text. No key, no login.

> Built by Mohammad Abbasi as part of the "Germany MCP factory". Not affiliated with ComputerBase.

## For AI agents

Add to your MCP client config (stdio):

```json
{
  "mcpServers": {
    "computerbase": {
      "command": "uvx",
      "args": ["computerbase-mcp==0.1.0"]
    }
  }
}
```

Or run locally: `python -m computerbase_mcp.server` (needs `mcp<2`, `httpx`).

## Tools

| Tool | Description |
|------|-------------|
| `computerbase_latest` | Latest ComputerBase tech news (the official main Atom feed, ~50 items), newest first — `limit` 1..50. Every item carries a title, a per-article link, a teaser, author (when the feed carries one), topic (the feed's `<category>` tag), section, an image URL and publish time |
| `computerbase_search_news` | Search ComputerBase news by keyword (title + teaser + author) across the official main Atom feed — `query` (e.g. "Grafikkarten" or "ChatGPT"), `limit` 1..50 |
| `computerbase_by_topic` | Newest ComputerBase stories on one topic — `topic`: Wirtschaft, Gaming, Apps, Internet, Prozessoren, Grafikkarten, Storage, Smartphones, Smart Home, Betriebssysteme, Kühlung, Wearables, Arbeitsspeicher (matched exactly, case-insensitively); `limit` 1..50 |
| `computerbase_topics` | The topics in today's ComputerBase main feed, with how many stories each carries — most stories first |
| `computerbase_by_author` | Newest ComputerBase stories by one author (the feed's author/name, e.g. "Frank Hüber" — matched case-insensitively as a substring, so a surname is enough) — `limit` 1..50 |
| `computerbase_authors` | The authors in today's ComputerBase main feed, with how many stories each wrote — most stories first |
| `computerbase_downloads` | Latest software downloads from ComputerBase (the official downloads Atom feed, ~50 items), newest first — `limit` 1..50. Every item carries the software name and version in the title (e.g. "Wine 11.23 Beta (Linux)"), a description and the download page link |
| `computerbase_get_article` | Full text of one ComputerBase article page (the server-rendered `<article>` paragraphs — ComputerBase pages carry no JSON-LD `articleBody`) — `url`: a computerbase.de article URL (/news/<topic>/….<id>/ or /artikel/<topic>/….<id>/). Returns title, author, the topic/section from the link path, body text and word count. A ComputerBase Plus page returns `paywalled: true` with only the teaser as body — the full text needs a subscription. Feed URLs, download pages, the home page and off-site links are refused |
| `computerbase_health` | Reachability probe (ok / blocked / error) — one polite request |

Example output (`computerbase_latest`, `limit` 1):

```json
{"feed_title": "ComputerBase", "total_results": 50, "count": 1,
 "items": [
  {"title": "Android-Integration für ChatGPT: Steuerung von Anrufen, SMS und Medien",
   "link": "https://www.computerbase.de/news/smartphones/android-integration-fuer-chatgpt-steuerung-von-anrufen-sms-und-medien.100573/",
   "description": "OpenAI arbeitet offenbar an einer tieferen Android-Integration für ChatGPT. Hinweise im Code der App-Version 1.2026.328 deuten darauf hin, dass der Assistent Anrufe tätigen, SMS lesen und versenden sowie die Medienwiedergabe steuern könnte.",
   "published": "2026-11-28T10:00:00+00:00", "author": "Frank Hüber",
   "topic": "Smartphones", "topics": ["Smartphones"], "section": "smartphones",
   "image_url": "https://pics.computerbase.de/1/2/6/2/2/6-48b4b96b55e6e786/article-640x360.1d606398.jpg"},
  ...]}
```

Notes:
- The server reads the official **news Atom feed** — `https://www.computerbase.de/rss/news.xml` (50 items, verified live 2026-11-28) — plus the official **downloads Atom feed** — `https://www.computerbase.de/rss/downloads.xml` (50 items). Feed titles: "ComputerBase" and "ComputerBase Downloads".
- **No per-topic news feeds:** /rss/news/prozessoren.xml, /rss/prozessoren.xml, /rss/news/grafikkarten.xml and /rss/tests.xml all 404 — topics come from the `<category term>` on each feed entry (Wirtschaft 15, Gaming 9, Apps 4, Internet 4, Prozessoren 3, Grafikkarten 3, Storage 3, Smartphones 2, Smart Home 2, Betriebssysteme 2, Kühlung 1, Wearables 1, Arbeitsspeicher 1 — sampled 2026-11-28), so `computerbase_by_topic` filters the main feed in memory.
- The news feed carries an author (`author/name`) and a `media` image in the summary on (nearly) every item; the downloads feed carries no author and no categories, and links to download pages (`/downloads/<area>/<tool>/`), not to files. Feed `published` dates are ISO 8601 with a +01:00 offset.
- **Article text, honestly:** ComputerBase pages carry NO JSON-LD at all (0 blocks on a news article and on a test article, verified live 2026-11-28) — the body comes from the server-rendered `<article>` paragraphs. The first paragraph is a header blob (breadcrumb + headline + "28.11.2026 11:00 Uhr <author> 3 Kommentare" + the teaser) and is dropped by the date+comments filter; photo captions ("Foto:") and byline fragments are filtered too. A news article sampled ~2,500 characters / 374 words; a test article 45 paragraphs plus `<h2>` subheadings, which are kept as section lines. Spec tables in test articles are not paragraphs and are not returned.
- **Title, honestly:** the `<title>` tag carries the plain headline; the `<h1>` on test articles is a styled variant headline ("Bose Open Earbuds im Test: Ultra und Sport klingen der Konkurrenz davon" vs. the plain "Bose Ultra Open Earbuds und Sport Open Earbuds im Test") — the title tag is used.
- **Paywall, honestly (defensive, unverified):** no "ComputerBase Plus" marker appeared on either sampled article (both free) and the feed carries no premium flag, so no paywalled article could be sampled. If a page carries a Plus / members-only marker AND its `<article>` body is empty after filtering, `computerbase_get_article` returns `paywalled: true` with only the teaser as body — never fabricated text. The branch is implemented and unit-tested with a synthetic fixture.
- Data: ComputerBase public Atom feeds and article pages — no key, no login, read-only.

## Development

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — offline, parses the two real captured feeds (news + downloads) plus two real article pages (a news article and a test article); the paywall branch uses a small synthetic page
- `tests/test_live.py` — cautious live requests against computerbase.de

Tests: 32/32 green (24 offline + 8 live, 2026-11-28).

## License

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — free for personal and non-commercial use; commercial use needs a separate license (see LICENSE).

---

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)

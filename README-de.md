# computerbase-mcp 💻

mcp-name: io.github.mohammad-abbasi-sh/computerbase-mcp

Inoffizieller **schreibgeschützter** MCP-Server für **[ComputerBase](https://www.computerbase.de)** — eine der größten deutschen Tech-Seiten — über die offiziellen Atom-Feeds (den Nachrichtenfeed /rss/news.xml, 50 Einträge, und den Downloadfeed /rss/downloads.xml, 50 Einträge) und Artikelseiten, deren Volltext aus den serverseitig gerenderten `<article>`-Absätzen gelesen wird (ComputerBase-Seiten enthalten kein JSON-LD-`articleBody`). Neueste Tech-Meldungen, Stichwortsuche, Artikel nach Thema und nach Autor:in, die Themen und Autor:innen des heutigen Feeds, die neuesten Software-Downloads und Volltexte. Kein Schlüssel, kein Login.

> Gebaut von Mohammad Abbasi als Teil der „Germany MCP factory". Nicht mit ComputerBase verbunden.

## Für KI-Agenten

In die MCP-Client-Konfiguration eintragen (stdio):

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

Oder lokal starten: `python -m computerbase_mcp.server` (benötigt `mcp<2`, `httpx`).

## Tools

| Tool | Beschreibung |
|------|-------------|
| `computerbase_latest` | Neueste ComputerBase-Tech-Meldungen (der offizielle Haupt-Atom-Feed, ~50 Einträge), neueste zuerst — `limit` 1..50. Jeder Eintrag enthält Titel, Artikellink, Teaser, Autor:in (wenn der Feed eine:n nennt), Thema (das `<category>`-Tag des Feeds), Ressort, Bild-URL und Veröffentlichungszeit |
| `computerbase_search_news` | Stichwortsuche in den ComputerBase-Meldungen (Titel + Teaser + Autor:in) im offiziellen Haupt-Atom-Feed — `query` (z. B. „Grafikkarten" oder „ChatGPT"), `limit` 1..50 |
| `computerbase_by_topic` | Neueste ComputerBase-Artikel zu einem Thema — `topic`: Wirtschaft, Gaming, Apps, Internet, Prozessoren, Grafikkarten, Storage, Smartphones, Smart Home, Betriebssysteme, Kühlung, Wearables, Arbeitsspeicher (exakte Übereinstimmung, Groß-/Kleinschreibung egal); `limit` 1..50 |
| `computerbase_topics` | Die Themen des heutigen ComputerBase-Hauptfeeds mit der Zahl der Artikel je Thema — die meisten Artikel zuerst |
| `computerbase_by_author` | Neueste ComputerBase-Artikel einer Autorin / eines Autors (der `author/name` des Feeds, z. B. „Frank Hüber" — Teilstring, Groß-/Kleinschreibung egal, ein Nachname reicht) — `limit` 1..50 |
| `computerbase_authors` | Die Autor:innen des heutigen ComputerBase-Hauptfeeds mit der Zahl ihrer Artikel — die meisten Artikel zuerst |
| `computerbase_downloads` | Neueste Software-Downloads von ComputerBase (der offizielle Download-Atom-Feed, ~50 Einträge), neueste zuerst — `limit` 1..50. Jeder Eintrag enthält Softwarename und Version im Titel (z. B. „Wine 11.23 Beta (Linux)"), eine Beschreibung und den Link zur Downloadseite |
| `computerbase_get_article` | Volltext einer ComputerBase-Artikelseite (die serverseitig gerenderten `<article>`-Absätze — ComputerBase-Seiten enthalten kein JSON-LD-`articleBody`) — `url`: eine computerbase.de-Artikel-URL (/news/<thema>/….<id>/ oder /artikel/<thema>/….<id>/). Liefert Titel, Autor:in, Thema/Ressort aus dem Linkpfad, Text und Wortzahl. Eine ComputerBase-Plus-Seite liefert `paywalled: true` mit nur dem Teaser als Text — der Volltext braucht ein Abonnement. Feed-URLs, Downloadseiten, die Startseite und externe Links werden abgelehnt |
| `computerbase_health` | Erreichbarkeitsprüfung (ok / blocked / error) — eine höfliche Anfrage |

Beispielausgabe (`computerbase_latest`, `limit` 1):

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

Hinweise:
- Der Server liest den offiziellen **Nachrichten-Atom-Feed** — `https://www.computerbase.de/rss/news.xml` (50 Einträge, live verifiziert am 2026-11-28) — sowie den offiziellen **Download-Atom-Feed** — `https://www.computerbase.de/rss/downloads.xml` (50 Einträge). Feed-Titel: „ComputerBase" und „ComputerBase Downloads".
- **Keine Themen-Feeds:** /rss/news/prozessoren.xml, /rss/prozessoren.xml, /rss/news/grafikkarten.xml und /rss/tests.xml liefern alle 404 — die Themen stammen aus dem `<category term>` jedes Feed-Eintrags (Wirtschaft 15, Gaming 9, Apps 4, Internet 4, Prozessoren 3, Grafikkarten 3, Storage 3, Smartphones 2, Smart Home 2, Betriebssysteme 2, Kühlung 1, Wearables 1, Arbeitsspeicher 1 — Stichprobe vom 2026-11-28), daher filtert `computerbase_by_topic` den Hauptfeed im Speicher.
- Der Nachrichtenfeed nennt (fast) bei jedem Eintrag eine:n Autor:in (`author/name`) und ein Vorschaubild in der Zusammenfassung; der Downloadfeed nennt keine Autor:innen und keine Kategorien und verlinkt auf Downloadseiten (`/downloads/<bereich>/<programm>/`), nicht auf Dateien. Die `published`-Daten des Feeds sind ISO 8601 mit +01:00-Versatz.
- **Artikeltext, ehrlich:** ComputerBase-Seiten enthalten überhaupt kein JSON-LD (0 Blöcke bei einem Nachrichtenartikel und bei einem Testartikel, live verifiziert am 2026-11-28) — der Text stammt aus den serverseitig gerenderten `<article>`-Absätzen. Der erste Absatz ist ein Kopfblock (Breadcrumb + Überschrift + „28.11.2026 11:00 Uhr <Autor:in> 3 Kommentare" + Teaser) und wird durch den Datum+Kommentar-Filter entfernt; auch Bildunterschriften („Foto:") und Byline-Fragmente werden gefiltert. Ein Nachrichtenartikel hatte ~2.500 Zeichen / 374 Wörter; ein Testartikel 45 Absätze plus `<h2>`-Zwischenüberschriften, die als Abschnittszeilen erhalten bleiben. Spec-Tabellen in Testartikeln sind keine Absätze und werden nicht zurückgegeben.
- **Titel, ehrlich:** Das `<title>`-Tag trägt die einfache Überschrift; das `<h1>` ist bei Testartikeln eine gestaltete Variantenüberschrift („Bose Open Earbuds im Test: Ultra und Sport klingen der Konkurrenz davon" gegenüber der einfachen „Bose Ultra Open Earbuds und Sport Open Earbuds im Test") — verwendet wird das Title-Tag.
- **Paywall, ehrlich (defensiv, nicht verifiziert):** Auf keinem der beiden untersuchten Artikel erschien ein „ComputerBase Plus"-Hinweis (beide frei), und der Feed trägt kein Premium-Kennzeichen — ein Bezahlartikel konnte daher nicht untersucht werden. Trägt eine Seite eine Plus-/Mitglieder-Markierung UND ist ihr `<article>`-Text nach der Filterung leer, liefert `computerbase_get_article` `paywalled: true` mit nur dem Teaser als Text — niemals erfundenen Text. Der Zweig ist implementiert und mit einer synthetischen Testseite abgedeckt.
- Daten: öffentliche Atom-Feeds und Artikelseiten von ComputerBase — kein Schlüssel, kein Login, nur lesend.

## Entwicklung

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — offline, parst die zwei echten aufgezeichneten Feeds (Nachrichten + Downloads) sowie zwei echte Artikelseiten (einen Nachrichtenartikel und einen Testartikel); der Paywall-Zweig nutzt eine kleine synthetische Seite
- `tests/test_live.py` — vorsichtige Live-Anfragen an computerbase.de

Tests: 32/32 grün (24 offline + 8 live, 2026-11-28).

## Lizenz

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — kostenlos für persönliche und nicht-kommerzielle Nutzung; kommerzielle Nutzung braucht eine separate Lizenz (siehe LICENSE).

---

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)

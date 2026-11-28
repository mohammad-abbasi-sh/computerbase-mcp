"""Offline tests — parse the recorded ComputerBase fixtures only,
no network.

Run:  pytest tests/test_domain.py -v
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from computerbase_mcp import domain as dom

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"


def _read(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


class TestParseAtom(unittest.TestCase):
    def setUp(self):
        self.feed = dom.parse_atom(_read("news.xml"))
        self.items = self.feed["items"]

    def test_feed_shape(self):
        self.assertEqual(self.feed["count"], 50)
        self.assertEqual(len(self.items), 50)
        self.assertTrue(self.feed["feed_title"])

    def test_first_item_fields(self):
        first = self.items[0]
        self.assertTrue(first["title"])
        self.assertTrue(first["link"].startswith("https://www.computerbase.de/news/"))
        self.assertTrue(first["description"])
        self.assertTrue(first["published"].endswith("+00:00"))
        self.assertTrue(first["author"])
        self.assertTrue(first["topic"])
        self.assertTrue(first["section"])
        self.assertTrue((first["image_url"] or "").startswith("https://pics.computerbase.de/"))

    def test_categories_present(self):
        topics = {i["topic"] for i in self.items}
        self.assertIn("Wirtschaft", topics)
        self.assertIn("Gaming", topics)
        self.assertIn("Smartphones", topics)

    def test_authors_present(self):
        authors = {i["author"] for i in self.items if i["author"]}
        self.assertIn("Frank Hüber", authors)
        self.assertGreaterEqual(len(authors), 5)

    def test_no_offsite_links(self):
        self.assertTrue(all(
            i["link"].startswith("https://www.computerbase.de/")
            for i in self.items
        ))

    def test_dedupe_sort_newest_first(self):
        merged = dom.dedupe_sort(self.items * 2)
        self.assertEqual(len(merged), 50)
        pubs = [i["published"] for i in merged]
        self.assertEqual(pubs, sorted(pubs, reverse=True))

    def test_invalid_xml(self):
        with self.assertRaises(ValueError):
            dom.parse_atom("<not xml")
        with self.assertRaises(ValueError):
            dom.parse_atom("<html><body>not a feed</body></html>")


class TestDownloadsFeed(unittest.TestCase):
    def setUp(self):
        self.feed = dom.parse_atom(_read("downloads.xml"))
        self.items = self.feed["items"]

    def test_downloads_shape(self):
        self.assertEqual(self.feed["count"], 50)
        first = self.items[0]
        self.assertTrue(first["title"])
        self.assertTrue(first["link"].startswith("https://www.computerbase.de/downloads/"))
        self.assertTrue(first["description"])
        self.assertTrue(first["published"])
        # The downloads feed carries no author and no categories.
        self.assertEqual(first["author"], "")
        self.assertEqual(first["topic"], "")
        self.assertEqual(first["section"], "downloads")

    def test_download_titles_carry_versions(self):
        self.assertTrue(any("Wine" in i["title"] for i in self.items))


class TestSearchAndFilters(unittest.TestCase):
    def setUp(self):
        self.items = dom.dedupe_sort(
            dom.parse_atom(_read("news.xml"))["items"]
        )

    def test_search_title(self):
        found = dom.search_items(self.items, "ChatGPT")
        self.assertGreaterEqual(len(found), 1)
        self.assertTrue(all(
            "chatgpt" in (i["title"] + i["description"]).casefold()
            for i in found
        ))

    def test_search_author(self):
        found = dom.search_items(self.items, "Hüber")
        self.assertGreaterEqual(len(found), 1)

    def test_search_empty_query(self):
        with self.assertRaises(ValueError):
            dom.search_items(self.items, "   ")

    def test_search_no_hits(self):
        self.assertEqual(dom.search_items(self.items, "zzqqxx-no-such-word"), [])

    def test_by_topic(self):
        gaming = dom.items_by_topic(self.items, "Gaming")
        self.assertGreaterEqual(len(gaming), 1)
        self.assertTrue(all(i["topic"] == "Gaming" for i in gaming))
        # Case-insensitive.
        self.assertEqual(
            len(dom.items_by_topic(self.items, "gaming")), len(gaming)
        )

    def test_by_topic_empty(self):
        with self.assertRaises(ValueError):
            dom.items_by_topic(self.items, " ")

    def test_topics_with_counts(self):
        topics = dom.topics_with_counts(self.items)
        self.assertGreaterEqual(len(topics), 10)
        self.assertEqual(topics[0]["topic"], "Wirtschaft")
        self.assertEqual(topics[0]["count"], 15)
        counts = [t["count"] for t in topics]
        self.assertEqual(counts, sorted(counts, reverse=True))
        self.assertEqual(sum(counts), 50)

    def test_by_author(self):
        found = dom.items_by_author(self.items, "hüber")
        self.assertGreaterEqual(len(found), 1)
        self.assertTrue(all("hüber" in i["author"].casefold() for i in found))

    def test_authors_with_counts(self):
        authors = dom.authors_with_counts(self.items)
        self.assertGreaterEqual(len(authors), 5)
        counts = [a["count"] for a in authors]
        self.assertEqual(counts, sorted(counts, reverse=True))
        self.assertEqual(authors[0]["author"], "Frank Hüber")
        self.assertEqual(authors[0]["count"], 9)

    def test_validate_limit(self):
        self.assertEqual(dom.validate_limit(1), 1)
        self.assertEqual(dom.validate_limit(50), 50)
        with self.assertRaises(ValueError):
            dom.validate_limit(0)
        with self.assertRaises(ValueError):
            dom.validate_limit(51)


class TestParseArticle(unittest.TestCase):
    def test_news_article(self):
        art = dom.parse_article(
            _read("article-news.html"),
            "https://www.computerbase.de/news/smartphones/"
            "android-integration-fuer-chatgpt-steuerung-von-anrufen-sms-und-medien.100573/",
        )
        self.assertEqual(
            art["title"],
            "Android-Integration für ChatGPT: Steuerung von Anrufen, SMS und Medien",
        )
        self.assertEqual(art["author"], "Frank Hüber")
        self.assertEqual(art["section"], "smartphones")
        self.assertFalse(art["paywalled"])
        self.assertFalse(art["teaser_only"])
        self.assertGreater(art["word_count"], 200)
        # The breadcrumb+headline paragraph must NOT leak into the body.
        self.assertNotIn("Android-Integration für ChatGPT: Steuerung", art["body"])
        self.assertIn("Android-Standardassistent", art["body"])

    def test_test_article(self):
        art = dom.parse_article(
            _read("article-test.html"),
            "https://www.computerbase.de/artikel/audio-video-foto/"
            "bose-ultra-open-earbuds-sport-open-earbuds-test.100236/",
        )
        self.assertEqual(
            art["title"],
            "Bose Ultra Open Earbuds und Sport Open Earbuds im Test",
        )
        self.assertEqual(art["section"], "audio-video-foto")
        self.assertFalse(art["paywalled"])
        self.assertGreater(art["word_count"], 500)
        # <h2> subheadings are kept as section lines.
        self.assertIn("Bluetooth 5.4, AAC, Fast Pair", art["body"])
        self.assertNotIn("Tests & Berichte", art["body"])

    def test_paywalled_article(self):
        # Synthetic fixture: a ComputerBase Plus page whose <article>
        # holds only the breadcrumb+headline paragraph — the
        # defensive paywall branch (no real Plus article could be
        # sampled; both live articles were free).
        art = dom.parse_article(_read("article-paywalled.html"))
        self.assertTrue(art["paywalled"])
        self.assertTrue(art["teaser_only"])
        self.assertEqual(art["body"], art["description"])
        self.assertIn("Nur für Mitglieder", art["body"])

    def test_no_article_body(self):
        with self.assertRaises(ValueError):
            dom.parse_article("<html><body><p>no article here</p></body></html>")

    def test_topic_from_link(self):
        self.assertEqual(
            dom.topic_from_link("https://www.computerbase.de/news/gaming/x.1/"),
            "gaming",
        )
        self.assertEqual(
            dom.topic_from_link("https://www.computerbase.de/artikel/apps/y.2/"),
            "apps",
        )
        self.assertEqual(
            dom.topic_from_link("https://www.computerbase.de/downloads/systemtools/wine/"),
            "downloads",
        )


if __name__ == "__main__":
    unittest.main()

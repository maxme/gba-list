import tempfile
import unittest
from pathlib import Path

from gbalist import japanese, site


class FakeApi:
    """Answers like Wikipedia and Wikidata for two games, without the network."""

    def __init__(self):
        self.calls = []

    def __call__(self, url, params, **_):
        self.calls.append((url, params))
        if url == japanese.WIKIPEDIA:
            return {"query": {
                "normalized": [{"from": "Advance_Wars", "to": "Advance Wars"}],
                "pages": {"1": {"title": "Advance Wars", "pageprops": {"wikibase_item": "Q1", "wikibase-shortdesc": "2001 video game"}},
                          "2": {"title": "Golden Sun", "pageprops": {"wikibase_item": "Q2", "wikibase-shortdesc": "2001 video game"}},
                          "3": {"title": "Latin only", "pageprops": {"wikibase_item": "Q3"}},
                          "4": {"title": "Gold Sun", "pageprops": {"wikibase_item": "Q4", "wikibase-shortdesc": "Japanese video game developer"}}}}}
        return {"entities": {
            "Q1": {"labels": {"ja": {"value": "ゲームボーイウォーズアドバンス"}}},
            "Q2": {"labels": {"ja": {"value": "黄金の太陽"}}},
            "Q3": {"labels": {"ja": {"value": "Latin only"}}},
            "Q4": {"labels": {"ja": {"value": "developer"}}},
        }}


GAMES = [
    {"id": "advance-wars", "name": "Advance Wars", "wikipedia_url": "https://en.wikipedia.org/wiki/Advance_Wars"},
    {"id": "golden-sun", "name": "Golden Sun", "wikipedia_url": "https://en.wikipedia.org/wiki/Golden_Sun"},
    {"id": "redirected", "name": "Redirected", "wikipedia_url": "https://en.wikipedia.org/wiki/Redirected"},
    {"id": "company", "name": "Company", "wikipedia_url": "https://en.wikipedia.org/wiki/Gold_Sun"},
    {"id": "latin", "name": "Latin", "wikipedia_url": "https://en.wikipedia.org/wiki/Latin_only"},
    {"id": "none", "name": "No article", "wikipedia_url": ""},
]


class JapaneseTest(unittest.TestCase):
    def test_article_title(self):
        self.assertEqual(japanese.article_title("https://en.wikipedia.org/wiki/Golden_Sun_(video_game)"),
                         "Golden Sun (video game)")
        self.assertEqual(japanese.article_title("https://fr.wikipedia.org/wiki/Golden_Sun"), "")
        self.assertEqual(japanese.article_title(""), "")

    def test_find_keeps_only_kana_or_kanji(self):
        rows = japanese.find(GAMES, FakeApi())
        self.assertEqual([(row["id"], row["japanese_title"]) for row in rows],
                         [("advance-wars", "ゲームボーイウォーズアドバンス"), ("golden-sun", "黄金の太陽")])

    def test_redirects_and_companies_give_no_title(self):
        ids = [row["id"] for row in japanese.find(GAMES, FakeApi())]
        self.assertNotIn("redirected", ids)
        self.assertNotIn("company", ids)

    def test_manual_titles_win_and_empty_removes(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        fetched = Path(folder.name) / "fetched.csv"
        manual = Path(folder.name) / "manual.csv"
        japanese.save([{"id": "a", "japanese_title": "ア", "wikidata": "Q1"}, {"id": "b", "japanese_title": "イ", "wikidata": "Q2"}], fetched)
        manual.write_text("id,japanese_title,note\na,ぐ,corrigé\nb,,retiré\n", encoding="utf-8")
        self.assertEqual(japanese.load(fetched, manual), {"a": "ぐ"})

    def test_save_and_load(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "titles.csv"
        japanese.save(japanese.find(GAMES, FakeApi()), path)
        self.assertEqual(japanese.load(path)["golden-sun"], "黄金の太陽")
        self.assertEqual(japanese.load(Path(folder.name) / "missing.csv", Path(folder.name) / "none.csv"), {})

    def test_disambiguation_is_removed(self):
        self.assertEqual(japanese.clean("テニスの王子様 (ゲーム)"), "テニスの王子様")
        self.assertEqual(japanese.clean("黄金の太陽"), "黄金の太陽")

    def test_site_gets_the_title_in_its_extra_column(self):
        content = site.extras([{"id": "golden-sun", "cover_url": ""}], {"golden-sun": "黄金の太陽"})
        self.assertEqual(content["golden-sun"][6], "黄金の太陽")
        self.assertEqual(site.extras([{"id": "x"}])["x"][6], "")


if __name__ == "__main__":
    unittest.main()

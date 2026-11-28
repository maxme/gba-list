"""The translations of game summaries (data/translations/summaries.json).

Each summary is translated from the French summary in data/games.json, which is
itself a paraphrase of the game's Wikipedia article. A translation must not add
facts: it only says the French summary in another language.
"""
import json
import unittest

from gbalist import data

TRANSLATIONS = data.ROOT / "data" / "translations" / "summaries.json"
LANGUAGES = {"en", "ja", "zh"}


class SummaryTranslationsTest(unittest.TestCase):
    def setUp(self):
        self.games = {g["id"]: g for g in data.load_raw()}
        self.translations = json.loads(TRANSLATIONS.read_text(encoding="utf-8"))

    def test_every_game_exists_and_has_a_french_summary(self):
        for game_id in self.translations:
            with self.subTest(game=game_id):
                self.assertIn(game_id, self.games)
                self.assertTrue(self.games[game_id].get("summary"))

    def test_only_known_languages_and_no_empty_text(self):
        for game_id, texts in self.translations.items():
            with self.subTest(game=game_id):
                self.assertLessEqual(set(texts), LANGUAGES)
                for language, text in texts.items():
                    self.assertTrue(text.strip(), language)

    def test_a_translation_is_not_the_french_summary(self):
        for game_id, texts in self.translations.items():
            french = self.games[game_id]["summary"]
            for language, text in texts.items():
                with self.subTest(game=game_id, language=language):
                    self.assertNotEqual(text.strip(), french.strip())


if __name__ == "__main__":
    unittest.main()


class SiteTranslationsTest(unittest.TestCase):
    """The site gets the translations of the games that have some, and nothing else changes."""

    def test_translations_travel_with_the_extras_of_their_game(self):
        from gbalist import site

        games = [{"id": "a", "name": "Alpha"}, {"id": "b", "name": "Beta"}]
        extras = site.extras(games, summaries={"a": {"en": "Text"}})
        self.assertEqual(extras["a"][10], {"en": "Text"})
        self.assertEqual(len(extras["b"]), 10)

"""data/manual/reception.csv : chaque accueil critique a un article source et une note cohérente."""
import csv
import json
import os
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")


class ReceptionTest(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ROOT, "data", "games.json"), encoding="utf-8") as f:
            self.games = {g["id"]: g for g in json.load(f)}
        with open(os.path.join(ROOT, "data", "manual", "reception.csv"), encoding="utf-8", newline="") as f:
            self.rows = list(csv.DictReader(f))

    def test_every_row_names_a_known_game(self):
        for row in self.rows:
            self.assertIn(row["id"], self.games, row["id"])

    def test_every_row_has_a_wikipedia_source(self):
        for row in self.rows:
            self.assertTrue(row["source_url"].startswith("https://en.wikipedia.org/wiki/"), row["id"])
            self.assertTrue(row["reception_fr"].strip(), row["id"])

    def test_metacritic_matches_games_json(self):
        for row in self.rows:
            self.assertEqual(int(row["metacritic"]), self.games[row["id"]]["metacritic"], row["id"])


if __name__ == "__main__":
    unittest.main()

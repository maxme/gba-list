import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import openpyxl

from gbalist import config, data, workbook


class ManualFilesTest(unittest.TestCase):
    def test_corrections(self):
        games = [{"id": "a", "name": "A"}]
        data.apply_corrections(games, [{"id": "a", "field": "french_title", "value": "Un"},
                                       {"id": "a", "field": "gamekult", "value": "7,5"},
                                       {"id": "a", "field": "scores.IGN", "value": "8/10"}])
        self.assertEqual(games[0], {"id": "a", "name": "A", "french_title": "Un", "gamekult": 7.5,
                                    "scores": {"IGN": "8/10"}})
        for bad in ({"id": "z", "field": "name", "value": "x"}, {"id": "a", "field": "nom", "value": "x"},
                    {"id": "a", "field": "metacritic", "value": "huit"}):
            with self.assertRaises(data.DataError):
                data.apply_corrections(games, [bad])

    def test_wrong_match_is_removed(self):
        games = [{"id": "a", "name": "A", "gbamk2_title": "T", "gbamk2_score": 50, "gbamk2_votes": 9}]
        data.apply_review(games, [{"id": "a", "kind": "gbamk2", "matched": "T", "verdict": "wrong"}])
        self.assertEqual(games[0], {"id": "a", "name": "A"})

    def test_verdict_on_a_changed_match_is_ignored(self):
        games = [{"id": "a", "name": "A", "gbamk2_title": "New"}]
        stale = data.apply_review(games, [{"id": "a", "kind": "gbamk2", "matched": "Old", "verdict": "wrong"}])
        self.assertEqual(len(stale), 1)
        self.assertEqual(games[0]["gbamk2_title"], "New")

    def test_real_files_apply_cleanly(self):
        games, warnings = data.load_games()
        self.assertEqual(warnings, [])
        self.assertEqual(len(games), 1540)


class JapaneseCoverTest(unittest.TestCase):
    def games(self):
        games = [{"id": "a", "name": "A", "cover_url": "west-a"}, {"id": "b", "name": "B"},
                 {"id": "c", "name": "C", "cover_url": "west-c"}]
        messages = data.apply_japanese_covers(games, [{"id": "a", "file": "A (Japan)"}, {"id": "b", "file": "B _ C"},
                                                      {"id": "z", "file": "Z"}])
        self.assertEqual(len(messages), 1)
        return games

    def test_japanese_cover_by_default(self):
        games = self.games()
        data.choose_covers(games)
        self.assertEqual(games[0]["cover_url"], data.IMAGES + "Named_Boxarts/A%20%28Japan%29.png")
        self.assertEqual(games[0]["cover_west_url"], "west-a")
        self.assertEqual(games[1]["cover_url"], data.IMAGES + "Named_Boxarts/B%20_%20C.png")
        self.assertNotIn("cover_west_url", games[1])
        self.assertEqual(games[2], {"id": "c", "name": "C", "cover_url": "west-c"})

    def test_setting_and_cover_chosen_by_hand(self):
        games = self.games()
        with mock.patch.object(config, "JAPANESE_COVERS", False):
            data.choose_covers(games)
        self.assertEqual(games[0]["cover_url"], "west-a")
        games = self.games()
        data.choose_covers(games, {"a"})
        self.assertEqual(games[0], {"id": "a", "name": "A", "cover_url": "west-a"})

    def test_real_list(self):
        rows = data.read_csv(data.COVERS_JP)
        self.assertEqual(len({row["id"] for row in rows}), len(rows))
        shown = {g["id"]: g.get("cover_url", "") for g in data.load_games()[0]}
        for row in rows:
            self.assertIn("%28Japan%29", shown[row["id"]], row["id"])


class WorkbookTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.games = data.load_games()[0]
        cls.book = openpyxl.load_workbook(workbook.build(cls.games, {}, Path(folder.name) / "t.xlsx"))

    def test_sheets(self):
        self.assertEqual(self.book.sheetnames, ["Essentiel", "Détails", "Top 250", "À propos"])

    def test_formulas_only_use_their_own_row(self):
        """This is what keeps sorting correct."""
        for name in ("Essentiel", "Top 250"):
            for row in self.book[name].iter_rows(min_row=2):
                for cell in row:
                    if cell.data_type == "f":
                        text = re.sub(r'"[^"]*"', "", cell.value)
                        used = {int(n) for n in re.findall(r"\b[A-Z]{1,2}(\d+)\b", text)}
                        self.assertLessEqual(used, {cell.row}, cell.value)

    def test_pictures_match_their_game(self):
        sheet = self.book["Essentiel"]
        for row, game in zip(sheet.iter_rows(min_row=2), self.games):
            self.assertEqual(row[2].value, game["name"])
            if game.get("cover_url"):
                self.assertEqual("".join(re.findall(r'"([^"]*)"', row[0].value)), game["cover_url"])
                self.assertTrue(all(len(p) <= 255 for p in re.findall(r'"([^"]*)"', row[0].value)))
            else:
                self.assertEqual(row[0].value, "Not found")


if __name__ == "__main__":
    unittest.main()

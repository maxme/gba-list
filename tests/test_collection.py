import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import openpyxl

from gbalist import collection, data, workbook
from gbalist.__main__ import main

GAMES = [{"id": "alpha", "name": "Alpha"}, {"id": "beta", "name": "Béta"}, {"id": "gamma", "name": "Gamma"}]


def entry(game_id, **values):
    return {"id": game_id, "name": game_id.title(), "owned": "", "finished": "", "wishlist": "", "my_rating": "",
            "value": "", **values}


class ParseTest(unittest.TestCase):
    def test_flags(self):
        for value in ("Oui", " oui ", "x", True, 1, 1.0):
            self.assertEqual(collection.parse_flag(value), "Oui", value)
        for value in ("Non", "non", 0):
            self.assertEqual(collection.parse_flag(value), "Non", value)
        for value in (None, "", False):
            self.assertEqual(collection.parse_flag(value), "", value)
        with self.assertRaises(ValueError):
            collection.parse_flag("peut-être")

    def test_ratings(self):
        self.assertEqual(collection.parse_rating("8,5"), "8.5")
        self.assertEqual(collection.parse_rating("7/10"), "7")
        self.assertEqual(collection.parse_rating(0), "0")
        self.assertEqual(collection.parse_rating(None), "")
        for value in (11, -1, "bien", True):
            with self.assertRaises(ValueError):
                collection.parse_rating(value)


class MoneyTest(unittest.TestCase):
    def test_amounts(self):
        for typed, kept in (("12,50 €", "12.5"), ("1\u202f250 EUR", "1250"), (8, "8"), (0, "0"), ("", ""), (None, ""),
                            (19.999, "20")):
            self.assertEqual(collection.parse_money(typed), kept, typed)
        for value in (-1, "environ 10", "1,234.50", True, "=2+2"):
            with self.assertRaises(ValueError, msg=value):
                collection.parse_money(value)

    def test_a_file_saved_before_the_price_column(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "collection.csv"
            path.write_text("id,name,owned,finished,wishlist,my_rating\nalpha,Alpha,Oui,,,8\n", encoding="utf-8")
            self.assertEqual(collection.load(path)["alpha"]["value"], "")


class MergeTest(unittest.TestCase):
    def test_export_wins_and_absent_games_are_kept(self):
        current = {"alpha": entry("alpha", owned="Oui"), "gamma": entry("gamma", wishlist="Oui")}
        rows = [{"id": "alpha", "owned": "Oui", "finished": "Oui", "wishlist": None, "my_rating": 9},
                {"id": "beta", "owned": None, "finished": None, "wishlist": "Oui", "my_rating": None}]
        result, report = collection.merge(current, rows, GAMES)
        self.assertEqual(result["alpha"]["finished"], "Oui")
        self.assertEqual(result["alpha"]["my_rating"], "9")
        self.assertEqual(result["gamma"], current["gamma"])
        self.assertEqual((report["added"], report["changed"], report["removed"]), (["Béta"], ["Alpha"], []))

    def test_emptied_cells_remove_the_entry(self):
        current = {"alpha": entry("alpha", owned="Oui")}
        rows = [{"id": "alpha", "owned": None, "finished": None, "wishlist": None, "my_rating": None}]
        result, report = collection.merge(current, rows, GAMES)
        self.assertEqual(result, {})
        self.assertTrue(collection.looks_destructive(current, report))

    def test_bad_value_keeps_the_old_one(self):
        current = {"alpha": entry("alpha", my_rating="7")}
        result, report = collection.merge(current, [{"id": "alpha", "my_rating": "super"}], GAMES)
        self.assertEqual(result["alpha"]["my_rating"], "7")
        self.assertEqual(len(report["warnings"]), 1)

    def test_lost_id_is_found_by_name(self):
        result, _ = collection.merge({}, [{"id": "", "name": "beta", "owned": "oui"}], GAMES)
        self.assertEqual(list(result), ["beta"])

    def test_zero_rating_is_kept(self):
        result, _ = collection.merge({}, [{"id": "alpha", "my_rating": 0}], GAMES)
        self.assertEqual(result["alpha"]["my_rating"], "0")

    def test_empty_duplicate_row_does_not_erase(self):
        rows = [{"id": "alpha", "owned": "Oui"}, {"id": "alpha", "owned": None}]
        self.assertEqual(collection.merge({}, rows, GAMES)[0]["alpha"]["owned"], "Oui")


class RoundTripTest(unittest.TestCase):
    """Build the sheet, type in it as the user would, import it, build again."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        patcher = mock.patch.object(data, "COLLECTION", self.folder / "collection.csv")
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_command(self, *arguments):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return main([str(a) for a in arguments])

    def fill(self, source, target, values, sort=False):
        book = openpyxl.load_workbook(source)
        sheet = book["Essentiel"]
        column = {c.value: c.column for c in sheet[1]}
        ids = {sheet.cell(r, column["ID"]).value: r for r in range(2, sheet.max_row + 1)}
        for (game_id, title), value in values.items():
            sheet.cell(ids[game_id], column[title]).value = value
        if sort:  # rows reordered, as after sorting in Google Sheets
            rows = [[c.value for c in r] for r in sheet.iter_rows(min_row=2)]
            rows.reverse()
            for r, cells in enumerate(rows, start=2):
                for c, value in enumerate(cells, start=1):
                    sheet.cell(r, c).value = value
        book.save(target)

    def test_round_trip(self):
        first, edited, second = (self.folder / n for n in ("first.xlsx", "edited.xlsx", "second.xlsx"))
        self.assertEqual(self.run_command("build", "-o", first), 0)
        ids = [g["id"] for g in data.load_raw()]
        self.fill(first, edited, {(ids[0], "Possédé"): "Oui", (ids[7], "Ma note (/10)"): 8.5,
                                  (ids[-1], "Envie"): "Oui",
                                  (ids[7], "Cote (€)"): 24.9}, sort=True)
        self.assertEqual(self.run_command("import-collection", edited), 0)
        stored = collection.load(data.COLLECTION)
        self.assertEqual(sorted(stored), sorted([ids[0], ids[7], ids[-1]]))
        self.assertEqual(stored[ids[7]]["my_rating"], "8.5")
        self.assertEqual(stored[ids[7]]["value"], "24.9")
        self.assertEqual(self.run_command("build", "-o", second), 0)
        again = collection.merge({}, collection.read_export(second), data.load_raw())[0]
        self.assertEqual(again, stored)
        # Importing an untouched sheet must not wipe the collection.
        self.assertEqual(self.run_command("import-collection", first), 1)
        self.assertEqual(collection.load(data.COLLECTION), stored)
        self.assertEqual(self.run_command("import-collection", first, "--force"), 0)
        self.assertEqual(collection.load(data.COLLECTION), {})
        self.assertTrue(Path(str(data.COLLECTION) + ".bak").exists())

    def test_csv_export(self):
        path = self.folder / "export.csv"
        path.write_text('Nom;ID;Possédé;Ma note (/10)\nX;{};Oui;"7,5"\n'.format(data.load_raw()[0]["id"]),
                        encoding="utf-8")
        self.assertEqual(self.run_command("import-collection", path), 0)
        self.assertEqual(list(collection.load(data.COLLECTION).values())[0]["my_rating"], "7.5")

    def test_sheet_without_id_and_with_own_column_title(self):
        game = data.load_raw()[0]
        path = self.folder / "old.csv"
        path.write_text('Name,Maxime\u2019s score\n"{}",9\n'.format(game["name"]), encoding="utf-8")
        self.assertEqual(self.run_command("import-collection", path), 0)
        self.assertEqual(collection.load(data.COLLECTION)[game["id"]]["my_rating"], "9")

    def test_names_identify_games(self):
        """Needed to import a sheet that has no ID column."""
        names = [collection._title_key(g["name"]) for g in data.load_raw()]
        self.assertEqual(len(names), len(set(names)))

    def test_wrong_file(self):
        path = self.folder / "other.csv"
        path.write_text("a,b\n1,2\n", encoding="utf-8")
        self.assertEqual(self.run_command("import-collection", path), 1)
        self.assertFalse(data.COLLECTION.exists())

    def test_build_function(self):
        path = workbook.build(data.load_games()[0], {}, self.folder / "x.xlsx")
        self.assertTrue(path.exists())


if __name__ == "__main__":
    unittest.main()

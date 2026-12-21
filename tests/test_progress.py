"""The CSV that the site exports (web/settings.js) must be read back by import-collection."""
import ast
import re
import unittest

from gbalist import collection, data
from gbalist.collection import HEADERS

GAMES = [{"id": "alpha", "name": "Alpha"}, {"id": "beta", "name": "Bêta"}, {"id": "gamma", "name": "Gamma"}]


def site_titles():
    """SHEET_TITLES as written in web/settings.js."""
    text = (data.ROOT / "web" / "settings.js").read_text(encoding="utf-8")
    found = re.search(r"const SHEET_TITLES = (\[[^\]]*\]);", text)
    return ast.literal_eval(found.group(1)) if found else None


class SheetExportTest(unittest.TestCase):
    def test_titles_are_the_sheet_columns(self):
        titles = site_titles()
        self.assertIsNotNone(titles)
        # "Terminé" is no longer exported: the import keeps the stored value of a column that is missing.
        self.assertEqual(titles, ["ID", HEADERS["owned"], HEADERS["wishlist"], HEADERS["my_rating"]])

    def test_export_is_read_back_by_the_import(self):
        # Rows as settings.js writes them: owned and finished, wanted, rating alone.
        rows = [
            ["ID", "Possédé", "Terminé", "Envie", "Ma note (/10)"],
            ["alpha", "Oui", "Oui", "", "7"],
            ["beta", "", "", "Oui", ""],
            ["gamma", "", "", "", "10"],
        ]
        table = collection.parse_table(rows)
        result, report = collection.merge({}, table, GAMES)
        self.assertEqual(result["alpha"]["owned"], "Oui")
        self.assertEqual(result["alpha"]["finished"], "Oui")
        self.assertEqual(result["alpha"]["my_rating"], "7")
        self.assertEqual(result["beta"]["wishlist"], "Oui")
        self.assertEqual(result["gamma"]["my_rating"], "10")
        self.assertEqual(report["filled"], 3)

    def test_import_keeps_the_columns_the_export_leaves_out(self):
        # The site does not know the price: a stored value survives the import.
        current = {"alpha": {"id": "alpha", "name": "Alpha", "owned": "", "finished": "", "wishlist": "",
                             "my_rating": "", "value": "42"}}
        rows = [{"id": "alpha", "owned": "Oui", "finished": "", "wishlist": "", "my_rating": "5"}]
        result, _ = collection.merge(current, rows, GAMES)
        self.assertEqual(result["alpha"]["value"], "42")
        self.assertEqual(result["alpha"]["owned"], "Oui")


class ProgressFieldsTest(unittest.TestCase):
    """The dates and the note kept with the progress (web/app.js and web/settings.js) must agree."""

    def read(self, name):
        return (data.ROOT / "web" / name).read_text(encoding="utf-8")

    def test_note_limit_is_the_same_on_both_pages(self):
        limit = re.compile(r"const NOTE_MAX = (\d+);")
        found = {name: limit.search(self.read(name)) for name in ("app.js", "settings.js")}
        self.assertTrue(all(found.values()))
        self.assertEqual(found["app.js"].group(1), found["settings.js"].group(1))

    def test_both_pages_check_the_dates_the_same_way(self):
        for name in ("app.js", "settings.js"):
            self.assertIn("const isDate = (value)", self.read(name), name)
            self.assertIn("toISOString().slice(0, 10) === value", self.read(name), name)

    def test_settings_keep_the_new_fields(self):
        text = self.read("settings.js")
        for key in ("acquired", "ended", "note"):
            self.assertIn(f"clean.{key} = ", text)


if __name__ == "__main__":
    unittest.main()

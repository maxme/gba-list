import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from gbalist import __main__, collection, data, google_sheets, sync
from gbalist.data import DataError
from gbalist.layout import ESSENTIAL_COLUMNS
from gbalist.workbook import data_cells, image_formula

SHEET = "x" * 44


def games():
    return [{"id": "a", "name": "Alpha", "first_release": "2002-01-01", "metacritic": 80, "summary": "Un jeu.",
             "cover_url": "https://example.org/a.png", "type": "Puzzle"},
            {"id": "b", "name": "Beta", "first_release": "2003", "type": "Course"},
            {"id": "c", "name": "=1+1", "type": "Autre"}]


def sheet_of(list_of_games, skip=("finished", "value", "time_hastily", "time_normally", "time_completely",
                                   "time_count")):
    """The "Essentiel" tab as the API returns it, without the columns in `skip`."""
    columns = [(key, title) for key, title, _ in ESSENTIAL_COLUMNS if key not in skip]
    table = [[title for _, title in columns]]
    for game in list_of_games:
        cells = data_cells(game)
        cells["average"], cells["count"] = "=AVERAGE()", "=COUNT()"
        table.append([("" if cells.get(key) is None else cells.get(key, "")) for key, _ in columns])
    return table


def column(table, title):
    return table[0].index(title)


class FakeSheets:
    """Enough of the API to apply the requests of a plan."""

    def __init__(self, table, top=None):
        self.table = [list(row) for row in table]
        self.top = None if top is None else [list(row) for row in top]
        self.width = len(table[0])
        self.batches = []

    def titles(self):
        return ["Essentiel"] + (["Top 250"] if self.top is not None else [])

    def sheet(self, title):
        number = 8 if title == "Top 250" else 7
        return {"id": number, "filter": {"sheetId": number, "startColumnIndex": 0, "endColumnIndex": self.width}}

    def read(self, title):
        rows = [list(row) for row in (self.top if title == "Top 250" else self.table)]
        for row in rows:  # the API leaves out the empty cells at the end of a line
            while row and row[-1] == "":
                row.pop()
        return rows

    def batch(self, requests):
        self.batches.append(requests)
        for request in requests:
            (kind, body), = request.items()
            if kind == "insertDimension":
                start, end = body["range"]["startIndex"], body["range"]["endIndex"]
                for row in self.table:
                    row[start:start] = [""] * (end - start)
                self.width += end - start
            elif kind == "updateCells":
                top, left = body["start"]["rowIndex"], body["start"]["columnIndex"]
                target = self.top if body["start"]["sheetId"] == 8 else self.table
                for offset, line in enumerate(body["rows"]):
                    value = line["values"][0].get("userEnteredValue", {})
                    target[top + offset][left] = next(iter(value.values()), "")
            elif kind not in ("repeatCell", "updateDimensionProperties"):
                raise AssertionError(kind)


class PlanTest(unittest.TestCase):
    def test_an_up_to_date_sheet_only_misses_the_new_column(self):
        planned = sync.plan(sheet_of(games()), games(), {})
        self.assertEqual(planned.changes, [])
        self.assertEqual(planned.new, ["value"])  # no durations yet: no empty columns for them

    def test_changed_data_is_found_after_sorting_and_moving_columns(self):
        table = sheet_of(list(reversed(games())))
        table = [row[::-1] for row in table]
        newer = games()
        newer[0]["type"] = "Réflexion"
        planned = sync.plan(table, newer, {})
        self.assertEqual([(n, key, old, new) for n, _, key, old, new in planned.changes],
                         [(2, "type", "Puzzle", "Réflexion")])

    def test_personal_and_formula_columns_are_never_changed(self):
        table = sheet_of(games())
        table[1][column(table, "Possédé")] = "Oui"
        table[1][column(table, "Ma note (/10)")] = 9
        table[1][column(table, "Note moyenne (/100)")] = "=1"
        self.assertEqual(sync.plan(table, games(), {}).changes, [])

    def test_a_filled_cell_is_not_emptied(self):
        table = sheet_of(games())
        table[2][column(table, "Résumé")] = "Écrit à la main"
        planned = sync.plan(table, games(), {})
        self.assertEqual((planned.changes, planned.kept), ([], 1))

    def test_a_deleted_column_stays_deleted(self):
        table = sheet_of(games())
        planned = sync.plan(table, games(), {}, added_before={"value"})
        self.assertEqual(planned.new, [])
        self.assertNotIn("Terminé", [sync.TITLES[k] for k in planned.new])

    def test_picture_formula_written_differently_is_the_same(self):
        url = "https://example.org/" + "a" * 300 + ".png"
        written = image_formula(url)
        self.assertTrue(sync.same(written.replace("&", " & ").replace("=IMAGE", "=image"), written))
        self.assertFalse(sync.same(image_formula(url + "x"), written))

    def test_missing_or_repeated_ids_are_refused(self):
        table = sheet_of(games())
        table[2][column(table, "ID")] = "a"
        with self.assertRaises(DataError):
            sync.plan(table, games(), {})
        with self.assertRaises(DataError):
            sync.plan([row[:-1] for row in sheet_of(games())], games(), {})

    def test_links_and_identifiers(self):
        link = f"https://docs.google.com/spreadsheets/d/{SHEET}/edit?usp=drivesdk"
        self.assertEqual(sync.spreadsheet_id(link), SHEET)
        self.assertEqual(sync.spreadsheet_id(SHEET), SHEET)
        with self.assertRaises(DataError):
            sync.spreadsheet_id("https://example.org/")


class ApplyTest(unittest.TestCase):
    def test_new_columns_and_changes_land_in_the_right_cells(self):
        sheets = FakeSheets(sheet_of(games()))
        newer = games()
        newer[1].update(type="Sport", time_normally=4.5, time_count=3)
        newer[2]["summary"] = "=IMPORTDATA(\"https://example.org\")"
        tracking = {"c": {"value": "12.5"}}
        planned = sync.plan(sheets.read("Essentiel"), newer, tracking)
        sync.apply(sheets, planned)
        table = sheets.table
        self.assertEqual(table[0][-1], "ID")
        self.assertEqual(table[0][-6:-1], ["Durée rapide (h)", "Durée normale (h)", "Durée 100 % (h)",
                                           "Votes durée", "Cote (€)"])
        self.assertEqual(table[2][column(table, "Type")], "Sport")
        self.assertEqual(table[2][column(table, "Durée normale (h)")], 4.5)
        self.assertEqual(table[3][column(table, "Cote (€)")], 12.5)
        self.assertEqual([row[-1] for row in table[1:]], ["a", "b", "c"])
        # Text that looks like a formula stays text.
        written = [r["updateCells"]["rows"] for r in sheets.batches[0] if "updateCells" in r]
        values = [line["values"][0].get("userEnteredValue", {}) for rows in written for line in rows]
        self.assertIn({"stringValue": newer[2]["summary"]}, values)
        self.assertEqual(len(sheets.batches), 1)  # all or nothing
        self.assertFalse(sync.plan(sheets.read("Essentiel"), newer, tracking, set(planned.new)))

    def test_nothing_is_written_if_the_sheet_was_sorted_meanwhile(self):
        sheets = FakeSheets(sheet_of(games()))
        planned = sync.plan(sheets.read("Essentiel"), games(), {})
        sheets.table[1], sheets.table[2] = sheets.table[2], sheets.table[1]
        with self.assertRaises(DataError):
            sync.apply(sheets, planned)
        self.assertEqual(sheets.batches, [])


class TopTest(unittest.TestCase):
    def setUp(self):
        self.games = games()
        for rank, game in enumerate(self.games, start=1):
            game["top250_rank"] = rank
        self.table = [["Rank", "Cover art", "Name"], [2, "Not found", "Beta"],
                      [1, image_formula("https://example.org/old.png"), "Alpha"], [3, "à moi", "=1+1"]]

    def test_only_the_covers_that_differ(self):
        self.games[1]["cover_url"] = "https://example.org/b.png"
        self.games[2]["cover_url"] = "https://example.org/c.png"
        sheets = FakeSheets(sheet_of(self.games), self.table)
        planned = sync.plan(sheets.read("Essentiel"), self.games, {})
        top = sync.plan_top(sheets.read("Top 250"), self.games)
        self.assertEqual([change[:2] for change in top.changes], [(0, 1), (1, 1)])
        sync.apply(sheets, planned, top)
        self.assertEqual([row[1] for row in sheets.top[1:]],
                         [image_formula("https://example.org/b.png"), image_formula("https://example.org/a.png"),
                          "à moi"])
        self.assertEqual(len(sheets.batches), 1)
        self.assertFalse(sync.plan_top(sheets.read("Top 250"), self.games))

    def test_nothing_is_written_if_the_top_was_sorted_meanwhile(self):
        sheets = FakeSheets(sheet_of(self.games), self.table)
        planned = sync.plan(sheets.read("Essentiel"), self.games, {})
        top = sync.plan_top(sheets.read("Top 250"), self.games)
        sheets.top[1], sheets.top[2] = sheets.top[2], sheets.top[1]
        with self.assertRaises(DataError):
            sync.apply(sheets, planned, top)
        self.assertEqual(sheets.batches, [])

    def test_missing_columns_or_repeated_names(self):
        self.assertFalse(sync.plan_top([["Name"], ["Alpha"]], self.games))
        self.games[1].update(name="Alpha", cover_url="https://example.org/b.png")
        self.assertFalse(sync.plan_top(self.table, self.games))


class Answer:
    def __init__(self, status, content):
        self.status_code, self.content, self.reason = status, content, "Reason"

    def json(self):
        return self.content


class Session:
    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def request(self, method, url, **options):
        self.calls.append((method, url, options))
        return self.answers.pop(0)


class ClientTest(unittest.TestCase):
    def test_addresses_of_the_calls(self):
        session = Session(Answer(200, {"values": [["ID"]]}), Answer(200, {}))
        sheets = google_sheets.Sheets("abc", session)
        self.assertEqual(sheets.read("Essentiel"), [["ID"]])
        sheets.batch([{}])
        self.assertEqual(session.calls[0][:2], ("GET", google_sheets.BASE + "abc/values/%27Essentiel%27"))
        self.assertEqual(session.calls[0][2]["params"], {"valueRenderOption": "FORMULA"})
        self.assertEqual(session.calls[1][:2], ("POST", google_sheets.BASE + "abc:batchUpdate"))

    def test_a_sheet_not_shared_says_with_whom_to_share_it(self):
        session = Session(Answer(403, {"error": {"message": "denied"}}))
        with self.assertRaisesRegex(DataError, "robot@example.org"):
            google_sheets.Sheets("abc", session, "robot@example.org").read("Essentiel")

    def test_missing_or_wrong_key(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "google.json"
            with self.assertRaisesRegex(DataError, "absente"):
                google_sheets.Sheets.with_key("abc", path)


class CommandTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        table = sheet_of(games())
        table[1][column(table, "Possédé")] = "Oui"
        table[2][column(table, "Ma note (/10)")] = 7
        self.sheets = FakeSheets(table)
        patches = (mock.patch.object(data, "COLLECTION", self.folder / "collection.csv"),
                   mock.patch.object(sync, "SETTINGS", self.folder / "sync.json"),
                   mock.patch.object(data, "load_games", lambda: (games(), [])),
                   mock.patch.object(google_sheets.Sheets, "with_key", lambda identifier, key: self.sheets))
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def run_command(self, *arguments):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = __main__.main(["sync", *arguments])
        return code, output.getvalue()

    def test_dry_run_writes_nothing(self):
        code, _ = self.run_command("--sheet", SHEET, "--dry-run")
        self.assertEqual(code, 0)
        self.assertEqual(self.sheets.batches, [])
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_sync_reads_your_cells_then_updates_the_sheet(self):
        code, output = self.run_command("--sheet", SHEET, "--yes")
        self.assertEqual(code, 0, output)
        stored = collection.load(data.COLLECTION)
        self.assertEqual(stored["a"]["owned"], "Oui")
        self.assertEqual(stored["b"]["my_rating"], "7")
        self.assertIn("Cote (€)", self.sheets.table[0])
        self.assertEqual(json.loads(sync.SETTINGS.read_text())["columns"], ["value"])
        # The price typed in the sheet comes back; the sheet needs no change.
        self.sheets.table[1][column(self.sheets.table, "Cote (€)")] = "15,50 €"
        code, output = self.run_command("--yes")
        self.assertEqual(code, 0, output)
        self.assertEqual(collection.load(data.COLLECTION)["a"]["value"], "15.5")
        self.assertEqual(len(self.sheets.batches), 1)

    def test_refusing_the_confirmation_leaves_the_sheet_alone(self):
        with mock.patch("builtins.input", lambda prompt: ""):
            code, _ = self.run_command("--sheet", SHEET)
        self.assertEqual(code, 0)
        self.assertEqual(self.sheets.batches, [])

    def test_an_emptied_sheet_does_not_erase_the_collection(self):
        collection.save(data.COLLECTION, {i: {"id": i, "name": i, "owned": "Oui"} for i in "abc"}, list("abc"))
        for row in self.sheets.table[1:]:
            for title in ("Possédé", "Ma note (/10)"):
                row[column(self.sheets.table, title)] = ""
        code, output = self.run_command("--sheet", SHEET, "--yes")
        self.assertEqual(code, 1, output)
        self.assertEqual(self.sheets.batches, [])
        self.assertEqual(len(collection.load(data.COLLECTION)), 3)


if __name__ == "__main__":
    unittest.main()

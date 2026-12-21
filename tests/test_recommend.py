"""The suggestions: the data written for the page (gbalist/recommend.py) and the engine (web/recommend.js)."""
import json
import shutil
import subprocess
import unittest

from gbalist import data, recommend


class RecordsTest(unittest.TestCase):
    def game(self, **extra):
        base = {"id": "x", "name": "X", "first_release": "2003-05-01", "publisher": "Konami", "type": "Action",
                "genre_detail": "Action", "max_players": 1, "summary": "Un résumé."}
        return {**base, **extra}

    def test_record_keeps_the_fields_the_engine_reads(self):
        record = recommend.record(self.game(french_title="Titre", series="Castle", developer="Konami", metacritic=80))
        self.assertEqual(record["id"], "x")
        self.assertEqual(record["french"], "Titre")
        self.assertEqual(record["year"], 2003)
        self.assertEqual(record["players"], 1)
        self.assertEqual(record["series"], "Castle")
        self.assertEqual(record["summary"], "Un résumé.")
        self.assertEqual(record["score"], 80)
        self.assertNotIn("metacritic", record)

    def test_missing_fields_become_empty_values(self):
        record = recommend.record({"id": "y", "name": "Y", "first_release": None, "publisher": None})
        self.assertIsNone(record["year"])
        self.assertEqual(record["publisher"], "")
        self.assertEqual(record["summary"], "")
        self.assertIsNone(record["score"])

    def test_dump_is_a_json_list_of_records(self):
        records = json.loads(recommend.dump([self.game(), self.game(id="z")]))
        self.assertEqual([r["id"] for r in records], ["x", "z"])


@unittest.skipUnless(shutil.which("node"), "node is needed for the engine tests")
class EngineTest(unittest.TestCase):
    def test_engine_unit_tests(self):
        result = subprocess.run(["node", "--test", str(data.ROOT / "tests" / "recommend.test.mjs")],
                                capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class PageScriptsTest(unittest.TestCase):
    """The classic scripts of a page share one global scope: a name declared twice stops the second script."""

    def top_level_names(self, path):
        import re
        text = (data.ROOT / "web" / path).read_text(encoding="utf-8")
        return set(re.findall(r"^(?:const|let|var|function|async function)\s+(\w+)", text, re.M))

    def test_suggestions_does_not_redeclare_dashboard_names(self):
        shared = self.top_level_names("dashboard.js") & self.top_level_names("suggestions.js")
        self.assertEqual(shared, set())

    def test_suggestions_has_its_own_scope(self):
        text = (data.ROOT / "web" / "suggestions.js").read_text(encoding="utf-8")
        self.assertIn("(function () {", text)


if __name__ == "__main__":
    unittest.main()

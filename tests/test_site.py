import contextlib
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from gbalist import __main__, data, site
from gbalist.data import DataError

GAMES = [{"id": "a", "name": "Alpha", "metacritic": 80, "first_release": "2002", "developer": "Dev",
          "cover_url": data.IMAGES + "Named_Boxarts/Alpha%20%28Japan%29.png",
          "cover_jp_url": data.IMAGES + "Named_Boxarts/Alpha%20%28Japan%29.png",
          "cover_west_url": data.IMAGES + "Named_Boxarts/Alpha.png", "wikipedia_url": "https://en.wikipedia.org/wiki/A"},
         {"id": "b", "name": "Bêta, \"le\" retour", "summary": "Deux\nlignes"}]
LINK = "https://docs.google.com/spreadsheets/d/e/2PACX-abc_DEF/pub?gid=5&single=true&output=csv"


class BuildTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def test_files_and_public_columns(self):
        (self.folder / ".git").mkdir()
        site.build(GAMES, self.folder, LINK)
        rows = list(csv.reader(io.StringIO((self.folder / "data/snapshot.csv").read_text(encoding="utf-8"))))
        self.assertFalse(site.PRIVATE_TITLES & set(rows[0]))
        self.assertNotIn("Cote (€)", rows[0])
        first = dict(zip(rows[0], rows[1]))
        self.assertEqual((first["Nom"], first["Année"], first["Note moyenne (/100)"], first["Nb de notes"]),
                         ("Alpha", "2002", "80", "1"))
        self.assertEqual(dict(zip(rows[0], rows[2]))["Résumé"], "Deux\nlignes")
        extra = json.loads((self.folder / "data/extra.json").read_text(encoding="utf-8"))
        self.assertEqual(extra["games"]["a"][:3], ["Named_Boxarts/Alpha.png", "", "Dev"])
        self.assertEqual(extra["games"]["a"][5], "Named_Boxarts/Alpha%20%28Japan%29.png")
        self.assertEqual(extra["games"]["b"][::5], ["", ""])
        self.assertTrue(extra["japanese"])
        self.assertEqual(json.loads((self.folder / "config.json").read_text())["csv"], LINK)
        for name in ("index.html", "app.js", "style.css", ".nojekyll", ".git"):
            self.assertTrue((self.folder / name).exists(), name)

    def test_rebuild_removes_files_that_are_gone(self):
        (self.folder / ".git").mkdir()
        site.build(GAMES, self.folder, LINK)
        old = self.folder / "gone" / "old.woff2"
        old.parent.mkdir()
        old.write_bytes(b"old")
        manifest = self.folder / site.MANIFEST
        manifest.write_text(json.dumps(["gone/old.woff2"]), encoding="utf-8")
        site.build(GAMES, self.folder, LINK)
        self.assertFalse(old.exists())
        self.assertFalse(old.parent.exists())
        self.assertTrue((self.folder / ".git").is_dir())
        self.assertTrue((self.folder / "index.html").exists())

    def test_your_collection_never_goes_into_the_site(self):
        games = data.load_games()[0]
        secret = {games[0]["id"]: {"owned": "Oui", "value": "987654"}}
        with mock.patch("gbalist.collection.load", lambda path: secret):
            site.build(games, self.folder)
        for path in self.folder.rglob("*"):
            if path.is_file() and path.suffix in (".csv", ".json"):
                self.assertNotIn("987654", path.read_text(encoding="utf-8"), path.name)

    def test_formula_lists_public_columns_only(self):
        formula = site.tab_formula(1540)
        self.assertIn("Essentiel!1:1541", formula)
        self.assertIn('"Nom|', formula)
        for title in site.PRIVATE_TITLES:
            self.assertNotIn(title, formula)

    def test_command_keeps_the_link(self):
        output = self.folder / "out"
        with mock.patch.object(site, "SETTINGS", self.folder / "site.json"), \
                mock.patch.object(site, "check_link", lambda link: None), \
                contextlib.redirect_stdout(io.StringIO()) as printed:
            self.assertEqual(__main__.main(["site", "-o", str(output)]), 0)
            self.assertIn("=FILTER(", printed.getvalue())
            self.assertEqual(__main__.main(["site", "-o", str(output), "--csv", LINK]), 0)
            self.assertEqual(__main__.main(["site", "-o", str(output)]), 0)
        self.assertEqual(json.loads((output / "config.json").read_text())["csv"], LINK)


class LinkTest(unittest.TestCase):
    def check(self, link=LINK, tab="Nom,ID\n", first=None):
        def download(url):
            if url == link:
                return tab
            if first is None:
                raise DataError("rien")
            return first
        site.check_link(link, download)

    def test_good_link(self):
        self.check()
        self.check(first="Nom,ID,Type\n")

    def test_wrong_links(self):
        for link in ("https://docs.google.com/spreadsheets/d/abc/edit",
                     "https://example.org/spreadsheets/d/e/x/pub?output=csv",
                     "https://docs.google.com/spreadsheets/d/e/x/pub?output=html"):
            with self.assertRaises(DataError, msg=link):
                self.check(link)

    def test_your_columns_are_refused(self):
        with self.assertRaisesRegex(DataError, "Possédé"):
            self.check(tab="Nom,ID,Possédé\n")
        with self.assertRaisesRegex(DataError, "Ma note"):
            self.check(first="Nom,Ma note (/10),ID\n")

    def test_a_page_or_a_formula_error_is_refused(self):
        for text in ("<!DOCTYPE html><html>", "#REF!\n", ""):
            with self.assertRaises(DataError):
                self.check(tab=text)


if __name__ == "__main__":
    unittest.main()

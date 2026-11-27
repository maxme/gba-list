import unittest

from gbalist import covers, data


class CoversTest(unittest.TestCase):
    def test_base_title_drops_region_and_revision(self):
        self.assertEqual(covers.base_title("Super Puzzle Fighter II (USA) (Rev 1).png"), "Super Puzzle Fighter II")
        self.assertEqual(covers.base_title("Advance Wars (Japan).png"), "Advance Wars")
        self.assertEqual(covers.base_title("Golden Sun.png"), "Golden Sun")

    def test_match_finds_each_region_by_exact_title(self):
        names = ["Super Puzzle Fighter II (USA).png", "Super Puzzle Fighter II (USA) (Rev 1).png",
                 "Super Puzzle Fighter II (Europe).png", "Super Puzzle Fighter II Turbo (USA).png"]
        games = [{"id": "spf2", "cover_west_url": data.IMAGES + "Named_Boxarts/Super%20Puzzle%20Fighter%20II%20%28USA%29.png"},
                 {"id": "none", "cover_url": data.IMAGES + "Named_Boxarts/Unknown%20%28USA%29.png"},
                 {"id": "japan-only", "cover_url": data.IMAGES + "Named_Boxarts/Advance%20Wars%20%28Japan%29.png"}]
        self.assertEqual(covers.match(games, names),
                         [{"id": "spf2", "us": "Super Puzzle Fighter II (USA).png", "eu": "Super Puzzle Fighter II (Europe).png"}])

    def test_load_gives_full_addresses(self):
        import tempfile
        from pathlib import Path
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "covers.csv"
        covers.save([{"id": "spf2", "us": "Super Puzzle Fighter II (USA).png", "eu": ""}], path)
        self.assertEqual(covers.load(path, Path(folder.name) / "none.csv"), {"spf2": {"us": data.IMAGES + "Named_Boxarts/Super%20Puzzle%20Fighter%20II%20%28USA%29.png"}})


if __name__ == "__main__":
    unittest.main()

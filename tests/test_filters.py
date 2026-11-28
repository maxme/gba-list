"""The filters of the game list (web/index.html and web/app.js) stay as the page offers them."""
import re
import unittest

from gbalist import data

WEB = data.ROOT / "web"


class BestSortTest(unittest.TestCase):
    def test_best_sorts_by_average_only(self):
        # "Mieux notés" orders by the average score alone: the number of ratings must not move a game.
        script = (WEB / "app.js").read_text(encoding="utf-8")
        best = re.search(r"^  best: (.*),$", script, re.M)
        self.assertIsNotNone(best)
        self.assertNotIn("count", best.group(1))
        self.assertNotIn("sort-help", (WEB / "app.js").read_text(encoding="utf-8"))
        self.assertNotIn("sort-help", (WEB / "index.html").read_text(encoding="utf-8"))
        self.assertNotIn("list.sortHelp", (WEB / "i18n.js").read_text(encoding="utf-8"))


class FiltersTest(unittest.TestCase):
    def test_no_minimum_number_of_scores_filter(self):
        # The "Au moins 3 notes" checkbox was removed: nothing in the page or the script may bring it back.
        page = (WEB / "index.html").read_text(encoding="utf-8")
        script = (WEB / "app.js").read_text(encoding="utf-8")
        self.assertNotIn('name="enough"', page)
        self.assertNotIn("enough", script)
        self.assertNotIn("filter.enough", (WEB / "i18n.js").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

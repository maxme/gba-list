import unittest

from gbalist.scores import famitsu_out_of_40, normalise, round_half_up, summarise


class NormaliseTest(unittest.TestCase):
    def check(self, text, expected, name=""):
        value = normalise(text, name)
        if expected is None:
            self.assertIsNone(value, text)
        else:
            self.assertIsNotNone(value, text)
            self.assertAlmostEqual(value, expected, places=2, msg=text)

    def test_scales(self):
        for text, expected in (("8/10", 80), ("7 of 10", 70), ("5 out of 10", 50), ("2.5 / 5", 50), ("25/40", 62.5),
                               ("13/20", 65), ("18/25", 72), ("72 / 100", 72), ("67.29%", 67.29), ("B−", 80),
                               ("A+", 97), ("F", 40)):
            self.check(text, expected)

    def test_review_counts_are_not_scores(self):
        self.check("68.0% (2 reviews)", 68)
        self.check("(1 review): 64.0%", 64)
        self.check("67.50%(13 reviews)", 67.5)
        self.check("82.14% (FireRed); (based on 37 reviews)", 82.14, "Pokémon LeafGreen")

    def test_several_reviewers(self):
        self.check("8/10, 7/10, 7/10, 7/10", 72.5)
        self.check("(Metts) 9.5/10; (Lake) 9/10", 92.5, "Bomberman Tournament")

    def test_version_of_the_row(self):
        text = "7/10 (Crash Purple); 4/10 (Spyro Orange)"
        self.check(text, 70, "Crash Bandicoot Purple: Ripto's Rampage")
        self.check(text, 40, "Spyro Orange: The Cortex Conspiracy")
        self.check("69% (Blue Moon); 71% (Red Sun)", 71, "Mega Man Battle Network 4: Red Sun")
        self.check("6/10 (SH); 6.5/10 (SW)", 65, "Shaman King: Legacy of the Spirits, Sprinting Wolf")
        self.check("8.4/10 (FireRed)", 84, "Pokémon LeafGreen")

    def test_ignored(self):
        for text in ("", "(unfavorable)", "83% recommend(As part of the Advance Collection)", "WIIU : 6/10",
                     "7/10 (mobile)", "6/10 (e-Reader)", "6.0", "12/10"):
            self.check(text, None)

    def test_second_review_ignored_when_there_is_a_first(self):
        self.check("(2001) 9/10; (2013) 10/10", 90, "Advance Wars")
        self.check("(Standalone) 9/10; (Rehash) 6/10", 90, "Advance Wars 2")
        self.check("(2013) 10/10", 100, "Advance Wars")


class AverageTest(unittest.TestCase):
    def test_each_publication_counts_once(self):
        game = {"name": "X", "metacritic": 80, "gamekult": 6,
                "scores": {"IGN": "9/10", "Gamekult": "2/10", "Play": "5/5", "Play Magazine": "3/5", "Edge": "6/10"}}
        figures = summarise(game)
        self.assertEqual(figures["main"], {"Metacritic": 80, "IGN": 90, "Gamekult": 60})
        self.assertEqual((figures["other_mean"], figures["other_count"]), (70, 2))
        self.assertEqual((figures["average"], figures["count"]), (74, 5))  # (80+90+60+80+60)/5

    def test_gbamk2_needs_votes(self):
        self.assertIsNone(summarise({"name": "X", "gbamk2_score": 90, "gbamk2_votes": 2})["average"])
        self.assertEqual(summarise({"name": "X", "gbamk2_score": 90, "gbamk2_votes": 3})["average"], 90)

    def test_unrated_and_other_platform(self):
        figures = summarise({"name": "X", "gamekult_other": 8})
        self.assertEqual((figures["average"], figures["count"]), (None, None))

    def test_famitsu(self):
        self.assertEqual(summarise({"name": "X", "famitsu_ja": 30, "scores": {"Famitsu": "20/40"}})["average"], 75)
        self.assertEqual(famitsu_out_of_40({"scores": {"Famitsu": "8/10, 7/10, 7/10, 7/10"}}), 29)
        self.assertEqual(famitsu_out_of_40({"scores": {"Famitsu": "25/40"}}), 25)
        self.assertIsNone(famitsu_out_of_40({"scores": {}}))

    def test_halves_round_up(self):
        self.assertEqual(round_half_up(72.5), 73)
        self.assertEqual(round_half_up(73.5), 74)


if __name__ == "__main__":
    unittest.main()

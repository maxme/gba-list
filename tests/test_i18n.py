"""The texts of the web pages in each interface language (web/i18n.js)."""
import json
import re
import unittest

from gbalist import data

WEB = data.ROOT / "web"
PLURAL = re.compile(r"\.(zero|one|two|few|many|other)$")


def i18n_data():
    text = (WEB / "i18n.js").read_text(encoding="utf-8")
    start = text.index("\nconst I18N_DATA =") + len("\nconst I18N_DATA =")
    end = text.index("; // end of I18N_DATA")
    return json.loads(text[start:end])


def base(key):
    return PLURAL.sub("", key)


class TranslationsTest(unittest.TestCase):
    def setUp(self):
        self.data = i18n_data()
        self.messages = self.data["messages"]

    def test_four_languages(self):
        self.assertEqual(set(self.data["languages"]), {"en", "fr", "ja", "zh"})
        self.assertEqual(set(self.messages), set(self.data["languages"]))

    def test_every_language_has_every_text(self):
        keys = {code: {base(key) for key in table} for code, table in self.messages.items()}
        for code, found in keys.items():
            self.assertEqual(found, keys["en"], code)
            for key in self.messages[code]:
                if PLURAL.search(key):
                    self.assertIn(base(key) + ".other", self.messages[code], f"{code} {key}")

    def test_same_placeholders(self):
        fields = lambda text: set(re.findall(r"\{(\w+)\}", text))
        english = {base(key): fields(text) for key, text in self.messages["en"].items()}
        for code, table in self.messages.items():
            for key, text in table.items():
                self.assertEqual(fields(text), english[base(key)], f"{code} {key}")

    def test_keys_used_by_the_pages_exist(self):
        known = {base(key) for key in self.messages["en"]}
        used = set()
        for name in ("index.html", "settings.html", "tiers.html", "dashboard.html"):
            page = (WEB / name).read_text(encoding="utf-8")
            used |= set(re.findall(r'data-i18n="([^"]+)"', page))
            for pairs in re.findall(r'data-i18n-attr="([^"]+)"', page):
                used |= {pair.split(":")[1].strip() for pair in pairs.split(";")}
        for name in ("app.js", "settings.js", "tiers.js", "dashboard.js"):
            used |= set(re.findall(r'\bt\("([^"]+)"(?! \+)', (WEB / name).read_text(encoding="utf-8")))
        self.assertTrue(used)
        self.assertFalse(used - known)
        # Keys built from a name: t("mark." + mark), t("game.titleIn." + lang).
        for key in ("mark.owned", "mark.wanted", "game.titleIn.en", "game.titleIn.fr", "game.titleIn.ja"):
            self.assertIn(key, known)

    def test_every_game_type_has_a_name(self):
        games = json.loads((data.ROOT / "data" / "games.json").read_text(encoding="utf-8"))
        games = games if isinstance(games, list) else games.get("games", games)
        types = {game.get("type") for game in games} - {None, ""}
        self.assertTrue(types)
        for name in types:
            self.assertIn(name, self.data["types"])
            self.assertEqual(set(self.data["types"][name]), {"en", "ja", "zh"}, name)

    def test_pages_load_the_translations_first(self):
        for name, script in (("index.html", "app.js"), ("settings.html", "settings.js")):
            page = (WEB / name).read_text(encoding="utf-8")
            self.assertLess(page.index('src="i18n.js"'), page.index(f'src="{script}"'), name)


if __name__ == "__main__":
    unittest.main()

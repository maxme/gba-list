"""Garde-fous de la synchronisation PocketBase (web/sync.js, pb_migrations/).

Les règles réelles sont vérifiées sur une instance vivante par tests/pocketbase_isolation.mjs ;
ici on vérifie que le fichier de migration et la page gardent les points non négociables.
"""
import re
import unittest

from gbalist import data

ROOT = data.ROOT
MIGRATIONS = sorted((ROOT / "pb_migrations").glob("*_gba_collection.js"))
SYNC = (ROOT / "web" / "sync.js").read_text(encoding="utf-8")
SETTINGS = (ROOT / "web" / "settings.html").read_text(encoding="utf-8")


class MigrationTest(unittest.TestCase):
    def setUp(self):
        self.assertEqual(len(MIGRATIONS), 1)
        self.text = MIGRATIONS[0].read_text(encoding="utf-8")

    def test_collection_is_prefixed_and_named(self):
        self.assertIn('name: "gba_collection"', self.text)

    def test_every_rule_is_limited_to_the_owner(self):
        for rule in ("listRule", "viewRule", "updateRule", "deleteRule"):
            with self.subTest(rule=rule):
                self.assertRegex(self.text, rf'{rule}: "[^"]*user = @request\.auth\.id')
        self.assertIn("createRule: \"@request.auth.id != '' && user = @request.auth.id\"", self.text)

    def test_owner_cannot_be_changed_on_update(self):
        self.assertIn("@request.body.user:isset = false", self.text)

    def test_user_relation_is_required_and_cascades(self):
        self.assertRegex(self.text, r'name: "user", required: true')
        self.assertIn("cascadeDelete: true", self.text)

    def test_one_row_per_user(self):
        self.assertIn("CREATE UNIQUE INDEX idx_gba_collection_user ON gba_collection (user)", self.text)

    def test_data_has_a_size_limit(self):
        self.assertRegex(self.text, r'type: "json", name: "data"[^}]*maxSize: \d+')

    def test_no_other_app_collection_is_touched(self):
        self.assertNotIn("shiori", self.text.lower())
        for name in re.findall(r'findCollectionByNameOrId\("([^"]+)"\)', self.text):
            self.assertIn(name, ("users", "gba_collection"))


class SyncPageTest(unittest.TestCase):
    def test_only_the_pocketbase_server_is_contacted(self):
        self.assertIn('const PB_URL = "https://pb.bia.is";', SYNC)
        self.assertIn("connect-src 'self' https://pb.bia.is", SETTINGS)
        self.assertNotIn("http://", SYNC.replace("http://www.w3.org", ""))

    def test_ids_are_checked_before_use(self):
        self.assertIn("const ID_PATTERN = /^[a-z0-9][a-z0-9-]{0,199}$/;", SYNC)

    def test_the_password_is_never_stored(self):
        self.assertNotRegex(SYNC, r"localStorage\.setItem\([^)]*password")

    def test_the_token_is_sent_raw_and_only_to_the_server(self):
        self.assertIn("headers.Authorization = token;", SYNC)
        self.assertNotIn('Authorization = "Bearer', SYNC)


if __name__ == "__main__":
    unittest.main()

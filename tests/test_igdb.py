import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from gbalist import data, igdb
from gbalist.data import DataError

GAMES = [{"id": "zelda", "name": "The Legend of Zelda: The Minish Cap"},
         {"id": "pokemon", "name": "Pokémon Emerald"},
         {"id": "other-name", "name": "Western Title", "alt_names": "Titre japonais; Another One"},
         {"id": "twice", "name": "Twin"},
         {"id": "unknown", "name": "Nowhere to be found"},
         {"id": "ii", "name": "Saga II"}]
IGDB = [{"id": 1, "name": "The Legend of Zelda: The Minish Cap"},
        {"id": 2, "name": "Pokemon Emerald"},
        {"id": 3, "name": "Titre japonais"},
        {"id": 4, "name": "Twin"}, {"id": 5, "name": "Twin"},
        {"id": 6, "name": "Saga"}]


class Fake:
    """Answers like Twitch and IGDB."""

    def __init__(self, slow=0):
        self.asked, self.slow = [], slow

    def __call__(self, url, body, headers):
        if url == igdb.TOKEN_URL:
            return {"access_token": "token"}
        if self.slow:
            self.slow -= 1
            raise igdb.TooFast()
        endpoint = url[len(igdb.API):]
        self.asked.append((endpoint, body))
        if endpoint == "platforms":
            return [{"id": 24, "name": "Game Boy Advance"}]
        if endpoint == "games":
            offset = int(body.rsplit("offset ", 1)[1].rstrip(";"))
            return IGDB[offset:offset + igdb.PAGE]
        return [{"game_id": 1, "hastily": 36000, "normally": 54000, "completely": 72000, "count": 40},
                {"game_id": 2, "normally": 111600, "count": 9},
                {"game_id": 3, "count": 0}]


class DownloadTest(unittest.TestCase):
    def test_pages_and_retries(self):
        fake = Fake(slow=2)
        client = igdb.Client("id", "secret", sender=fake, pause=0)
        with mock.patch.object(igdb, "PAGE", 4):
            games, times = igdb.download(client)
        self.assertEqual([g["id"] for g in games], [1, 2, 3, 4, 5, 6])
        self.assertEqual(sorted(times), [1, 2, 3])
        self.assertEqual([e for e, _ in fake.asked].count("games"), 2)
        self.assertEqual(client.headers["Authorization"], "Bearer token")

    def test_gives_up_when_always_too_fast(self):
        client = igdb.Client("id", "secret", sender=Fake(slow=99), pause=0)
        with self.assertRaises(DataError):
            client.query("games", "")


class MatchTest(unittest.TestCase):
    def test_names_alternatives_and_ambiguity(self):
        found, ambiguous = igdb.match(GAMES, IGDB)
        self.assertEqual({k: v[0] for k, v in found.items()}, {"zelda": 1, "pokemon": 2, "other-name": 3})
        self.assertEqual(ambiguous, ["Twin"])

    def test_one_igdb_game_for_two_rows(self):
        games = [{"id": "x", "name": "Same"}, {"id": "y", "name": "Else", "alt_names": "Same"}]
        found, ambiguous = igdb.match(games, [{"id": 1, "name": "Same"}])
        self.assertEqual(list(found), ["x"])
        self.assertEqual(ambiguous, ["Else"])

    def test_rows_are_in_hours_and_can_be_loaded(self):
        times = {1: {"game_id": 1, "hastily": 36000, "normally": 54000, "count": 40}, 3: {"count": 0}}
        rows, report = igdb.rows_for(GAMES, IGDB, times)
        self.assertEqual(report["timed"], 1)
        self.assertEqual((rows[0]["time_hastily"], rows[0]["time_normally"], rows[0]["time_completely"]),
                         (10.0, 15.0, ""))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "durations.csv"
            igdb.save(rows, path)
            games = [dict(g) for g in GAMES]
            self.assertEqual(data.apply_durations(games, data.read_csv(path)), [])
            self.assertEqual((games[0]["time_normally"], games[0]["time_count"]), (15, 40))
            self.assertNotIn("time_completely", games[0])
            with self.assertRaises(DataError):
                igdb.save([], path)
            self.assertTrue(path.exists())


class SendTest(unittest.TestCase):
    def failure(self, error):
        with mock.patch("urllib.request.urlopen", side_effect=error):
            igdb.send(igdb.TOKEN_URL, "client_secret=hidden", {})

    def test_errors_are_explained_without_the_secret(self):
        refused = urllib.error.HTTPError(igdb.TOKEN_URL, 403, "Forbidden", {}, None)
        with self.assertRaisesRegex(DataError, "403") as caught:
            self.failure(refused)
        self.assertNotIn("hidden", str(caught.exception))
        with self.assertRaises(igdb.TooFast):
            self.failure(urllib.error.HTTPError(igdb.API, 429, "Too Many Requests", {}, None))
        with self.assertRaisesRegex(DataError, "injoignable"):
            self.failure(urllib.error.URLError("no network"))


class CredentialsTest(unittest.TestCase):
    def test_file_or_environment(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict("os.environ", {}, clear=True):
            path = Path(folder) / "igdb.json"
            with self.assertRaises(DataError):
                igdb.credentials(path)
            path.write_text(json.dumps({"client_id": "a", "client_secret": "b"}))
            self.assertEqual(igdb.credentials(path), ("a", "b"))
            path.write_text("[]")
            with self.assertRaises(DataError):
                igdb.credentials(path)


if __name__ == "__main__":
    unittest.main()

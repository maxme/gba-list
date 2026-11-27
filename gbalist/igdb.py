"""Playing times from IGDB (https://api-docs.igdb.com), free for non-commercial use.

IGDB gives, in seconds: "hastily" (to the credits, skipping extras), "normally"
(with some extras), "completely" (everything), and the number of submissions.
The times belong to a game, whatever the console it was played on.
"""
import csv
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from . import data
from .data import DataError
from .scores import fold

CREDENTIALS = data.ROOT / "secrets" / "igdb.json"
TOKEN_URL = "https://id.twitch.tv/oauth2/token"
API = "https://api.igdb.com/v4/"
PLATFORM = "Game Boy Advance"
FIELDS = ("id", "name", "igdb_id", "igdb_name") + data.DURATION_FIELDS + ("match",)
PAGE = 500  # the largest page IGDB accepts


class TooFast(Exception):
    """IGDB asked us to slow down."""


def credentials(path=None):
    path = path or CREDENTIALS
    client = os.environ.get("TWITCH_CLIENT_ID")
    secret = os.environ.get("TWITCH_CLIENT_SECRET")
    if not (client and secret) and path.exists():
        try:
            content = json.loads(path.read_text(encoding="utf-8"))
            client, secret = content["client_id"], content["client_secret"]
        except (ValueError, KeyError, TypeError):
            raise DataError(f"{path} doit contenir « client_id » et « client_secret » (voir le README)")
    if not (client and secret):
        raise DataError(f"Identifiants IGDB absents : créez {path} (voir « Durées de jeu » dans le README)")
    return client, secret


def send(url, body, headers):
    """POST `body` and return the decoded JSON answer."""
    request = urllib.request.Request(url, data=body.encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 429:
            raise TooFast()
        hint = " (identifiants refusés ?)" if error.code in (400, 401, 403) else ""
        # The request itself is not repeated: it may hold the secret.
        raise DataError(f"IGDB a répondu {error.code} {error.reason}{hint}")
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        raise DataError(f"IGDB injoignable : {getattr(error, 'reason', error)}")


class Client:
    def __init__(self, client_id, secret, sender=send, pause=0.3):
        self.sender, self.pause = sender, pause  # IGDB allows 4 requests a second
        answer = sender(TOKEN_URL, urllib.parse.urlencode(
            {"client_id": client_id, "client_secret": secret, "grant_type": "client_credentials"}),
            {"Content-Type": "application/x-www-form-urlencoded"})
        self.headers = {"Client-ID": client_id, "Authorization": "Bearer " + answer["access_token"],
                        "Accept": "application/json"}

    def query(self, endpoint, body):
        for attempt in range(5):
            time.sleep(self.pause * (attempt + 1))
            try:
                return self.sender(API + endpoint, body, self.headers)
            except TooFast:
                continue
        raise DataError("IGDB refuse les requêtes (trop nombreuses). Réessayez plus tard.")


def download(client):
    """(Game Boy Advance games of IGDB, {game id: times})."""
    platforms = client.query("platforms", f'fields id,name; where name = "{PLATFORM}";')
    if not platforms:
        raise DataError(f"Console « {PLATFORM} » introuvable dans IGDB")
    games, offset = [], 0
    while True:
        page = client.query("games", "fields id,name,alternative_names.name; "
                            f"where platforms = ({platforms[0]['id']}); sort id asc; "
                            f"limit {PAGE}; offset {offset};")
        games += page
        if len(page) < PAGE:
            break
        offset += PAGE
    times = {}
    ids = [g["id"] for g in games]
    for start in range(0, len(ids), PAGE):
        wanted = ",".join(map(str, ids[start:start + PAGE]))
        for row in client.query("game_time_to_beats", "fields game_id,hastily,normally,completely,count; "
                                f"where game_id = ({wanted}); limit {PAGE};"):
            kept = times.get(row["game_id"])
            if kept is None or row.get("count", 0) > kept.get("count", 0):
                times[row["game_id"]] = row
    return games, times


def title_key(text):
    """A title reduced to its words, to compare two spellings."""
    text = re.sub(r"\([^()]*\)", " ", fold(text)).replace("&", " and ")
    return "".join(w for w in re.findall(r"[^\W_]+", text) if w != "the")


def _index(pairs):
    index = {}
    for title, game_id in pairs:
        key = title_key(title)
        if key:
            index.setdefault(key, set()).add(game_id)
    return index


def match(games, igdb_games):
    """({our id: (IGDB id, how)}, [names left out because several games fit])."""
    names = _index((g.get("name", ""), g["id"]) for g in igdb_games)
    others = _index((a.get("name", ""), g["id"]) for g in igdb_games for a in g.get("alternative_names", []))
    found, ambiguous = {}, []
    for game in games:
        alternatives = [a for a in game.get("alt_names", "").split(";") if a.strip()]
        for how, titles, index in (("Nom", [game["name"]], names), ("Autre nom IGDB", [game["name"]], others),
                                   ("Autre nom de la liste", alternatives, names)):
            candidates = set()
            for title in titles:
                candidates |= index.get(title_key(title), set())
            if len(candidates) == 1:
                found[game["id"]] = (candidates.pop(), how)
            elif candidates:
                ambiguous.append(game["name"])
            else:
                continue
            break
    # One IGDB game cannot stand for two rows, unless a single row has its exact name.
    claims = {}
    for game_id, (igdb_id, how) in found.items():
        claims.setdefault(igdb_id, []).append((game_id, how))
    for claimants in claims.values():
        if len(claimants) > 1:
            exact = [c for c in claimants if c[1] == "Nom"]
            for game_id, _ in claimants:
                if len(exact) != 1 or game_id != exact[0][0]:
                    del found[game_id]
                    ambiguous.append(next(g["name"] for g in games if g["id"] == game_id))
    return found, ambiguous


def rows_for(games, igdb_games, times):
    found, ambiguous = match(games, igdb_games)
    titles = {g["id"]: g.get("name", "") for g in igdb_games}
    hours = lambda seconds: round(seconds / 3600, 1) if seconds else ""
    rows = []
    for game in games:
        if game["id"] not in found:
            continue
        igdb_id, how = found[game["id"]]
        entry = times.get(igdb_id)
        if not entry:
            continue
        values = (hours(entry.get("hastily")), hours(entry.get("normally")), hours(entry.get("completely")))
        if not any(values):
            continue
        rows.append(dict(zip(FIELDS, (game["id"], game["name"], igdb_id, titles[igdb_id], *values,
                                      entry.get("count", ""), how))))
    report = {"games": len(games), "matched": len(found), "timed": len(rows), "ambiguous": ambiguous}
    return rows, report


def save(rows, path):
    if not rows:
        raise DataError("Aucune durée trouvée : le fichier existant est gardé.")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = str(path) + ".tmp"
    with open(temporary, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    os.replace(temporary, path)

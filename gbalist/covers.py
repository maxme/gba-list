"""American and European box art of each game, from libretro-thumbnails.

The Japanese box art comes from data/covers_jp.csv (see data.py). For the other two
regions, libretro names its files "Title (USA).png" and "Title (Europe).png": a game
gets a file when its title matches exactly, whatever the revision ("(Rev 1)").
"""
import csv
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from . import data
from .data import DataError

TABLE = data.ROOT / "data" / "imported" / "covers_regions.csv"  # written by "fetch-covers"
IGDB_TABLE = data.ROOT / "data" / "imported" / "covers_igdb_jp.csv"  # Japanese covers from IGDB, same command
IGDB_IMAGE = "https://images.igdb.com/igdb/image/upload/t_cover_big/{}.jpg"
JAPAN = 3  # the region id of Japan in IGDB (see the "regions" endpoint)
TREE = "https://api.github.com/repos/libretro-thumbnails/Nintendo_-_Game_Boy_Advance/git/trees/master?recursive=1"
AGENT = "gbalist/1.0 (static list of Game Boy Advance games)"
FOLDER = "Named_Boxarts/"
REGION_TAGS = {"us": "(USA)", "eu": "(Europe)"}
FIELDS = ("id", "us", "eu")


def fetch_names(url=TREE):
    """The file names in Named_Boxarts, without the folder."""
    request = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            tree = json.loads(response.read().decode("utf-8")).get("tree", [])
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        raise DataError(f"GitHub injoignable : {getattr(error, 'reason', error)}")
    return sorted(item["path"][len(FOLDER):] for item in tree
                  if item.get("path", "").startswith(FOLDER) and item["path"].endswith(".png"))


def base_title(file_name):
    """"Super Puzzle Fighter II" for "Super Puzzle Fighter II (USA) (Rev 1).png"."""
    stem = file_name[:-4] if file_name.endswith(".png") else file_name
    return re.sub(r"( \([^)]*\))+$", "", stem)


def region_of(file_name):
    for region, tag in REGION_TAGS.items():
        if tag in file_name:
            return region
    return ""


def match(games, names):
    """Rows (id, us, eu): the file names to use, or "" when libretro has no such box."""
    by_title = {}
    for name in names:
        region = region_of(name)
        if region:
            found = by_title.setdefault(base_title(name), {})
            found.setdefault(region, name)  # names are sorted: the first revision wins
    rows = []
    for game in games:
        # The western picture the game already has tells the title; a Japanese one does not.
        source = game.get("cover_west_url") or game.get("cover_url") or ""
        if not source.startswith(data.IMAGES + FOLDER):
            continue
        title = base_title(urllib.parse.unquote(source[len(data.IMAGES + FOLDER):]))
        regions = by_title.get(title, {})
        if regions:
            rows.append({"id": game["id"], "us": regions.get("us", ""), "eu": regions.get("eu", "")})
    return rows


def igdb_japanese(games, client):
    """Rows (id, image_id): the Japanese cover IGDB gives a game that matches one of ours."""
    from . import igdb
    igdb_games, _ = igdb.download(client)
    found, _ = igdb.match(games, igdb_games)
    ours = {igdb_id: game_id for game_id, (igdb_id, _) in found.items()}
    localized = []
    keys = list(ours)
    for start in range(0, len(keys), 400):
        chunk = keys[start:start + 400]
        localized += client.query("game_localizations", f"fields game,cover.image_id; where region = {JAPAN} & "
                                  f"game = ({','.join(map(str, chunk))}); limit 500;")
    rows, seen = [], set()
    for entry in localized:
        game_id = ours.get(entry.get("game"))
        if entry.get("cover") and game_id and game_id not in seen:
            seen.add(game_id)
            rows.append({"id": game_id, "image_id": entry["cover"]["image_id"]})
    return rows


def save_igdb(rows, path=None):
    path = path or IGDB_TABLE
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=("id", "image_id"))
        writer.writeheader()
        writer.writerows(rows)


def save(rows, path=None):
    path = path or TABLE
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def load(path=None, igdb_path=None):
    """{game id: {"us": url, "eu": url, "jp": url}}: full picture addresses, missing regions left out."""
    path = path or TABLE
    covers = {}
    if path.exists():
        with path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                for region in ("us", "eu"):
                    if row.get(region):
                        covers.setdefault(row["id"], {})[region] = data.IMAGES + FOLDER + urllib.parse.quote(row[region])
    igdb_path = igdb_path or IGDB_TABLE
    if igdb_path.exists():
        with igdb_path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if row.get("image_id"):
                    covers.setdefault(row["id"], {})["jp"] = IGDB_IMAGE.format(row["image_id"])
    return covers

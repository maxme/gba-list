"""Load the games and apply the hand-made files in data/manual/."""
import csv
import json
from pathlib import Path
from urllib.parse import quote

from . import config

ROOT = Path(__file__).resolve().parent.parent
GAMES = ROOT / "data" / "games.json"
MANUAL = ROOT / "data" / "manual"
CORRECTIONS = MANUAL / "corrections.csv"
REVIEW = MANUAL / "match_review.csv"
COLLECTION = MANUAL / "collection.csv"
DURATIONS = ROOT / "data" / "imported" / "durations.csv"  # written by "fetch-durations"
DURATION_FIELDS = ("time_hastily", "time_normally", "time_completely", "time_count")
COVERS_JP = ROOT / "data" / "covers_jp.csv"  # Japanese box art: file names of libretro-thumbnails
IMAGES = "https://raw.githubusercontent.com/libretro-thumbnails/Nintendo_-_Game_Boy_Advance/master/"

INTEGER_FIELDS = {"metacritic", "gbamk2_score", "gbamk2_votes", "famitsu_ja", "max_players", "top250_rank",
                  "time_count"}
DECIMAL_FIELDS = {"gamekult", "gamekult_other", "time_hastily", "time_normally", "time_completely"}
TEXT_FIELDS = {
    "name", "french_title", "type", "first_release", "publisher", "regions", "alt_names", "developer",
    "cover_url", "cover_jp_url", "snapshot_url", "summary", "director", "composer", "designer", "writer", "producer", "series",
    "gamekult_other_platform", "release_jp", "release_na", "release_eu", "release_au",
    "flag_jp", "flag_na", "flag_eu", "flag_au", "flag_kr", "metacritic_source", "metacritic_url",
    "wikipedia_url", "wikipedia_cover_url", "image_match", "developer_source", "gamekult_title",
    "gamekult_url", "gbamk2_title", "gbamk2_url", "gbamk2_match", "famitsu_ja_url", "notes", "genre_detail",
    "type_source", "credits_source", "summary_url", "wikipedia_fr_url", "french_title_source",
}

# What a verdict does to the match column.
REVIEW_KINDS = {
    "cover": {"field": "image_match", "matched": "cover_url",
              "ok": "Approximate, checked", "probable": "Approximate, probable",
              "drop": ("cover_url", "snapshot_url", "image_match")},
    "gbamk2": {"field": "gbamk2_match", "matched": "gbamk2_title",
               "ok": "Approximate title, checked", "probable": "Approximate title, probable",
               "drop": ("gbamk2_score", "gbamk2_votes", "gbamk2_title", "gbamk2_url", "gbamk2_match")},
}


class DataError(Exception):
    """A problem in one of the data files, with a message meant for the user."""


def read_csv(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def load_raw(path=GAMES):
    with open(path, encoding="utf-8") as handle:
        games = json.load(handle)
    ids = [g["id"] for g in games]
    if len(ids) != len(set(ids)):
        raise DataError("Des identifiants sont en double dans " + str(path))
    return games


def apply_corrections(games, rows):
    by_id = {g["id"]: g for g in games}
    for line, row in enumerate(rows, start=2):
        where = f"corrections.csv, ligne {line}"
        game_id, field = (row.get("id") or "").strip(), (row.get("field") or "").strip()
        value = (row.get("value") or "").strip()
        if not game_id and not field:
            continue
        if game_id not in by_id:
            raise DataError(f"{where} : identifiant inconnu « {game_id} »")
        game = by_id[game_id]
        if field.startswith("scores.") and len(field) > len("scores."):
            publication = field[len("scores."):]
            scores = game.setdefault("scores", {})
            if value:
                scores[publication] = value
            else:
                scores.pop(publication, None)
            continue
        if field not in TEXT_FIELDS | INTEGER_FIELDS | DECIMAL_FIELDS:
            raise DataError(f"{where} : champ inconnu « {field} »")
        if not value:
            game.pop(field, None)
            continue
        try:
            if field in INTEGER_FIELDS:
                game[field] = int(value)
            elif field in DECIMAL_FIELDS:
                number = float(value.replace(",", "."))
                game[field] = int(number) if number.is_integer() else number
            else:
                game[field] = value
        except ValueError:
            raise DataError(f"{where} : « {value} » n'est pas un nombre valable pour {field}")


def apply_review(games, rows):
    """Apply the verdicts on uncertain matches. Returns messages about stale rows."""
    by_id = {g["id"]: g for g in games}
    stale = []
    for line, row in enumerate(rows, start=2):
        where = f"match_review.csv, ligne {line}"
        game_id, kind = (row.get("id") or "").strip(), (row.get("kind") or "").strip()
        verdict = (row.get("verdict") or "").strip().lower()
        if kind not in REVIEW_KINDS:
            raise DataError(f"{where} : type inconnu « {kind} » (cover ou gbamk2)")
        if verdict not in ("ok", "probable", "wrong"):
            raise DataError(f"{where} : verdict « {verdict} » (ok, probable ou wrong)")
        if game_id not in by_id:
            raise DataError(f"{where} : identifiant inconnu « {game_id} »")
        game, rule = by_id[game_id], REVIEW_KINDS[kind]
        # A verdict only holds for the match that was looked at.
        if game.get(rule["matched"], "") != (row.get("matched") or "").strip():
            stale.append(f"{where} : l'association a changé depuis la vérification ({game_id})")
            continue
        if verdict == "wrong":
            for field in rule["drop"]:
                game.pop(field, None)
        else:
            game[rule["field"]] = rule[verdict]
    return stale


def apply_durations(games, rows):
    """Add the downloaded playing times. Returns messages about unusable rows."""
    by_id = {g["id"]: g for g in games}
    messages = []
    for line, row in enumerate(rows, start=2):
        game = by_id.get((row.get("id") or "").strip())
        if game is None:
            messages.append(f"durations.csv, ligne {line} : identifiant inconnu « {row.get('id')} », ignoré")
            continue
        for field in DURATION_FIELDS:
            value = (row.get(field) or "").strip()
            if not value:
                continue
            try:
                number = float(value)
            except ValueError:
                raise DataError(f"durations.csv, ligne {line} : « {value} » n'est pas un nombre")
            game[field] = int(number) if number.is_integer() else number
    return messages


def apply_japanese_covers(games, rows):
    """Note the Japanese box art of each game. Returns messages about unusable rows."""
    by_id = {g["id"]: g for g in games}
    messages = []
    for line, row in enumerate(rows, start=2):
        game = by_id.get((row.get("id") or "").strip())
        name = (row.get("file") or "").strip()
        if game is None:
            messages.append(f"covers_jp.csv, ligne {line} : identifiant inconnu « {row.get('id')} », ignoré")
        elif name:
            game["cover_jp_url"] = IMAGES + "Named_Boxarts/" + quote(name) + ".png"
    return messages


def choose_covers(games, chosen_by_hand=frozenset()):
    """Show the Japanese box art when there is one (see config.JAPANESE_COVERS).

    "cover_url" is the picture shown; the other one stays in "cover_west_url" or
    "cover_jp_url". A cover you set yourself in corrections.csv is left as it is.
    """
    for game in games:
        japanese = game.get("cover_jp_url")
        if game["id"] in chosen_by_hand:
            game.pop("cover_jp_url", None)
            continue
        if not japanese:
            continue
        western = game.get("cover_url")
        if western and western != japanese:
            game["cover_west_url"] = western
        if config.JAPANESE_COVERS:
            game["cover_url"] = japanese


def load_games():
    """Games ready to be written, plus a list of warnings."""
    games = load_raw()
    warnings = apply_durations(games, read_csv(DURATIONS))
    warnings += apply_japanese_covers(games, read_csv(COVERS_JP))
    corrections = read_csv(CORRECTIONS)
    apply_corrections(games, corrections)  # your corrections have the last word
    warnings += apply_review(games, read_csv(REVIEW))
    choose_covers(games, {(row.get("id") or "").strip() for row in corrections
                          if (row.get("field") or "").strip() == "cover_url"})
    return games, warnings

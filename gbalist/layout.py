"""Which columns each sheet has, and in which order."""
from xlsxwriter.utility import xl_col_to_name

from . import config
from .collection import HEADERS

# Playing times downloaded from IGDB (see igdb.py).
DURATION_COLUMNS = (("time_hastily", "Durée rapide (h)", 9), ("time_normally", "Durée normale (h)", 9),
                    ("time_completely", "Durée 100 % (h)", 9), ("time_count", "Votes durée", 7))
DURATION_KEYS = tuple(key for key, _, _ in DURATION_COLUMNS)

# (key, title, width). Keys of the source columns are the publication names.
ESSENTIAL_COLUMNS = (
    [("cover", "Jaquette", 18), ("snapshot", "Écran", 18), ("name", "Nom", 30), ("french_title", "Titre français", 26),
     ("type", "Type", 15), ("year", "Année", 7)] + list(DURATION_COLUMNS)
    + [("average", "Note moyenne (/100)", 10), ("count", "Nb de notes", 7),
     ("owned", HEADERS["owned"], 9), ("finished", HEADERS["finished"], 9), ("wishlist", HEADERS["wishlist"], 8),
     ("my_rating", HEADERS["my_rating"], 9), ("value", HEADERS["value"], 9), ("summary", "Résumé", 90)]
    + [(source, source + " /100", 11) for source in config.MAIN_SOURCES]
    + [("other_mean", "Autres (moyenne /100)", 11), ("other_count", "Autres (nombre)", 9), ("id", "ID", 24)]
)
E = {key: position for position, (key, _, _) in enumerate(ESSENTIAL_COLUMNS)}
MINE = ("owned", "finished", "wishlist", "my_rating", "value")


# (title, key, width, kind)
DETAIL_COLUMNS = [
    ("Name", "name", 34, "name"), ("French title", "french_title", 30, "text"), ("Game type", "type", 17, "mid"),
    ("Top 250 rank", "top250_rank", 8, "mid"), ("First release", "first_release", 13, "mid"), ("Year", "year", 7, "year"),
    ("Publisher", "publisher", 24, "text"), ("Regions released", "regions", 16, "mid"),
    ("Alternative names", "alt_names", 40, "text"), ("Developer", "developer", 24, "text"),
    ("Cover art", "cover_url", 14, "picture"), ("Screenshot", "snapshot_url", 18, "picture"),
    ("Summary (French)", "summary", 82, "text"), ("Director", "director", 20, "text"), ("Composer", "composer", 24, "text"),
    ("Designer", "designer", 20, "text"), ("Writer", "writer", 20, "text"), ("Producer", "producer", 20, "text"),
    ("Series", "series", 22, "text"), ("Max players", "max_players", 8, "mid"),
    ("Metacritic (/100)", "metacritic", 11, "number"), ("Gamekult score (/10)", "gamekult", 11, "number"),
    ("Gamekult, other platform (/10)", "gamekult_other", 13, "mid"),
    ("Gamekult other platform", "gamekult_other_platform", 12, "mid"),
    ("GBAmk2 players (/100)", "gbamk2_score", 11, "number"), ("GBAmk2 votes", "gbamk2_votes", 8, "mid"),
    ("Famitsu from Japanese Wikipedia (/40)", "famitsu_ja", 14, "number"),
    ("GameRankings", "GameRankings", 13, "score"), ("IGN", "IGN", 11, "score"), ("GameSpot", "GameSpot", 11, "score"),
    ("Famitsu", "Famitsu", 15, "score"), ("Nintendo Power", "Nintendo Power", 12, "score"),
    ("Game Informer", "Game Informer", 12, "score"), ("Other scores", "other", 50, "other"),
    ("Japan release", "release_jp", 13, "mid"), ("North America release", "release_na", 13, "mid"),
    ("Europe / PAL release", "release_eu", 15, "mid"), ("Australia release", "release_au", 13, "mid"),
    ("JP", "flag_jp", 6, "mid"), ("NA", "flag_na", 6, "mid"), ("EU/PAL", "flag_eu", 8, "mid"), ("AU", "flag_au", 6, "mid"),
    ("KR", "flag_kr", 6, "mid"), ("Metacritic score from", "metacritic_source", 17, "mid"),
    ("Metacritic page", "metacritic_url", 13, "link:Metacritic"), ("Wikipedia page", "wikipedia_url", 13, "link:Wikipedia"),
    ("Full-size cover", "cover_url", 13, "link:Image"), ("Full-size screenshot", "snapshot_url", 13, "link:Image"),
    ("Wikipedia cover", "wikipedia_cover_url", 13, "link:Image"), ("Image match", "image_match", 20, "mid"),
    ("Developer from", "developer_source", 20, "mid"), ("Gamekult title", "gamekult_title", 30, "text"),
    ("Gamekult page", "gamekult_url", 11, "link:Gamekult"), ("Japanese title (GBAmk2)", "gbamk2_title", 34, "text"),
    ("GBAmk2 page", "gbamk2_url", 11, "link:GBAmk2"), ("GBAmk2 match", "gbamk2_match", 18, "mid"),
    ("Japanese Wikipedia page", "famitsu_ja_url", 12, "link:Wikipedia"), ("Notes", "notes", 48, "text"),
    ("Genre detail", "genre_detail", 30, "text"), ("Type from", "type_source", 22, "mid"),
    ("Credits from", "credits_source", 24, "text"), ("Summary source", "summary_url", 13, "link:Wikipedia"),
    ("French Wikipedia", "wikipedia_fr_url", 13, "link:Wikipedia"),
    ("French title source", "french_title_source", 22, "mid"),
    ("Western cover", "cover_west_url", 13, "link:Image"),
]


def detail_columns():
    return [c for c in DETAIL_COLUMNS if config.DETAILS_PICTURES or c[3] != "picture"]


TOP_COLUMNS = (("Rank", 6), ("Cover art", 14), ("Name", 30), ("French title", 28), ("Game type", 16), ("Year", 7),
               ("Metacritic (/100)", 10), ("Gamekult (/10)", 10), ("GBAmk2 players (/100)", 11), ("Famitsu (/40)", 10),
               ("Summary (French)", 92), ("Developer", 22), ("Composer", 24))


def column_range(sheet, position, rows):
    letter = xl_col_to_name(position)
    return f"'{sheet}'!{letter}2:{letter}{rows + 1}"

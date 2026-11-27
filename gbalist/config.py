"""Réglages que l'on peut modifier sans toucher au reste du code."""

# Colonnes de notes de la feuille "Essentiel", dans l'ordre.
# Toutes les autres publications sont regroupées dans "Autres (moyenne)".
MAIN_SOURCES = ("Metacritic", "GameRankings", "IGN", "GameSpot", "Famitsu",
                "Nintendo Power", "Game Informer", "Gamekult", "GBAmk2")

# True : la jaquette japonaise est affichée quand elle existe (data/covers_jp.csv).
# False : la jaquette américaine ou européenne.
JAPANESE_COVERS = True

# Publications de la feuille "Détails" qui ont leur propre colonne.
DETAIL_SCORE_COLUMNS = ("GameRankings", "IGN", "GameSpot", "Famitsu", "Nintendo Power", "Game Informer")

# Note des joueurs GBAmk2 : ignorée dans la moyenne en dessous de ce nombre de votes.
GBAMK2_MIN_VOTES = 3

# Publications à ne pas compter dans la moyenne, par exemple {"GameRankings"}.
EXCLUDED_SOURCES = frozenset()

# Une même publication écrite de plusieurs façons ne doit compter qu'une fois.
PUBLICATION_ALIASES = {
    "Jeuxvideo": "Jeuxvideo.com",
    "Play Magazine": "Play",
    "Official Nintendo Magazine": "Nintendo Official Magazine",
    "Nintendo Official Magazine UK": "Nintendo Official Magazine",
    "NintenDojo": "Nintendojo",
    "GameMaster": "GamesMaster",
    "Game Boy Extreme": "Game Boy Xtreme",
}

# Mentions indiquant qu'une note concerne un autre support : la note est ignorée.
OTHER_PLATFORMS = ("wiiu", "wii u", "mobile", "e-reader", "gen", "32x")

# Mentions indiquant une réédition ou un second test : ignorés s'il existe une autre note.
REVISIT_MARKERS = ("2013", "rehash")

# Notes en lettres, converties sur 100.
LETTER_GRADES = {"A+": 97, "A": 93, "A-": 90, "B+": 87, "B": 83, "B-": 80, "C+": 77, "C": 73, "C-": 70,
                 "D+": 67, "D": 63, "D-": 60, "F": 40}

# True pour afficher aussi les images dans "Détails" (double le nombre d'images à charger).
DETAILS_PICTURES = False

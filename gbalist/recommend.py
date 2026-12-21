"""The data the suggestions on « Ma collection » run on: data/recommend.json, one record per game.

It is written with the site from data/games.json. Only what the recommenders read is kept, so the page
does not load the whole file. Fields of games.json left out here: the durations (not in games.json, they
come from IGDB and the sheet), the notes, the review sources (Gamekult, GBAmk2, Metacritic, ...), the
regions and flags, the cover and screenshot links (the page reads them from data/extra.json), the
composer, director, designer, writer and producer credits, and the Japanese release dates.
"""
import json

from .scores import summarise


def record(game):
    year = str(game.get("first_release") or "")[:4]
    return {
        "id": game["id"],
        "name": game["name"],
        "french": game.get("french_title") or "",
        "type": game.get("type") or "",
        "genre": game.get("genre_detail") or "",
        "year": int(year) if year.isdigit() else None,
        "publisher": game.get("publisher") or "",
        "developer": game.get("developer") or "",
        "series": game.get("series") or "",
        "players": game.get("max_players"),
        "score": summarise(game)["average"],
        "summary": game.get("summary") or "",
    }


def dump(games):
    return json.dumps([record(game) for game in games], ensure_ascii=False, separators=(",", ":"))

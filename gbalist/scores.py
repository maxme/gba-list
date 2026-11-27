"""Turn the many ways a score is written into a number out of 100."""
import math
import re
import unicodedata

from . import config

_REVIEW_COUNT = re.compile(r"\(\s*(?:based on\s+)?\d+\s+reviews?\s*\)\s*:?", re.IGNORECASE)
_FRACTION = re.compile(r"(\d+(?:\.\d+)?)\s*(?:/|out of\b|of\b)\s*(\d+(?:\.\d+)?)", re.IGNORECASE)
_PERCENT = re.compile(r"(\d+(?:\.\d+)?)\s*%")
_PARENTHESIS = re.compile(r"\(([^()]*)\)")


def fold(text):
    """Lower case without accents."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()


def round_half_up(value, digits=0):
    """Round like a spreadsheet does (halves go up; values here are never negative)."""
    factor = 10 ** digits
    result = math.floor(value * factor + 0.5 + 1e-9) / factor
    return int(result) if digits == 0 else result


def _mean(values):
    return sum(values) / len(values)


def _value_of(segment):
    """Score out of 100 held by one segment, or None."""
    if "recommend" in segment.lower():  # share of critics recommending, not a score
        return None
    percent = _PERCENT.search(segment)
    if percent:
        number = float(percent.group(1))
        return number if number <= 100 else None
    # Several fractions are the marks of several reviewers.
    marks = [float(a) / float(b) * 100 for a, b in _FRACTION.findall(segment) if 0 < float(b) and float(a) <= float(b)]
    if marks:
        return _mean(marks)
    letter = _PARENTHESIS.sub("", segment).strip().replace("−", "-").replace("–", "-")
    return config.LETTER_GRADES.get(letter)


def _qualifiers(segment):
    """What a segment says it is about: '(Ruby)' or a 'WIIU :' prefix."""
    found = [q.strip() for q in _PARENTHESIS.findall(segment) if q.strip()]
    prefix = re.match(r"\s*([A-Za-z0-9 ]+?)\s+:\s", segment)
    if prefix:
        found.append(prefix.group(1))
    return found


def _is_other_platform(qualifier):
    parts = [p.strip() for p in fold(qualifier).split(",")]
    return any(p in config.OTHER_PLATFORMS for p in parts)


def _names_this_game(qualifier, game_name):
    """True when a version label such as 'Blue Moon' or 'SH' points at this row."""
    words = re.findall(r"[a-z0-9]+", fold(game_name))
    wanted = re.findall(r"[a-z0-9]+", fold(qualifier))
    if not wanted:
        return False
    if all(w in words for w in wanted):
        return True
    if len(wanted) == 1 and len(wanted[0]) == 2 and qualifier.strip().isupper():  # initials: SH, SW
        initials = {a[0] + b[0] for a, b in zip(words, words[1:])}
        return wanted[0] in initials
    return False


def normalise(text, game_name=""):
    """Return the score written in `text` out of 100, or None if there is none."""
    if not text:
        return None
    candidates = []  # (value, qualifiers)
    for segment in str(text).split(";"):
        segment = _REVIEW_COUNT.sub(" ", segment).strip()
        value = _value_of(segment)
        if value is None:
            continue
        qualifiers = _qualifiers(segment)
        if any(_is_other_platform(q) for q in qualifiers):
            continue
        candidates.append((value, qualifiers))
    if not candidates:
        return None
    first_reviews = [c for c in candidates if not any(fold(q) in config.REVISIT_MARKERS for q in c[1])]
    candidates = first_reviews or candidates
    matching = [c for c in candidates if any(_names_this_game(q, game_name) for q in c[1])]
    candidates = matching or candidates
    return _mean([value for value, _ in candidates])


def famitsu_out_of_40(game):
    """Famitsu total: Japanese Wikipedia first, then the English figure."""
    if game.get("famitsu_ja") is not None:
        return game["famitsu_ja"]
    text = game.get("scores", {}).get("Famitsu", "")
    total = re.search(r"(\d+)\s*(?:/|of)\s*40", text)
    if total:
        return int(total.group(1))
    marks = re.findall(r"(\d+)\s*/\s*10(?!\d)", text)
    if len(marks) == 4:
        return sum(map(int, marks))
    return None


def source_scores(game):
    """All usable scores of one game.

    Returns (main, others): `main` maps a column of MAIN_SOURCES to a value out
    of 100; `others` maps every remaining publication to a value out of 100.
    Each publication appears once.
    """
    name = game.get("name", "")
    published = game.get("scores", {})
    main = {}

    if game.get("metacritic") is not None:
        main["Metacritic"] = float(game["metacritic"])
    for publication in ("GameRankings", "IGN", "GameSpot", "Nintendo Power", "Game Informer"):
        value = normalise(published.get(publication), name)
        if value is not None:
            main[publication] = value
    if game.get("famitsu_ja") is not None:
        main["Famitsu"] = game["famitsu_ja"] / 40 * 100
    else:
        value = normalise(published.get("Famitsu"), name)
        if value is not None:
            main["Famitsu"] = value
    if game.get("gamekult") is not None:
        main["Gamekult"] = game["gamekult"] * 10.0
    else:
        value = normalise(published.get("Gamekult"), name)
        if value is not None:
            main["Gamekult"] = value
    if game.get("gbamk2_score") is not None and (game.get("gbamk2_votes") or 0) >= config.GBAMK2_MIN_VOTES:
        main["GBAmk2"] = float(game["gbamk2_score"])

    grouped = {}
    for publication, text in published.items():
        if publication in config.MAIN_SOURCES:
            continue
        value = normalise(text, name)
        if value is not None:
            grouped.setdefault(config.PUBLICATION_ALIASES.get(publication, publication), []).append(value)
    others = {publication: _mean(values) for publication, values in grouped.items()}

    excluded = config.EXCLUDED_SOURCES
    main = {k: round_half_up(v, 1) for k, v in main.items() if k not in excluded}
    others = {k: v for k, v in others.items() if k not in excluded}
    return main, others


def summarise(game):
    """The figures written in the "Essentiel" sheet, computed the way the formula does."""
    main, others = source_scores(game)
    other_mean = round_half_up(_mean(list(others.values())), 2) if others else None
    count = len(main) + len(others)
    average = None
    if count:
        total = sum(main.values()) + (other_mean or 0) * len(others)
        average = round_half_up(total / count)
    return {"main": main, "other_mean": other_mean, "other_count": len(others) or None,
            "count": count or None, "average": average}

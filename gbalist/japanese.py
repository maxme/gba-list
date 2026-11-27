"""Japanese titles, from Wikidata (CC0), through the Wikipedia article of each game.

Each game's English Wikipedia article gives its Wikidata item; that item's Japanese
label is the title as printed in Japan. A title is kept only when it contains
kana or kanji, so that a Latin label is never shown as a Japanese one.
"""
import csv
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from . import data
from .data import DataError

TITLES = data.ROOT / "data" / "imported" / "japanese_titles.csv"  # written by "fetch-japanese"
WIKIPEDIA = "https://en.wikipedia.org/w/api.php"
WIKIDATA = "https://www.wikidata.org/w/api.php"
AGENT = "gbalist/1.0 (static list of Game Boy Advance games)"
BATCH = 50  # the most titles the APIs take per request
NOT_A_GAME = re.compile(r"developer|company|publisher|studio|manufacturer|maker", re.IGNORECASE)
MANUAL = data.MANUAL / "japanese_titles.csv"  # your own titles, which win over the fetched ones
JAPANESE = re.compile(r"[぀-ヿ㐀-䶿一-鿿ｦ-ﾟ]")
FIELDS = ("id", "japanese_title", "wikidata")


def article_title(url):
    """"Advance Wars" for https://en.wikipedia.org/wiki/Advance_Wars, or "" when the link is not one."""
    parts = urllib.parse.urlsplit(url or "")
    if parts.scheme != "https" or parts.netloc != "en.wikipedia.org" or not parts.path.startswith("/wiki/"):
        return ""
    return urllib.parse.unquote(parts.path[len("/wiki/"):]).replace("_", " ")


def get(url, params, pause=1.0, tries=4):
    """One API call, returned as JSON. A short pause keeps the requests polite; a refused one is retried later."""
    query = urllib.parse.urlencode({**params, "format": "json", "maxlag": 5})
    request = urllib.request.Request(f"{url}?{query}", headers={"User-Agent": AGENT})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                body = json.loads(response.read().decode("utf-8"))
            if body.get("error", {}).get("code") != "maxlag":
                time.sleep(pause)
                return body
            wait = 10
        except urllib.error.HTTPError as error:
            if error.code not in (429, 503) or attempt == tries - 1:
                raise DataError(f"Wikipédia ou Wikidata a refusé la requête : {error.code}")
            wait = int(error.headers.get("Retry-After") or 30)
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            raise DataError(f"Wikipédia ou Wikidata injoignable : {getattr(error, 'reason', error)}")
        time.sleep(wait)
    raise DataError("Wikipédia ou Wikidata est surchargé. Réessayez plus tard.")


def articles_to_items(titles, get=get):
    """Map each article title to its Wikidata item (Q…), after redirects and normalisation."""
    items = {}
    for start in range(0, len(titles), BATCH):
        chunk = titles[start:start + BATCH]
        # No redirects: an article that only redirects (to a developer, say) is another subject.
        body = get(WIKIPEDIA, {"action": "query", "titles": "|".join(chunk), "prop": "pageprops"})
        query = body.get("query", {})
        # The API may rename a title (underscores, capitals): follow that renaming back to ours.
        final = {title: title for title in chunk}
        for step in query.get("normalized", []):
            for original, now in final.items():
                if now == step["from"]:
                    final[original] = step["to"]
        pages = {page.get("title"): page.get("pageprops", {}) for page in query.get("pages", {}).values()}
        for original, now in final.items():
            props = pages.get(now, {})
            # A company or studio page is not a game page, even when a game article leads to it.
            if props.get("wikibase_item") and not NOT_A_GAME.search(props.get("wikibase-shortdesc", "")):
                items[original] = props["wikibase_item"]
    return items


def japanese_labels(item_ids, get=get):
    """Japanese label of each Wikidata item that has one written in kana or kanji."""
    labels = {}
    unique = sorted(set(item_ids))
    for start in range(0, len(unique), BATCH):
        chunk = unique[start:start + BATCH]
        body = get(WIKIDATA, {"action": "wbgetentities", "ids": "|".join(chunk), "props": "labels",
                              "languages": "ja"})
        for item, entity in body.get("entities", {}).items():
            value = entity.get("labels", {}).get("ja", {}).get("value", "")
            if JAPANESE.search(value):
                labels[item] = value
    return labels


# Wikidata adds the kind of item to the label of a disambiguated game: "テニスの王子様 (ゲーム)".
DISAMBIGUATION = re.compile(r"\s*[（(](ゲーム|ビデオゲーム|video game|game)[)）]$", re.IGNORECASE)


def clean(title):
    return DISAMBIGUATION.sub("", title).strip()


def find(games, get=get):
    """Rows (id, japanese_title, wikidata) for the games whose article gives a Japanese title."""
    wanted = {}
    for game in games:
        title = article_title(game.get("wikipedia_url"))
        if title:
            wanted[game["id"]] = title
    items = articles_to_items(sorted(set(wanted.values())), get)
    labels = japanese_labels(items.values(), get)
    rows = []
    for game_id, title in sorted(wanted.items()):
        item = items.get(title)
        if item in labels:
            rows.append({"id": game_id, "japanese_title": clean(labels[item]), "wikidata": item})
    return rows


def save(rows, path=None):
    path = path or TITLES
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def load(path=None, manual=None):
    """{game id: Japanese title}: the fetched titles, corrected by data/manual/japanese_titles.csv.

    A line with an empty japanese_title removes the fetched title of that game.
    """
    path = path or TITLES
    titles = {}
    if path.exists():
        with path.open(encoding="utf-8", newline="") as handle:
            titles = {row["id"]: row["japanese_title"] for row in csv.DictReader(handle) if row.get("japanese_title")}
    manual = manual or MANUAL
    if manual.exists():
        with manual.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if row.get("id"):
                    if row.get("japanese_title"):
                        titles[row["id"]] = row["japanese_title"]
                    else:
                        titles.pop(row["id"], None)
    return titles

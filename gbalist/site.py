"""Make the web site: static pages that read a published tab of the Google Sheet.

Only a "Public" tab is meant to be published: it repeats "Essentiel" without your
columns. Nothing of collection.csv goes into the site.
"""
import csv
import datetime
import io
import json
import re
import shutil
import urllib.error
import urllib.request
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from . import config, data, recommend
from .collection import HEADERS, OTHER_TITLES
from .data import DataError
from .layout import ESSENTIAL_COLUMNS, MINE
from .scores import summarise
from .workbook import data_cells

WEB = data.ROOT / "web"
OUTPUT = data.ROOT / "site"
SETTINGS = data.MANUAL / "site.json"
# A list of what may be public: any other column, yours included, stays private.
PUBLIC = tuple((key, title) for key, title, _ in ESSENTIAL_COLUMNS if key not in MINE + ("cover", "snapshot"))
PRIVATE_TITLES = set(HEADERS.values()) | set(OTHER_TITLES)


def tab_formula(rows):
    """Formula to type in cell A1 of the "Public" tab."""
    titles = "|".join(title for _, title in PUBLIC)
    return (f'=FILTER(Essentiel!1:{rows + 1}, '
            f'ISNUMBER(MATCH(Essentiel!1:1, SPLIT("{titles}", "|"), 0)))')


def _download(url):
    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            return response.read().decode("utf-8-sig", errors="replace")
    except (urllib.error.URLError, TimeoutError) as error:
        raise DataError(f"Lien injoignable : {getattr(error, 'reason', error)}")


def _header(text):
    return [title.strip() for title in next(csv.reader(io.StringIO(text)), [])]


def check_link(url, download=_download):
    """Refuse a link that would not work, or that shows your columns."""
    parts = urlsplit(url.strip())
    query = parse_qsl(parts.query)
    if not (parts.scheme == "https" and parts.netloc == "docs.google.com"
            and re.fullmatch(r"/spreadsheets/d/e/[\w-]+/pub", parts.path) and ("output", "csv") in query):
        raise DataError("Ce n'est pas un lien de publication CSV. Dans Google Sheets : Fichier › Partager › "
                        "Publier sur le Web, onglet « Public », format CSV. Le lien contient « /d/e/ » et "
                        "finit par « output=csv ».")

    def refuse_private(header, what):
        private = sorted(PRIVATE_TITLES & set(header))
        if private:
            raise DataError(f"{what} montre vos colonnes personnelles ({', '.join(private)}). Dans « Publier sur "
                            "le Web », arrêtez la publication, puis publiez seulement l'onglet « Public ».")

    header = _header(download(url.strip()))
    refuse_private(header, "Ce lien")
    if "ID" not in header or "Nom" not in header:
        raise DataError("Le lien ne donne pas les colonnes attendues. L'onglet « Public » affiche-t-il bien la "
                        "liste (et pas une erreur) ? La publication peut mettre quelques minutes.")
    # Without a tab number the link gives the first published tab: "Essentiel" if everything was published.
    bare = urlunsplit(parts._replace(query=urlencode([(k, v) for k, v in query if k not in ("gid", "single")])))
    if bare != url.strip():
        try:
            first = _header(download(bare))
        except DataError:
            return  # nothing else is served
        refuse_private(first, "La publication")


def snapshot(games):
    """The public columns as CSV text, with the same titles as the sheet."""
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow([title for _, title in PUBLIC])
    for game in games:
        figures = summarise(game)
        cells = data_cells(game, figures)
        cells["average"], cells["count"] = figures["average"], figures["count"]
        writer.writerow(["" if cells.get(key) is None else cells.get(key) for key, _ in PUBLIC])
    return output.getvalue()


SUMMARIES = data.ROOT / "data" / "translations" / "summaries.json"


def load_summaries(path=None):
    """The translated summaries, by game id: {"en": ..., "ja": ..., "zh": ...}."""
    path = path or SUMMARIES
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def extras(games, titles=None, regions=None, summaries=None):
    """What the sheet does not hold in text: pictures, credits and article.

    Two covers, so that the page can switch: the western one (or the only one),
    then the Japanese one when it is a different picture.
    """
    short = lambda url: url[len(data.IMAGES):] if url.startswith(data.IMAGES) else url

    titles = titles or {}
    regions = regions or {}
    summaries = summaries or {}

    def entry(game):
        american = regions.get(game["id"], {}).get("us", "")
        european = regions.get(game["id"], {}).get("eu", "")
        first = game.get("cover_west_url") or game.get("cover_url") or game.get("cover_jp_url") or ""
        # Japanese: the libretro picture, else the one IGDB gives for this game.
        japanese = game.get("cover_jp_url") or regions.get(game["id"], {}).get("jp", "")
        return [short(first), short(game.get("snapshot_url") or ""),
                game.get("developer") or "", game.get("publisher") or "",
                game.get("summary_url") or game.get("wikipedia_url") or "",
                short(japanese) if japanese != first else "", titles.get(game["id"], ""),
                game.get("alt_names") or "", short(american), short(european)]

    # The translations come last, and only for the games that have some.
    return {g["id"]: entry(g) + ([summaries[g["id"]]] if g["id"] in summaries else []) for g in games}


MANIFEST = ".built-files.json"  # what the last build wrote, so the next one can remove what is gone


def _remove_previous(destination, keep):
    """Delete the files the last build wrote and this one does not; other files stay."""
    path = destination / MANIFEST
    try:
        previous = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    except (ValueError, OSError):
        previous = []
    for name in previous:
        if name in keep:
            continue
        target = destination / name
        target.unlink(missing_ok=True)
        for folder in target.parents:
            if folder == destination or any(folder.iterdir()):
                break
            folder.rmdir()


def build(games, destination, link="", today=None, titles=None, regions=None, summaries=None):
    """Write the site; other files of the folder (such as .git) are left alone."""
    if not WEB.is_dir():
        raise DataError(f"Dossier des pages introuvable : {WEB}")
    generated = {
        "data/snapshot.csv": snapshot(games),
        "data/extra.json": json.dumps({"built": (today or datetime.date.today()).isoformat(), "base": data.IMAGES,
                                       "japanese": config.JAPANESE_COVERS,
                                       "games": extras(games, titles, regions, load_summaries() if summaries is None else summaries)},
                                      ensure_ascii=False, separators=(",", ":")),
        "config.json": json.dumps({"csv": link}) + "\n",
        "data/recommend.json": recommend.dump(games),
        ".nojekyll": "",  # GitHub Pages: serve the files as they are
    }
    copied = sorted(path.relative_to(WEB).as_posix() for path in WEB.rglob("*") if path.is_file())
    written = sorted(set(copied) | set(generated) | {MANIFEST})
    _remove_previous(destination, set(written))
    shutil.copytree(WEB, destination, dirs_exist_ok=True)
    for name, text in generated.items():
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    (destination / MANIFEST).write_text(json.dumps(written, indent=2) + "\n", encoding="utf-8")
    return destination


def load_link(path=None):
    path = path or SETTINGS
    if not path.exists():
        return ""
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("csv", "")
    except (ValueError, AttributeError) as error:
        raise DataError(f"{path.name} illisible : {error}")


def save_link(link, path=None):
    path = path or SETTINGS
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"csv": link}, indent=2) + "\n", encoding="utf-8")

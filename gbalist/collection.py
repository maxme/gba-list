"""The personal tracking columns: data/manual/collection.csv."""
import csv
import os
import re
import shutil
from pathlib import Path

from .data import DataError, read_csv
from .scores import fold

FLAGS = ("owned", "finished", "wishlist")
INPUTS = FLAGS + ("my_rating", "value")  # "value": what the game is worth, in euros
FIELDS = ("id", "name") + INPUTS
# Column titles in the "Essentiel" sheet.
HEADERS = {"owned": "Possédé", "finished": "Terminé", "wishlist": "Envie", "my_rating": "Ma note (/10)",
           "value": "Cote (€)"}
# Other titles accepted by the import, for columns added by hand.
OTHER_TITLES = {"Maxime's score": "my_rating"}

_YES = {"oui", "o", "yes", "y", "x", "vrai", "true", "1"}
_NO = {"non", "n", "no", "faux", "false", "0"}


def parse_flag(value):
    """'Oui', 'Non' or ''. Raises ValueError for anything else."""
    if value is None:
        return ""
    if isinstance(value, bool):
        # An unticked Google Sheets checkbox means nothing was said.
        return "Oui" if value else ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    text = fold(str(value)).strip()
    if not text:
        return ""
    if text in _YES:
        return "Oui"
    if text in _NO:
        return "Non"
    raise ValueError(value)


def parse_rating(value):
    """A number between 0 and 10, or ''. Raises ValueError for anything else."""
    if value is None or isinstance(value, bool):
        if value is None:
            return ""
        raise ValueError(value)
    if isinstance(value, (int, float)):
        number = float(value)
    else:
        text = re.sub(r"\s*/\s*10$", "", str(value).strip()).replace(",", ".")
        if not text:
            return ""
        number = float(text)
    if not 0 <= number <= 10:
        raise ValueError(value)
    return str(int(number)) if number.is_integer() else str(number)


def parse_money(value):
    """A positive amount in euros, or ''. Raises ValueError for anything else."""
    if value is None:
        return ""
    if isinstance(value, bool):
        raise ValueError(value)
    if isinstance(value, (int, float)):
        number = float(value)
    else:
        # "1 250,50 €": spaces of any kind separate thousands.
        text = re.sub(r"\s|€|(?i:eur)", "", str(value))
        if not text:
            return ""
        if not re.fullmatch(r"\d+([.,]\d{1,2})?", text):
            raise ValueError(value)
        number = float(text.replace(",", "."))
    if not 0 <= number < 1_000_000:
        raise ValueError(value)
    number = round(number, 2)
    return str(int(number)) if number.is_integer() else str(number)


PARSERS = {**dict.fromkeys(FLAGS, parse_flag), "my_rating": parse_rating, "value": parse_money}


def _has_data(entry):
    return any(entry.get(f) for f in INPUTS)


def load(path):
    """{id: entry} from collection.csv."""
    entries = {}
    for line, row in enumerate(read_csv(path), start=2):
        game_id = (row.get("id") or "").strip()
        if not game_id:
            continue
        entry = {"id": game_id, "name": row.get("name") or ""}
        try:
            for key in INPUTS:
                entry[key] = PARSERS[key](row.get(key))
        except ValueError as error:
            raise DataError(f"collection.csv, ligne {line} : valeur incorrecte « {error} »")
        entries[game_id] = entry
    return entries


def save(path, entries, order):
    """Write collection.csv (keeping a .bak copy of the previous one)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        shutil.copyfile(path, str(path) + ".bak")
    position = {game_id: n for n, game_id in enumerate(order)}
    temporary = str(path) + ".tmp"
    with open(temporary, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for game_id in sorted(entries, key=lambda i: (position.get(i, len(position)), i)):
            writer.writerow({f: entries[game_id].get(f, "") for f in FIELDS})
    os.replace(temporary, path)


def _title_key(text):
    return fold(str(text or "")).replace("\u2019", "'").strip()


def parse_table(table):
    """Rows of a table whose first line holds titles, as {column key: value}.

    None when it has no column to recognise the games, or none of yours.
    """
    table = iter(table)
    header = next(table, None)
    if header is None:
        return None
    wanted = {_title_key(title): key for key, title in HEADERS.items()}
    wanted.update({_title_key(title): key for title, key in OTHER_TITLES.items()})
    wanted.update({"id": "id", "nom": "name", "name": "name"})
    columns = {}
    for position, title in enumerate(header):
        key = wanted.get(_title_key(title))
        if key and key not in columns:
            columns[key] = position
    # Games are recognised by "ID", or by their name in sheets without it.
    if not ("id" in columns or "name" in columns) or not any(k in columns for k in HEADERS):
        return None
    return [{k: (cells[p] if p < len(cells) else None) for k, p in columns.items()} for cells in table]


def read_export(path):
    """Rows of a spreadsheet downloaded from Google Sheets, as {column key: value}."""
    path = Path(path)
    if not path.exists():
        raise DataError(f"Fichier introuvable : {path}")
    if path.suffix.lower() == ".csv":
        with open(path, encoding="utf-8-sig", newline="") as handle:
            sample = handle.readline()
            handle.seek(0)
            delimiter = ";" if sample.count(";") > sample.count(",") else ","
            rows = parse_table(csv.reader(handle, delimiter=delimiter))
    else:
        import openpyxl

        try:
            book = openpyxl.load_workbook(path, read_only=True, data_only=True)
        except Exception as error:  # openpyxl raises many unrelated types here
            raise DataError(f"Impossible de lire {path.name} : {error}")
        names = sorted(book.sheetnames, key=lambda n: n != "Essentiel")
        rows = None
        for name in names:
            sheet = book[name]
            sheet.reset_dimensions()  # some programs store a wrong sheet size
            rows = parse_table(sheet.iter_rows(values_only=True))
            if rows is not None:
                break
        book.close()
    if rows is None:
        raise DataError("Aucune feuille avec les colonnes « ID » ou « Nom », et « Possédé », « Terminé », "
                        "« Envie », « Ma note » ou « Cote ».")
    return rows


def merge(current, rows, games):
    """Combine the stored collection with an export.

    For every game present in the export, the export wins (including emptied
    cells). Games absent from the export keep what was stored.
    Returns (new entries, report).
    """
    names = {g["id"]: g["name"] for g in games}
    by_name = {_title_key(g["name"]): g["id"] for g in games}
    report = {"added": [], "changed": [], "removed": [], "warnings": [], "filled": 0}
    seen = {}
    for line, row in enumerate(rows, start=2):
        raw_id = str(row.get("id") or "").strip()
        has_input = any(row.get(k) is not None and row.get(k) is not False and row.get(k) != "" for k in HEADERS)
        game_id = raw_id if raw_id in names else by_name.get(_title_key(row.get("name")))
        if game_id is None:
            if has_input:
                report["warnings"].append(f"ligne {line} : jeu non reconnu « {row.get('name') or raw_id} », ignoré")
            continue
        previous = current.get(game_id, {})
        entry = {"id": game_id, "name": names[game_id]}
        for key in INPUTS:
            if key not in row:  # column missing from the export
                entry[key] = previous.get(key, "")
                continue
            try:
                entry[key] = PARSERS[key](row[key])
            except ValueError:
                report["warnings"].append(
                    f"ligne {line} ({names[game_id]}) : « {row[key]} » incorrect dans « {HEADERS[key]} », ancienne valeur gardée")
                entry[key] = previous.get(key, "")
        if game_id in seen:
            if _has_data(entry) and entry != seen[game_id]:
                report["warnings"].append(f"ligne {line} : « {names[game_id]} » apparaît deux fois")
            if _has_data(seen[game_id]):
                continue
        seen[game_id] = entry

    result = dict(current)
    for game_id, entry in seen.items():
        old = current.get(game_id)
        if _has_data(entry):
            report["filled"] += 1
            if old is None:
                report["added"].append(entry["name"])
            elif any(old.get(k, "") != entry[k] for k in INPUTS):
                report["changed"].append(entry["name"])
            result[game_id] = entry
        elif old is not None:
            report["removed"].append(old.get("name") or names[game_id])
            del result[game_id]
    return result, report


def looks_destructive(current, report):
    """True when the import would erase most of what is stored."""
    return bool(current) and len(report["removed"]) * 2 > len(current)

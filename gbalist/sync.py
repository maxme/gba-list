"""Update an existing Google Sheet in place, so that its link never changes.

Rules:
- cells are found by column title and by "ID", so rows and columns may be moved;
- the tracking columns are read, never written;
- only cells that differ are written, and a filled cell is never emptied;
- a column you deleted is not put back; only the new columns of ADDABLE are
  added, once, just before "ID";
- in "Top 250", only the covers are updated, found by the name of the game.
"""
import collections
import json
import re

from . import data
from .data import DataError
from .layout import DURATION_KEYS, ESSENTIAL_COLUMNS, MINE
from .workbook import data_cells, image_formula

SETTINGS = data.ROOT / "data" / "manual" / "sync.json"
GREEN = {"red": 46 / 255, "green": 125 / 255, "blue": 79 / 255}
PALE_GREEN = {"red": 241 / 255, "green": 248 / 255, "blue": 233 / 255}
KEY = data.ROOT / "secrets" / "google.json"
TAB = "Essentiel"
TOP_TAB = "Top 250"
ADDABLE = tuple(DURATION_KEYS) + ("value",)
TITLES = {key: title for key, title, _ in ESSENTIAL_COLUMNS}


def spreadsheet_id(text):
    """The identifier in a Google Sheets link, or the identifier itself."""
    found = re.search(r"/d/([A-Za-z0-9_-]{20,})", text) or re.fullmatch(r"\s*([A-Za-z0-9_-]{20,})\s*", text)
    if not found:
        raise DataError(f"Lien de feuille Google non reconnu : {text}")
    return found.group(1)


def load_settings(path=None):
    path = path or SETTINGS
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise DataError(f"{path.name} illisible : {error}")


def save_settings(settings, path=None):
    path = path or SETTINGS
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def same(current, wanted):
    """True when a cell already holds the wanted value."""
    if wanted in (None, ""):
        return current in (None, "")
    if isinstance(wanted, (int, float)):
        return isinstance(current, (int, float)) and abs(current - wanted) < 1e-9
    if wanted.startswith("=IMAGE("):
        # Google may rewrite the spacing; only the address matters.
        address = lambda formula: "".join(re.findall(r'"([^"]*)"', formula))
        return str(current).upper().startswith("=IMAGE(") and address(str(current)) == address(wanted)
    return str(current) == wanted


class Plan:
    def __init__(self):
        self.header = []        # titles and "ID" column as read, to detect a change before writing
        self.ids = []
        self.id_column = 0
        self.new = []           # keys of the columns to add
        self.new_values = {}    # key -> values, one per row
        self.changes = []       # (row index from 0, column index, key, old, new)
        self.kept = 0           # filled cells that the project would have emptied
        self.warnings = []

    def __bool__(self):
        return bool(self.new or self.changes)


def plan(table, games, tracking, added_before=()):
    """Compare the cells of the tab with the project's data."""
    if not table:
        raise DataError(f"L'onglet « {TAB} » est vide")
    header = [str(title) for title in table[0]]
    if TITLES["id"] not in header:
        raise DataError(f"La colonne « ID » manque dans « {TAB} » : impossible de reconnaître les jeux")
    result = Plan()
    result.header = header
    result.id_column = header.index(TITLES["id"])
    rows = [list(row) + [""] * (len(header) - len(row)) for row in table[1:]]
    result.ids = [str(row[result.id_column]) for row in rows]
    filled = [i for i in result.ids if i]
    if len(filled) != len(set(filled)):
        raise DataError("Des identifiants sont en double dans la colonne « ID » : rien n'a été modifié")

    by_id = {g["id"]: g for g in games}
    unknown = [i for i in filled if i not in by_id]
    if unknown:
        result.warnings.append(f"{len(unknown)} ligne(s) avec un ID inconnu, laissées telles quelles")
    missing = len(set(by_id) - set(filled))
    if missing:
        result.warnings.append(f"{missing} jeu(x) absent(s) de la feuille (ils ne sont pas ajoutés)")
    cells = [data_cells(by_id[i]) if i in by_id else {} for i in result.ids]

    for key, title in TITLES.items():
        if key in MINE or key == "id" or title not in header:
            continue
        column = header.index(title)
        for number, (row, wanted_row) in enumerate(zip(rows, cells)):
            if key not in wanted_row:
                continue
            current, wanted = row[column], wanted_row[key]
            if same(current, wanted):
                continue
            if wanted in (None, ""):
                result.kept += 1
                continue
            result.changes.append((number, column, key, current, wanted))

    timed = any(row.get(key) not in (None, "") for row in cells for key in DURATION_KEYS)
    for key in ADDABLE:
        if TITLES[key] in header or key in added_before:
            continue
        if key == "value":
            values = [tracking.get(i, {}).get("value", "") for i in result.ids]
            values = [float(v) if v != "" else "" for v in values]
        elif timed:
            values = [row.get(key) for row in cells]
            values = ["" if v is None else v for v in values]
        else:
            continue  # no durations downloaded yet: no empty columns
        result.new.append(key)
        result.new_values[key] = values
    return result


class TopPlan:
    def __init__(self):
        self.header = []
        self.names = []
        self.changes = []  # (row index from 0, column index, new formula)

    def __bool__(self):
        return bool(self.changes)


def plan_top(table, games):
    """The covers of "Top 250" that differ. That tab has no "ID": names are used."""
    result = TopPlan()
    if not table:
        return result
    result.header = [str(title) for title in table[0]]
    if "Name" not in result.header or "Cover art" not in result.header:
        return result
    names, covers = result.header.index("Name"), result.header.index("Cover art")
    ranked = collections.defaultdict(list)
    for game in games:
        if game.get("top250_rank"):
            ranked[game["name"]].append(game)
    for number, row in enumerate(table[1:]):
        name = str(row[names]) if names < len(row) else ""
        result.names.append(name)
        current = str(row[covers]) if covers < len(row) else ""
        found = ranked.get(name, [])
        if len(found) != 1 or not found[0].get("cover_url"):
            continue
        # Only replace a picture: anything else typed there is yours.
        if not (current in ("", "Not found") or current.upper().startswith("=IMAGE(")):
            continue
        wanted = image_formula(found[0]["cover_url"])
        if not same(current, wanted):
            result.changes.append((number, covers, wanted))
    return result


def _runs(items):
    """Group (row, value) pairs sorted by row into blocks of consecutive rows."""
    block = []
    for row, value in items:
        if block and row != block[-1][0] + 1:
            yield block
            block = []
        block.append((row, value))
    if block:
        yield block


def cell(value):
    """A value as the API stores it: text stays text, whatever it looks like."""
    if value is None or value == "":
        return {}
    if isinstance(value, bool):
        return {"userEnteredValue": {"boolValue": value}}
    if isinstance(value, (int, float)):
        return {"userEnteredValue": {"numberValue": value}}
    kind = "formulaValue" if value.startswith("=IMAGE(") else "stringValue"
    return {"userEnteredValue": {kind: value}}


def _write(sheet_id, row, column, values):
    return {"updateCells": {"start": {"sheetId": sheet_id, "rowIndex": row, "columnIndex": column},
                            "rows": [{"values": [cell(v)]} for v in values], "fields": "userEnteredValue"}}


def _paint(sheet_id, column, first, last, colour):
    return {"repeatCell": {
        "range": {"sheetId": sheet_id, "startRowIndex": first, "endRowIndex": last,
                  "startColumnIndex": column, "endColumnIndex": column + 1},
        "cell": {"userEnteredFormat": {"backgroundColor": colour}},
        "fields": "userEnteredFormat.backgroundColor"}}


def requests_for(planned, sheet_id):
    """The changes of a plan, as requests of the API."""
    requests = []
    added = len(planned.new)
    start = planned.id_column
    if added:
        columns = {"sheetId": sheet_id, "dimension": "COLUMNS", "startIndex": start, "endIndex": start + added}
        requests.append({"insertDimension": {"range": columns, "inheritFromBefore": start > 0}})
        requests.append({"updateDimensionProperties": {
            "range": columns, "properties": {"pixelSize": 80}, "fields": "pixelSize"}})
    for offset, key in enumerate(planned.new):
        values = [TITLES[key]] + planned.new_values[key]
        requests.append(_write(sheet_id, 0, start + offset, values))
        if key in MINE:  # same green as the other columns that are yours
            requests.append(_paint(sheet_id, start + offset, 0, 1, GREEN))
            requests.append(_paint(sheet_id, start + offset, 1, len(values), PALE_GREEN))
    columns = {}
    for number, position, _, _, wanted in planned.changes:
        columns.setdefault(position, []).append((number, wanted))
    for position, items in sorted(columns.items()):
        moved = position + added if position >= start else position
        for block in _runs(sorted(items)):
            # Row 0 of the data is the second row of the sheet.
            requests.append(_write(sheet_id, block[0][0] + 1, moved, [value for _, value in block]))
    return requests


def _trimmed(values):
    values = list(values)
    while values and not values[-1]:
        values.pop()
    return values


def apply(sheets, planned, top=None):
    """Write the plans in one go. Returns messages to show."""
    info = sheets.sheet(TAB)
    table = sheets.read(TAB)
    column = planned.id_column
    header = [str(title) for title in table[0]] if table else []
    ids = [str(row[column]) if column < len(row) else "" for row in table[1:]]
    if header != planned.header or _trimmed(ids) != _trimmed(planned.ids):
        raise DataError("La feuille a changé depuis sa lecture (tri, colonnes ?). Rien n'a été écrit : "
                        "relancez la commande.")
    requests = requests_for(planned, info["id"])
    if top:
        top_id = sheets.sheet(TOP_TAB)["id"]
        now = plan_top(sheets.read(TOP_TAB), [])
        if now.header != top.header or _trimmed(now.names) != _trimmed(top.names):
            raise DataError(f"L'onglet « {TOP_TAB} » a changé depuis sa lecture. Rien n'a été écrit : "
                            "relancez la commande.")
        columns = {}
        for number, position, wanted in top.changes:
            columns.setdefault(position, []).append((number, wanted))
        for position, items in sorted(columns.items()):
            for block in _runs(sorted(items)):
                requests.append(_write(top_id, block[0][0] + 1, position, [value for _, value in block]))
    sheets.batch(requests)

    messages = []
    if planned.new and info["filter"] and "endColumnIndex" in info["filter"]:
        wanted = info["filter"]["endColumnIndex"] + len(planned.new)
        after = sheets.sheet(TAB)["filter"]
        if after and after.get("endColumnIndex", wanted) < wanted:
            messages.append("Attention : le filtre ne couvre plus toutes les colonnes. "
                            "Supprimez-le et recréez-le avant de trier.")
    return messages

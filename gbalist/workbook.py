"""Write the spreadsheet (made to be imported into Google Sheets)."""
import math
from pathlib import Path

import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell

from . import about, config
from .collection import HEADERS
from .layout import DURATION_KEYS, E, ESSENTIAL_COLUMNS, MINE, TOP_COLUMNS, detail_columns
from .scores import famitsu_out_of_40, summarise

PICTURE_ROW_PX = 88


def image_formula(url):
    # Excel limits a text constant to 255 characters, so long links are split.
    return "=IMAGE(" + "&".join('"' + url[k:k + 250] + '"' for k in range(0, len(url), 250)) + ")"


def text_height(text, per_line, minimum):
    """Row height in pixels that shows `text` wrapped at about `per_line` characters."""
    if not text:
        return minimum
    lines = sum(max(1, math.ceil(len(part) / per_line)) for part in text.split("\n"))
    return max(minimum, lines * 14 + 10)


def year_of(game):
    first = game.get("first_release", "")
    return int(first[:4]) if first[:4].isdigit() else None


def other_scores_text(game):
    return "; ".join(f"{k}: {v}" for k, v in game.get("scores", {}).items() if k not in config.DETAIL_SCORE_COLUMNS)


class Styles:
    def __init__(self, book):
        base = {"valign": "vcenter", "font_size": 10}
        head = {"bold": True, "font_color": "#FFFFFF", "text_wrap": True, "valign": "vcenter", "font_size": 10}
        self.head = book.add_format({**head, "bg_color": "#2F2A5A"})
        self.head_mine = book.add_format({**head, "bg_color": "#2E7D4F"})
        self.head_scores = book.add_format({**head, "bg_color": "#5F6B7A"})
        self.text = book.add_format({**base, "text_wrap": True})
        self.small = book.add_format({**base, "font_color": "#777777"})
        self.name = book.add_format({**base, "text_wrap": True, "bold": True})
        self.mid = book.add_format({**base, "align": "center", "text_wrap": True})
        self.number = book.add_format({**base, "align": "center", "bold": True, "font_size": 12})
        self.link = book.add_format({**base, "align": "center", "font_color": "#1155CC", "underline": 1})
        self.mine = book.add_format({**base, "align": "center", "bg_color": "#F1F8E9", "border": 1,
                                     "border_color": "#D7E3CC"})
        self.left = book.add_format({"align": "left"})
        self.bold = book.add_format({"bold": True, "valign": "top", "text_wrap": True})
        self.wrap = book.add_format({"text_wrap": True, "valign": "top"})
        self.title = book.add_format({"bold": True, "font_size": 12})


def put(sheet, row, col, value, fmt):
    """Write a value of any simple type; empty values give a formatted blank."""
    if value is None or value == "":
        sheet.write_blank(row, col, None, fmt)
    elif isinstance(value, (int, float)):
        sheet.write_number(row, col, value, fmt)
    else:
        sheet.write_string(row, col, value, fmt)


def put_picture(sheet, row, col, url, styles):
    if url:
        sheet.write_formula(row, col, image_formula(url), styles.mid, "")
    else:
        sheet.write_string(row, col, "Not found", styles.mid)


# ---------------------------------------------------------------- Essentiel

def average_formulas(row):
    """Formulas of the average and of the number of scores, using only cells of `row`."""
    first = xl_rowcol_to_cell(row, E[config.MAIN_SOURCES[0]])
    last = xl_rowcol_to_cell(row, E[config.MAIN_SOURCES[-1]])
    main = f"{first}:{last}"
    mean = xl_rowcol_to_cell(row, E["other_mean"])
    number = xl_rowcol_to_cell(row, E["other_count"])
    total = f"COUNT({main})+N({number})"
    average = f'=IF({total}=0,"",ROUND((SUM({main})+N({mean})*N({number}))/({total}),0))'
    count = f'=IF({total}=0,"",{total})'
    return average, count


def data_cells(game, figures=None):
    """{column key: value} of the "Essentiel" cells that come from the data.

    The average and the number of scores are formulas, and your columns are yours:
    neither is here. Used both to build the file and to update a Google Sheet.
    """
    figures = figures or summarise(game)
    picture = lambda url: image_formula(url) if url else "Not found"
    cells = {"cover": picture(game.get("cover_url")), "snapshot": picture(game.get("snapshot_url")),
             "year": year_of(game), "other_mean": figures["other_mean"], "other_count": figures["other_count"]}
    for key in ("name", "french_title", "type", "summary", "id") + DURATION_KEYS:
        cells[key] = game.get(key)
    for source in config.MAIN_SOURCES:
        cells[source] = figures["main"].get(source)
    return cells


def write_essential(book, styles, games, tracking):
    sheet = book.add_worksheet("Essentiel")
    for position, (key, title, width) in enumerate(ESSENTIAL_COLUMNS):
        sheet.set_column(position, position, width)
        if key in MINE:
            head = styles.head_mine
        elif position > E["summary"]:
            head = styles.head_scores
        else:
            head = styles.head
        sheet.write_string(0, position, title, head)
    sheet.set_column_pixels(E["cover"], E["cover"], 130)  # Japanese boxes are wide
    sheet.set_column_pixels(E["snapshot"], E["snapshot"], 130)
    sheet.set_row(0, 44)

    formats = {"name": styles.name, "french_title": styles.text, "summary": styles.text, "id": styles.small}
    for row, game in enumerate(games, start=1):
        sheet.set_row_pixels(row, text_height(game.get("summary"), 96, PICTURE_ROW_PX))
        figures = summarise(game)
        cells = data_cells(game, figures)
        put_picture(sheet, row, E["cover"], game.get("cover_url"), styles)
        put_picture(sheet, row, E["snapshot"], game.get("snapshot_url"), styles)
        for key, value in cells.items():
            if key not in ("cover", "snapshot"):
                put(sheet, row, E[key], value, formats.get(key, styles.mid))
        average, count = average_formulas(row)
        blank = lambda value: "" if value is None else value
        sheet.write_formula(row, E["average"], average, styles.number, blank(figures["average"]))
        sheet.write_formula(row, E["count"], count, styles.mid, blank(figures["count"]))
        entry = tracking.get(game["id"], {})
        for key in MINE:
            value = entry.get(key, "")
            if key in ("my_rating", "value") and value != "":
                value = float(value)
            put(sheet, row, E[key], value, styles.mine)

    last = len(games)
    sheet.freeze_panes(1, E["name"] + 1)
    sheet.autofilter(0, 0, last, len(ESSENTIAL_COLUMNS) - 1)
    for key in ("owned", "finished", "wishlist"):
        sheet.data_validation(1, E[key], last, E[key], {
            "validate": "list", "source": ["Oui", "Non"],
            "error_title": HEADERS[key], "error_message": "Choisissez Oui ou Non, ou laissez la case vide."})
    sheet.data_validation(1, E["my_rating"], last, E["my_rating"], {
        "validate": "decimal", "criteria": "between", "minimum": 0, "maximum": 10,
        "error_title": HEADERS["my_rating"], "error_message": "Une note entre 0 et 10."})
    sheet.data_validation(1, E["value"], last, E["value"], {
        "validate": "decimal", "criteria": ">=", "value": 0,
        "error_title": HEADERS["value"], "error_message": "Un montant en euros, sans unité."})
    sheet.conditional_format(1, E["average"], last, E["average"], {
        "type": "3_color_scale",
        "min_type": "num", "min_value": 30, "min_color": "#F4A6A0",
        "mid_type": "num", "mid_value": 65, "mid_color": "#FFE699",
        "max_type": "num", "max_value": 90, "max_color": "#8FD19E"})
    return sheet


# ---------------------------------------------------------------- Détails

def write_details(book, styles, games):
    sheet = book.add_worksheet("Détails")
    columns = detail_columns()
    for position, (title, _, width, kind) in enumerate(columns):
        sheet.set_column(position, position, width)
        if kind == "picture":
            sheet.set_column_pixels(position, position, 104 if title == "Cover art" else 130)
        sheet.write_string(0, position, title, styles.head)
    sheet.set_row(0, 44)
    for row, game in enumerate(games, start=1):
        other = other_scores_text(game)
        height = max(text_height(game.get("summary"), 88, PICTURE_ROW_PX if config.DETAILS_PICTURES else 30),
                     text_height(game.get("alt_names"), 44, 30), text_height(other, 56, 30),
                     text_height(game.get("notes"), 54, 30))
        sheet.set_row_pixels(row, height)
        for position, (_, key, _, kind) in enumerate(columns):
            if kind == "picture":
                put_picture(sheet, row, position, game.get(key), styles)
            elif kind.startswith("link:"):
                if game.get(key):
                    sheet.write_url(row, position, game[key], styles.link, kind[5:])
            elif kind == "year":
                put(sheet, row, position, year_of(game), styles.mid)
            elif kind == "score":
                put(sheet, row, position, game.get("scores", {}).get(key), styles.mid)
            elif kind == "other":
                put(sheet, row, position, other, styles.text)
            else:
                put(sheet, row, position, game.get(key), getattr(styles, kind))
    sheet.freeze_panes(1, 1)
    sheet.autofilter(0, 0, len(games), len(columns) - 1)
    return sheet


# ---------------------------------------------------------------- Top 250

def write_top(book, styles, games):
    sheet = book.add_worksheet("Top 250")
    for position, (title, width) in enumerate(TOP_COLUMNS):
        sheet.set_column(position, position, width)
        sheet.write_string(0, position, title, styles.head)
    sheet.set_column_pixels(1, 1, 130)
    sheet.set_row(0, 32)
    ranked = sorted((g for g in games if g.get("top250_rank")), key=lambda g: g["top250_rank"])
    for row, game in enumerate(ranked, start=1):
        sheet.set_row_pixels(row, text_height(game.get("summary"), 100, 92))
        put(sheet, row, 0, game["top250_rank"], styles.number)
        put_picture(sheet, row, 1, game.get("cover_url"), styles)
        values = (game["name"], game.get("french_title"), game.get("type"), year_of(game), game.get("metacritic"),
                  game.get("gamekult"), game.get("gbamk2_score"), famitsu_out_of_40(game), game.get("summary"),
                  game.get("developer"), game.get("composer"))
        formats = (styles.name, styles.text, styles.mid, styles.mid, styles.number, styles.number, styles.number,
                   styles.number, styles.text, styles.text, styles.text)
        for position, (value, fmt) in enumerate(zip(values, formats), start=2):
            put(sheet, row, position, value, fmt)
    sheet.freeze_panes(1, 3)
    sheet.autofilter(0, 0, len(ranked), len(TOP_COLUMNS) - 1)
    return sheet


def build(games, tracking, destination):
    """Write the whole workbook."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    book = xlsxwriter.Workbook(str(destination), {"strings_to_urls": False, "strings_to_formulas": False})
    styles = Styles(book)
    write_essential(book, styles, games, tracking)
    write_details(book, styles, games)
    write_top(book, styles, games)
    about.write_about(book, styles, games, tracking)
    book.close()
    return destination

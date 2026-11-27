"""Command line: python3 -m gbalist <commande>."""
import argparse
import collections
import sys
from pathlib import Path

from . import collection, covers, data, google_sheets, igdb, japanese, site, sync, workbook
from .scores import normalise, summarise

DEFAULT_OUTPUT = data.ROOT / "output" / "Game_Boy_Advance_games.xlsx"


def _load():
    games, warnings = data.load_games()
    for warning in warnings:
        print("Attention :", warning, file=sys.stderr)
    return games


def command_build(options):
    games = _load()
    tracking = collection.load(data.COLLECTION)
    unknown = sorted(set(tracking) - {g["id"] for g in games})
    if unknown:
        print("Attention : identifiants inconnus dans collection.csv :", ", ".join(unknown), file=sys.stderr)
    path = workbook.build(games, tracking, options.output)
    figures = [summarise(g) for g in games]
    print(f"Tableau écrit : {path}")
    print(f"  {len(games)} jeux, {sum(f['average'] is not None for f in figures)} avec une note moyenne, "
          f"{len(tracking)} dans votre collection")


def _show(report, source):
    for warning in report["warnings"]:
        print("Attention :", warning, file=sys.stderr)
    for key, label in (("added", "Ajoutés"), ("changed", "Modifiés"), ("removed", "Retirés")):
        names = report[key]
        shown = ", ".join(names[:10]) + (" …" if len(names) > 10 else "")
        print(f"{label} : {len(names)}" + (f" ({shown})" if names else ""))
    print(f"Jeux renseignés dans {source} : {report['filled']}")


def _refuse_destructive(current, report, force):
    if collection.looks_destructive(current, report) and not force:
        raise data.DataError(
            f"Cet import effacerait {len(report['removed'])} des {len(current)} jeux enregistrés. "
            "Vérifiez le fichier ou la feuille ; ajoutez --force si c'est bien voulu.")


def command_import(options):
    games = _load()
    current = collection.load(data.COLLECTION)
    rows = collection.read_export(options.file)
    result, report = collection.merge(current, rows, games)
    _show(report, "le fichier")
    if options.dry_run:
        print("Essai : rien n'a été écrit.")
        return
    _refuse_destructive(current, report, options.force)
    if result == current:
        print("Rien à changer.")
        return
    collection.save(data.COLLECTION, result, [g["id"] for g in games])
    print(f"Enregistré dans {data.COLLECTION}")


def command_durations(options):
    games = _load()
    client = igdb.Client(*igdb.credentials())
    print("Téléchargement depuis IGDB…")
    igdb_games, times = igdb.download(client)
    rows, report = igdb.rows_for(games, igdb_games, times)
    print(f"{len(igdb_games)} jeux GBA dans IGDB ; {report['matched']} de vos {report['games']} jeux reconnus, "
          f"dont {report['timed']} avec une durée")
    if report["ambiguous"]:
        names = sorted(set(report["ambiguous"]))
        shown = ", ".join(names[:10]) + (" …" if len(names) > 10 else "")
        print(f"Laissés vides car plusieurs correspondances possibles : {len(names)} ({shown})")
    igdb.save(rows, data.DURATIONS)
    print(f"Enregistré dans {data.DURATIONS}\nPour les voir dans votre feuille : python3 -m gbalist sync")


def _describe(planned, games):
    names = {g["id"]: g["name"] for g in games}
    for warning in planned.warnings:
        print("Attention :", warning, file=sys.stderr)
    if planned.new:
        print("Colonnes à ajouter avant « ID » :", ", ".join(sync.TITLES[k] for k in planned.new))
    if planned.changes:
        per_column = collections.Counter(sync.TITLES[key] for _, _, key, _, _ in planned.changes)
        print(f"Cellules à réécrire : {len(planned.changes)} "
              f"({', '.join(f'{title} : {count}' for title, count in per_column.most_common())})")
        short = lambda value: "(vide)" if value in (None, "") else str(value)[:50]
        for number, _, key, old, new in planned.changes[:15]:
            name = names.get(planned.ids[number], planned.ids[number])
            print(f"  {name} — {sync.TITLES[key]} : {short(old)} -> {short(new)}")
        if len(planned.changes) > 15:
            print(f"  … et {len(planned.changes) - 15} autres")
    if planned.kept:
        print(f"{planned.kept} cellule(s) remplie(s) dans la feuille mais vide(s) dans le projet : gardées")


def command_sync(options):
    games = _load()
    settings = sync.load_settings()
    target = options.sheet or settings.get("spreadsheet")
    if not target:
        raise data.DataError("Donnez le lien de la feuille la première fois : python3 -m gbalist sync --sheet LIEN")
    target = sync.spreadsheet_id(target)
    # Columns already seen or added in this sheet: if you delete one, it stays deleted.
    known = set(settings.get("columns", [])) if settings.get("spreadsheet") == target else set()
    sheets = google_sheets.Sheets.with_key(target, options.key)

    table = sheets.read(sync.TAB)
    current = collection.load(data.COLLECTION)
    rows = collection.parse_table(table)
    if rows is None:
        tracking = current
        print("La feuille n'a aucune de vos colonnes : collection.csv n'est pas modifié.")
    else:
        tracking, report = collection.merge(current, rows, games)
        print("Vos saisies, de la feuille vers collection.csv :")
        _show(report, "la feuille")
        _refuse_destructive(current, report, options.force)

    planned = sync.plan(table, games, tracking, known)
    has_top = sync.TOP_TAB in sheets.titles()
    read_top = lambda: sync.plan_top(sheets.read(sync.TOP_TAB) if has_top else [], games)
    top = read_top()
    print("Les données, du projet vers la feuille :")
    _describe(planned, games)
    if top:
        print(f"Jaquettes à réécrire dans « {sync.TOP_TAB} » : {len(top.changes)}")
    if options.dry_run:
        print("Essai : rien n'a été écrit, ni dans la feuille ni dans le projet.")
        return
    if tracking != current:
        collection.save(data.COLLECTION, tracking, [g["id"] for g in games])
        print(f"Saisies enregistrées dans {data.COLLECTION}")

    present = {key for key in sync.ADDABLE if sync.TITLES[key] in planned.header}
    if planned or top:
        if not options.yes and not _confirmed():
            print("Abandon : la feuille n'a pas été modifiée.")
            return
        for message in sync.apply(sheets, planned, top):
            print(message, file=sys.stderr)
        present |= set(planned.new)
    sync.save_settings({"spreadsheet": target, "columns": sorted(known | present)})
    if not (planned or top):
        print("La feuille est déjà à jour.")
        return

    # Read the sheet again: nothing should be left to write.
    left = sync.plan(sheets.read(sync.TAB), games, tracking, known | present)
    left_top = read_top()
    if left or left_top:
        raise data.DataError(f"Après écriture, {len(left.changes) + len(left_top.changes)} cellule(s) diffèrent encore. "
                             "Vérifiez la feuille (l'historique des versions permet de revenir en arrière).")
    print("Feuille mise à jour et relue : le lien ne change pas.")


def _confirmed():
    try:
        return input("Écrire ces changements dans la feuille ? [o/N] ").strip().lower() in ("o", "oui", "y", "yes")
    except EOFError:
        return False


def command_covers(options):
    games = _load()
    print("Recherche des jaquettes américaines et européennes sur libretro-thumbnails…")
    rows = covers.match(games, covers.fetch_names())
    covers.save(rows)
    us = sum(1 for row in rows if row["us"])
    eu = sum(1 for row in rows if row["eu"])
    print(f"{us} jaquettes américaines et {eu} européennes sur {len(games)} jeux\nEnregistré dans {covers.TABLE}")
    try:
        client = igdb.Client(*igdb.credentials())
    except data.DataError as error:
        print(f"Jaquettes japonaises IGDB non cherchées : {error}")
        return
    print("Recherche des jaquettes japonaises sur IGDB…")
    japanese_rows = covers.igdb_japanese(games, client)
    covers.save_igdb(japanese_rows)
    print(f"{len(japanese_rows)} jaquettes japonaises IGDB\nEnregistré dans {covers.IGDB_TABLE}")


def command_japanese(options):
    games = _load()
    print("Recherche des titres japonais sur Wikipédia et Wikidata…")
    rows = japanese.find(games)
    japanese.save(rows)
    print(f"{len(rows)} titres japonais trouvés sur {len(games)} jeux\nEnregistré dans {japanese.TITLES}")


def command_site(options):
    games = _load()
    if options.csv is None:
        link = site.load_link()
    else:
        link = options.csv.strip()
        if link:
            site.check_link(link)
        site.save_link(link)
    path = site.build(games, options.output, link, titles=japanese.load(), regions=covers.load())
    print(f"Site écrit dans {path}")
    if link:
        print("Il lit l'onglet publié de votre feuille.")
        if options.csv:
            print("Pour le site en ligne : envoyez data/manual/site.json sur GitHub (commit puis push).")
        return
    print("Il montre une copie des données. Pour qu'il lise votre feuille :\n"
          "1. Dans la feuille Google, créez un onglet « Public » et collez en A1 :\n\n"
          f"{site.tab_formula(len(games))}\n\n"
          "2. Fichier › Partager › Publier sur le Web : onglet « Public » seulement, format CSV.\n"
          "3. python3 -m gbalist site --csv \"LIEN\"\n"
          "4. Envoyez data/manual/site.json sur GitHub (commit puis push).")


def command_check(options):
    games = _load()
    tracking = collection.load(data.COLLECTION)
    ids = {g["id"] for g in games}
    figures = [summarise(g) for g in games]
    per_count = collections.Counter(min(f["count"] or 0, 3) for f in figures)
    print(f"{len(games)} jeux")
    print(f"Notes par jeu : aucune {per_count[0]}, une {per_count[1]}, deux {per_count[2]}, trois ou plus {per_count[3]}")
    unread = [(g["name"], publication, text) for g in games for publication, text in g.get("scores", {}).items()
              if normalise(text, g["name"]) is None]
    print(f"Notes écrites mais non comptées : {len(unread)}")
    for name, publication, text in unread:
        print(f"  {name} — {publication} : {text}")
    pending = sum(g.get("image_match") == "Approximate, please check" for g in games)
    pending += sum(g.get("gbamk2_match") == "Approximate title match" for g in games)
    print(f"Associations approximatives à vérifier : {pending}")
    print(f"Collection : {len(tracking)} jeux, {len(set(tracking) - ids)} identifiant(s) inconnu(s)")


def main(arguments=None):
    parser = argparse.ArgumentParser(prog="python3 -m gbalist", description="Tableau des jeux Game Boy Advance.")
    commands = parser.add_subparsers(dest="command", required=True)

    build = commands.add_parser("build", help="fabriquer le tableau .xlsx")
    build.add_argument("-o", "--output", type=Path, default=DEFAULT_OUTPUT, help="fichier à écrire")
    build.set_defaults(run=command_build)

    importer = commands.add_parser("import-collection", help="reprendre vos saisies depuis un export de Google Sheets")
    importer.add_argument("file", type=Path, help="fichier .xlsx ou .csv téléchargé")
    importer.add_argument("--dry-run", action="store_true", help="montrer les changements sans rien écrire")
    importer.add_argument("--force", action="store_true", help="accepter un import qui efface beaucoup de saisies")
    importer.set_defaults(run=command_import)

    durations = commands.add_parser("fetch-durations", help="télécharger les durées de jeu depuis IGDB")
    durations.set_defaults(run=command_durations)

    titles = commands.add_parser("fetch-japanese", help="télécharger les titres japonais (Wikidata)")
    titles.set_defaults(run=command_japanese)

    boxes = commands.add_parser("fetch-covers", help="repérer les jaquettes américaines et européennes (libretro)")
    boxes.set_defaults(run=command_covers)

    syncer = commands.add_parser("sync", help="mettre à jour votre Google Sheet sans changer son lien")
    syncer.add_argument("--sheet", help="lien de la feuille (retenu ensuite)")
    syncer.add_argument("--key", type=Path, default=sync.KEY, help="clé du compte de service Google")
    syncer.add_argument("--dry-run", action="store_true", help="montrer les changements sans rien écrire")
    syncer.add_argument("--yes", action="store_true", help="écrire sans demander confirmation")
    syncer.add_argument("--force", action="store_true", help="accepter une feuille qui efface beaucoup de saisies")
    syncer.set_defaults(run=command_sync)

    web = commands.add_parser("site", help="fabriquer le site web")
    web.add_argument("--csv", help="lien « Publier sur le Web » (CSV) de l'onglet Public ; \"\" pour l'oublier")
    web.add_argument("-o", "--output", type=Path, default=site.OUTPUT, help="dossier à écrire")
    web.set_defaults(run=command_site)

    check = commands.add_parser("check", help="contrôler les données")
    check.set_defaults(run=command_check)

    options = parser.parse_args(arguments)
    try:
        options.run(options)
    except data.DataError as error:
        print("Erreur :", error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

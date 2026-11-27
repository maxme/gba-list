"""The "À propos" sheet: counters and explanations."""
from . import config
from .scores import summarise
from .layout import E, column_range, detail_columns


def _counters(games, tracking):
    """(label, formula, value shown before the spreadsheet recalculates)."""
    rows = len(games)
    details = {title: position for position, (title, _, _, _) in enumerate(detail_columns())}
    detail = lambda title: column_range("Détails", details[title], rows)
    mine = lambda key: column_range("Essentiel", E[key], rows)
    figures = [summarise(g) for g in games]
    ids = {g["id"] for g in games}
    tracked = [v for k, v in tracking.items() if k in ids]
    having = lambda key: sum(g.get(key) not in (None, "") for g in games)

    yield "Jeux listés", f"=COUNTA({detail('Name')})", rows
    yield ("Avec une note moyenne", f"=COUNT({mine('average')})", sum(f["average"] is not None for f in figures))
    yield ("Avec au moins 3 notes", f'=COUNTIF({mine("count")},">=3")', sum((f["count"] or 0) >= 3 for f in figures))
    # COUNT for columns of numbers, COUNTA for columns of text.
    for label, function, title, key in (
            ("Avec un titre français", "COUNTA", "French title", "french_title"),
            ("Avec un score Metacritic", "COUNT", "Metacritic (/100)", "metacritic"),
            ("Avec un score Gamekult (GBA)", "COUNT", "Gamekult score (/10)", "gamekult"),
            ("Avec un score Gamekult (autre support seulement)", "COUNT", "Gamekult, other platform (/10)",
             "gamekult_other"),
            ("Avec une note des joueurs GBAmk2", "COUNT", "GBAmk2 players (/100)", "gbamk2_score"),
            ("Avec un total Famitsu du Wikipédia japonais", "COUNT", "Famitsu from Japanese Wikipedia (/40)",
             "famitsu_ja"),
            ("Avec une jaquette", "COUNTA", "Full-size cover", "cover_url"),
            ("Avec une capture d'écran", "COUNTA", "Full-size screenshot", "snapshot_url"),
            ("Avec un développeur", "COUNTA", "Developer", "developer"),
            ("Avec un type de jeu", "COUNTA", "Game type", "type"),
            ("Avec un résumé en français", "COUNTA", "Summary (French)", "summary"),
            ("Avec un compositeur", "COUNTA", "Composer", "composer")):
        yield label, f"={function}({detail(title)})", having(key)
    yield ("Avec une durée de jeu", f"=COUNT({mine('time_normally')})", having("time_normally"))
    for label, key in (("Mes jeux possédés", "owned"), ("Mes jeux terminés", "finished"), ("Mes envies", "wishlist")):
        yield label, f'=COUNTIF({mine(key)},"Oui")', sum(t.get(key) == "Oui" for t in tracked)
    yield ("Jeux que j'ai notés", f"=COUNT({mine('my_rating')})", sum(t.get("my_rating", "") != "" for t in tracked))


def _texts(games):
    checked = sum(g.get("image_match") == "Approximate, checked" for g in games)
    unchecked = sum(g.get("image_match") == "Approximate, please check" for g in games)
    scores_checked = sum(g.get("gbamk2_match") == "Approximate title, checked" for g in games)
    scores_probable = sum(g.get("gbamk2_match") == "Approximate title, probable" for g in games)
    scores_unchecked = sum(g.get("gbamk2_match") == "Approximate title match" for g in games)
    letters = ", ".join(f"{k} = {v}" for k, v in config.LETTER_GRADES.items())
    excluded = (" Publications exclues par réglage : " + ", ".join(sorted(config.EXCLUDED_SOURCES)) + "."
                if config.EXCLUDED_SOURCES else "")
    return (
        ("Feuille « Essentiel »", "La vue principale, une ligne par jeu. Triez et filtrez avec les boutons de la ligne d'en-tête : les images et les calculs suivent leur ligne. Les colonnes à en-tête vert sont les vôtres. La feuille « Détails » garde toutes les informations et leurs sources."),
        ("Note moyenne (/100)", "Moyenne simple de toutes les notes trouvées, chacune ramenée sur 100, une seule fois par publication. À droite du résumé, une colonne par grande source ; « Autres (moyenne /100) » regroupe toutes les autres publications et compte pour « Autres (nombre) » notes. La moyenne est une formule : modifier ou effacer une note à droite la recalcule. Une moyenne fondée sur une ou deux notes dit peu de chose : filtrez « Nb de notes » (3 ou plus, par exemple) avant de trier." + excluded),
        ("Conversion des notes", f"x/y devient x ÷ y × 100 ; les pourcentages sont repris tels quels ; lettres : {letters}. Plusieurs testeurs d'un même magazine : leur moyenne. Famitsu : total sur 40, celui du Wikipédia japonais en priorité. Gamekult : la version GBA seulement. GBAmk2 : à partir de {config.GBAMK2_MIN_VOTES} votes. Pour un article commun à deux versions, la note de la version de la ligne est prise quand elle est indiquée. Sont ignorées : les notes d'autres supports, les seconds tests et rééditions quand une première note existe, et les mentions sans note chiffrée ni lettre. Metacritic et GameRankings sont déjà des moyennes de presse, qui recoupent en partie les autres colonnes."),
        ("Suivi de collection", "« Possédé », « Terminé », « Envie » (Oui / Non), « Ma note (/10) » et « Cote (€) ». Ce tableau est fabriqué par le projet gba-list. La commande « python3 -m gbalist sync » met à jour la feuille Google sans changer son lien et reprend vos saisies. Pour la remplacer par un nouveau fichier, importez-les d'abord (python3 -m gbalist import-collection fichier.xlsx). Ne modifiez pas la colonne « ID »."),
        ("Durées de jeu", "En heures, d'après les envois des membres d'IGDB (igdb.com) : rapide, normale, 100 %, avec le nombre d'envois. Elles valent pour le jeu, toutes consoles confondues. Les jeux sont associés par leur nom ; vides tant que « fetch-durations » n'a pas été lancé, ou si rien n'a été trouvé."),
        ("Cote", "Colonne à remplir vous-même, en euros."),
        ("Associations vérifiées", f"Images dont le nom ne correspondait qu'approximativement : {checked} vérifiées sur la jaquette (les captures d'écran portent le même nom de fichier et n'ont pas été regardées une à une), {unchecked} restant à vérifier. Notes GBAmk2 associées sur un titre approximatif : {scores_checked} jugées cohérentes (titre, date, genre et, pour certains titres traduits, autres noms ou développeur), {scores_probable} probable, {scores_unchecked} restant à vérifier. Les associations « Matched by hand » et « Close spelling » ne sont pas concernées. Les verdicts sont dans data/manual/match_review.csv."),
        ("Titre français", "Le nom français quand il en existe un différent du nom anglais, plus trois jeux dont le titre d'origine est français. « French title source » indique d'où il vient : les noms français de la liste Wikipédia anglaise, la liste Wikipédia française des jeux GBA, votre fichier Gamekult ou le titre d'origine. Accents, majuscules et ponctuation ont été corrigés à la main. Certains sont peut-être des noms descriptifs de la source plutôt que le texte exact de la boîte. Une case vide ne prouve pas qu'il n'existe aucun titre français."),
        ("Type de jeu", "Catégorie pour trier et filtrer. « Type from » indique sa provenance (article Wikipédia, base libretro, catégorie GBAmk2, titre ou correction à la main) ; « Genre detail » garde les mots de la source. Un jeu qui mêle les genres n'a qu'une catégorie."),
        ("Résumés", "Écrits en français pour les 250 jeux les mieux notés selon la feuille « Top 250 », à partir de l'article Wikipédia de chaque jeu (en anglais surtout, en japonais pour six). « Summary source » y renvoie. Ils reformulent en bref, ce ne sont pas des traductions. Certains articles sources sont très courts ou parlent surtout de la version console. À prendre comme un premier jet."),
        ("Classement « Top 250 »", "Classement antérieur à la note moyenne, qui n'a servi qu'à choisir les jeux à résumer : il ne donne donc pas le même ordre. Chaque note y est convertie en position parmi les jeux notés par la même source, puis combinée (Metacritic poids 3, GameRankings 2 à défaut, Gamekult 1,5, Famitsu 1, GBAmk2 1,5 avec un minimum de votes), en ramenant vers le milieu les jeux peu notés. Il est figé et ne suit pas les corrections de notes."),
        ("Crédits", "Réalisation, musique, conception, scénario et production viennent de l'encadré de l'article Wikipédia du jeu. « Multi-platform article, please check » : l'article couvre plusieurs consoles, les noms peuvent concerner une autre version. Une case vide signifie non trouvé."),
        ("Série et joueurs", "« Series » vient de l'article Wikipédia ou de la base libretro ; « Max players » de la base libretro."),
        ("Collecte", "Données collectées le 26 novembre 2026."),
        ("Liste des jeux", "Wikipédia anglais, List of Game Boy Advance games : noms, autres noms, développeurs, éditeurs, dates et régions. L'introduction de la page annonce 1538 jeux ; son tableau compte 1540 lignes, toutes reprises."),
        ("Metacritic", "Liste Game Boy Advance de metacritic.com (448 résultats). Un jeu y figurait deux fois : 447 jeux distincts ont été relevés, tous associés, et un jeu de la liste a pu manquer. Pour les jeux absents de cette liste, le score cité par l'article Wikipédia est repris. « Metacritic score from » précise lequel."),
        ("Autres notes", "Encadrés de notes de l'article Wikipédia de chaque jeu, limités aux chiffres rattachables à la version GBA, chacun sur l'échelle de sa publication. Une case vide signifie rien trouvé ainsi, pas que le jeu n'a jamais été testé."),
        ("Gamekult", "Votre fichier Notes Gamekult - 2022, pour les seuls jeux qui y ont la GBA parmi leurs supports. « Gamekult score » est le test de la version GBA. Quand la note disponible semble concerner un autre support, elle reste à part dans « Gamekult, other platform » : ce peut être un jeu très différent sous le même titre. « Not specified » : le fichier n'indique pas le support."),
        ("GBAmk2", "gba-mk2.com, site japonais de critiques de jeux GBA (archive qui n'accepte plus d'avis). La note est le chiffre affiché sur 100, tiré des avis des joueurs ; beaucoup reposent sur très peu de votes. « GBAmk2 match » indique comment chaque ligne a été associée. « One review for several versions » répète un même avis pour des versions ou volumes jumeaux ; Advance Wars 1 et 2 partagent l'avis de leur compilation japonaise."),
        ("Famitsu (japonais)", "Totaux sur 40 donnés explicitement par le Wikipédia japonais pour la version GBA, pour les seules pages consultées. La colonne « Famitsu » vient du Wikipédia anglais."),
        ("Images", "libretro-thumbnails, Nintendo - Game Boy Advance. Les versions régionales diffèrent. Jaquette : la japonaise quand la source a une vraie boîte japonaise (liste dans data/covers_jp.csv), sinon l'américaine, puis l'européenne ; « Western cover » (Détails) donne un lien vers l'autre. Certains fichiers marqués « Japan » dans la source copient la boîte occidentale : ceux repérés à l'œil n'ont pas été retenus. Captures d'écran : l'américaine est préférée, puis l'européenne, puis la japonaise. Chaque image est une formule IMAGE dans sa cellule. Dans Google Sheets, cliquez sur « Autoriser l'accès » si on vous le demande et restez connecté. « Full-size cover » et « Full-size screenshot » ouvrent l'image en grand."),
        ("Jaquette Wikipédia", "« Wikipedia cover » est un second lien vers la jaquette de l'article. Pour un jeu multi-support, ce peut être la boîte d'une autre console."),
        ("Développeurs", "Quand la liste Wikipédia ne donne pas le développeur, il vient de l'article du jeu ou de la base libretro quand c'est possible."),
        ("Dates et régions", "Dates écrites année-mois-jour pour se trier ; certaines se limitent à l'année ou au mois. « Yes », « No » et « ? » sont repris du tableau Wikipédia : « ? » signifie inconnu."),
    )


LINKS = (("Source : liste", "https://en.wikipedia.org/wiki/List_of_Game_Boy_Advance_games"),
         ("Source : liste française", "https://fr.wikipedia.org/wiki/Liste_de_jeux_Game_Boy_Advance"),
         ("Source : Metacritic",
          "https://www.metacritic.com/browse/game/game-boy-advance/all/all-time/metascore/"),
         ("Source : images", "https://github.com/libretro-thumbnails/Nintendo_-_Game_Boy_Advance"),
         ("Source : notes japonaises", "http://gba-mk2.com/"))


def write_about(book, styles, games, tracking):
    sheet = book.add_worksheet("À propos")
    sheet.set_column(0, 0, 46)
    sheet.set_column(1, 1, 110)
    line = 0
    for label, formula, value in _counters(games, tracking):
        sheet.write_string(line, 0, label, styles.bold)
        sheet.write_formula(line, 1, formula, styles.left, value)
        line += 1
    line += 1
    for label, text in _texts(games):
        sheet.write_string(line, 0, label, styles.bold)
        sheet.write_string(line, 1, text, styles.wrap)
        line += 1
    for label, url in LINKS:
        sheet.write_string(line, 0, label, styles.bold)
        sheet.write_url(line, 1, url)
        line += 1
    return sheet

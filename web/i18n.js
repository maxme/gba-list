"use strict";
// The languages of the interface: English, French, Japanese and Chinese (Mandarin, simplified script).
// The choice stays in this browser. Without one, the first language of the browser that the site
// knows is used, else English. The game data (names, developers, summaries) is not translated;
// only the game types, a fixed list of categories, have a name in each language.
//
// Texts of the pages: an element with data-i18n="key" gets the text of that key, and
// data-i18n-attr="placeholder:key;aria-label:key" sets attributes. data-i18n-vars holds JSON
// values for the {placeholders}. A key with a {n} count can have ".one" and ".other" forms.
// The block between "const I18N_DATA =" and "// end of I18N_DATA" must stay plain JSON:
// tests/test_i18n.py reads it to check that every language has every key.

const I18N_DATA = {
  "languages": {
    "en": { "name": "English", "locale": "en", "html": "en" },
    "fr": { "name": "Français", "locale": "fr-FR", "html": "fr" },
    "ja": { "name": "日本語", "locale": "ja-JP", "html": "ja" },
    "zh": { "name": "中文（简体）", "locale": "zh-CN", "html": "zh-Hans" }
  },
  "messages": {
    "en": {
      "site.title": "Game Boy Advance games",
      "site.description": "Search, filter and compare Game Boy Advance games: box art, screenshots, scores and summaries.",
      "nav.settings": "Settings",
      "nav.back": "Back to the list",
      "lang.label": "Interface language",
      "source.loading": "Loading games…",
      "source.sheet": "Data read from the Google Sheet.",
      "source.copy": "Copy of the data from {day}.",
      "source.sheetFailed": "The Google Sheet could not be read. Copy of the data from {day}.",
      "source.failed": "The games could not be loaded. Please reload the page.",
      "filter.search": "Search for a title",
      "filter.searchPlaceholder": "Metroid, Castlevania…",
      "filter.type": "Game type",
      "filter.allTypes": "All",
      "filter.year": "Year",
      "filter.allYears": "All",
      "filter.time": "Normal length",
      "filter.anyTime": "Any",
      "filter.upTo": "{n} h or less",
      "filter.marks": "Marks",
      "filter.allMarks": "All",
      "filter.owned": "Owned",
      "filter.wanted": "Wanted",
      "filter.unmarked": "Not marked",
      "filter.sort": "Sort by",
      "filter.enough": "At least 3 scores",
      "sort.best": "Highest rated",
      "sort.worst": "Lowest rated",
      "sort.most": "Most scores",
      "sort.name": "Name (A → Z)",
      "sort.zname": "Name (Z → A)",
      "sort.japanese": "Japanese title",
      "sort.old": "Oldest",
      "sort.new": "Newest",
      "sort.short": "Shortest",
      "sort.long": "Longest",
      "sort.marks": "My marks first",
      "list.count.one": "{n} game",
      "list.count.other": "{n} games",
      "list.owned": "{n} owned",
      "list.wanted": "{n} wanted",
      "list.rest": "{n} to discover",
      "list.random": "A random game",
      "list.sortHelp": "Games scored by at least 3 sources come first.",
      "list.empty": "No game matches these criteria.",
      "list.reset": "Clear the filters",
      "list.more": "Show more games",
      "footer.list": "Game list and summaries (in French) from Wikipedia",
      "footer.scores": "Scores: Metacritic, Gamekult, GBAmk2 and the publications cited on Wikipedia.",
      "footer.images": "Images: libretro-thumbnails.",
      "footer.times": "Play times:",
      "footer.unofficial": "Unofficial site, not affiliated with Nintendo.",
      "footer.rights": "Box art and screenshots belong to their publishers.",
      "card.noCover": "No box art",
      "card.join": ", ",
      "score.none": "No score",
      "score.title.one": "Average score out of 100, {n} score",
      "score.title.other": "Average score out of 100, {n} scores",
      "score.aria": "Score {score} out of 100",
      "mark.owned": "Owned",
      "mark.wanted": "Wanted",
      "mark.finished": "Finished",
      "game.myRating": "My rating",
      "game.noRating": "No rating",
      "unit.hours": "{n} h",
      "game.page": "{name} (Game Boy Advance)",
      "game.close": "Close",
      "game.pager": "Previous and next games",
      "game.prev": "← Previous",
      "game.next": "Next →",
      "game.titleIn.en": "In English",
      "game.titleIn.fr": "In French",
      "game.titleIn.ja": "In Japanese",
      "game.titleLine": "{language}: {title}",
      "game.noScreen": "No screenshot",
      "game.screenAlt": "Screenshot of {name}",
      "game.coverAlt": "Box art of {name}",
      "game.type": "Game type",
      "game.year": "Year",
      "game.developer": "Developer",
      "game.publisher": "Publisher",
      "game.quick": "Rushed",
      "game.normal": "Normal length",
      "game.full": "Completionist",
      "game.votes": "Play time submissions",
      "game.summary": "Summary (in French)",
      "game.summaryTranslated": "Summary",
      "game.summaryNote": "Translated from the French summary, not yet proofread.",
      "game.average": "Average score: {score} out of 100",
      "game.scores": "Scores out of 100",
      "game.noScores": "No score found for this game.",
      "game.others": "Others ({n})",
      "game.wikipedia": "Wikipedia article",
      "settings.title": "Settings",
      "settings.page": "Settings – Game Boy Advance games",
      "settings.description": "Settings: interface language, title language, box art, backup of your marks.",
      "settings.local": "These settings stay in this browser.",
      "settings.titles": "Title language",
      "settings.titlesHelp": "The title shown first in the list and on a game's page. When a game has no title in the chosen language, the English name is shown; the other titles stay below. Until you choose, it follows the interface language.",
      "settings.titleEn": "English",
      "settings.titleFr": "French",
      "settings.titleJa": "Japanese",
      "settings.covers": "Box art",
      "settings.coversLegend": "Region of the box art",
      "settings.coversHelp": "The region whose box art is shown. When that region has no box art for a game, the western one is shown instead.",
      "settings.coverJp": "Japanese",
      "settings.coverUs": "American",
      "settings.coverEu": "European",
      "settings.saved": "Saved. The list uses this choice the next time it is shown.",
      "settings.notSaved": "The setting could not be saved in this browser.",
      "settings.marks": "My marks",
      "settings.marksHelp": "The “Owned” and “Wanted” marks are saved in this browser only. Export them to keep them or to use them on another device.",
      "settings.marksCount": "{owned}, {wanted}.",
      "settings.export": "Export my marks",
      "settings.import": "Import a file",
      "settings.exported": "File ready: gba-marks.json.",
      "settings.exportSheet": "Export for the sheet (CSV)",
      "settings.exportedSheet": "File ready: gba-collection.csv.",
      "settings.sheetHelp": "The sheet’s columns (Possédé, Terminé, Envie, Ma note), to import with the import-collection command. An empty cell there clears the matching value.",
      "settings.notExport": "This file is not an export of the marks.",
      "settings.noValid": "No valid mark in this file.",
      "settings.marksNotSaved": "The marks could not be saved in this browser.",
      "settings.imported.one": "{n} mark imported.",
      "settings.imported.other": "{n} marks imported."
    },
    "fr": {
      "site.title": "Les jeux Game Boy Advance",
      "site.description": "Chercher, filtrer et comparer les jeux Game Boy Advance : jaquettes, captures, notes et résumés.",
      "nav.settings": "Réglages",
      "nav.back": "Retour à la liste",
      "lang.label": "Langue de l’interface",
      "source.loading": "Chargement des jeux…",
      "source.sheet": "Données lues dans la feuille Google.",
      "source.copy": "Copie des données du {day}.",
      "source.sheetFailed": "La feuille Google n’a pas pu être lue. Copie des données du {day}.",
      "source.failed": "Les jeux n’ont pas pu être chargés. Rechargez la page.",
      "filter.search": "Chercher un titre",
      "filter.searchPlaceholder": "Metroid, Castlevania…",
      "filter.type": "Type de jeu",
      "filter.allTypes": "Tous",
      "filter.year": "Année",
      "filter.allYears": "Toutes",
      "filter.time": "Durée normale",
      "filter.anyTime": "Peu importe",
      "filter.upTo": "{n} h au plus",
      "filter.marks": "Marques",
      "filter.allMarks": "Toutes",
      "filter.owned": "Possédés",
      "filter.wanted": "Envies",
      "filter.unmarked": "Non marqués",
      "filter.sort": "Trier par",
      "filter.enough": "Au moins 3 notes",
      "sort.best": "Mieux notés",
      "sort.worst": "Moins bien notés",
      "sort.most": "Le plus de notes",
      "sort.name": "Nom (A → Z)",
      "sort.zname": "Nom (Z → A)",
      "sort.japanese": "Titre japonais",
      "sort.old": "Plus anciens",
      "sort.new": "Plus récents",
      "sort.short": "Plus courts",
      "sort.long": "Plus longs",
      "sort.marks": "Mes marques d’abord",
      "list.count.one": "{n} jeu",
      "list.count.other": "{n} jeux",
      "list.owned.one": "{n} possédé",
      "list.owned.other": "{n} possédés",
      "list.wanted.one": "{n} envie",
      "list.wanted.other": "{n} envies",
      "list.rest": "{n} à découvrir",
      "list.random": "Un jeu au hasard",
      "list.sortHelp": "Les jeux notés par au moins 3 sources sont classés en premier.",
      "list.empty": "Aucun jeu ne correspond à ces critères.",
      "list.reset": "Effacer les filtres",
      "list.more": "Afficher plus de jeux",
      "footer.list": "Liste des jeux et résumés d’après Wikipédia",
      "footer.scores": "Notes : Metacritic, Gamekult, GBAmk2 et les publications citées sur Wikipédia.",
      "footer.images": "Images : libretro-thumbnails.",
      "footer.times": "Durées de jeu :",
      "footer.unofficial": "Site non officiel, sans lien avec Nintendo.",
      "footer.rights": "Les jaquettes et captures appartiennent à leurs éditeurs.",
      "card.noCover": "Pas de jaquette",
      "card.join": ", ",
      "score.none": "Pas de note",
      "score.title.one": "Note moyenne sur 100, {n} note",
      "score.title.other": "Note moyenne sur 100, {n} notes",
      "score.aria": "Note {score} sur 100",
      "mark.owned": "Possédé",
      "mark.wanted": "Envie",
      "mark.finished": "Terminé",
      "game.myRating": "Ma note",
      "game.noRating": "Pas de note",
      "unit.hours": "{n} h",
      "game.page": "{name} (Game Boy Advance)",
      "game.close": "Fermer",
      "game.pager": "Jeux précédent et suivant",
      "game.prev": "← Précédent",
      "game.next": "Suivant →",
      "game.titleIn.en": "En anglais",
      "game.titleIn.fr": "En français",
      "game.titleIn.ja": "En japonais",
      "game.titleLine": "{language} : {title}",
      "game.noScreen": "Pas de capture d’écran",
      "game.screenAlt": "Capture d’écran de {name}",
      "game.coverAlt": "Jaquette de {name}",
      "game.type": "Type de jeu",
      "game.year": "Année",
      "game.developer": "Développeur",
      "game.publisher": "Éditeur",
      "game.quick": "Durée rapide",
      "game.normal": "Durée normale",
      "game.full": "Pour tout finir",
      "game.votes": "Envois pour la durée",
      "game.summary": "Résumé",
      "game.summaryTranslated": "Résumé",
      "game.summaryNote": "Traduit du résumé français.",
      "game.average": "Note moyenne : {score} sur 100",
      "game.scores": "Notes sur 100",
      "game.noScores": "Aucune note trouvée pour ce jeu.",
      "game.others": "Autres ({n})",
      "game.wikipedia": "Article Wikipédia",
      "settings.title": "Réglages",
      "settings.page": "Réglages – Les jeux Game Boy Advance",
      "settings.description": "Réglages : langue de l’interface, langue des titres, jaquettes, sauvegarde de vos marques.",
      "settings.local": "Ces réglages restent dans ce navigateur.",
      "settings.titles": "Langue des titres",
      "settings.titlesHelp": "Le titre affiché en premier sur la liste et dans la fiche d’un jeu. Un titre absent dans la langue choisie reprend le nom anglais ; les autres titres restent affichés en dessous. Tant que vous n’avez pas choisi, elle suit la langue de l’interface.",
      "settings.titleEn": "Anglais",
      "settings.titleFr": "Français",
      "settings.titleJa": "Japonais",
      "settings.covers": "Jaquettes",
      "settings.coversLegend": "Région des jaquettes",
      "settings.coversHelp": "La région dont la jaquette est affichée. Si cette région n’a pas de jaquette pour un jeu, c’est la jaquette occidentale qui s’affiche à la place.",
      "settings.coverJp": "Japonaise",
      "settings.coverUs": "Américaine",
      "settings.coverEu": "Européenne",
      "settings.saved": "Enregistré. La liste reprend ce choix à son prochain affichage.",
      "settings.notSaved": "Le réglage n’a pas pu être enregistré dans ce navigateur.",
      "settings.marks": "Mes marques",
      "settings.marksHelp": "Les marques « Possédé » et « Envie » ne sont enregistrées que dans ce navigateur. Exportez-les pour les garder ou les retrouver sur un autre appareil.",
      "settings.marksCount": "{owned}, {wanted}.",
      "settings.export": "Exporter mes marques",
      "settings.import": "Importer un fichier",
      "settings.exported": "Fichier prêt : gba-marks.json.",
      "settings.exportSheet": "Exporter pour la feuille (CSV)",
      "settings.exportedSheet": "Fichier prêt : gba-collection.csv.",
      "settings.sheetHelp": "Les colonnes de la feuille (Possédé, Terminé, Envie, Ma note), à importer avec la commande import-collection. Une case vide y efface la valeur correspondante.",
      "settings.notExport": "Ce fichier n’est pas un export des marques.",
      "settings.noValid": "Aucune marque valide dans ce fichier.",
      "settings.marksNotSaved": "Les marques n’ont pas pu être enregistrées dans ce navigateur.",
      "settings.imported.one": "{n} marque importée.",
      "settings.imported.other": "{n} marques importées."
    },
    "ja": {
      "site.title": "ゲームボーイアドバンスのゲーム",
      "site.description": "ゲームボーイアドバンスのゲームを検索・絞り込み・比較：パッケージ、スクリーンショット、評価、あらすじ。",
      "nav.settings": "設定",
      "nav.back": "一覧に戻る",
      "lang.label": "表示言語",
      "source.loading": "ゲームを読み込んでいます…",
      "source.sheet": "Google スプレッドシートから読み込んだデータです。",
      "source.copy": "{day}時点のデータのコピーです。",
      "source.sheetFailed": "Google スプレッドシートを読み込めませんでした。{day}時点のデータのコピーです。",
      "source.failed": "ゲームを読み込めませんでした。ページを再読み込みしてください。",
      "filter.search": "タイトルを検索",
      "filter.searchPlaceholder": "メトロイド、Castlevania…",
      "filter.type": "ジャンル",
      "filter.allTypes": "すべて",
      "filter.year": "発売年",
      "filter.allYears": "すべて",
      "filter.time": "通常のプレイ時間",
      "filter.anyTime": "指定なし",
      "filter.upTo": "{n}時間以内",
      "filter.marks": "マーク",
      "filter.allMarks": "すべて",
      "filter.owned": "持っている",
      "filter.wanted": "欲しい",
      "filter.unmarked": "マークなし",
      "filter.sort": "並べ替え",
      "filter.enough": "評価3件以上",
      "sort.best": "評価が高い順",
      "sort.worst": "評価が低い順",
      "sort.most": "評価の数が多い順",
      "sort.name": "名前順（A → Z）",
      "sort.zname": "名前順（Z → A）",
      "sort.japanese": "日本語タイトル順",
      "sort.old": "古い順",
      "sort.new": "新しい順",
      "sort.short": "短い順",
      "sort.long": "長い順",
      "sort.marks": "マークしたものを先に",
      "list.count": "{n}本",
      "list.owned": "持っている {n}",
      "list.wanted": "欲しい {n}",
      "list.rest": "未マーク {n}",
      "list.random": "ランダムに1本",
      "list.sortHelp": "3つ以上の評価元があるゲームが先に表示されます。",
      "list.empty": "条件に合うゲームはありません。",
      "list.reset": "絞り込みを解除",
      "list.more": "さらに表示",
      "footer.list": "ゲーム一覧とあらすじ（フランス語）は Wikipedia より",
      "footer.scores": "評価：Metacritic、Gamekult、GBAmk2、および Wikipedia に引用された各誌。",
      "footer.images": "画像：libretro-thumbnails。",
      "footer.times": "プレイ時間：",
      "footer.unofficial": "非公式サイトであり、任天堂とは関係ありません。",
      "footer.rights": "パッケージ画像とスクリーンショットの権利は各発売元に帰属します。",
      "card.noCover": "パッケージ画像なし",
      "card.join": "、",
      "score.none": "評価なし",
      "score.title": "100点満点の平均評価（{n}件）",
      "score.aria": "評価 {score}／100",
      "mark.owned": "持っている",
      "mark.wanted": "欲しい",
      "mark.finished": "クリア済み",
      "game.myRating": "自分の評価",
      "game.noRating": "評価なし",
      "unit.hours": "{n}時間",
      "game.page": "{name}（ゲームボーイアドバンス）",
      "game.close": "閉じる",
      "game.pager": "前後のゲーム",
      "game.prev": "← 前へ",
      "game.next": "次へ →",
      "game.titleIn.en": "英語",
      "game.titleIn.fr": "フランス語",
      "game.titleIn.ja": "日本語",
      "game.titleLine": "{language}：{title}",
      "game.noScreen": "スクリーンショットなし",
      "game.screenAlt": "{name}のスクリーンショット",
      "game.coverAlt": "{name}のパッケージ",
      "game.type": "ジャンル",
      "game.year": "発売年",
      "game.developer": "開発",
      "game.publisher": "発売元",
      "game.quick": "急ぎのクリア",
      "game.normal": "通常のクリア",
      "game.full": "完全クリア",
      "game.votes": "プレイ時間の投稿数",
      "game.summary": "あらすじ（フランス語）",
      "game.summaryTranslated": "あらすじ",
      "game.summaryNote": "フランス語の要約からの翻訳で、まだ校正していません。",
      "game.average": "平均評価：{score}／100",
      "game.scores": "評価（100点満点）",
      "game.noScores": "このゲームの評価は見つかりませんでした。",
      "game.others": "その他（{n}）",
      "game.wikipedia": "Wikipedia の記事",
      "settings.title": "設定",
      "settings.page": "設定 – ゲームボーイアドバンスのゲーム",
      "settings.description": "設定：表示言語、タイトルの言語、パッケージ画像、マークのバックアップ。",
      "settings.local": "これらの設定はこのブラウザにだけ保存されます。",
      "settings.titles": "タイトルの言語",
      "settings.titlesHelp": "一覧とゲームの詳細で最初に表示されるタイトルです。選んだ言語のタイトルがないゲームでは英語名を表示し、ほかのタイトルはその下に表示します。選ぶまでは表示言語に合わせます。",
      "settings.titleEn": "英語",
      "settings.titleFr": "フランス語",
      "settings.titleJa": "日本語",
      "settings.covers": "パッケージ画像",
      "settings.coversLegend": "パッケージ画像の地域",
      "settings.coversHelp": "表示するパッケージ画像の地域です。その地域の画像がないゲームでは、欧米版の画像を代わりに表示します。",
      "settings.coverJp": "日本版",
      "settings.coverUs": "北米版",
      "settings.coverEu": "欧州版",
      "settings.saved": "保存しました。次に一覧を表示したときに反映されます。",
      "settings.notSaved": "この設定をブラウザに保存できませんでした。",
      "settings.marks": "マーク",
      "settings.marksHelp": "「持っている」と「欲しい」のマークはこのブラウザにだけ保存されます。残しておくときや別の端末で使うときはエクスポートしてください。",
      "settings.marksCount": "{owned}、{wanted}。",
      "settings.export": "マークをエクスポート",
      "settings.import": "ファイルをインポート",
      "settings.exported": "ファイルを用意しました：gba-marks.json。",
      "settings.exportSheet": "シート用にエクスポート（CSV）",
      "settings.exportedSheet": "ファイルを用意しました：gba-collection.csv。",
      "settings.sheetHelp": "シートの列（Possédé、Terminé、Envie、Ma note）。import-collection コマンドで取り込みます。空の欄は、シートの対応する値を消します。",
      "settings.notExport": "このファイルはマークのエクスポートではありません。",
      "settings.noValid": "このファイルに有効なマークはありません。",
      "settings.marksNotSaved": "マークをこのブラウザに保存できませんでした。",
      "settings.imported": "{n}件のマークをインポートしました。"
    },
    "zh": {
      "site.title": "Game Boy Advance 游戏",
      "site.description": "搜索、筛选和比较 Game Boy Advance 游戏：封面、截图、评分和简介。",
      "nav.settings": "设置",
      "nav.back": "返回列表",
      "lang.label": "界面语言",
      "source.loading": "正在加载游戏…",
      "source.sheet": "数据读取自 Google 表格。",
      "source.copy": "{day}的数据副本。",
      "source.sheetFailed": "无法读取 Google 表格。显示{day}的数据副本。",
      "source.failed": "无法加载游戏。请刷新页面。",
      "filter.search": "搜索标题",
      "filter.searchPlaceholder": "Metroid、Castlevania…",
      "filter.type": "游戏类型",
      "filter.allTypes": "全部",
      "filter.year": "年份",
      "filter.allYears": "全部",
      "filter.time": "一般通关时长",
      "filter.anyTime": "不限",
      "filter.upTo": "不超过 {n} 小时",
      "filter.marks": "标记",
      "filter.allMarks": "全部",
      "filter.owned": "已拥有",
      "filter.wanted": "想要",
      "filter.unmarked": "未标记",
      "filter.sort": "排序方式",
      "filter.enough": "至少 3 个评分",
      "sort.best": "评分最高",
      "sort.worst": "评分最低",
      "sort.most": "评分数量最多",
      "sort.name": "名称（A → Z）",
      "sort.zname": "名称（Z → A）",
      "sort.japanese": "日文标题",
      "sort.old": "最早",
      "sort.new": "最新",
      "sort.short": "最短",
      "sort.long": "最长",
      "sort.marks": "我的标记优先",
      "list.count": "{n} 款游戏",
      "list.owned": "已拥有 {n}",
      "list.wanted": "想要 {n}",
      "list.rest": "待发现 {n}",
      "list.random": "随机一款游戏",
      "list.sortHelp": "至少有 3 个来源评分的游戏排在前面。",
      "list.empty": "没有符合条件的游戏。",
      "list.reset": "清除筛选",
      "list.more": "显示更多游戏",
      "footer.list": "游戏列表和简介（法语）来自维基百科",
      "footer.scores": "评分：Metacritic、Gamekult、GBAmk2 以及维基百科引用的媒体。",
      "footer.images": "图片：libretro-thumbnails。",
      "footer.times": "游戏时长：",
      "footer.unofficial": "非官方网站，与任天堂无关。",
      "footer.rights": "封面和截图的版权归各发行商所有。",
      "card.noCover": "无封面",
      "card.join": "，",
      "score.none": "暂无评分",
      "score.title": "平均评分（满分 100），共 {n} 个评分",
      "score.aria": "评分 {score}/100",
      "mark.owned": "已拥有",
      "mark.wanted": "想要",
      "mark.finished": "已通关",
      "game.myRating": "我的评分",
      "game.noRating": "未评分",
      "unit.hours": "{n} 小时",
      "game.page": "{name}（Game Boy Advance）",
      "game.close": "关闭",
      "game.pager": "上一款和下一款游戏",
      "game.prev": "← 上一款",
      "game.next": "下一款 →",
      "game.titleIn.en": "英文",
      "game.titleIn.fr": "法文",
      "game.titleIn.ja": "日文",
      "game.titleLine": "{language}：{title}",
      "game.noScreen": "无截图",
      "game.screenAlt": "{name} 的截图",
      "game.coverAlt": "{name} 的封面",
      "game.type": "游戏类型",
      "game.year": "年份",
      "game.developer": "开发商",
      "game.publisher": "发行商",
      "game.quick": "快速通关",
      "game.normal": "一般通关",
      "game.full": "完美通关",
      "game.votes": "时长提交数",
      "game.summary": "简介（法语）",
      "game.summaryTranslated": "简介",
      "game.summaryNote": "译自法语摘要，尚未校对。",
      "game.average": "平均评分：{score}/100",
      "game.scores": "评分（满分 100）",
      "game.noScores": "未找到该游戏的评分。",
      "game.others": "其他（{n}）",
      "game.wikipedia": "维基百科条目",
      "settings.title": "设置",
      "settings.page": "设置 – Game Boy Advance 游戏",
      "settings.description": "设置：界面语言、标题语言、封面、标记备份。",
      "settings.local": "这些设置只保存在此浏览器中。",
      "settings.titles": "标题语言",
      "settings.titlesHelp": "在列表和游戏详情中首先显示的标题。如果游戏没有所选语言的标题，则显示英文名称；其他标题仍显示在下方。在你选择之前，它跟随界面语言。",
      "settings.titleEn": "英文",
      "settings.titleFr": "法文",
      "settings.titleJa": "日文",
      "settings.covers": "封面",
      "settings.coversLegend": "封面地区",
      "settings.coversHelp": "显示哪个地区的封面。如果某款游戏没有该地区的封面，则改为显示欧美版封面。",
      "settings.coverJp": "日版",
      "settings.coverUs": "美版",
      "settings.coverEu": "欧版",
      "settings.saved": "已保存。下次显示列表时生效。",
      "settings.notSaved": "无法在此浏览器中保存该设置。",
      "settings.marks": "我的标记",
      "settings.marksHelp": "“已拥有”和“想要”标记只保存在此浏览器中。导出后可以留作备份，或在其他设备上使用。",
      "settings.marksCount": "{owned}，{wanted}。",
      "settings.export": "导出我的标记",
      "settings.import": "导入文件",
      "settings.exported": "文件已就绪：gba-marks.json。",
      "settings.exportSheet": "导出为表格（CSV）",
      "settings.exportedSheet": "文件已就绪：gba-collection.csv。",
      "settings.sheetHelp": "表格的列（Possédé、Terminé、Envie、Ma note），用 import-collection 命令导入。空白单元格会清除表格中对应的值。",
      "settings.notExport": "此文件不是标记的导出文件。",
      "settings.noValid": "此文件中没有有效的标记。",
      "settings.marksNotSaved": "无法在此浏览器中保存标记。",
      "settings.imported": "已导入 {n} 个标记。"
    }
  },
  "types": {
    "Plate-forme": { "en": "Platformer", "ja": "プラットフォーム", "zh": "平台跳跃" },
    "Sport": { "en": "Sports", "ja": "スポーツ", "zh": "体育" },
    "Jeu de rôle (RPG)": { "en": "Role-playing (RPG)", "ja": "ロールプレイング（RPG）", "zh": "角色扮演（RPG）" },
    "Action": { "en": "Action", "ja": "アクション", "zh": "动作" },
    "Aventure / narratif": { "en": "Adventure / story", "ja": "アドベンチャー", "zh": "冒险 / 剧情" },
    "Action-aventure": { "en": "Action-adventure", "ja": "アクションアドベンチャー", "zh": "动作冒险" },
    "Course": { "en": "Racing", "ja": "レース", "zh": "竞速" },
    "Cartes / plateau / casino": { "en": "Cards / board / casino", "ja": "カード・ボード・カジノ", "zh": "卡牌 / 桌游 / 博彩" },
    "Réflexion / puzzle": { "en": "Puzzle", "ja": "パズル", "zh": "益智 / 解谜" },
    "Simulation / gestion": { "en": "Simulation / management", "ja": "シミュレーション・経営", "zh": "模拟 / 经营" },
    "Compilation": { "en": "Compilation", "ja": "オムニバス", "zh": "合集" },
    "Stratégie": { "en": "Strategy", "ja": "ストラテジー", "zh": "策略" },
    "Combat": { "en": "Fighting", "ja": "対戦格闘", "zh": "格斗" },
    "Tir (FPS / TPS)": { "en": "Shooter (FPS / TPS)", "ja": "シューター（FPS・TPS）", "zh": "射击（FPS / TPS）" },
    "Shoot them up": { "en": "Shoot ’em up", "ja": "シューティング", "zh": "飞行射击" },
    "Beat them all": { "en": "Beat ’em up", "ja": "ベルトスクロールアクション", "zh": "清版动作" },
    "RPG tactique": { "en": "Tactical RPG", "ja": "シミュレーションRPG", "zh": "战棋 RPG" },
    "Action-RPG": { "en": "Action RPG", "ja": "アクションRPG", "zh": "动作 RPG" },
    "Éducatif / quiz": { "en": "Educational / quiz", "ja": "学習・クイズ", "zh": "教育 / 问答" },
    "Mini-jeux / party game": { "en": "Minigames / party", "ja": "ミニゲーム・パーティー", "zh": "小游戏 / 派对" },
    "Rythme / musique": { "en": "Rhythm / music", "ja": "リズム・音楽", "zh": "节奏 / 音乐" },
    "Flipper": { "en": "Pinball", "ja": "ピンボール", "zh": "弹珠台" }
  }
}; // end of I18N_DATA

const I18N = (() => {
  const STORAGE = "gba-interface-language"; // this browser only: "en", "fr", "ja" or "zh"
  const TITLE_STORAGE = "gba-title-language"; // as in app.js and settings.js
  const FALLBACK = "en";
  const known = (code) => Object.hasOwn(I18N_DATA.languages, code);

  // The saved choice, else the first language of the browser the site has, else English.
  function initial() {
    try {
      const saved = localStorage.getItem(STORAGE);
      if (known(saved)) return saved;
    } catch { /* storage refused */ }
    for (const wanted of navigator.languages || [navigator.language || ""]) {
      const base = String(wanted).toLowerCase().split("-")[0];
      if (known(base)) return base;
    }
    return FALLBACK;
  }

  let lang = initial();
  const locale = () => I18N_DATA.languages[lang].locale;

  function lookup(key, count) {
    for (const code of [lang, FALLBACK]) {
      const table = I18N_DATA.messages[code];
      if (typeof count === "number") {
        const form = new Intl.PluralRules(I18N_DATA.languages[code].locale).select(count);
        if (Object.hasOwn(table, `${key}.${form}`)) return table[`${key}.${form}`];
        if (Object.hasOwn(table, `${key}.other`)) return table[`${key}.other`];
      }
      if (Object.hasOwn(table, key)) return table[key];
    }
    return key;
  }

  // t("list.count", { n: 3 }): the text of a key, with its {placeholders} filled in.
  // Numbers and dates are written the way the language writes them; "n" also picks the plural form.
  function t(key, vars = {}) {
    const text = lookup(key, typeof vars.n === "number" ? vars.n : undefined);
    return text.replace(/\{(\w+)\}/g, (whole, name) => {
      if (!Object.hasOwn(vars, name)) return whole;
      const value = vars[name];
      if (typeof value === "number") return value.toLocaleString(locale());
      if (value instanceof Date) return value.toLocaleDateString(locale(), { day: "numeric", month: "long", year: "numeric" });
      return String(value);
    });
  }

  // The name of a game type: the data holds the French name, which is also the filter value.
  function type(name) {
    if (!name || lang === "fr") return name;
    return I18N_DATA.types[name]?.[lang] || name;
  }

  // The title language used until one is chosen in the settings: the interface one when the data
  // has titles in it (English, French, Japanese), else English.
  function titleLanguage() {
    try {
      const saved = localStorage.getItem(TITLE_STORAGE);
      if (["en", "fr", "ja"].includes(saved)) return saved;
    } catch { /* storage refused */ }
    return ["fr", "ja"].includes(lang) ? lang : "en";
  }

  function apply(root = document) {
    document.documentElement.lang = I18N_DATA.languages[lang].html;
    for (const node of root.querySelectorAll("[data-i18n]")) {
      let vars = {};
      try { vars = JSON.parse(node.dataset.i18nVars || "{}"); } catch { /* keep none */ }
      node.textContent = t(node.dataset.i18n, vars);
    }
    for (const node of root.querySelectorAll("[data-i18n-attr]")) {
      for (const pair of node.dataset.i18nAttr.split(";")) {
        const [attribute, key] = pair.split(":").map((part) => part.trim());
        if (attribute && key) node.setAttribute(attribute, t(key));
      }
    }
    for (const select of root.querySelectorAll("select[data-language-switch]")) select.value = lang;
  }

  // A new language: saved, the static texts change, and the page redraws what it wrote itself
  // when it hears "gba:language".
  function set(code) {
    if (!known(code) || code === lang) return;
    lang = code;
    try { localStorage.setItem(STORAGE, code); } catch { /* the choice lasts for this page only */ }
    apply();
    document.dispatchEvent(new CustomEvent("gba:language", { detail: code }));
  }

  for (const select of document.querySelectorAll("select[data-language-switch]")) {
    select.replaceChildren(...Object.entries(I18N_DATA.languages).map(([code, { name, html }]) => {
      const option = new Option(name, code);
      option.lang = html;
      return option;
    }));
    select.addEventListener("change", () => set(select.value));
  }
  apply();

  return { t, type, set, apply, locale, titleLanguage, get lang() { return lang; } };
})();

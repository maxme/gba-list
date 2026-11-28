# gba-list

Fabrique le tableau des 1540 jeux Game Boy Advance (pour Google Sheets), avec une
note moyenne, les durées de jeu et un suivi de collection, met à jour votre
feuille sans changer son lien, et publie un site web.

## Installation (une fois)

Python 3.9 ou plus récent.

```sh
cd ~/work/gba-list
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Dans un nouveau terminal, refaire `cd ~/work/gba-list && source .venv/bin/activate`.

## Commandes

| Commande | Effet |
| --- | --- |
| `python3 -m gbalist sync` | met à jour votre Google Sheet (même lien) et reprend vos saisies |
| `python3 -m gbalist fetch-durations` | télécharge les durées de jeu depuis IGDB |
| `python3 -m gbalist site` | fabrique le site web dans `site/` |
| `python3 -m gbalist build` | écrit `output/Game_Boy_Advance_games.xlsx` |
| `python3 -m gbalist import-collection FICHIER` | reprend vos saisies depuis un export `.xlsx` ou `.csv` |
| `python3 -m gbalist check` | résume les données, liste les notes non comptées |
| `python3 -m unittest discover -s tests` | lance les tests |

## Mettre à jour la feuille sans changer son lien

### Réglage (une fois)

1. Sur <https://console.cloud.google.com>, créer un projet.
2. « API et services » › « Bibliothèque » : activer **Google Sheets API**.
3. « IAM et administration » › « Comptes de service » : créer un compte de
   service (aucun rôle nécessaire).
4. Ouvrir ce compte › « Clés » › « Ajouter une clé » › « Créer une clé » ›
   **JSON**. Enregistrer le fichier téléchargé sous `secrets/google.json`.
5. Dans votre feuille Google, « Partager » avec l'adresse du compte de service
   (champ `client_email` du fichier), rôle **Éditeur**.

La clé donne accès aux seules feuilles partagées avec ce compte. Ne la
transmettez à personne ; le dossier `secrets/` n'est pas versionné.

### Ensuite

```sh
python3 -m gbalist sync --dry-run   # montre les changements, n'écrit rien
python3 -m gbalist sync             # demande confirmation, puis écrit
```

La feuille visée est notée dans `data/manual/sync.json` ; `--sheet LIEN` en
choisit une autre.

Ce que fait `sync` sur l'onglet **Essentiel** :

- il recopie d'abord vos colonnes (« Possédé », « Terminé », « Envie »,
  « Ma note », « Cote ») dans `data/manual/collection.csv`, avec les mêmes règles
  que l'import ci-dessous ; il ne réécrit jamais une de ces colonnes dans la feuille ;
- il réécrit les cellules de données qui diffèrent du projet, après vous les
  avoir montrées. Une correction tapée directement dans la feuille serait donc
  remplacée : mettez-la dans `corrections.csv` ;
- il ne vide jamais une cellule remplie ;
- il retrouve les lignes par « ID » et les colonnes par leur titre : vous pouvez
  trier, déplacer des colonnes et en ajouter ;
- il ajoute une seule fois les colonnes « Cote (€) » et de durée, juste avant
  « ID ». Une colonne que vous supprimez ensuite n'est pas recréée, et une
  colonne que vous aviez déjà supprimée (« Terminé ») ne revient pas ;
- il n'ajoute pas de lignes et ne touche pas aux formules de note moyenne.

Dans **Top 250**, il ne remplace que les jaquettes (retrouvées par le nom du jeu).
Les autres onglets ne sont pas modifiés.

Ne triez pas la feuille pendant l'écriture. En cas de problème : Fichier ›
Historique des versions.

## Jaquettes japonaises

La jaquette japonaise est affichée par défaut, dans la feuille comme sur le site
(une case « Jaquettes japonaises » permet d'y revenir à tout moment). Pour
garder partout les jaquettes occidentales : `JAPANESE_COVERS = False` dans
`gbalist/config.py`, puis `sync`. La feuille Détails d'un nouveau `build` a une
colonne « Western cover ».

`data/covers_jp.csv` liste les jaquettes japonaises ajoutées (`id`, nom du
fichier chez libretro-thumbnails). Beaucoup de fichiers nommés « (Japan) » y sont
en réalité des copies de la boîte américaine ou européenne : seules les boîtes
vérifiées à l'œil sont retenues, les autres jeux gardent leur jaquette. Pour en
écarter une, supprimer sa ligne. Une `cover_url` écrite dans `corrections.csv`
l'emporte toujours.

## Durées de jeu (IGDB)

Réglage, une fois ([documentation](https://api-docs.igdb.com/#account-creation),
usage non commercial gratuit) :

1. Avoir un compte Twitch avec la validation en deux étapes activée.
2. Sur <https://dev.twitch.tv/console>, enregistrer une application : URL de
   redirection `localhost`, type de client **Confidentiel**.
3. « Gérer » › « Nouveau secret ».
4. Créer `secrets/igdb.json` :

```json
{"client_id": "…", "client_secret": "…"}
```

Puis :

```sh
python3 -m gbalist fetch-durations
python3 -m gbalist sync
```

Les durées (heures) sont celles qu'IGDB donne pour le jeu, d'après les envois de
ses membres : « rapide » (jusqu'au générique), « normale » (avec une partie des à-côtés),
« 100 % ». « Votes durée » indique sur combien d'envois elles reposent. Elles ne
distinguent pas les consoles : pour un jeu multi-support, elles peuvent venir
d'une autre version. Les jeux sont associés par leur nom ; en cas de doute, la
case reste vide. La colonne `igdb_name` de `data/imported/durations.csv` permet de
vérifier. Pour écarter une mauvaise association, mettre le champ `time_normally`
(etc.) avec une valeur vide dans `corrections.csv`, et vider la cellule dans la
feuille.

## Cote

« Cote (€) » est une colonne à remplir vous-même (`12,50` ou `12,50 €`). Aucune
source gratuite autorisant cet usage n'a été trouvée (recherche de novembre 2026).

## Site web

`python3 -m gbalist site` écrit dans `site/` des pages fixes (pour GitHub Pages) :
recherche, filtres, tri et fiche de chaque jeu. Sans réglage, le site montre une
copie des données ; relié à la feuille, il la lit à chaque visite.

L'interface existe en anglais, français, japonais et chinois (mandarin, caractères
simplifiés) : le choix se fait en haut de chaque page et reste dans le navigateur.
Sans choix, le site prend la langue du navigateur, sinon l'anglais. Les textes sont
dans `web/i18n.js` ; les données des jeux (noms, développeurs, résumés) ne sont pas
traduites, seuls les types de jeu ont un nom dans chaque langue.

Aperçu sur votre machine : `python3 -m http.server -d site 8000`, puis
<http://localhost:8000>.

### Relier la feuille (une fois)

1. Dans la feuille Google, créer un onglet nommé **Public** et coller en A1 la
   formule affichée par `python3 -m gbalist site`. Elle recopie les colonnes
   publiques d'« Essentiel », choisies par leur titre. Si Sheets la refuse,
   remplacer les virgules entre les arguments par des points-virgules ; s'il
   manque des lignes, en ajouter en bas de l'onglet.
2. Fichier › Partager › Publier sur le Web : choisir **l'onglet Public** (pas
   « Document entier »), format **CSV**, « Publier », copier le lien.
3. `python3 -m gbalist site --csv "LIEN"`. La commande refuse un lien qui
   montre « Possédé », « Terminé », « Envie », « Ma note » ou « Cote ».

Tout ce que contient l'onglet Public devient lisible par n'importe qui : titres,
type, année, durées, notes et résumés. Pour arrêter, même menu Google.

### Mettre en ligne

Ce dossier est la racine du dépôt GitHub. À chaque envoi sur la branche `main`,
GitHub lance les tests, fabrique le site et le publie
(`.github/workflows/pages.yml`) : `site/` n'a pas à être envoyé.

Le `.gitignore` laisse sur votre machine `secrets/`,
`data/manual/collection.csv` (votre collection), `data/manual/sync.json`
(l'adresse de votre feuille), `output/`, `site/`, `.venv/`, les fichiers
`.xlsx` et les fichiers `.json` posés à la racine. **Tout le reste devient
public** avec un dépôt public : le code, les données (dont les notes reprises de
votre fichier Gamekult) et le site. GitHub Pages est gratuit pour un dépôt
public.

Une fois. La première commande met en place le fichier de publication, fourni dans
`ci/` (les outils de Claude ne peuvent pas écrire dans `.github/workflows/`) :

```sh
cd ~/work/gba-list
mkdir -p .github/workflows && mv ci/pages.yml .github/workflows/pages.yml
git init -b main
git add .
git status        # relire la liste : ni secrets/ ni collection.csv
git commit -m "Liste des jeux GBA"
gh repo create gba-list --public --source=. --push
```

Sans l'outil `gh` : créer sur github.com un dépôt vide `gba-list`, puis

```sh
git remote add origin https://github.com/VOTRE_PSEUDO/gba-list.git
git push -u origin main
```

Si GitHub refuse l'envoi à cause du fichier de workflow :
`gh auth refresh -s workflow`, puis recommencer l'envoi.

Ensuite, sur GitHub : dépôt `gba-list` › Settings › Pages › « Build and
deployment » › Source : **GitHub Actions**. Puis onglet Actions › « Site » ›
« Run workflow » (le premier envoi est parti avant ce réglage, sa publication a
donc échoué). L'adresse est `https://VOTRE_PSEUDO.github.io/gba-list/`.

### Mettre à jour

```sh
git add -A
git commit -m "Mise à jour"
git push
```

Les changements faits dans la feuille apparaissent sur le site sans rien envoyer,
après quelques minutes (une fois la feuille reliée, et `data/manual/site.json`
envoyé). Un envoi sert pour un jeu ajouté, une image, un développeur, un éditeur,
le code, ou pour rafraîchir la copie de secours.

Les notes viennent de publications tierces et les images appartiennent à leurs
éditeurs : à vous de juger de leur rediffusion.

## Utilisation avec Google Sheets sans `sync`

1. `python3 -m gbalist build`
2. Dans Google Drive, envoyer le fichier puis l'ouvrir avec Google Sheets.
   Accepter « Autoriser l'accès » pour afficher les images.
3. Dans la feuille **Essentiel**, remplir « Possédé », « Terminé », « Envie »,
   « Ma note (/10) », « Cote (€) ».

**Avant de remplacer la feuille par une nouvelle version**, sinon vos saisies
ne seront pas reprises :

1. Google Sheets : Fichier › Télécharger › Microsoft Excel (.xlsx)
2. `python3 -m gbalist import-collection ~/Downloads/LE_FICHIER.xlsx`
   (ajouter `--dry-run` pour voir les changements sans rien écrire)
3. `python3 -m gbalist build`, puis envoyer le nouveau fichier.

Règles de l'import :

- pour un jeu présent dans le fichier, le fichier a raison, même si les cases ont été vidées ;
- un jeu absent du fichier garde ce qui était enregistré ;
- un import qui effacerait plus de la moitié des jeux enregistrés est refusé (`--force` pour l'imposer) ;
- l'état précédent est gardé dans `data/manual/collection.csv.bak`.

L'import reconnaît aussi une feuille sans colonne « ID » (les jeux sont alors
retrouvés par leur nom) et une colonne de notes intitulée « Maxime's score ».

Seules ces cinq colonnes sont reprises : les autres modifications faites dans
Google Sheets (corrections, colonnes ajoutées, mise en forme) ne le sont pas.
Pour corriger une donnée durablement, utiliser `corrections.csv`.

## Corriger une donnée

`data/manual/corrections.csv`, une ligne par correction :

```csv
id,field,value,note
advance-wars,french_title,Mon titre,pourquoi
advance-wars,scores.IGN,9.9/10,
advance-wars,developer,,une valeur vide efface le champ
```

L'`id` est dans la dernière colonne de la feuille Essentiel. Les noms de champs
sont ceux de `data/games.json` (liste dans `gbalist/data.py`). La colonne
« Other scores » et la note moyenne se recalculent à partir des champs corrigés.

## Vérifier une association

`data/manual/match_review.csv` garde le verdict sur les images et les notes
japonaises associées sur un nom approximatif : `ok`, `probable` ou `wrong`
(l'association est alors retirée). Un verdict ne vaut que pour l'association
regardée (colonne `matched`) ; si elle change, un avertissement s'affiche.

## Note moyenne

Moyenne simple des notes ramenées sur 100, une fois par publication. La règle de
conversion est dans `gbalist/scores.py`, les réglages dans `gbalist/config.py` :
publications exclues, minimum de votes GBAmk2, équivalences de noms, valeur des
notes en lettres, images dans la feuille Détails. Refaire un `build` après un
changement.

Dans le tableau, la moyenne est une formule qui n'utilise que sa propre ligne :
le tri ne la fausse pas.

## Organisation

```
data/games.json               les données (une ligne par jeu)
data/covers_jp.csv            les jaquettes japonaises
data/imported/durations.csv   les durées de jeu (écrit par fetch-durations)
data/manual/collection.csv    votre collection (créé au premier import, non versionné)
data/manual/sync.json         la feuille mise à jour par sync (non versionné)
data/manual/site.json         le lien publié lu par le site
web/                          les pages du site (source)
site/                         le site fabriqué (non versionné)
.github/workflows/pages.yml   la publication du site par GitHub
data/manual/corrections.csv   vos corrections
data/manual/match_review.csv  associations vérifiées
gbalist/                      le code
tests/                        les tests
secrets/                      vos clés (à créer, non versionné)
output/                       tableaux fabriqués (non versionnés)
```

## Origine des données et limites

`data/games.json` reprend les données de la version 5 du tableau, collectées le
26 novembre 2026 (Wikipédia, Metacritic, GBAmk2, libretro-thumbnails, votre
fichier Gamekult). Les jaquettes japonaises ajoutées (27 novembre 2026)
viennent aussi de libretro-thumbnails et libretro-database. **Hormis les durées de jeu, le projet ne sait pas les
collecter à nouveau** : il les transforme, il ne les actualise pas. Les sources et leurs limites
sont décrites dans la feuille « À propos ».

Le classement « Top 250 » est figé dans les données ; il a servi à choisir les
jeux à résumer et ne suit pas la note moyenne.

# Raccourcis du projet. Essayez : make help

PY ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
PORT ?= 8000

.PHONY: help setup site serve stop test check build sync sync-dry durations japanese covers clean

help: ## Liste les commandes
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-12s %s\n", $$1, $$2}'

setup: ## Crée .venv et installe les dépendances
	python3 -m venv .venv
	.venv/bin/pip install -r requirements.txt

site: ## Fabrique le site web dans site/
	$(PY) -m gbalist site

serve: site ## Fabrique le site et le sert sur http://localhost:$(PORT)
	@echo "Ouvrez http://localhost:$(PORT)  (Ctrl+C pour arrêter, ou make stop)"
	$(PY) -m http.server -d site $(PORT)

stop: ## Arrête le serveur lancé par make serve
	@pid=$$(lsof -ti :$(PORT)); if [ -n "$$pid" ]; then kill $$pid && echo "Serveur arrêté (port $(PORT))"; else echo "Rien ne tourne sur le port $(PORT)"; fi

test: ## Lance les tests
	$(PY) -m unittest discover -s tests

check: ## Résume les données et liste les notes non comptées
	$(PY) -m gbalist check

build: ## Écrit output/Game_Boy_Advance_games.xlsx
	$(PY) -m gbalist build

sync-dry: ## Montre les changements de la feuille Google sans rien écrire
	$(PY) -m gbalist sync --dry-run

sync: ## Met à jour la feuille Google (demande confirmation)
	$(PY) -m gbalist sync

durations: ## Télécharge les durées de jeu depuis IGDB (secrets/igdb.json)
	$(PY) -m gbalist fetch-durations

japanese: ## Télécharge les titres japonais (Wikipédia et Wikidata)
	$(PY) -m gbalist fetch-japanese

covers: ## Repère les jaquettes américaines et européennes (libretro)
	$(PY) -m gbalist fetch-covers

clean: ## Supprime les dossiers fabriqués site/ et output/
	rm -rf site output

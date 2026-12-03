# =============================================================================
# la_dictee — Makefile
#
# Cibles principales :
#   make build         Reconstruit les images Docker (web, ai)
#   make rebuild       Reconstruit tout sans cache
#   make up            Démarre la stack (db, web, ai)
#   make down          Arrête tout (conserve les données)
#   make reset         ⚠️ Efface tout et repart de zéro
#   make status        Affiche l'état des conteneurs
#   make logs          Suit les logs en direct
#   make psql          Ouvre un shell SQL
#
# Données :
#   make migrate       Applique les migrations + le seed (hôte, Python)
#   make verify        Affiche le nombre de lignes de chaque table
#
# Qualité :
#   make typecheck     Vérifie les types du frontend (tsc)
#   make test          Lance tous les tests (web, db, ai)
#   make check         Enchaîne typecheck + test
# =============================================================================

# Charger les variables d'environnement depuis .env (obligatoire)
-include .env
export

# Shell plus strict pour éviter les faux positifs
SHELL := /bin/bash

export PYTHONIOENCODING := utf-8

# -----------------------------------------------------------------------------
# Configuration — tout vient de .env, aucun défaut ici.
# -----------------------------------------------------------------------------
PYTHON ?= python
COMPOSE := docker compose

REQUIRED_VARS := POSTGRES_USER POSTGRES_PASSWORD POSTGRES_DB POSTGRES_PORT \
                 SEED_USERNAME_PARENT SEED_USERNAME_ELEVE SEED_PASSWORD SESSION_SECRET

# `make help` reste accessible sans .env ; les autres cibles l'exigent.
ifneq ($(filter help,$(MAKECMDGOALS)),help)
ifeq ($(wildcard .env),)
$(error .env absent — copiez .env.example vers .env)
endif
$(foreach v,$(REQUIRED_VARS),$(if $(strip $($(v))),,$(error $(v) manquant dans .env)))
endif

# DSN utilisé depuis l'hôte (le conteneur db publie POSTGRES_PORT).
HOST_DSN := postgresql://$(POSTGRES_USER):$(POSTGRES_PASSWORD)@localhost:$(POSTGRES_PORT)/$(POSTGRES_DB)

# Cible par défaut
.DEFAULT_GOAL := help

.PHONY: help \
        build rebuild up down reset status logs psql \
        migrate verify \
        typecheck test test-web test-db test-ai check \
        ensure-up


# =============================================================================
# Aide
# =============================================================================
help:
	@echo ""
	@echo "la_dictee — commandes disponibles"
	@echo "======================================================"
	@echo ""
	@echo "  Docker"
	@echo "    make build             Construit les images (web, ai)"
	@echo "    make rebuild           Reconstruit tout sans cache"
	@echo "    make up                Démarre la stack (db, web, ai)"
	@echo "    make down              Arrête tout (conserve les données)"
	@echo "    make reset             ⚠️  Efface tout et repart de zéro"
	@echo "    make status            Affiche l'état des conteneurs"
	@echo "    make logs              Suit les logs en direct"
	@echo "    make psql              Ouvre un shell SQL dans Postgres"
	@echo ""
	@echo "  Données"
	@echo "    make migrate           Applique les migrations + le seed"
	@echo "    make verify            Affiche le nombre de lignes par table"
	@echo ""
	@echo "  Qualité du code"
	@echo "    make typecheck         Vérifie les types du frontend (tsc)"
	@echo "    make test              Lance tous les tests (web, db, ai)"
	@echo "    make check             Enchaîne typecheck + test"
	@echo ""


# =============================================================================
# Docker — cycle de vie
# =============================================================================
build:
	@echo "→ Construction des images (web, ai)…"
	$(COMPOSE) build
	@echo "✓ Images construites."

rebuild:
	@echo "→ Reconstruction complète (sans cache)…"
	$(COMPOSE) build --no-cache
	@echo "✓ Images reconstruites."

up:
	@echo "→ Démarrage de la stack (db, web, ai)…"
	$(COMPOSE) up -d
	@echo "✓ Stack démarrée. État :"
	@$(MAKE) --no-print-directory status

down:
	@echo "→ Arrêt de la stack…"
	$(COMPOSE) down
	@echo "✓ Stack arrêtée."

reset:
	@echo "⚠️  ATTENTION : toutes les données seront supprimées."
	@echo "   (Ctrl+C dans les 3 secondes pour annuler)"
	@ping -n 4 127.0.0.1 > /dev/null 2>&1 || sleep 3
	@echo "→ Suppression des conteneurs, volumes et données…"
	$(COMPOSE) down -v
	@echo "→ Redémarrage sur une base vierge…"
	$(COMPOSE) up -d db
	@$(MAKE) --no-print-directory migrate
	@echo "✓ Reset complet effectué. État :"
	@$(MAKE) --no-print-directory status

status:
	@echo ""
	@echo "État des conteneurs la_dictee"
	@echo "======================================================"
	@$(COMPOSE) ps --format "table {{.Name}}\t{{.Service}}\t{{.Status}}\t{{.Ports}}" || true
	@echo ""
	@echo "Images :"
	@docker images --filter "reference=la_dictee*" \
		--format "  {{.Repository}}:{{.Tag}}  ({{.Size}}, créée {{.CreatedSince}})" || true
	@echo ""

logs:
	$(COMPOSE) logs -f

psql:
	$(COMPOSE) exec db psql -U $(POSTGRES_USER) -d $(POSTGRES_DB)


# =============================================================================
# Données — migrations (hôte, Python)
# =============================================================================

# Le schéma appartient au backend : la migration est un script Python lancé
# depuis l'hôte, pas un service Compose.
migrate: ensure-up
	@echo "→ Application des migrations ($(POSTGRES_DB))…"
	@echo "   DSN : postgresql://$(POSTGRES_USER):***@localhost:$(POSTGRES_PORT)/$(POSTGRES_DB)"
	DATABASE_URL="$(HOST_DSN)" \
	SEED_USERNAME_PARENT="$(SEED_USERNAME_PARENT)" \
	SEED_USERNAME_ELEVE="$(SEED_USERNAME_ELEVE)" \
	SEED_PASSWORD="$(SEED_PASSWORD)" \
	$(PYTHON) services/db/migrate.py
	@echo "✓ Migrations appliquées."

# Vérification post-migration : nombre de lignes par table.
# Dynamique : le SQL parcourt pg_tables, pas de liste figée à maintenir.
verify:
	@echo ""
	@echo "Contenu de la base $(POSTGRES_DB)"
	@echo "======================================================"
	$(COMPOSE) exec -T db psql -U $(POSTGRES_USER) -d $(POSTGRES_DB) \
		-f - < services/db/verify_counts.sql
	@echo ""


# =============================================================================
# Garde-fou : démarre Postgres si nécessaire
# =============================================================================
ensure-up:
	@$(COMPOSE) up -d db


# =============================================================================
# Qualité du code
# =============================================================================
typecheck:
	@echo "→ Vérification des types du frontend…"
	cd apps/web && npx tsc --noEmit
	@echo "✓ Types conformes."

# Les tests web (login) et db (schéma) exigent une base migrée.
test-web: migrate
	@echo "→ Tests du frontend (vitest)…"
	cd apps/web && DATABASE_URL="$(HOST_DSN)" npm test
	@echo "✓ Tests web terminés."

test-db: migrate
	@echo "→ Tests du schéma (pytest)…"
	DATABASE_URL="$(HOST_DSN)" $(PYTHON) -m pytest services/db/tests -q
	@echo "✓ Tests db terminés."

test-ai:
	@echo "→ Tests du service IA (pytest)…"
	$(COMPOSE) run --rm --entrypoint pytest ai tests/ -q
	@echo "✓ Tests ai terminés."

test: test-web test-db test-ai
	@echo ""
	@echo "════════════════════════════════════════════════════════"
	@echo "  ✓ Tous les tests sont verts."
	@echo "════════════════════════════════════════════════════════"

check:
	@echo ""
	@echo "════════════════════════════════════════════════════════"
	@echo "  Contrôle qualité complet"
	@echo "════════════════════════════════════════════════════════"
	@$(MAKE) --no-print-directory typecheck
	@echo ""
	@$(MAKE) --no-print-directory test
	@echo ""
	@echo "════════════════════════════════════════════════════════"
	@echo "  ✓ Tout est vert. Prêt à commiter."
	@echo "════════════════════════════════════════════════════════"
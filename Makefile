SHELL := /bin/bash
COMPOSE := docker compose

.PHONY: help up down restart logs ps build backend-logs frontend-logs db-shell migrate seed \
        test test-backend test-frontend test-e2e lint build-frontend dev-backend dev-frontend clean

help: ## Muestra los comandos disponibles
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

up: ## Levanta todo el stack (db + backend + frontend) en segundo plano
	$(COMPOSE) up -d --build

down: ## Detiene y elimina los contenedores (conserva el volumen de PostgreSQL)
	$(COMPOSE) down

restart: ## Reinicia todo el stack
	$(COMPOSE) restart

ps: ## Estado de los servicios
	$(COMPOSE) ps

logs: ## Logs en vivo de todos los servicios
	$(COMPOSE) logs -f

build: ## Construye las imágenes de backend y frontend
	$(COMPOSE) build

db-shell: ## Consola psql sobre la base de datos
	$(COMPOSE) exec db psql -U $${POSTGRES_USER:-mining360} -d $${POSTGRES_DB:-mining360}

migrate: ## Aplica migraciones Alembic dentro del backend
	$(COMPOSE) exec backend alembic upgrade head

seed: ## Ejecuta la semilla idempotente dentro del backend
	$(COMPOSE) exec backend python -m app.seed.run

test: test-backend test-frontend ## Ejecuta todas las pruebas (backend + frontend)

test-backend: ## Ejecuta pytest contra una base de datos de prueba dedicada
	$(COMPOSE) exec backend python -m pytest -q

test-frontend: ## Ejecuta Vitest en el frontend
	cd frontend && npm run test

test-e2e: ## Ejecuta las pruebas end-to-end con Playwright (requiere navegador instalado)
	cd frontend && npm run test:e2e

build-frontend: ## Compila el frontend con TypeScript + Vite
	cd frontend && npm run build

dev-backend: ## Ejecuta la API localmente en :8010 (requiere PostgreSQL en :5432)
	cd backend && uvicorn app.main:app --reload --port 8010

dev-frontend: ## Ejecuta Vite en :5173 con proxy a la API
	cd frontend && npm run dev

clean: ## Limpia artefactos de build y pruebas locales
	rm -rf frontend/dist frontend/coverage backend/.pytest_cache
	find backend -name '__pycache__' -type d -prune -exec rm -rf {} +

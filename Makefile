.DEFAULT_GOAL := help

.PHONY: help build up down dev-backend dev-frontend bogota medellin test shell logs clean

help:
	@echo ""
	@echo "  Disaster Response Swarm"
	@echo ""
	@echo "  Docker (producción):"
	@echo "  make build          Construir todas las imágenes"
	@echo "  make up             Levantar backend + frontend  →  http://localhost:7002"
	@echo "  make up-ollama      Levantar todo + Ollama local  →  http://localhost:7002"
	@echo "  make down           Parar todos los servicios"
	@echo "  make logs           Ver logs en tiempo real"
	@echo ""
	@echo "  Desarrollo local:"
	@echo "  make dev-backend    FastAPI con hot-reload  →  http://localhost:7001"
	@echo "  make dev-frontend   Vite dev server        →  http://localhost:5173"
	@echo ""
	@echo "  CLI:"
	@echo "  make bogota         Escenario Bogotá (terminal)"
	@echo "  make medellin       Escenario Medellín (terminal)"
	@echo ""
	@echo "  make test           Tests unitarios"
	@echo "  make clean          Borrar contenedores e imágenes"
	@echo ""

build:
	docker compose build backend frontend

up: build
	docker compose up backend frontend

up-ollama: build
	OLLAMA_BASE_URL=http://ollama:11434 docker compose --profile ollama up

down:
	docker compose down

logs:
	docker compose logs -f backend frontend

dev-backend:
	ENV=development uvicorn disaster_swarm.api.main:app --reload --host 0.0.0.0 --port 8000

dev-frontend:
	cd frontend && npm run dev

bogota:
	docker compose run --rm --entrypoint disaster-swarm backend bogota

medellin:
	docker compose run --rm --entrypoint disaster-swarm backend medellin

test:
	docker compose run --rm test

shell:
	docker compose run --rm --entrypoint /bin/bash backend

clean:
	docker compose down --rmi local --volumes --remove-orphans

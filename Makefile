PROJECT_NAME ?= blueagent
FRONTEND_IMAGE ?= blueagent-frontend
BACKEND_IMAGE ?= blueagent-backend
FRONTEND_PORT ?= 8080
BACKEND_PORT ?= 8000
VITE_API_BASE ?= /api
COMPOSE ?= docker compose

export PROJECT_NAME FRONTEND_IMAGE BACKEND_IMAGE FRONTEND_PORT BACKEND_PORT VITE_API_BASE

.PHONY: help build build-frontend build-backend up down restart logs ps test test-frontend test-backend dev-frontend dev-backend clean

help:
	@printf "Targets:\n"
	@printf "  make build          Build frontend and backend Docker images\n"
	@printf "  make build-frontend Build only the frontend image\n"
	@printf "  make build-backend  Build only the backend image\n"
	@printf "  make up             Start local Docker test environment\n"
	@printf "  make down           Stop local Docker test environment\n"
	@printf "  make restart        Restart local Docker test environment\n"
	@printf "  make logs           Follow container logs\n"
	@printf "  make ps             Show container status\n"
	@printf "  make test           Run frontend build and backend import checks\n"
	@printf "  make clean          Remove containers and named volumes\n"

build:
	$(COMPOSE) build

build-frontend:
	docker build --build-arg VITE_API_BASE=$(VITE_API_BASE) -t $(FRONTEND_IMAGE) ./frontend

build-backend:
	docker build -t $(BACKEND_IMAGE) ./backend

up:
	$(COMPOSE) up --build -d

down:
	$(COMPOSE) down

restart: down up

logs:
	$(COMPOSE) logs -f

ps:
	$(COMPOSE) ps

test: test-frontend test-backend

test-frontend:
	cd frontend && npm run build

test-backend:
	cd backend && python -m py_compile main.py agent.py database.py models.py

dev-frontend:
	cd frontend && npm run dev -- --host 0.0.0.0

dev-backend:
	cd backend && uvicorn main:app --host 0.0.0.0 --port $(BACKEND_PORT) --reload

clean:
	$(COMPOSE) down -v --remove-orphans

.DEFAULT_GOAL := help

HOST ?= 0.0.0.0
PORT ?= 8000

run: ## Run the application using uvicorn
	poetry run uvicorn app.main:app --host $(HOST) --port $(PORT)

install: ## Install a dependency using poetry
	@echo "Installing dependency $(LIBRARY)"
	poetry add $(LIBRARY)

uninstall: ## Uninstall a dependency using poetry
	@echo "Uninstalling dependency $(LIBRARY)"
	poetry remove $(LIBRARY)

docker-build: ## Build the Docker image
	docker compose build

docker-up: ## Start the application in Docker
	docker compose up -d --build

docker-down: ## Stop Docker containers
	docker compose down

docker-logs: ## Show Docker container logs
	docker compose logs -f

migrate-create: ## Create a new Alembic migration
	poetry run alembic revision --autogenerate -m "$(MESSAGE)"

migrate-apply: ## Apply all pending Alembic migrations
	poetry run alembic upgrade head

help: ## Show this help message
	@echo Usage: make [command]
	@echo.
	@echo Commands:
	@echo   run                 Run the application using uvicorn
	@echo   install LIBRARY=...  Install a dependency using poetry
	@echo   uninstall LIBRARY=.. Uninstall a dependency using poetry
	@echo   docker-build        Build the Docker image
	@echo   docker-up           Start the application in Docker
	@echo   docker-down         Stop Docker containers
	@echo   docker-logs         Show Docker container logs
	@echo   help                Show this help message
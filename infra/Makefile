.PHONY: up down logs build test clean

APP=ai-video-studio

up: ## Start production stack
	docker-compose -f docker-compose.prod.yml up -d

down: ## Stop production stack
	docker-compose -f docker-compose.prod.yml down

logs: ## View application logs
	docker-compose -f docker-compose.prod.yml logs -f backend frontend

build: ## Rebuild images
	docker-compose -f docker-compose.prod.yml build

test: ## Run test containers
	docker-compose -f docker-compose.test.yml up -d
	docker compose -f docker-compose.test.yml exec backend pytest -q

clean: ## Remove old images and containers
	docker container prune -f
	docker image prune -f -a
	docker system prune -f

shell-backend: ## Open shell in backend
	docker-compose -f docker-compose.prod.yml exec backend /bin/sh

shell-celery: ## Open shell in celery worker
	docker-compose -f docker-compose.prod.yml exec celery /bin/sh

ps: ## List running containers
	docker-compose -f docker-compose.prod.yml ps

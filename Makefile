SHELL := /bin/bash

.PHONY: up down logs seed test lint format migrate shell-api shell-db demo-data

up:
	docker compose up --build

down:
	docker compose down -v

logs:
	docker compose logs -f --tail=200

migrate:
	docker compose run --rm api alembic upgrade head

seed:
	docker compose run --rm api python -m app.seed --documents 600 --annotations 1600

test:
	docker compose run --rm api pytest -q
	docker compose run --rm web npm test -- --run

lint:
	docker compose run --rm api ruff check app tests
	docker compose run --rm api mypy app
	docker compose run --rm web npm run lint

format:
	docker compose run --rm api ruff format app tests
	docker compose run --rm web npm run format

shell-api:
	docker compose exec api bash

shell-db:
	docker compose exec postgres psql -U human_data -d human_data

demo-data:
	python scripts/generate_example_dataset.py --documents 500 --annotations 1200

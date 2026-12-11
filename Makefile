.PHONY: up up-lite down logs smoke seed eval lint test reset

up:
	docker compose up --build -d

up-lite:
	docker compose up --build -d postgres qdrant docling api frontend

down:
	docker compose down

logs:
	docker compose logs -f

smoke:
	docker compose exec api python -m app.smoke

seed:
	python scripts/generate_corpus.py

eval:
	docker compose exec api python -m app.eval_runner

lint:
	cd backend && python -m flake8 app tests

format:
	cd backend && python -m black app tests

test:
	cd backend && python -m pytest -q

reset:
	docker compose down -v

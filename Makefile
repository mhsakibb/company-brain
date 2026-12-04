.PHONY: up up-lite down logs smoke seed eval lint test reset

up:
	docker compose up --build -d

up-lite:
	docker compose --profile lite up --build -d

down:
	docker compose down

logs:
	docker compose logs -f

smoke:
	docker compose exec api python -m app.smoke

seed:
	python scripts/generate_corpus.py

lint:
	cd backend && flake8 app tests && black --check app tests

format:
	cd backend && black app tests

test:
	cd backend && pytest -q

eval:
	@echo "Evaluation suite will be wired in Step 7 (make eval)."

reset:
	docker compose down -v

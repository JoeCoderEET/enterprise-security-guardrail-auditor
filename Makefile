.PHONY: install dev-api dev-dashboard test test-unit test-integration db-init docker-up docker-down lint format

install:
	pip install -r requirements.txt

dev-api:
	PYTHONPATH=. uvicorn api.main:app --reload --port 8000

dev-dashboard:
	PYTHONPATH=. streamlit run dashboard/app.py --server.port 8501

test:
	PYTHONPATH=. pytest

test-unit:
	PYTHONPATH=. pytest tests/unit -v

test-integration:
	PYTHONPATH=. pytest tests/integration -v

db-init:
	PYTHONPATH=. python -c "from db.database import init_db; init_db(); print('DB initialized at data/guardrail.db')"

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

lint:
	ruff check .

format:
	ruff format .

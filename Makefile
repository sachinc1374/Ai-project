.PHONY: help install train train-quick demo api dashboard test clean docker-up docker-down

help:
	@echo "Targets:"
	@echo "  install       - install python dependencies"
	@echo "  train         - train on medium dataset (~115k rows)"
	@echo "  train-quick   - smoke-test training on tiny dataset"
	@echo "  train-large   - train on full ~280k rows"
	@echo "  demo          - score 4 demo transactions"
	@echo "  api           - run FastAPI on http://localhost:8000"
	@echo "  dashboard     - run Streamlit on http://localhost:8501"
	@echo "  test          - run unit tests"
	@echo "  clean         - remove generated artifacts"
	@echo "  docker-up     - build & run train + api + dashboard via compose"
	@echo "  docker-down   - stop compose stack"

install:
	pip install -r requirements.txt

train:
	python -m scripts.train

train-quick:
	python -m scripts.train --quick

train-large:
	python -m scripts.train --large

demo:
	python -m scripts.score_demo

api:
	uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload

dashboard:
	streamlit run dashboard/app.py

test:
	pytest -q tests/

clean:
	rm -rf artifacts/models artifacts/plots artifacts/reports
	rm -rf data/processed
	find . -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true

docker-up:
	docker compose up --build

docker-down:
	docker compose down

.PHONY: install corpus test eval up serve demo-users
install:
	pip install -e ".[dev]"
corpus:
	python -m scripts.generate_corpus data/corpus
test:
	python -m pytest -q
eval: corpus
	python -m app.evaluation.runner --golden data/golden_set_large.json
up:
	docker compose up -d
serve:
	uvicorn app.api:app --reload

demo-users:
	python -m scripts.create_user --demo

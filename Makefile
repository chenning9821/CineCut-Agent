PYTHON=python
PIP=$(PYTHON) -m pip
UVICORN=$(PYTHON) -m uvicorn

.PHONY: install install-video api gradio test demo eval train-reranker lint fmt

install:
	$(PIP) install -e .

install-video:
	$(PIP) install -e .[video]

api:
	$(UVICORN) app.main:app --host 0.0.0.0 --port 8000 --reload --app-dir backend

gradio:
	$(PYTHON) -m frontend.gradio_app.app

test:
	$(PYTHON) -m pytest

demo:
	$(PYTHON) scripts/run_demo.py

eval:
	$(PYTHON) scripts/run_eval.py --benchmark sample_data/benchmark.json

train-reranker:
	$(PYTHON) scripts/train_reranker.py --pairs sample_data/preference_pairs.json

lint:
	$(PYTHON) -m ruff check backend tests scripts

fmt:
	$(PYTHON) -m ruff format backend tests scripts

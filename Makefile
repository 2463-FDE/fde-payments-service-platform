PYTHON ?= python3
VENV := .venv
BIN := $(VENV)/bin
API_PORT ?= 8461
WEB_PORT ?= 8462

.PHONY: setup run dev reset test test-python test-web lint build check clean-local

setup:
	$(PYTHON) -m venv $(VENV)
	$(BIN)/python -m pip install --upgrade pip
	$(BIN)/python -m pip install -e '.[dev]'
	npm --prefix apps/web install

run: build
	PAYMENTS_DATA_DIR=.local $(BIN)/uvicorn payments_platform.api:create_app --factory --host 127.0.0.1 --port $(API_PORT)

dev:
	PAYMENTS_DATA_DIR=.local API_PORT=$(API_PORT) WEB_PORT=$(WEB_PORT) $(BIN)/python scripts/dev.py

reset:
	PAYMENTS_DATA_DIR=.local $(BIN)/python scripts/reset_demo.py

test: test-python test-web

# The coverage gate exercises executable APIs and domain behavior.
test-python:
	$(BIN)/pytest --cov=payments_platform --cov-report=term-missing

test-web:
	npm --prefix apps/web test -- --run

lint:
	$(BIN)/ruff check src tests scripts
	npm --prefix apps/web run lint

build:
	npm --prefix apps/web run build

check: lint test build
	$(BIN)/python scripts/check_docs.py

clean-local:
	PAYMENTS_DATA_DIR=.local $(BIN)/python scripts/reset_demo.py --remove-only

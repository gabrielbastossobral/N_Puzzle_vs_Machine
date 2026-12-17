ifeq ($(OS),Windows_NT)
PYTHON ?= py
BIN := .venv/Scripts
else
PYTHON ?= python3
BIN := .venv/bin
endif

PY := $(BIN)/python
STAMP := .venv/installed

all: $(STAMP)

$(STAMP): requirements.txt requirements-dev.txt
	$(PYTHON) -m venv .venv
	$(PY) -m pip install -q -r requirements-dev.txt
	$(PY) -c "open('$(STAMP)', 'w').close()"

# make run ARGS="examples/3-enunciado.txt -H linear"
run: all
	$(PY) main.py $(ARGS)

web: all
	$(PY) -m uvicorn npuzzle.web:app --reload --port 8000

test: all
	$(PY) -m pytest -q

lint: all
	$(PY) -m ruff check .

clean:
	$(PYTHON) -c "import pathlib, shutil; [shutil.rmtree(p, True) for p in [*pathlib.Path('npuzzle').rglob('__pycache__'), *pathlib.Path('tests').rglob('__pycache__'), '.pytest_cache', '.ruff_cache']]"

fclean: clean
	$(PYTHON) -c "import shutil; shutil.rmtree('.venv', True)"

re: fclean all

.PHONY: all run web test lint clean fclean re

PYTHON = python3
PIP = pip
MAP = maps/easy/easy_map.txt

.PHONY: all install run debug clean lint lint-strict help

all: install lint

install:
	@echo "Installing dependencies with pip..."
	$(PIP) install --upgrade pip
	$(PIP) install flake8 mypy pygame pytest

run:
	$(PYTHON) main.py $(MAP)

gui:
	$(PYTHON) main.py $(MAP) --gui

debug:
	$(PYTHON) -m pdb main.py $(MAP)

clean:
	@echo "Cleaning up Python temporary files and caches..."
	rm -rf __pycache__ .mypy_cache .pytest_cache *.pyc
	find . -type d -name "__pycache__" -exec rm -rf {} +

lint:
	@echo "Running linter checks and strict type checking..."
	flake8 *.py
	mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	flake8 *.py
	mypy *.py --strict

help:
	@echo "Available commands:"
	@echo "  make install     - Install required libraries"
	@echo "  make run MAP=... - Run the simulation via the console"
	@echo "  make gui MAP=... - Run the simulation with a Pygame interface"
	@echo "  make lint        - Run static analysis using mypy and flake8"
	@echo "  make clean       - Delete .pyc files and cache directories"
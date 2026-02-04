# ==============================================================================
# Makefile for di-effect
# ==============================================================================

.PHONY: help check policy test examples data-platform matrix benchmarks lock dev-install optional-install

help:
	@echo "Targets: check policy test examples data-platform matrix benchmarks lock dev-install optional-install"

check: policy test

policy:
	python scripts/run_policy.py

test:
	python scripts/run_tests.py

examples:
	python scripts/run_examples.py

data-platform:
	python scripts/run_data_platform_examples.py

matrix:
	python scripts/run_matrix_tests.py

benchmarks:
	python scripts/run_benchmarks.py

dev-install:
	python -m pip install --upgrade pip
	python -m pip install -r requirements-dev.txt

optional-install:
	python -m pip install -r requirements-optional.txt

lock:
	uv pip compile requirements-dev.txt -o requirements.lock

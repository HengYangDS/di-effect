# ==============================================================================
# Makefile for di-effect
# ==============================================================================

.PHONY: \
	help \
	check \
	policy \
	lint \
	type-check \
	format \
	format-check \
	ide-check \
	ide-sync \
	ide-apply \
	test \
	test-fast \
	test-unit \
	test-integration \
	test-e2e \
	test-property \
	test-benchmark \
	benchmark-baseline \
	benchmark-compare \
	test-allure \
	examples \
	data-platform \
	matrix \
	docs \
	lock \
	lock-dev \
	lock-optional \
	lock-optional-pydantic1 \
	lock-optional-pydantic2 \
	dev-install \
	optional-install-pydantic1 \
	optional-install-pydantic2 \
	env-help \
	env-uv \
	env-conda \
	env-poetry \
	clean-artifacts \
	clean-artifacts-dry \
	airflow-pause \
	airflow-unpause \
	airflow-trigger \
	airflow-clean

DAG_ID ?=
RUN_ID ?=
STATES ?= failed,queued
PYTHON_DEFAULT ?= $(shell python scripts/_shared/print_python_default.py)
RUFF_PATHS = packages scripts tests examples tools docs conftest.py sitecustomize.py

help:
	@echo "Targets: check policy lint type-check format format-check ide-check ide-sync ide-apply test test-fast test-unit test-integration test-e2e test-property test-benchmark benchmark-baseline benchmark-compare test-allure examples data-platform matrix docs lock lock-optional lock-optional-pydantic1 lock-optional-pydantic2 dev-install optional-install-pydantic1 optional-install-pydantic2 env-help env-uv env-conda env-poetry clean-artifacts clean-artifacts-dry airflow-pause airflow-unpause airflow-trigger airflow-clean"

check: policy lint test

policy:
	python scripts/run/run_policy.py

lint: format-check type-check
	python -m ruff check $(RUFF_PATHS)

type-check:
	python scripts/run/run_mypy.py

format:
	python -m ruff format $(RUFF_PATHS)

format-check:
	python -m ruff format --check $(RUFF_PATHS)

ide-check:
	python scripts/sync/sync_ide_settings.py --check --ide-dir .config/ide/pycharm

ide-sync:
	python scripts/sync/sync_ide_settings.py --ide-dir .config/ide/pycharm

ide-apply:
	python scripts/sync/sync_ide_settings.py --ide-dir .idea

test:
	python scripts/run/run_tests.py

test-fast:
	python scripts/run/run_tests.py --fast

test-unit:
	python scripts/run/run_tests.py --pytest-args tests/unit

test-integration:
	python scripts/run/run_tests.py --pytest-args tests/integration

test-e2e:
	python scripts/run/run_tests.py --pytest-args tests/e2e

test-property:
	DI_EFFECT_PROPERTY_TESTS=1 python scripts/run/run_tests.py --pytest-args tests/property

test-benchmark:
	python -m pytest tests/benchmarks/ -o addopts="" --benchmark-only --benchmark-autosave -v

benchmark-baseline:
	@echo "Usage: make benchmark-baseline NAME=<baseline_name>"
	@if [ -z "$(NAME)" ]; then \
		echo "Error: NAME is required. Example: make benchmark-baseline NAME=initial"; \
		exit 1; \
	fi
	python scripts/benchmarks/baseline.py save $(NAME)

benchmark-compare:
	python scripts/benchmarks/compare.py --threshold 0.20

test-allure:
	python scripts/run/run_tests.py --allure --allure-single-file

examples:
	python scripts/run/run_examples.py

data-platform:
	python scripts/run/run_data_platform_examples.py

matrix:
	python scripts/run/run_matrix_tests.py

docs:
	python scripts/run/run_docs.py

dev-install:
	python -c "import subprocess, sys; spec = 'pip<24' if sys.version_info < (3, 8) else 'pip'; subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--upgrade', '--disable-pip-version-check', spec])"
	python -m pip install -r .config/requirements/requirements-dev.txt

optional-install-pydantic1:
	python -m pip install -r .config/requirements/requirements-optional-pydantic1.txt

optional-install-pydantic2:
	python -m pip install -r .config/requirements/requirements-optional-pydantic2.txt

env-help:
	python scripts/env/bootstrap_env.py

env-uv:
	python scripts/env/bootstrap_env.py --tool uv

env-conda:
	python scripts/env/bootstrap_env.py --tool conda

env-poetry:
	python scripts/env/bootstrap_env.py --tool poetry

clean-artifacts:
	python scripts/maintenance/clean_artifacts.py --apply

clean-artifacts-dry:
	python scripts/maintenance/clean_artifacts.py

lock-dev:
	uv pip compile --python $(PYTHON_DEFAULT) .config/requirements/requirements-dev.txt -o .config/requirements/requirements-dev.lock

lock: lock-dev lock-optional

lock-optional: lock-optional-pydantic1 lock-optional-pydantic2

lock-optional-pydantic1:
	uv pip compile --python $(PYTHON_DEFAULT) .config/requirements/requirements-optional-pydantic1.txt -o .config/requirements/requirements-optional-pydantic1.lock

lock-optional-pydantic2:
	uv pip compile --python $(PYTHON_DEFAULT) .config/requirements/requirements-optional-pydantic2.txt -o .config/requirements/requirements-optional-pydantic2.lock

airflow-pause:
	python scripts/ops/airflow_ops.py pause --dag-id $(DAG_ID)

airflow-unpause:
	python scripts/ops/airflow_ops.py unpause --dag-id $(DAG_ID)

airflow-trigger:
	python scripts/ops/airflow_ops.py trigger --dag-id $(DAG_ID) $(if $(RUN_ID),--run-id $(RUN_ID),)

airflow-clean:
	python scripts/ops/airflow_ops.py clean --dag-id $(DAG_ID) --states $(STATES)

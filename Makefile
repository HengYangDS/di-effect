# ==============================================================================
# Makefile for di-effect
# ==============================================================================

.PHONY: help check policy test test-fast test-unit test-integration test-e2e test-property test-allure examples data-platform matrix benchmarks lock lock-optional lock-optional-pydantic1 lock-optional-pydantic2 dev-install optional-install env-help env-uv env-conda env-poetry clean-artifacts clean-artifacts-dry airflow-pause airflow-unpause airflow-trigger airflow-clean

DAG_ID ?=
RUN_ID ?=
STATES ?= failed,queued

help:
	@echo "Targets: check policy test test-fast test-unit test-integration test-e2e test-property test-allure examples data-platform matrix benchmarks lock lock-optional lock-optional-pydantic1 lock-optional-pydantic2 dev-install optional-install env-help env-uv env-conda env-poetry clean-artifacts clean-artifacts-dry airflow-pause airflow-unpause airflow-trigger airflow-clean"

check: policy test

policy:
	python scripts/run_policy.py

test:
	python scripts/run_tests.py

test-fast:
	python scripts/run_tests.py --fast

test-unit:
	python scripts/run_tests.py --pytest-args tests/unit

test-integration:
	python scripts/run_tests.py --pytest-args tests/integration

test-e2e:
	python scripts/run_tests.py --pytest-args tests/e2e

test-property:
	DI_EFFECT_PROPERTY_TESTS=1 python scripts/run_tests.py --pytest-args tests/property

test-allure:
	python scripts/run_tests.py --allure --allure-single-file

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

env-help:
	python scripts/bootstrap_env.py

env-uv:
	python scripts/bootstrap_env.py --tool uv

env-conda:
	python scripts/bootstrap_env.py --tool conda

env-poetry:
	python scripts/bootstrap_env.py --tool poetry

clean-artifacts:
	python scripts/clean_artifacts.py --apply

clean-artifacts-dry:
	python scripts/clean_artifacts.py

lock:
	uv pip compile --python 3.11 requirements-dev.txt -o requirements.lock

lock-optional: lock-optional-pydantic1 lock-optional-pydantic2

lock-optional-pydantic1:
	uv pip compile --python 3.11 requirements-optional-pydantic1.txt -o requirements-optional-pydantic1.lock

lock-optional-pydantic2:
	uv pip compile --python 3.11 requirements-optional-pydantic2.txt -o requirements-optional-pydantic2.lock

airflow-pause:
	python scripts/airflow_ops.py pause --dag-id $(DAG_ID)

airflow-unpause:
	python scripts/airflow_ops.py unpause --dag-id $(DAG_ID)

airflow-trigger:
	python scripts/airflow_ops.py trigger --dag-id $(DAG_ID) $(if $(RUN_ID),--run-id $(RUN_ID),)

airflow-clean:
	python scripts/airflow_ops.py clean --dag-id $(DAG_ID) --states $(STATES)

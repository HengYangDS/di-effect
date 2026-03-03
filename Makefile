# ==============================================================================
# Makefile for di-effect
# ==============================================================================

# ------------------------------------------------------------------------------
# Variables
# ------------------------------------------------------------------------------
DAG_ID ?=
RUN_ID ?=
STATES ?= failed,queued
PYTHON_DEFAULT ?= $(shell python -m di_effect_tooling.python.print_default)
# Dataeng optional deps exclude py312; override to 3.11 to pin soda deps.
PYTHON_DATAENG_LOCK ?= $(PYTHON_DEFAULT)
RUFF_PATHS = packages scripts tests examples tools docs conftest.py sitecustomize.py

# ------------------------------------------------------------------------------
# Help
# ------------------------------------------------------------------------------
.PHONY: help
help:
	@echo "Quality: check policy lint type-check format format-check precommit-fast gitleaks"
	@echo "IDE: ide-check ide-sync ide-apply"
	@echo "Tests: test test-fast test-changed test-changed-fast test-unit test-integration test-e2e test-property test-benchmark test-allure matrix"
	@echo "Benchmarks: benchmark-baseline benchmark-compare"
	@echo "Docs: docs doc-checks-fast"
	@echo "Examples: examples data-platform"
	@echo "Agentic: agentic-quick agentic-standard agentic-hardening"
	@echo "Markdown: markdown-compact-metrics-check markdown-compact-metrics-fix"
	@echo "Env: dev-install optional-install-pydantic1 optional-install-pydantic2 optional-install-pydantic2-orchestration optional-install-pydantic2-governance optional-install-pydantic2-db optional-install-pydantic2-dataeng env-help env-uv env-conda env-poetry"
	@echo "Lockfiles: lock lock-dev lock-optional lock-optional-pydantic1 lock-optional-pydantic2 lock-optional-pydantic2-orchestration lock-optional-pydantic2-governance lock-optional-pydantic2-db lock-optional-pydantic2-dataeng"
	@echo "Maintenance: clean-artifacts clean-artifacts-dry git-clean git-clean-dry git-setup git-setup-global"
	@echo "Airflow: airflow-pause airflow-unpause airflow-trigger airflow-clean"

# ------------------------------------------------------------------------------
# Quality Gates
# ------------------------------------------------------------------------------
.PHONY: check policy lint type-check format format-check precommit-fast gitleaks
check: policy lint test

policy:
	python -m scripts.run.run_policy

lint: format-check type-check
	python -m ruff check $(RUFF_PATHS)

type-check:
	python -m scripts.run.run_mypy

format:
	python -m ruff format $(RUFF_PATHS)

format-check:
	python -m ruff format --check $(RUFF_PATHS)

precommit-fast:
	python -m pre_commit run

gitleaks:
	python -m pre_commit run gitleaks --all-files --hook-stage manual --color always
	@if [ -x .bin/gitleaks ]; then \
		mkdir -p var/reports/gitleaks; \
		.bin/gitleaks detect --no-git --report-format json --report-path var/reports/gitleaks/report.json --redact; \
	else \
		echo "gitleaks binary not found at .bin/gitleaks; skip binary scan"; \
		echo "Fetch like CI: GITLEAKS_VERSION=8.18.4; mkdir -p .bin; \\"; \
		echo "  curl -sL https://github.com/gitleaks/gitleaks/releases/download/v$$GITLEAKS_VERSION/gitleaks_$${GITLEAKS_VERSION}_linux_x64.tar.gz | tar -xz -C .bin gitleaks"; \
	fi

# ------------------------------------------------------------------------------
# IDE
# ------------------------------------------------------------------------------
.PHONY: ide-check ide-sync ide-apply
ide-check:
	python -m scripts.sync.sync_ide_settings --check --ide-dir .config/ide/pycharm

ide-sync:
	python -m scripts.sync.sync_ide_settings --ide-dir .config/ide/pycharm

ide-apply:
	python -m scripts.sync.sync_ide_settings --ide-dir .idea

# ------------------------------------------------------------------------------
# Tests
# ------------------------------------------------------------------------------
.PHONY: test test-fast test-changed test-changed-fast test-unit test-integration test-e2e test-property test-benchmark test-allure matrix
test:
	python -m scripts.run.run_tests

test-fast:
	python -m scripts.run.run_tests --fast

test-changed:
	python -m scripts.run.run_changed_tests

test-changed-fast:
	python -m scripts.run.run_changed_tests --fast

test-unit:
	python -m scripts.run.run_tests --pytest-args tests/unit

test-integration:
	python -m scripts.run.run_tests --pytest-args tests/integration

test-e2e:
	python -m scripts.run.run_tests --pytest-args tests/e2e

test-property:
	DI_EFFECT_PROPERTY_TESTS=1 python -m scripts.run.run_tests --pytest-args tests/property

test-benchmark:
	python -m pytest tests/benchmarks/ -o addopts="" --benchmark-only --benchmark-autosave -v

test-allure:
	python -m scripts.run.run_tests --allure --allure-single-file

matrix:
	python -m scripts.run.run_matrix_tests

# ------------------------------------------------------------------------------
# Benchmarks
# ------------------------------------------------------------------------------
.PHONY: benchmark-baseline benchmark-compare
benchmark-baseline:
	@echo "Usage: make benchmark-baseline NAME=<baseline_name>"
	@if [ -z "$(NAME)" ]; then \
		echo "Error: NAME is required. Example: make benchmark-baseline NAME=initial"; \
		exit 1; \
	fi
	python -m scripts.benchmarks.baseline save $(NAME)

benchmark-compare:
	python -m scripts.benchmarks.compare --threshold 0.20

# ------------------------------------------------------------------------------
# Docs and Examples
# ------------------------------------------------------------------------------
.PHONY: docs doc-checks-fast examples data-platform agentic-quick agentic-standard agentic-hardening markdown-compact-metrics-check markdown-compact-metrics-fix
docs:
	python -m scripts.run.run_docs

doc-checks-fast:
	python -m scripts.run.run_doc_checks_fast

examples:
	python -m scripts.run.run_examples

data-platform:
	python -m scripts.run.run_data_platform_examples

agentic-quick:
	python -m scripts.run.run_agentic_workflow --profile quick

agentic-standard:
	python -m scripts.run.run_agentic_workflow --profile standard

agentic-hardening:
	python -m scripts.run.run_agentic_workflow --profile hardening

markdown-compact-metrics-check:
	python -m scripts.maintenance.normalize_markdown_compact_metrics --check docs examples README.md

markdown-compact-metrics-fix:
	python -m scripts.maintenance.normalize_markdown_compact_metrics docs examples README.md

# ------------------------------------------------------------------------------
# Environment and Installs
# ------------------------------------------------------------------------------
.PHONY: dev-install optional-install-pydantic1 optional-install-pydantic2 optional-install-pydantic2-orchestration optional-install-pydantic2-governance optional-install-pydantic2-db optional-install-pydantic2-dataeng env-help env-uv env-conda env-poetry
dev-install:
	python -c "import subprocess, sys; spec = 'pip<24' if sys.version_info < (3, 8) else 'pip'; subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--upgrade', '--disable-pip-version-check', spec])"
	python -m pip install -r .config/requirements/requirements-dev.txt

optional-install-pydantic1:
	python -m pip install -r .config/requirements/requirements-optional-pydantic1.txt

optional-install-pydantic2:
	python -m pip install -r .config/requirements/requirements-optional-pydantic2.txt

optional-install-pydantic2-orchestration:
	python -m pip install -r .config/requirements/requirements-optional-pydantic2-orchestration.txt

optional-install-pydantic2-governance:
	python -m pip install -r .config/requirements/requirements-optional-pydantic2-governance.txt

optional-install-pydantic2-db:
	python -m pip install -r .config/requirements/requirements-optional-pydantic2-db.txt

optional-install-pydantic2-dataeng:
	python -m pip install -r .config/requirements/requirements-optional-pydantic2-dataeng.txt

env-help:
	python -m scripts.env.bootstrap_env

env-uv:
	python -m scripts.env.bootstrap_env --tool uv

env-conda:
	python -m scripts.env.bootstrap_env --tool conda

env-poetry:
	python -m scripts.env.bootstrap_env --tool poetry

# ------------------------------------------------------------------------------
# Lockfiles
# ------------------------------------------------------------------------------
.PHONY: lock lock-dev lock-optional lock-optional-pydantic1 lock-optional-pydantic2 lock-optional-pydantic2-orchestration lock-optional-pydantic2-governance lock-optional-pydantic2-db lock-optional-pydantic2-dataeng
lock: lock-dev lock-optional

lock-dev:
	uv pip compile --python $(PYTHON_DEFAULT) .config/requirements/requirements-dev.txt -o .config/requirements/requirements-dev.lock

lock-optional: lock-optional-pydantic1 lock-optional-pydantic2 lock-optional-pydantic2-orchestration lock-optional-pydantic2-governance lock-optional-pydantic2-db lock-optional-pydantic2-dataeng

lock-optional-pydantic1:
	uv pip compile --python $(PYTHON_DEFAULT) .config/requirements/requirements-optional-pydantic1.txt -o .config/requirements/requirements-optional-pydantic1.lock

lock-optional-pydantic2:
	uv pip compile --python $(PYTHON_DEFAULT) .config/requirements/requirements-optional-pydantic2.txt -o .config/requirements/requirements-optional-pydantic2.lock

lock-optional-pydantic2-orchestration:
	uv pip compile --python $(PYTHON_DEFAULT) .config/requirements/requirements-optional-pydantic2-orchestration.txt -o .config/requirements/requirements-optional-pydantic2-orchestration.lock

lock-optional-pydantic2-governance:
	uv pip compile --python $(PYTHON_DEFAULT) .config/requirements/requirements-optional-pydantic2-governance.txt -o .config/requirements/requirements-optional-pydantic2-governance.lock

lock-optional-pydantic2-db:
	uv pip compile --python $(PYTHON_DEFAULT) .config/requirements/requirements-optional-pydantic2-db.txt -o .config/requirements/requirements-optional-pydantic2-db.lock

lock-optional-pydantic2-dataeng:
	uv pip compile --python $(PYTHON_DATAENG_LOCK) .config/requirements/requirements-optional-pydantic2-dataeng.txt -o .config/requirements/requirements-optional-pydantic2-dataeng.lock

# ------------------------------------------------------------------------------
# Maintenance
# ------------------------------------------------------------------------------
.PHONY: clean-artifacts clean-artifacts-dry git-clean git-clean-dry git-setup git-setup-global
git-clean:
	QUIET=0 sh ./.githooks/_cleanup-branches.sh

git-clean-dry:
	DRY_RUN=1 QUIET=0 sh ./.githooks/_cleanup-branches.sh

git-setup:
	python -m scripts.git.setup

git-setup-global:
	python -m scripts.git.setup --global-prune

clean-artifacts:
	python -m scripts.maintenance.clean_artifacts --apply

clean-artifacts-dry:
	python -m scripts.maintenance.clean_artifacts

# ------------------------------------------------------------------------------
# Airflow Ops
# ------------------------------------------------------------------------------
.PHONY: airflow-pause airflow-unpause airflow-trigger airflow-clean
airflow-pause:
	python -m scripts.ops.airflow_ops pause --dag-id $(DAG_ID)

airflow-unpause:
	python -m scripts.ops.airflow_ops unpause --dag-id $(DAG_ID)

airflow-trigger:
	python -m scripts.ops.airflow_ops trigger --dag-id $(DAG_ID) $(if $(RUN_ID),--run-id $(RUN_ID),)

airflow-clean:
	python -m scripts.ops.airflow_ops clean --dag-id $(DAG_ID) --states $(STATES)

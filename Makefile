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
	@echo "Quality: check policy lint type-check format format-check precommit-fast precommit-all ci ci-fast ci-strict ci-autofix ci-autopilot-detect ci-autopilot-sync gitleaks cross-platform-check cross-platform-fix ci-prepare-github ci-prepare-gitlab ci-templates-check ci-templates-consistency"
	@echo "Automation: collab-health collab-autofix autonomous-daily autonomous-weekly autonomous-schedule-plan autonomous-schedule-check autonomous-schedule-apply autonomous-schedule-remove refactor-opportunities refactor-opportunities-sync destructive-refactor-lane"
	@echo "IDE: ide-check ide-sync ide-apply"
	@echo "Tests: test test-fast test-changed test-changed-fast test-unit test-integration test-e2e test-property test-benchmark test-allure matrix"
	@echo "Benchmarks: benchmark-baseline benchmark-compare"
	@echo "Docs: docs doc-checks-fast"
	@echo "Examples: examples data-platform"
	@echo "Agentic: agentic-quick agentic-standard agentic-hardening"
	@echo "Markdown: markdown-compact-metrics-check markdown-compact-metrics-fix"
	@echo "Env: dev-install optional-install-pydantic1 optional-install-pydantic2 optional-install-pydantic2-orchestration optional-install-pydantic2-governance optional-install-pydantic2-db optional-install-pydantic2-dataeng env-help env-uv env-conda env-poetry"
	@echo "Lockfiles: lock lock-dev lock-optional lock-optional-pydantic1 lock-optional-pydantic2 lock-optional-pydantic2-orchestration lock-optional-pydantic2-governance lock-optional-pydantic2-db lock-optional-pydantic2-dataeng"
	@echo "Maintenance: clean-artifacts clean-artifacts-dry git-clean git-clean-dry git-setup git-setup-global style-opportunities style-opportunities-apply"
	@echo "Airflow: airflow-pause airflow-unpause airflow-trigger airflow-clean"

# ------------------------------------------------------------------------------
# Quality Gates
# ------------------------------------------------------------------------------
.PHONY: check policy lint type-check format format-check precommit-fast precommit-all ci ci-fast ci-strict ci-autofix ci-autopilot-detect ci-autopilot-sync gitleaks cross-platform-check cross-platform-fix ci-prepare-github ci-prepare-gitlab ci-templates-check ci-templates-consistency collab-health collab-autofix autonomous-daily autonomous-weekly autonomous-schedule-plan autonomous-schedule-check autonomous-schedule-apply autonomous-schedule-remove refactor-opportunities refactor-opportunities-sync destructive-refactor-lane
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

precommit-all:
	python -m pre_commit run --all-files --hook-stage manual --color always

ci:
	python -m scripts.run.run_ci_pipeline --mode full

ci-fast:
	python -m scripts.run.run_ci_pipeline --mode fast

ci-strict:
	python -m scripts.run.run_ci_pipeline --mode full --check-hosted-templates --hosted-templates-require-present

ci-autofix:
	python -m scripts.run.run_ci_pipeline --mode full --auto-fix-cross-platform

ci-autopilot-detect:
	python -m scripts.run.run_ci_pipeline --mode full --auto-fix-cross-platform --auto-discover-refactor-opportunities --auto-discover-skill-opportunities

ci-autopilot-sync:
	python -m scripts.run.run_ci_pipeline --mode full --auto-fix-cross-platform --auto-discover-refactor-opportunities --auto-sync-refactor-tasks --auto-discover-skill-opportunities --auto-sync-skill-tasks

gitleaks:
	python -m scripts.run.run_gitleaks_local

cross-platform-check:
	python -m scripts.checks.check_cross_platform_compat

cross-platform-fix:
	python -m scripts.checks.check_cross_platform_compat --fix

ci-prepare-github:
	python -m scripts.sync.sync_ci_templates --target github --force

ci-prepare-gitlab:
	python -m scripts.sync.sync_ci_templates --target gitlab --force

ci-templates-check:
	python -m scripts.sync.sync_ci_templates --target github,gitlab --check
	python -m scripts.checks.check_ci_template_consistency

ci-templates-consistency:
	python -m scripts.checks.check_ci_template_consistency

collab-health:
	python -m scripts.maintenance.harden_collaboration --refresh-cli-metadata --fail-on-open

collab-autofix:
	python -m scripts.maintenance.harden_collaboration --apply --refresh-cli-metadata

autonomous-daily:
	python -m scripts.maintenance.autonomous_evolve --profile daily --evidence-tag auto_daily --fail-on-revisit --max-changed-files 30

autonomous-weekly:
	python -m scripts.maintenance.autonomous_evolve --profile weekly --evidence-tag auto_weekly --fail-on-revisit

autonomous-schedule-plan:
	python -m scripts.maintenance.schedule_autonomous_evolve

autonomous-schedule-check:
	python -m scripts.maintenance.schedule_autonomous_evolve --check

autonomous-schedule-apply:
	python -m scripts.maintenance.schedule_autonomous_evolve --apply

autonomous-schedule-remove:
	python -m scripts.maintenance.schedule_autonomous_evolve --remove

refactor-opportunities:
	python -m scripts.maintenance.discover_refactor_opportunities

refactor-opportunities-sync:
	python -m scripts.maintenance.sync_refactor_opportunity_tasks --apply

destructive-refactor-lane:
	@echo "Usage: make destructive-refactor-lane EVIDENCE_TAG=<tag> [EXECUTE_COMMIT=1]"
	@python -c "import os,sys; tag=os.environ.get('EVIDENCE_TAG','').strip(); sys.exit('Error: EVIDENCE_TAG is required. Example: make destructive-refactor-lane EVIDENCE_TAG=refactor_20260304' if not tag else 0)"
	python -m scripts.maintenance.run_destructive_refactor_lane --evidence-tag $(EVIDENCE_TAG) $(if $(EXECUTE_COMMIT),--execute-commit,)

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
	python -c "import os,subprocess,sys; env=dict(os.environ); env['DI_EFFECT_PROPERTY_TESTS']='1'; raise SystemExit(subprocess.call([sys.executable, '-m', 'scripts.run.run_tests', '--pytest-args', 'tests/property'], env=env))"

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
	@python -c "import sys; name='$(NAME)'.strip(); sys.exit('Error: NAME is required. Example: make benchmark-baseline NAME=initial' if not name else 0)"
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
	python -c "from pathlib import Path; import subprocess, sys; lock=Path('.config/requirements/requirements-dev.lock'); req=str(lock if lock.is_file() else Path('.config/requirements/requirements-dev.txt')); subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', req])"

optional-install-pydantic1:
	python -c "from pathlib import Path; import subprocess, sys; lock=Path('.config/requirements/requirements-optional-pydantic1.lock'); req=str(lock if lock.is_file() else Path('.config/requirements/requirements-optional-pydantic1.txt')); subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', req])"

optional-install-pydantic2:
	python -c "from pathlib import Path; import subprocess, sys; lock=Path('.config/requirements/requirements-optional-pydantic2.lock'); req=str(lock if lock.is_file() else Path('.config/requirements/requirements-optional-pydantic2.txt')); subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', req])"

optional-install-pydantic2-orchestration:
	python -c "from pathlib import Path; import subprocess, sys; lock=Path('.config/requirements/requirements-optional-pydantic2-orchestration.lock'); req=str(lock if lock.is_file() else Path('.config/requirements/requirements-optional-pydantic2-orchestration.txt')); subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', req])"

optional-install-pydantic2-governance:
	python -c "from pathlib import Path; import subprocess, sys; lock=Path('.config/requirements/requirements-optional-pydantic2-governance.lock'); req=str(lock if lock.is_file() else Path('.config/requirements/requirements-optional-pydantic2-governance.txt')); subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', req])"

optional-install-pydantic2-db:
	python -c "from pathlib import Path; import subprocess, sys; lock=Path('.config/requirements/requirements-optional-pydantic2-db.lock'); req=str(lock if lock.is_file() else Path('.config/requirements/requirements-optional-pydantic2-db.txt')); subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', req])"

optional-install-pydantic2-dataeng:
	python -c "from pathlib import Path; import subprocess, sys; lock=Path('.config/requirements/requirements-optional-pydantic2-dataeng.lock'); req=str(lock if lock.is_file() else Path('.config/requirements/requirements-optional-pydantic2-dataeng.txt')); subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', req])"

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
	uv pip compile --python $(PYTHON_DEFAULT) --universal --no-strip-markers .config/requirements/requirements-dev.txt -o .config/requirements/requirements-dev.lock

lock-optional: lock-optional-pydantic1 lock-optional-pydantic2 lock-optional-pydantic2-orchestration lock-optional-pydantic2-governance lock-optional-pydantic2-db lock-optional-pydantic2-dataeng

lock-optional-pydantic1:
	uv pip compile --python $(PYTHON_DEFAULT) --universal --no-strip-markers .config/requirements/requirements-optional-pydantic1.txt -o .config/requirements/requirements-optional-pydantic1.lock

lock-optional-pydantic2:
	uv pip compile --python $(PYTHON_DEFAULT) --universal --no-strip-markers .config/requirements/requirements-optional-pydantic2.txt -o .config/requirements/requirements-optional-pydantic2.lock

lock-optional-pydantic2-orchestration:
	uv pip compile --python $(PYTHON_DEFAULT) --universal --no-strip-markers .config/requirements/requirements-optional-pydantic2-orchestration.txt -o .config/requirements/requirements-optional-pydantic2-orchestration.lock

lock-optional-pydantic2-governance:
	uv pip compile --python $(PYTHON_DEFAULT) --universal --no-strip-markers .config/requirements/requirements-optional-pydantic2-governance.txt -o .config/requirements/requirements-optional-pydantic2-governance.lock

lock-optional-pydantic2-db:
	uv pip compile --python $(PYTHON_DEFAULT) --universal --no-strip-markers .config/requirements/requirements-optional-pydantic2-db.txt -o .config/requirements/requirements-optional-pydantic2-db.lock

lock-optional-pydantic2-dataeng:
	uv pip compile --python $(PYTHON_DATAENG_LOCK) --universal --no-strip-markers .config/requirements/requirements-optional-pydantic2-dataeng.txt -o .config/requirements/requirements-optional-pydantic2-dataeng.lock

# ------------------------------------------------------------------------------
# Maintenance
# ------------------------------------------------------------------------------
.PHONY: clean-artifacts clean-artifacts-dry git-clean git-clean-dry git-setup git-setup-global style-opportunities style-opportunities-apply
git-clean:
	python -c "import os,subprocess,sys; env=dict(os.environ); env['QUIET']='0'; raise SystemExit(subprocess.call([sys.executable,'.githooks/_cleanup_branches.py'], env=env))"

git-clean-dry:
	python -c "import os,subprocess,sys; env=dict(os.environ); env['DRY_RUN']='1'; env['QUIET']='0'; raise SystemExit(subprocess.call([sys.executable,'.githooks/_cleanup_branches.py'], env=env))"

git-setup:
	python -m scripts.git.setup

git-setup-global:
	python -m scripts.git.setup --global-prune

clean-artifacts:
	python -m scripts.maintenance.clean_artifacts --apply

clean-artifacts-dry:
	python -m scripts.maintenance.clean_artifacts

style-opportunities:
	python -m scripts.maintenance.style_opportunity_autopilot --strict

style-opportunities-apply:
	python -m scripts.maintenance.style_opportunity_autopilot --apply --strict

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

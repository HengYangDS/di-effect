set shell := ["bash", "-eu", "-o", "pipefail", "-c"]
set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]

default:
  @just --list --unsorted

help:
  @just --list --unsorted

# Quality
policy:
  python -m scripts.run.run_policy

lint:
  python -m ruff format --check packages scripts tests examples tools docs conftest.py sitecustomize.py
  python -m scripts.run.run_mypy
  python -m ruff check packages scripts tests examples tools docs conftest.py sitecustomize.py

format:
  python -m ruff format packages scripts tests examples tools docs conftest.py sitecustomize.py

ci:
  python -m scripts.run.run_ci_pipeline --mode full

ci-fast:
  python -m scripts.run.run_ci_pipeline --mode fast

ci-strict:
  python -m scripts.run.run_ci_pipeline --mode full --check-hosted-templates --hosted-templates-require-present

gitleaks:
  python -m scripts.run.run_gitleaks_local

# Tests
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

# Docs
docs:
  python -m scripts.run.run_docs

doc-checks-fast:
  python -m scripts.run.run_doc_checks_fast

# IDE
ide-check:
  python -m scripts.sync.sync_ide_settings --check --ide-dir .config/ide/pycharm

ide-sync:
  python -m scripts.sync.sync_ide_settings --ide-dir .config/ide/pycharm

ide-apply:
  python -m scripts.sync.sync_ide_settings --ide-dir .idea

# CI emulators
act:
  python -m scripts.run.run_act

act-args args='':
  python -m scripts.run.run_act {{args}}

gitlab-ci-local:
  python -m scripts.run.run_gitlab_ci_local

gitlab-ci-local-args args='':
  python -m scripts.run.run_gitlab_ci_local {{args}}

# Docker-first autonomy runtime
autonomy-start:
  python -m scripts.maintenance.manage_autonomy_runtime start --runtime auto

autonomy-stop:
  python -m scripts.maintenance.manage_autonomy_runtime stop --runtime auto

autonomy-status:
  python -m scripts.maintenance.manage_autonomy_runtime status --runtime auto --require-running --require-healthy

autonomy-doctor:
  python -m scripts.maintenance.manage_autonomy_runtime doctor --runtime auto --require-running --require-healthy --require-orphan-free

# Container CI parity
docker-ci-fast:
  docker compose -f tools/autonomy/docker-compose.autonomy-dev.yml exec autonomy-runtime autonomy-ci-parity fast

docker-ci-full:
  docker compose -f tools/autonomy/docker-compose.autonomy-dev.yml exec autonomy-runtime autonomy-ci-parity full

# ==============================================================================
# Justfile
# ==============================================================================
set shell := ["bash", "-eu", "-o", "pipefail", "-c"]
set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]

# Force project root path for sitecustomize discovery and monorepo src routing
export PYTHONPATH := "."
pixi_cmd := `if command -v pixi > /dev/null 2>&1; then echo "pixi run "; else echo ""; fi`

python_default := `python -c "from pathlib import Path; from repo_path_bootstrap import bootstrap_repo_paths; root=Path('.').resolve(); bootstrap_repo_paths(root); from di_effect_tooling.python.policy import get_python_default; print(get_python_default(root))"`
work_tracking_mcp_profile := `python -c "from pathlib import Path; from repo_path_bootstrap import bootstrap_repo_paths; bootstrap_repo_paths(Path('.').resolve()); from di_effect_tooling.repo.work_tracking_policy import mcp_profile_for_provider, single_master_provider; print(mcp_profile_for_provider(single_master_provider()))"`
python_dataeng_lock := env_var_or_default('PYTHON_DATAENG_LOCK', python_default)
dag_id := env_var_or_default('DAG_ID', '')
run_id := env_var_or_default('RUN_ID', '')
states := env_var_or_default('STATES', 'failed,queued')
docker_gate_compose_file := `python -c "from pathlib import Path; from repo_path_bootstrap import bootstrap_repo_paths; bootstrap_repo_paths(Path('.').resolve()); from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_REL; print(AUTONOMY_COMPOSE_REL)"`
docker_gate_project_name := `python -c "from pathlib import Path; from repo_path_bootstrap import bootstrap_repo_paths; bootstrap_repo_paths(Path('.').resolve()); from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_PROJECT_NAME; print(AUTONOMY_COMPOSE_PROJECT_NAME)"`
docker_gate_runtime_image := `python -c "from pathlib import Path; from repo_path_bootstrap import bootstrap_repo_paths; bootstrap_repo_paths(Path('.').resolve()); from di_effect_tooling.repo.tool_stack.compose_metadata import autonomy_gate_image; print(autonomy_gate_image())"`
docker_gate_runtime_service := `python -c "from pathlib import Path; from repo_path_bootstrap import bootstrap_repo_paths; bootstrap_repo_paths(Path('.').resolve()); from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_RUNTIME_SERVICE; print(AUTONOMY_RUNTIME_SERVICE)"`

_default:
    @just --list --unsorted

default:
    @just --list --unsorted

help:
    @just --list --unsorted

# ==============================================================================
# Quality Gates
# ==============================================================================
check: policy lint test

docker-gate-up service='gate-dev':
    @python -c "import subprocess; from pathlib import Path; from di_effect_tooling.repo.autonomy_worktree_compose_override import prepare_linked_worktree_compose_override; base=['docker','compose','--project-name','{{ docker_gate_project_name }}','-f','{{ docker_gate_compose_file }}']; override=prepare_linked_worktree_compose_override(Path('.'), Path('var/tools/autonomy/runtime/docker-compose.autonomy-worktree.override.yml')); base = [*base, '-f', override.as_posix()] if override is not None else base; svc='{{ service }}'; ps=subprocess.run([*base,'ps','--status','running','--services'],check=False,text=True,capture_output=True); running={line.strip() for line in (ps.stdout or '').splitlines() if line.strip()} if ps.returncode==0 else set(); raise SystemExit(0 if svc in running else subprocess.call([*base,'up','-d',svc]))"
    @python -m scripts.maintenance.prune_autonomy_dangling_images --mode prune --project-name "{{ docker_gate_project_name }}" --runtime-image "{{ docker_gate_runtime_image }}"

docker-gate-exec service='gate-dev' args='':
    @python -c "import shlex, subprocess; svc='{{ service }}'.strip(); raw='{{ args }}'.strip(); svc=svc[8:] if svc.startswith('service=') else svc; svc, raw=('gate-dev', svc[5:]) if (not raw and svc.startswith('args=')) else (svc, raw); raw=raw[5:] if raw.startswith('args=') else raw; svc='gate-dev' if not svc else svc; (_ for _ in ()).throw(SystemExit('Error: docker-gate-exec requires a command string.')) if not raw else None; cmd=['docker','compose','--project-name','{{ docker_gate_project_name }}','-f','{{ docker_gate_compose_file }}','exec','-T',svc,*shlex.split(raw)]; raise SystemExit(subprocess.call(cmd))"

docker-test args='':
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.run.run_tests --fast {{ args }}"

docker-gate-images:
    @python -m scripts.maintenance.prune_autonomy_dangling_images --mode list --project-name "{{ docker_gate_project_name }}" --runtime-image "{{ docker_gate_runtime_image }}"

docker-gate-prune:
    @python -m scripts.maintenance.prune_autonomy_dangling_images --mode prune --project-name "{{ docker_gate_project_name }}" --runtime-image "{{ docker_gate_runtime_image }}"

policy:
    just docker-gate-up
    just docker-gate-exec args="{{ pixi_cmd }}python -m scripts.run.run_universal_gate --stage ci_full --execute"
    just docker-gate-exec args="{{ pixi_cmd }}python -m scripts.run.run_policy"

lint:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.checks.check_execution_boundary"
    just docker-gate-exec args="python -m scripts.checks.check_section_governance --check"
    just docker-gate-exec args="python -m scripts.checks.check_ini_syntax"
    just docker-gate-exec args="python -m ruff format --check packages scripts tests examples tools docs conftest.py sitecustomize.py"
    just docker-gate-exec args="python -m scripts.run.run_mypy"
    just docker-gate-exec args="python -m scripts.run.run_ty"
    just docker-gate-exec args="python -m ruff check packages scripts tests examples tools docs conftest.py sitecustomize.py"

type-check:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.run.run_mypy"
    just docker-gate-exec args="python -m scripts.run.run_ty"

ty-check:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.run.run_ty"

format:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.checks.check_section_governance --fix"
    just docker-gate-exec args="python -m pre_commit run pretty-format-ini --all-files"
    just docker-gate-exec args="python -m ruff format packages scripts tests examples tools docs conftest.py sitecustomize.py"

format-check:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.checks.check_section_governance --check"
    just docker-gate-exec args="python -m pre_commit run pretty-format-ini-check --all-files"
    just docker-gate-exec args="python -m ruff format --check packages scripts tests examples tools docs conftest.py sitecustomize.py"

section-headers:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.checks.check_section_headers --check"

section-governance-fix:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.checks.check_section_governance --fix --init-missing-sections"

section-scaffold-changed:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.scaffold_section_headers --changed-only"

governance-weekly:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.generate_governance_weekly_report"

governance-mapping:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.generate.generate_governance_mapping"

governance-scorecard:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.generate_governance_scorecard"

py36-fast:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.checks.check_py36_compat --changed-only"

precommit-fast:
    just docker-gate-up
    just docker-gate-exec args="python -m pre_commit run"

precommit-all:
    just docker-gate-up
    just docker-gate-exec args="python -m pre_commit run --all-files --hook-stage manual --color always"

ci:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_pipeline --mode full"

ci-fast:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_pipeline --mode fast"

ci-strict:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_pipeline --mode full --check-hosted-templates --hosted-templates-require-present"

ci-strict-fastlocal:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="env SKIP=spectral,vale,doc-checks-fast DI_EFFECT_DIFF_BASE=HEAD~1 DI_EFFECT_POLICY_DOCS_CHANGED_ONLY=1 DI_EFFECT_POLICY_MYPY_CHANGED_ONLY=1 DI_EFFECT_POLICY_CLI_CHANGED_ONLY=1 python -m scripts.run.run_ci_pipeline --mode fast --check-hosted-templates --hosted-templates-require-present"

ci-autofix:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_pipeline --mode full --auto-fix-cross-platform"

ci-autopilot-detect:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_pipeline --mode full --auto-fix-cross-platform --auto-discover-refactor-opportunities --auto-discover-skill-opportunities"

ci-autopilot-sync:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_pipeline --mode full --auto-fix-cross-platform --auto-discover-refactor-opportunities --auto-sync-refactor-tasks --auto-discover-skill-opportunities --auto-sync-skill-tasks"

gitleaks:
    just docker-gate-up gate-security
    just docker-gate-exec gate-security args="python -m scripts.run.run_gitleaks_local"

cross-platform-check:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.checks.check_cross_platform_compat"

cross-platform-fix:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.checks.check_cross_platform_compat --fix"

ci-prepare-github:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.sync.sync_ci_templates --target github --force"

ci-prepare-gitlab:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.sync.sync_ci_templates --target gitlab --force"

ci-templates-check:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.sync.sync_ci_templates --target github,gitlab --check"
    just docker-gate-exec args="python -m scripts.checks.check_ci_template_consistency"

ci-templates-consistency:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.checks.check_ci_template_consistency"

collab-health:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.harden_collaboration --refresh-cli-metadata --fail-on-open"

collab-autofix:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.harden_collaboration --apply --refresh-cli-metadata"

autonomous-daily:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.autonomous_evolve --profile daily --evidence-tag auto_daily --fail-on-revisit --max-changed-files 30"

autonomous-weekly:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.autonomous_evolve --profile weekly --evidence-tag auto_weekly --fail-on-revisit"

# Host runtime residue cleanup only (runtime remains Docker-only).
autonomy-host-runtime-residue-check:
    python -m scripts.maintenance.cleanup_host_runtime_residue --strict

autonomy-host-runtime-residue-clean:
    python -m scripts.maintenance.cleanup_host_runtime_residue --apply

refactor-opportunities:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.discover_refactor_opportunities"

refactor-opportunities-sync:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.sync_refactor_opportunity_tasks --apply"

destructive-refactor-lane evidence_tag='' execute_commit='':
    @python -c "import subprocess, sys; tag='{{ evidence_tag }}'.strip(); exec_commit='{{ execute_commit }}'.strip(); sys.exit('Error: evidence_tag is required. Example: just destructive-refactor-lane evidence_tag=refactor_20260304' if not tag else 0); args=[sys.executable, '-m', 'scripts.maintenance.run_destructive_refactor_lane', '--evidence-tag', tag]; args += ['--execute-commit'] if exec_commit else []; raise SystemExit(subprocess.call(args))"

# ==============================================================================
# IDE Sync
# ==============================================================================
mcp-local-check profile='':
    @python -c "import subprocess, sys; profile='{{ profile }}'.strip(); profile=profile[8:] if profile.startswith('profile=') else profile; profile='{{ work_tracking_mcp_profile }}' if not profile else profile; raise SystemExit(subprocess.call([sys.executable, '-m', 'scripts.sync.sync_local_mcp_config', '--profile', profile, '--check']))"

mcp-local-sync profile='':
    @python -c "import subprocess, sys; profile='{{ profile }}'.strip(); profile=profile[8:] if profile.startswith('profile=') else profile; profile='{{ work_tracking_mcp_profile }}' if not profile else profile; raise SystemExit(subprocess.call([sys.executable, '-m', 'scripts.sync.sync_local_mcp_config', '--profile', profile]))"

_mcp args='':
    @python -c "import shlex, subprocess, sys; from pathlib import Path; from di_effect_tooling.repo.pythonpath import apply_pythonpath; extra='{{ args }}'.strip(); extra=extra[5:] if extra.startswith('args=') else extra; env=apply_pythonpath(root=Path.cwd()); cmd=[sys.executable, '-m', 'di_effect_tooling.mcp']; cmd += shlex.split(extra) if extra else []; raise SystemExit(subprocess.call(cmd, env=env))"

_mcp_smoke config_flag='' servers='':
    @python -c "import subprocess, sys; from pathlib import Path; from di_effect_tooling.repo.pythonpath import apply_pythonpath; flag='{{ config_flag }}'.strip(); servers='{{ servers }}'.strip(); flag=flag[12:] if flag.startswith('config_flag=') else flag; servers=servers[8:] if servers.startswith('servers=') else servers; env=apply_pythonpath(root=Path.cwd()); cmd=[sys.executable, '-m', 'di_effect_tooling.mcp', 'smoke', flag]; cmd += ['--servers', servers] if servers else []; raise SystemExit(subprocess.call(cmd, env=env))"

mcp-local-smoke servers='':
    just _mcp_smoke --use-repo-local-ai-config "{{ servers }}"

mcp-local-refresh profile='':
    just mcp-local-sync "{{ profile }}"
    just mcp-local-smoke

mcp-local-team-refresh:
    just mcp-local-refresh agentic-team

mcp-ai-install profile='':
    @python -c "import subprocess, sys; from pathlib import Path; from di_effect_tooling.repo.pythonpath import apply_pythonpath; profile='{{ profile }}'.strip(); profile=profile[8:] if profile.startswith('profile=') else profile; profile='{{ work_tracking_mcp_profile }}' if not profile else profile; env=apply_pythonpath(root=Path.cwd()); cmd=[sys.executable, '-m', 'di_effect_tooling.mcp', 'install', '--clients', 'ai', '--profile', profile, '--skip-pycharm']; raise SystemExit(subprocess.call(cmd, env=env))"

mcp-ai-smoke servers='':
    just _mcp_smoke --use-ai-config "{{ servers }}"

mcp-ai-refresh profile='':
    just mcp-ai-install "{{ profile }}"
    just mcp-ai-smoke

mcp-junie-install profile='':
    @python -c "import subprocess, sys; from pathlib import Path; from di_effect_tooling.repo.pythonpath import apply_pythonpath; profile='{{ profile }}'.strip(); profile=profile[8:] if profile.startswith('profile=') else profile; profile='{{ work_tracking_mcp_profile }}' if not profile else profile; env=apply_pythonpath(root=Path.cwd()); cmd=[sys.executable, '-m', 'di_effect_tooling.mcp', 'install', '--clients', 'junie', '--profile', profile, '--skip-pycharm']; raise SystemExit(subprocess.call(cmd, env=env))"

mcp-junie-smoke servers='':
    just _mcp_smoke --use-junie-config "{{ servers }}"

mcp-junie-refresh profile='':
    just mcp-junie-install "{{ profile }}"
    just mcp-junie-smoke

ai-ide-refresh profile='':
    @python -c "import subprocess, sys; from pathlib import Path; from di_effect_tooling.repo.pythonpath import apply_pythonpath; profile='{{ profile }}'.strip(); profile=profile[8:] if profile.startswith('profile=') else profile; profile='{{ work_tracking_mcp_profile }}' if not profile else profile; env=apply_pythonpath(root=Path.cwd()); cmd=[sys.executable, '-m', 'di_effect_tooling.mcp', 'install', '--profile', profile]; raise SystemExit(subprocess.call(cmd, env=env))"
    just mcp-local-sync "{{ profile }}"
    just ide-apply
    python -m scripts.run.run_ai_ide_audit --with-mcp --no-manual

mcp-doctor:
    just _mcp args="doctor"

mcp-doctor-strict:
    just _mcp args="doctor --strict"

mcp-doctor-json:
    just _mcp args="doctor --json"

ai-ide-audit:
    python -m scripts.run.run_ai_ide_audit

ai-ide-audit-mcp:
    python -m scripts.run.run_ai_ide_audit --with-mcp

ide-check:
    python -m scripts.sync.sync_ide_settings --check --ide-dir .config/ide/pycharm

ide-sync:
    python -m scripts.sync.sync_ide_settings --ide-dir .config/ide/pycharm

ide-apply:
    python -m scripts.sync.sync_ide_settings --ide-dir .idea

openspec-full-chain-drill:
    python -m scripts.run.run_openspec_full_chain_drill

# ==============================================================================
# Test Lanes
# ==============================================================================
test:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="{{ pixi_cmd }}python -m scripts.run.run_tests"

test-fast:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_tests --fast"

test-changed:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_changed_tests"

test-changed-fast:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_changed_tests --fast"

test-unit:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_tests --pytest-args tests/unit"

test-integration:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_tests --pytest-args tests/integration"

test-e2e:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_tests --pytest-args tests/e2e"

test-property:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="bash -lc \"DI_EFFECT_PROPERTY_TESTS=1 python -m scripts.run.run_tests --pytest-args tests/property\""

test-benchmark:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m pytest tests/benchmarks/ -o addopts='' --benchmark-only --benchmark-autosave -v"

test-allure:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_tests --allure --allure-single-file"

matrix:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_matrix_tests"

tox-matrix-docker:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_tox_docker_matrix"

tox-matrix-docker-args args='':
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_tox_docker_matrix {{ args }}"

# ==============================================================================
# Benchmark Lanes
# ==============================================================================
benchmark-baseline name:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.benchmarks.baseline save {{ name }}"

benchmark-compare:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.benchmarks.compare --threshold 0.20"

# ==============================================================================
# Docs and Examples
# ==============================================================================
docs:
    just docker-gate-up gate-docs
    just docker-gate-exec gate-docs args="python -m scripts.run.run_docs"

doc-checks-fast:
    just docker-gate-up gate-docs
    just docker-gate-exec gate-docs args="python -m scripts.run.run_doc_checks_fast"

examples:
    just docker-gate-up gate-docs
    just docker-gate-exec gate-docs args="python -m scripts.run.run_examples"

data-platform:
    just docker-gate-up gate-docs
    just docker-gate-exec gate-docs args="python -m scripts.run.run_data_platform_examples"

agentic-quick:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.run.run_agentic_workflow --profile quick --git-config .config/tooling/agents/profiles/interactive.toml"

agentic-standard:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.run.run_agentic_workflow --profile standard --git-config .config/tooling/agents/profiles/supervised.toml"

agentic-hardening:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.run.run_agentic_workflow --profile hardening --git-config .config/tooling/agents/profiles/unattended.toml"

agentic-docs-governance-batch:
    just docker-gate-up
    just docker-gate-exec args="python -m di_effect_cli.agents.cli commit --plan --git-config .config/tooling/agents/profiles/docs-governance-batch.toml"

agentic-docs-governance-batch-execute:
    just docker-gate-up
    just docker-gate-exec args="python -m di_effect_cli.agents.cli commit --git-config .config/tooling/agents/profiles/docs-governance-batch.toml"

markdown-compact-metrics-check:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.normalize_markdown_compact_metrics --check docs examples README.md"

markdown-compact-metrics-fix:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.normalize_markdown_compact_metrics docs examples README.md"

# ==============================================================================
# Environment Bootstrap and Install
# ==============================================================================
dev-install:
    python -c "import subprocess, sys; spec='pip<24' if sys.version_info < (3, 8) else 'pip'; subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--upgrade', '--disable-pip-version-check', spec])"
    # resolves .config/requirements/requirements-dev.lock (fallback: .config/requirements/requirements-dev.txt)
    python -m di_effect_cli.doctor env install --group dev

optional-install-pydantic1:
    python -m di_effect_cli.doctor env install --group optional-pydantic1

optional-install-pydantic2:
    python -m di_effect_cli.doctor env install --group optional-pydantic2

optional-install-pydantic2-orchestration:
    python -m di_effect_cli.doctor env install --group optional-pydantic2-orchestration

optional-install-pydantic2-governance:
    python -m di_effect_cli.doctor env install --group optional-pydantic2-governance

optional-install-pydantic2-db:
    python -m di_effect_cli.doctor env install --group optional-pydantic2-db

optional-install-pydantic2-dataeng:
    python -m di_effect_cli.doctor env install --group optional-pydantic2-dataeng

host-env-doctor:
    python -m di_effect_cli.doctor env doctor

host-env-apply:
    python -m di_effect_cli.doctor env apply

host-python:
    python -m di_effect_cli.doctor env python --ensure

workspace-doctor provider='' profile='':
    python -m di_effect_cli.doctor env doctor --work-provider "{{ provider }}" --mcp-profile "{{ profile }}"

workspace-bootstrap provider='' profile='':
    python -m di_effect_cli.doctor env apply --work-provider "{{ provider }}" --mcp-profile "{{ profile }}"

env-help:
    @printf '%s\n' \
      'python -m di_effect_cli.doctor env doctor' \
      'python -m di_effect_cli.doctor env apply' \
      'python -m di_effect_cli.doctor env python --ensure' \
      'python -m di_effect_cli.doctor env install --group dev'

# ==============================================================================
# Lockfile Maintenance
# ==============================================================================
lock: lock-dev lock-optional

lock-dev:
    uv pip compile --python {{ python_default }} --universal --no-strip-markers .config/requirements/requirements-dev.txt -o .config/requirements/requirements-dev.lock

lock-optional: lock-optional-pydantic1 lock-optional-pydantic2 lock-optional-pydantic2-orchestration lock-optional-pydantic2-governance lock-optional-pydantic2-db lock-optional-pydantic2-dataeng

lock-optional-pydantic1:
    uv pip compile --python {{ python_default }} --universal --no-strip-markers .config/requirements/requirements-optional-pydantic1.txt -o .config/requirements/requirements-optional-pydantic1.lock

lock-optional-pydantic2:
    uv pip compile --python {{ python_default }} --universal --no-strip-markers .config/requirements/requirements-optional-pydantic2.txt -o .config/requirements/requirements-optional-pydantic2.lock

lock-optional-pydantic2-orchestration:
    uv pip compile --python {{ python_default }} --universal --no-strip-markers .config/requirements/requirements-optional-pydantic2-orchestration.txt -o .config/requirements/requirements-optional-pydantic2-orchestration.lock

lock-optional-pydantic2-governance:
    uv pip compile --python {{ python_default }} --universal --no-strip-markers .config/requirements/requirements-optional-pydantic2-governance.txt -o .config/requirements/requirements-optional-pydantic2-governance.lock

lock-optional-pydantic2-db:
    uv pip compile --python {{ python_default }} --universal --no-strip-markers .config/requirements/requirements-optional-pydantic2-db.txt -o .config/requirements/requirements-optional-pydantic2-db.lock

lock-optional-pydantic2-dataeng:
    uv pip compile --python {{ python_dataeng_lock }} --universal --no-strip-markers .config/requirements/requirements-optional-pydantic2-dataeng.txt -o .config/requirements/requirements-optional-pydantic2-dataeng.lock

# ==============================================================================
# Repository Maintenance
# ==============================================================================
git-clean:
    python -c "import os, subprocess, sys; env=dict(os.environ); env['QUIET']='0'; raise SystemExit(subprocess.call([sys.executable, '.githooks/_cleanup_branches.py'], env=env))"

git-clean-dry:
    python -c "import os, subprocess, sys; env=dict(os.environ); env['DRY_RUN']='1'; env['QUIET']='0'; raise SystemExit(subprocess.call([sys.executable, '.githooks/_cleanup_branches.py'], env=env))"

git-setup:
    python -m scripts.git.setup

git-setup-global:
    python -m scripts.git.setup --global-prune

clean-artifacts:
    python -m scripts.maintenance.clean_artifacts --apply

clean-artifacts-dry:
    python -m scripts.maintenance.clean_artifacts

style-opportunities:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.style_opportunity_autopilot --strict"

style-opportunities-apply:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.style_opportunity_autopilot --apply --strict"

# ==============================================================================
# Tool Stack Operations
# ==============================================================================
tool-stacks:
    python -m di_effect_tooling.tools.stacks list

tool-stack-show stack:
    @python -c "import subprocess, sys; stack='{{ stack }}'.strip(); sys.exit('Error: tool-stack-show requires stack.' if not stack else 0); raise SystemExit(subprocess.call([sys.executable, '-m', 'di_effect_tooling.tools.stacks', 'show', stack]))"

tool-stack-command stack action variant='' args='':
    @python -c "import shlex, subprocess, sys; stack='{{ stack }}'.strip(); action='{{ action }}'.strip(); variant='{{ variant }}'.strip(); extra='{{ args }}'.strip(); sys.exit('Error: tool-stack-command requires stack and action.' if (not stack or not action) else 0); cmd=[sys.executable, '-m', 'di_effect_tooling.tools.stacks', 'command', stack, action]; cmd += ['--variant', variant] if variant else []; cmd += ['--', *shlex.split(extra)] if extra else []; raise SystemExit(subprocess.call(cmd))"

tool-stack-run stack action variant='' args='':
    @python -c "import shlex, subprocess, sys; stack='{{ stack }}'.strip(); action='{{ action }}'.strip(); variant='{{ variant }}'.strip(); extra='{{ args }}'.strip(); sys.exit('Error: tool-stack-run requires stack and action.' if (not stack or not action) else 0); cmd=[sys.executable, '-m', 'di_effect_tooling.tools.stacks', 'run', stack, action]; cmd += ['--variant', variant] if variant else []; cmd += ['--', *shlex.split(extra)] if extra else []; raise SystemExit(subprocess.call(cmd))"

tool-stack-up stack variant='' args='':
    @python -c "import shlex, subprocess, sys; stack='{{ stack }}'.strip(); variant='{{ variant }}'.strip(); extra='{{ args }}'.strip(); sys.exit('Error: tool-stack-up requires stack.' if not stack else 0); cmd=[sys.executable, '-m', 'di_effect_tooling.tools.stacks', 'up', stack]; cmd += ['--variant', variant] if variant else []; cmd += ['--', *shlex.split(extra)] if extra else []; raise SystemExit(subprocess.call(cmd))"

tool-stack-down stack variant='' args='':
    @python -c "import shlex, subprocess, sys; stack='{{ stack }}'.strip(); variant='{{ variant }}'.strip(); extra='{{ args }}'.strip(); sys.exit('Error: tool-stack-down requires stack.' if not stack else 0); cmd=[sys.executable, '-m', 'di_effect_tooling.tools.stacks', 'down', stack]; cmd += ['--variant', variant] if variant else []; cmd += ['--', *shlex.split(extra)] if extra else []; raise SystemExit(subprocess.call(cmd))"

tool-stack-ps stack variant='' args='':
    @python -c "import shlex, subprocess, sys; stack='{{ stack }}'.strip(); variant='{{ variant }}'.strip(); extra='{{ args }}'.strip(); sys.exit('Error: tool-stack-ps requires stack.' if not stack else 0); cmd=[sys.executable, '-m', 'di_effect_tooling.tools.stacks', 'ps', stack]; cmd += ['--variant', variant] if variant else []; cmd += ['--', *shlex.split(extra)] if extra else []; raise SystemExit(subprocess.call(cmd))"

# ==============================================================================
# Airflow Operations
# ==============================================================================
airflow-pause:
    @python -c "import subprocess, sys; dag='{{ dag_id }}'.strip(); sys.exit('Error: set DAG_ID or pass env DAG_ID before running airflow-pause' if not dag else 0); raise SystemExit(subprocess.call([sys.executable, '-m', 'scripts.ops.airflow_ops', 'pause', '--dag-id', dag]))"

airflow-unpause:
    @python -c "import subprocess, sys; dag='{{ dag_id }}'.strip(); sys.exit('Error: set DAG_ID or pass env DAG_ID before running airflow-unpause' if not dag else 0); raise SystemExit(subprocess.call([sys.executable, '-m', 'scripts.ops.airflow_ops', 'unpause', '--dag-id', dag]))"

airflow-trigger:
    @python -c "import subprocess, sys; dag='{{ dag_id }}'.strip(); rid='{{ run_id }}'.strip(); sys.exit('Error: set DAG_ID or pass env DAG_ID before running airflow-trigger' if not dag else 0); args=[sys.executable, '-m', 'scripts.ops.airflow_ops', 'trigger', '--dag-id', dag]; args += ['--run-id', rid] if rid else []; raise SystemExit(subprocess.call(args))"

airflow-clean:
    @python -c "import subprocess, sys; dag='{{ dag_id }}'.strip(); states='{{ states }}'.strip(); sys.exit('Error: set DAG_ID or pass env DAG_ID before running airflow-clean' if not dag else 0); raise SystemExit(subprocess.call([sys.executable, '-m', 'scripts.ops.airflow_ops', 'clean', '--dag-id', dag, '--states', states]))"

# ==============================================================================
# CI Emulators (Docker Gate Entrypoints)
# ==============================================================================
ci-emulators-check:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_emulators --mode check"

ci-emulators:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_emulators --mode both"

ci-emulators-github:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_emulators --mode github"

ci-emulators-gitlab:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_emulators --mode gitlab"

ci-emulators-matrix:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_emulators --mode both --act-workflow .config/ci/act.local.matrix.yml --gitlab-pipeline-file .config/ci/gitlab-ci.local.matrix.yml"

ci-emulators-github-matrix:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_emulators --mode github --act-workflow .config/ci/act.local.matrix.yml"

ci-emulators-gitlab-matrix:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_emulators --mode gitlab --gitlab-pipeline-file .config/ci/gitlab-ci.local.matrix.yml"

act:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_act"

act-args args='':
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_act {{ args }}"

gitlab-ci-local:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_gitlab_ci_local"

gitlab-ci-local-args args='':
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.run.run_gitlab_ci_local {{ args }}"

# ==============================================================================
# Autonomy Runtime (Docker-Only Policy)
# ==============================================================================
autonomy-start:
    python -m scripts.maintenance.manage_autonomy_runtime start --runtime auto

autonomy-stop:
    python -m scripts.maintenance.manage_autonomy_runtime stop --runtime auto
    python -m scripts.maintenance.manage_temporal_runtime stop

autonomy-status:
    python -m scripts.maintenance.manage_autonomy_runtime status --runtime auto --require-running --require-healthy

autonomy-doctor:
    python -m scripts.maintenance.manage_autonomy_runtime doctor --runtime auto --require-running --require-healthy --require-orphan-free --require-ci-emulation

autonomy-up-all:
    just temporal-start
    just temporal-doctor
    just autonomy-start
    just autonomy-doctor

temporal-assess:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.assess_temporal_migration --doctor-report-path var/artifacts/autonomy/runtime-doctor-all-gates-live.json --scheduler-runs-path var/artifacts/autonomy/scheduler_runs.jsonl --max-scheduler-samples 200 --minimum-events-for-auto-signal 20"

temporal-assess-manual:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.assess_temporal_migration --doctor-report-path var/artifacts/autonomy/runtime-doctor-all-gates-live.json --manual-signals-only --require-multi-worker --require-workflow-replay --minimum-positive-signals 2"

temporal-start:
    python -m scripts.maintenance.manage_temporal_runtime start

temporal-stop:
    python -m scripts.maintenance.manage_temporal_runtime stop

temporal-status:
    python -m scripts.maintenance.manage_temporal_runtime status --require-running --require-healthy

temporal-doctor:
    python -m scripts.maintenance.manage_temporal_runtime doctor --require-running --require-healthy

temporal-report:
    python -m scripts.maintenance.manage_temporal_runtime doctor --require-running --require-healthy --probe-workflow-status --max-dispatch-rows 100

temporal-recover:
    python -m scripts.maintenance.manage_temporal_runtime recover

# ==============================================================================
# Container CI Parity
# ==============================================================================
autonomy-tmux:
    just docker-gate-up
    just docker-gate-exec service="{{ docker_gate_runtime_service }}" args="autonomy-tmux"

docker-ci-fast:
    docker compose --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} exec {{ docker_gate_runtime_service }} autonomy-ci-parity fast

docker-ci-full:
    docker compose --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} exec {{ docker_gate_runtime_service }} autonomy-ci-parity full

docker-ci-emulators-check:
    docker compose --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} exec {{ docker_gate_runtime_service }} autonomy-ci-emulators check

docker-ci-emulators:
    docker compose --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} exec {{ docker_gate_runtime_service }} autonomy-ci-emulators both

docker-ci-emulators-matrix:
    docker compose --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} exec {{ docker_gate_runtime_service }} autonomy-ci-emulators both --act-workflow .config/ci/act.local.matrix.yml --gitlab-pipeline-file .config/ci/gitlab-ci.local.matrix.yml

docker-ci-emulators-github-matrix:
    docker compose --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} exec {{ docker_gate_runtime_service }} autonomy-ci-emulators github --act-workflow .config/ci/act.local.matrix.yml

docker-ci-emulators-github-dry-run:
    docker compose --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} exec {{ docker_gate_runtime_service }} autonomy-ci-emulators github --act-dry-run

docker-ci-emulators-gitlab-matrix:
    docker compose --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} exec {{ docker_gate_runtime_service }} autonomy-ci-emulators gitlab --gitlab-pipeline-file .config/ci/gitlab-ci.local.matrix.yml

docker-ci-emulators-gitlab-list-jobs:
    docker compose --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} exec {{ docker_gate_runtime_service }} autonomy-ci-emulators gitlab --gitlab-list-jobs

# ==============================================================================
# Temporal Governance Shortest Path
# ==============================================================================
temporal-process-inventory:
    python -m scripts.maintenance.capture_runtime_process_inventory --require-running

temporal-capacity-report:
    python -m scripts.maintenance.generate_temporal_capacity_report --strict

rollout-temporal-governance:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="python -m scripts.checks.check_temporal_runtime_governance"
    just docker-gate-exec gate-ci args="python -m scripts.checks.check_execution_boundary"
    just docker-gate-exec gate-ci args="python -m scripts.checks.check_spec_deltas"

rollout-temporal-resilience:
    python -m scripts.maintenance.manage_autonomy_runtime recover --runtime auto --require-running --require-healthy --require-orphan-free --require-ci-emulation --no-exclusive
    python -m scripts.maintenance.manage_autonomy_runtime doctor --runtime auto --require-running --require-healthy --require-orphan-free --require-ci-emulation --strict-audit --no-exclusive

rollout-temporal-capacity:
    python -m scripts.maintenance.manage_temporal_runtime doctor --require-running --require-healthy --probe-workflow-status --max-dispatch-rows 500 --report-path var/artifacts/autonomy/temporal_runtime_report.json
    just temporal-capacity-report

rollout-temporal-observability:
    just temporal-process-inventory
    python -m scripts.maintenance.manage_autonomy_runtime doctor --runtime auto --require-running --require-healthy --require-orphan-free --require-ci-emulation --strict-audit --no-exclusive

rollout-temporal-governance-cycle profile='unattended':
    python -m scripts.maintenance.run_temporal_governance_cycle --profile "{{ profile }}"

rollout-temporal-shortest-path:
    just rollout-temporal-governance
    just rollout-temporal-resilience
    just rollout-temporal-capacity
    just rollout-temporal-observability
    just rollout-temporal-governance-cycle

rollout-temporal-shortest-path-script profile='unattended':
    python -m scripts.maintenance.run_temporal_governance_cycle --profile "{{ profile }}"

# ==============================================================================
# Autonomy Foundation Rollout Lanes
# ==============================================================================
rollout-autonomy-baseline:
    just autonomy-start
    just autonomy-doctor

rollout-autonomy-opportunity-discovery:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.discover_refactor_opportunities"
    just docker-gate-exec args="python -m scripts.maintenance.discover_skill_opportunities"

rollout-autonomy-refactor-sync:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.sync_refactor_opportunity_tasks --apply"

rollout-autonomy-architecture-abstraction:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.build_repo_graph_index"
    just docker-gate-exec args="python -m scripts.maintenance.generate_abstraction_recommendations"

rollout-autonomy-runtime-matrix:
    just docker-ci-emulators-matrix
    just tox-matrix-docker

rollout-autonomy-learning-loop:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.tune_skill_opportunity_weights --profile unattended"
    just docker-gate-exec args="python -m scripts.maintenance.sync_skill_evolution_tasks --apply"

rollout-autonomy-governance-consistency:
    just collab-health
    just section-scaffold-changed
    just governance-weekly
    just governance-scorecard
    just policy

rollout-autonomy-foundation:
    just rollout-autonomy-baseline
    just rollout-autonomy-opportunity-discovery
    just rollout-autonomy-refactor-sync
    just rollout-autonomy-architecture-abstraction
    just rollout-autonomy-runtime-matrix
    just rollout-autonomy-learning-loop
    just rollout-autonomy-governance-consistency

# ==============================================================================
# Autonomy Evolution Rollout Lanes
# ==============================================================================
rollout-autonomy-agent-planning:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.run_single_agent_orchestrator --profile weekly --stage scout --verify-mode fast"
    just docker-gate-exec args="python -m scripts.maintenance.run_single_agent_orchestrator --profile weekly --stage architect --verify-mode fast"

rollout-autonomy-runtime-hardening:
    just autonomy-doctor
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.audit_process_lifecycle --strict"

rollout-autonomy-format-governance:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.checks.check_format_selection"
    just docker-gate-exec args="python -m scripts.checks.check_section_governance --check"
    just docker-gate-exec args="python -m scripts.generate.generate_governance_mapping"
    just docker-gate-exec args="python -m scripts.maintenance.generate_governance_scorecard"
    just docker-gate-exec args="python -m scripts.checks.check_no_shims_or_deprecated --full-scope"

rollout-autonomy-ci-parity-hardening:
    just py36-fast
    just ci-strict
    just ci-emulators-matrix

rollout-autonomy-memory-learning:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.ingest_external_knowledge"
    just docker-gate-exec args="python -m scripts.maintenance.maintain_autonomy_memory"
    just docker-gate-exec args="python -m scripts.maintenance.tune_skill_sync_policy --profile unattended"

rollout-autonomy-task-sync:
    just refactor-opportunities-sync
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.sync_skill_evolution_tasks --apply"

rollout-autonomy-convergence-gate:
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.run_diff_validation --run-policy --run-tests --changed-only --tests-full"
    just collab-health
    just policy

rollout-autonomy-full:
    just rollout-autonomy-foundation
    just rollout-autonomy-agent-planning
    just rollout-autonomy-runtime-hardening
    just rollout-autonomy-format-governance
    just rollout-autonomy-ci-parity-hardening
    just rollout-autonomy-memory-learning
    just rollout-autonomy-task-sync
    just rollout-autonomy-convergence-gate

rollout-autonomy-full-script profile='full':
    just docker-gate-up
    just docker-gate-exec args="python -m scripts.maintenance.run_autonomy_full_rollout --profile {{ profile }}"

rollout-autonomy-smoke-script:
    just rollout-autonomy-full-script profile='smoke'

rollout-autonomy-fast-script:
    just rollout-autonomy-full-script profile='fast'

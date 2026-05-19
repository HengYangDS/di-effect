# ==============================================================================
# Justfile
# ==============================================================================
set shell := ["bash", "-eu", "-o", "pipefail", "-c"]
set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]

# Force project root path for sitecustomize discovery, monorepo src routing,
# and local public command-plane launcher resolution.
export PYTHONPATH := "."
export PATH := justfile_directory() + ":" + env_var('PATH')

python_default := `python -c "from pathlib import Path; import repo_path_bootstrap; repo_path_bootstrap.bootstrap_repo_paths(Path.cwd()); from di_effect_tooling.python.print_default import main; raise SystemExit(main())"`
python_dataeng_lock := env_var_or_default('PYTHON_DATAENG_LOCK', python_default)
dag_id := env_var_or_default('DAG_ID', '')
run_id := env_var_or_default('RUN_ID', '')
states := env_var_or_default('STATES', 'failed,queued')
docker_gate_compose_file := `python -c "from pathlib import Path; import repo_path_bootstrap; repo_path_bootstrap.bootstrap_repo_paths(Path.cwd()); from di_effect_tooling.repo.tool_stack.print_default import main; raise SystemExit(main(['autonomy.compose_rel']))"`
docker_gate_project_name := `python -c "from pathlib import Path; import repo_path_bootstrap; repo_path_bootstrap.bootstrap_repo_paths(Path.cwd()); from di_effect_tooling.repo.tool_stack.print_default import main; raise SystemExit(main(['autonomy.project_name']))"`
docker_gate_runtime_image := `python -c "from pathlib import Path; import repo_path_bootstrap; repo_path_bootstrap.bootstrap_repo_paths(Path.cwd()); from di_effect_tooling.repo.tool_stack.print_default import main; raise SystemExit(main(['autonomy.gate_image']))"`
docker_gate_runtime_service := `python -c "from pathlib import Path; import repo_path_bootstrap; repo_path_bootstrap.bootstrap_repo_paths(Path.cwd()); from di_effect_tooling.repo.tool_stack.print_default import main; raise SystemExit(main(['autonomy.runtime_service']))"`
docker_tools_env_file := `python -c "from pathlib import Path; import repo_path_bootstrap; repo_path_bootstrap.bootstrap_repo_paths(Path.cwd()); from di_effect_tooling.repo.env.paths import TOOLS_ENV_LOCAL_REL; print(TOOLS_ENV_LOCAL_REL)"`
docker_gate_governance_manifest := 'var/tmp/docker-gate/governance-facts.json'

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
    @python -c "import subprocess; base=['docker','compose','--env-file','{{ docker_tools_env_file }}','--project-name','{{ docker_gate_project_name }}','-f','{{ docker_gate_compose_file }}']; svc='{{ service }}'; raise SystemExit(subprocess.call([*base,'up','-d','--build',svc]))"

docker-gate-exec service='gate-dev' args='':
    @python -c "from pathlib import Path; import os, shlex, subprocess; import repo_path_bootstrap; root=Path.cwd(); repo_path_bootstrap.bootstrap_repo_paths(root); from di_effect_tooling.repo.tool_stack.compose.execution import build_compose_base_args, build_governance_facts_env_args; svc='{{ service }}'.strip(); raw='{{ args }}'.strip(); svc=svc[8:] if svc.startswith('service=') else svc; svc, raw=('gate-dev', svc[5:]) if (not raw and svc.startswith('args=')) else (svc, raw); raw=raw[5:] if raw.startswith('args=') else raw; svc='gate-dev' if not svc else svc; (_ for _ in ()).throw(SystemExit('Error: docker-gate-exec requires a command string.')) if not raw else None; manifest=Path('{{ docker_gate_governance_manifest }}'); manifest=manifest.with_name(f'{manifest.stem}-{os.getpid()}{manifest.suffix}'); env_args=build_governance_facts_env_args(root=root, output_path=manifest); bootstrap=['di-effect','repo','autonomy','container','bootstrap','--']; cmd=[*build_compose_base_args(compose_file=Path('{{ docker_gate_compose_file }}'), env_file=Path('{{ docker_tools_env_file }}'), project_name='{{ docker_gate_project_name }}'),'exec','-T',*env_args,svc,*bootstrap,*shlex.split(raw)]; raise SystemExit(subprocess.call(cmd))"

docker-test args='':
    just docker-gate-up
    just docker-gate-exec args="di-effect test run --fast {{ args }}"

docker-gate-images:
    @docker compose --env-file {{ docker_tools_env_file }} --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} images

docker-gate-prune:
    @docker image prune --force --filter "label=com.docker.compose.project={{ docker_gate_project_name }}"

policy:
    just docker-gate-up
    just docker-gate-exec args="di-effect policy run"

lint:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo check boundaries execution"
    just docker-gate-exec args="di-effect repo check governance sections --check"
    just docker-gate-exec args="di-effect repo check cli config"
    just docker-gate-exec args="di-effect repo check quality ruff format --check packages tests examples tools docs conftest.py sitecustomize.py"
    just docker-gate-exec args="di-effect repo check quality mypy"
    just docker-gate-exec args="di-effect repo check quality ty"
    just docker-gate-exec args="di-effect repo check quality ruff check packages tests examples tools docs conftest.py sitecustomize.py"

type-check:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo check quality mypy"
    just docker-gate-exec args="di-effect repo check quality ty"

ty-check:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo check quality ty"

format:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo check governance sections --fix"
    just docker-gate-exec args="di-effect repo pre-commit run --all-files --hook pretty-format-ini"
    just docker-gate-exec args="di-effect repo check quality ruff format packages tests examples tools docs conftest.py sitecustomize.py"

format-check:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo check governance sections --check"
    just docker-gate-exec args="di-effect repo pre-commit run --all-files --hook pretty-format-ini-check"
    just docker-gate-exec args="di-effect repo check quality ruff format --check packages tests examples tools docs conftest.py sitecustomize.py"

section-headers:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo check governance root-sections --check"

section-governance-fix:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo check governance sections --fix --init-missing-sections"

section-scaffold-changed:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo check governance sections --fix --init-missing-sections --changed-only"

python312-portability-fast:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo check portability cross-platform --changed-only"

precommit-fast:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo pre-commit run"

precommit-all:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo pre-commit run --all-files --hook-stage manual --color"

ci:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect ci pipeline --mode full"

ci-fast:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect ci pipeline --mode fast"

ci-strict:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect ci pipeline --mode full --check-hosted-templates --hosted-templates-require-present"

ci-strict-fastlocal:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="env SKIP=spectral,vale,doc-checks-fast DI_EFFECT_DIFF_BASE=HEAD~1 DI_EFFECT_POLICY_DOCS_CHANGED_ONLY=1 DI_EFFECT_POLICY_MYPY_CHANGED_ONLY=1 DI_EFFECT_POLICY_CLI_CHANGED_ONLY=1 di-effect ci pipeline --mode fast --check-hosted-templates --hosted-templates-require-present"

ci-autofix:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect ci pipeline --mode full --auto-fix-cross-platform"

ci-autopilot-scan:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect ci pipeline --mode full --auto-fix-cross-platform --auto-scan-refactor-opportunities --auto-scan-skill-opportunities"

ci-autopilot-sync:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect ci pipeline --mode full --auto-fix-cross-platform --auto-scan-refactor-opportunities --auto-sync-refactor-tasks --auto-scan-skill-opportunities --auto-sync-skill-tasks"

gitleaks:
    just docker-gate-up gate-security
    just docker-gate-exec gate-security args="di-effect repo check quality gitleaks"

cross-platform-check:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo check portability cross-platform"

cross-platform-fix:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo check portability cross-platform --fix"

ci-prepare-github:
    just docker-gate-up
    just docker-gate-exec args="di-effect ci templates sync --target github --force"

ci-prepare-gitlab:
    just docker-gate-up
    just docker-gate-exec args="di-effect ci templates sync --target gitlab --force"

ci-templates-check:
    just docker-gate-up
    just docker-gate-exec args="di-effect ci templates sync --target github,gitlab --check --require-present"

ci-templates-consistency:
    just docker-gate-up
    just docker-gate-exec args="di-effect ci templates sync --target github,gitlab --check --require-present"

collab-health:
    just docker-gate-up
    just docker-gate-exec args="di-effect control-plane check handoff-recovery"
    just docker-gate-exec args="di-effect control-plane check skill-activation --working-tree-scope"

collab-autofix:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo governance report handoff-recovery"

autonomous-daily:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo autonomy single-agent --profile daily --stage full --invocation-trigger scheduled --invocation-reason auto_daily --enable-opportunity-discovery --verify-mode fast"

autonomous-weekly:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo autonomy single-agent --profile weekly --stage full --invocation-trigger scheduled --invocation-reason auto_weekly --enable-opportunity-discovery --verify-mode fast"

# Host runtime residue cleanup only (runtime remains Docker-only).
autonomy-host-runtime-residue-check:
    di-effect repo autonomy lifecycle-audit --strict

autonomy-host-runtime-residue-clean:
    di-effect repo cleanup artifacts --apply

refactor-opportunities:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo opportunity refactor-scan"

refactor-opportunities-sync:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo opportunity refactor-sync --apply"

destructive-refactor-lane evidence_tag='' execute_commit='':
    @python -c "import subprocess, sys; tag='{{ evidence_tag }}'.strip(); exec_commit='{{ execute_commit }}'.strip(); sys.exit('Error: evidence_tag is required. Example: just destructive-refactor-lane evidence_tag=refactor_20260304' if not tag else 0); args=['di-effect', 'repo', 'opportunity', 'refactor-destructive-lane', '--evidence-tag', tag]; args += ['--execute-commit'] if exec_commit else []; raise SystemExit(subprocess.call(args))"

openspec-full-chain-drill:
    di-effect repo openspec full-chain-drill

# ==============================================================================
# Test Lanes
# ==============================================================================
test:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect test run"

test-fast:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect test run --fast"

test-changed:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect test changed --working-tree-scope"

test-changed-fast:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect test changed --working-tree-scope --fast"

test-unit:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect test run --pytest-args tests/unit"

test-integration:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect test run --pytest-args tests/integration"

test-e2e:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect test run --pytest-args tests/e2e"

test-property:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="bash -lc \"DI_EFFECT_PROPERTY_TESTS=1 di-effect test run --pytest-args tests/property\""

test-benchmark:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect test benchmarks"

test-allure:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect test run --allure --allure-single-file"

matrix:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect test matrix"

tox-matrix-docker:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect test tox-matrix"

tox-matrix-docker-args args='':
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect test tox-matrix {{ args }}"

# ==============================================================================
# Benchmark Lanes
# ==============================================================================
benchmark-baseline name:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect test benchmark baseline save {{ name }}"

benchmark-compare:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect test benchmark compare --threshold 0.20"

# ==============================================================================
# Docs and Examples
# ==============================================================================
docs:
    just docker-gate-up gate-docs
    just docker-gate-exec gate-docs args="di-effect docs build"

doc-checks-fast:
    just docker-gate-up gate-docs
    just docker-gate-exec gate-docs args="di-effect docs check fast"

examples:
    just docker-gate-up gate-docs
    just docker-gate-exec gate-docs args="di-effect repo workflow examples"

data-platform:
    just docker-gate-up gate-docs
    just docker-gate-exec gate-docs args="di-effect repo workflow data-platform examples"

agentic-quick:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo workflow agentic --profile quick --git-config .config/tooling/control_plane/profiles/interactive.toml"

agentic-standard:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo workflow agentic --profile standard --git-config .config/tooling/control_plane/profiles/supervised.toml"

agentic-hardening:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo workflow agentic --profile hardening --git-config .config/tooling/control_plane/profiles/unattended.toml"

agentic-docs-governance-batch:
    just docker-gate-up
    just docker-gate-exec args="di-effect control-plane commit --plan --git-config .config/tooling/control_plane/profiles/docs-governance-batch.toml"

agentic-docs-governance-batch-execute:
    just docker-gate-up
    just docker-gate-exec args="di-effect control-plane commit --git-config .config/tooling/control_plane/profiles/docs-governance-batch.toml"

markdown-compact-metrics-check:
    just docker-gate-up
    just docker-gate-exec args="di-effect docs normalize markdown compact-metrics --check docs examples README.md"

markdown-compact-metrics-fix:
    just docker-gate-up
    just docker-gate-exec args="di-effect docs normalize markdown compact-metrics docs examples README.md"

# ==============================================================================
# Environment Bootstrap and Install
# ==============================================================================
dev-install:
    python -c "import subprocess, sys; spec='pip<24' if sys.version_info < (3, 8) else 'pip'; subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--upgrade', '--disable-pip-version-check', spec])"
    # resolves .config/requirements/requirements-dev.lock (fallback: .config/requirements/requirements-dev.txt)
    di-effect env install --group dev

optional-install-pydantic1:
    di-effect env install --group optional-pydantic1

optional-install-pydantic2:
    di-effect env install --group optional-pydantic2

optional-install-pydantic2-orchestration:
    di-effect env install --group optional-pydantic2-orchestration

optional-install-pydantic2-governance:
    di-effect env install --group optional-pydantic2-governance

optional-install-pydantic2-db:
    di-effect env install --group optional-pydantic2-db

optional-install-pydantic2-dataeng:
    di-effect env install --group optional-pydantic2-dataeng

host-env-doctor:
    di-effect env doctor

host-env-apply:
    di-effect env apply

host-python:
    di-effect env python --ensure

workspace-doctor provider='' profile='':
    di-effect env doctor --work-provider "{{ provider }}" --mcp-profile "{{ profile }}"

workspace-bootstrap provider='' profile='':
    di-effect env apply --work-provider "{{ provider }}" --mcp-profile "{{ profile }}"

env-help:
    @printf '%s\n' \
      'di-effect env doctor' \
      'di-effect env apply' \
      'di-effect env python --ensure' \
      'di-effect env install --group dev' \
      'di-effect env install --group optional-pydantic2-governance' \
      'di-effect env doctor --work-provider <provider> --mcp-profile <profile>' \
      'di-effect env apply --work-provider <provider> --mcp-profile <profile>'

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
    di-effect repo workspace clean-branches

git-clean-dry:
    di-effect repo workspace clean-branches --dry-run

git-setup:
    di-effect repo workspace setup-git

git-setup-global:
    di-effect repo workspace setup-git --global-prune

clean-artifacts:
    di-effect repo cleanup artifacts --apply

clean-artifacts-dry:
    di-effect repo cleanup artifacts

style-opportunities:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo opportunity style-autopilot --strict"

style-opportunities-apply:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo opportunity style-autopilot --apply --strict"

# ==============================================================================
# Tool Stack Operations
# ==============================================================================
tool-stacks:
    di-effect tools stacks list

tool-stack-show stack:
    @python -c "import subprocess, sys; stack='{{ stack }}'.strip(); sys.exit('Error: tool-stack-show requires stack.' if not stack else 0); raise SystemExit(subprocess.call(['di-effect', 'tools', 'stacks', 'show', stack]))"

tool-stack-command stack action variant='' args='':
    @python -c "import shlex, subprocess, sys; stack='{{ stack }}'.strip(); action='{{ action }}'.strip(); variant='{{ variant }}'.strip(); extra='{{ args }}'.strip(); sys.exit('Error: tool-stack-command requires stack and action.' if (not stack or not action) else 0); cmd=['di-effect', 'tools', 'stacks', 'command', stack, action]; cmd += ['--variant', variant] if variant else []; cmd += ['--', *shlex.split(extra)] if extra else []; raise SystemExit(subprocess.call(cmd))"

tool-stack-run stack action variant='' args='':
    @python -c "import shlex, subprocess, sys; stack='{{ stack }}'.strip(); action='{{ action }}'.strip(); variant='{{ variant }}'.strip(); extra='{{ args }}'.strip(); sys.exit('Error: tool-stack-run requires stack and action.' if (not stack or not action) else 0); cmd=['di-effect', 'tools', 'stacks', 'run', stack, action]; cmd += ['--variant', variant] if variant else []; cmd += ['--', *shlex.split(extra)] if extra else []; raise SystemExit(subprocess.call(cmd))"

tool-stack-up stack variant='' args='':
    @python -c "import shlex, subprocess, sys; stack='{{ stack }}'.strip(); variant='{{ variant }}'.strip(); extra='{{ args }}'.strip(); sys.exit('Error: tool-stack-up requires stack.' if not stack else 0); cmd=['di-effect', 'tools', 'stacks', 'up', stack]; cmd += ['--variant', variant] if variant else []; cmd += ['--', *shlex.split(extra)] if extra else []; raise SystemExit(subprocess.call(cmd))"

tool-stack-down stack variant='' args='':
    @python -c "import shlex, subprocess, sys; stack='{{ stack }}'.strip(); variant='{{ variant }}'.strip(); extra='{{ args }}'.strip(); sys.exit('Error: tool-stack-down requires stack.' if not stack else 0); cmd=['di-effect', 'tools', 'stacks', 'down', stack]; cmd += ['--variant', variant] if variant else []; cmd += ['--', *shlex.split(extra)] if extra else []; raise SystemExit(subprocess.call(cmd))"

tool-stack-ps stack variant='' args='':
    @python -c "import shlex, subprocess, sys; stack='{{ stack }}'.strip(); variant='{{ variant }}'.strip(); extra='{{ args }}'.strip(); sys.exit('Error: tool-stack-ps requires stack.' if not stack else 0); cmd=['di-effect', 'tools', 'stacks', 'ps', stack]; cmd += ['--variant', variant] if variant else []; cmd += ['--', *shlex.split(extra)] if extra else []; raise SystemExit(subprocess.call(cmd))"

# ==============================================================================
# Airflow Operations
# ==============================================================================
airflow-pause:
    @python -c "import shlex, subprocess, sys; dag='{{ dag_id }}'.strip(); sys.exit('Error: set DAG_ID or pass env DAG_ID before running airflow-pause' if not dag else 0); base=shlex.split(subprocess.check_output(['di-effect','tools','stacks','command','airflow','exec'], text=True).strip()); raise SystemExit(subprocess.call([*base, 'airflow', 'airflow', 'dags', 'pause', dag]))"

airflow-unpause:
    @python -c "import shlex, subprocess, sys; dag='{{ dag_id }}'.strip(); sys.exit('Error: set DAG_ID or pass env DAG_ID before running airflow-unpause' if not dag else 0); base=shlex.split(subprocess.check_output(['di-effect','tools','stacks','command','airflow','exec'], text=True).strip()); raise SystemExit(subprocess.call([*base, 'airflow', 'airflow', 'dags', 'unpause', dag]))"

airflow-trigger:
    @python -c "import shlex, subprocess, sys; dag='{{ dag_id }}'.strip(); rid='{{ run_id }}'.strip(); sys.exit('Error: set DAG_ID or pass env DAG_ID before running airflow-trigger' if not dag else 0); base=shlex.split(subprocess.check_output(['di-effect','tools','stacks','command','airflow','exec'], text=True).strip()); args=[*base, 'airflow', 'airflow', 'dags', 'trigger', dag]; args += ['--run-id', rid] if rid else []; raise SystemExit(subprocess.call(args))"

airflow-clean:
    @python -c "import shlex, subprocess, sys; dag='{{ dag_id }}'.strip(); sys.exit('Error: set DAG_ID or pass env DAG_ID before running airflow-clean' if not dag else 0); base=shlex.split(subprocess.check_output(['di-effect','tools','stacks','command','airflow','exec'], text=True).strip()); raise SystemExit(subprocess.call([*base, 'airflow', 'airflow', 'tasks', 'clear', '--dag-id', dag, '--yes']))"

# ==============================================================================
# CI Emulators (Docker Gate Entrypoints)
# ==============================================================================
ci-emulators-check:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect ci emulation --mode check"

ci-emulators:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect ci emulation --mode both"

ci-emulators-github:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect ci emulation --mode github"

ci-emulators-gitlab:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect ci emulation --mode gitlab"

ci-emulators-matrix:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect ci emulation --mode both --act-workflow .config/ci/act.local.matrix.yml --gitlab-pipeline-file .config/ci/gitlab-ci.local.matrix.yml"

ci-emulators-github-matrix:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect ci emulation --mode github --act-workflow .config/ci/act.local.matrix.yml"

ci-emulators-gitlab-matrix:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect ci emulation --mode gitlab --gitlab-pipeline-file .config/ci/gitlab-ci.local.matrix.yml"

act:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect ci act"

act-args args='':
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect ci act {{ args }}"

gitlab-ci-local:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect ci gitlab-local"

gitlab-ci-local-args args='':
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect ci gitlab-local {{ args }}"

# ==============================================================================
# Autonomy Runtime (Docker-Only Policy)
# ==============================================================================
autonomy-start:
    di-effect repo temporal runtime start

autonomy-stop:
    di-effect repo temporal runtime stop

autonomy-status:
    di-effect repo temporal runtime status

autonomy-doctor:
    di-effect repo temporal runtime doctor --require-running --require-healthy --probe-workflow-status

autonomy-up-all:
    just temporal-start
    just temporal-doctor
    just autonomy-doctor

temporal-assess:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo temporal runtime doctor --require-running --require-healthy --probe-workflow-status --max-runtime-fact-rows 200 --report-path var/artifacts/autonomy/runtime-doctor-all-gates-live.json"

temporal-assess-manual:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo temporal runtime doctor --require-running --require-healthy --probe-workflow-status --max-timed-out-workflows 0 --report-path var/artifacts/autonomy/runtime-doctor-all-gates-live.json"

temporal-start:
    di-effect repo temporal runtime start

temporal-stop:
    di-effect repo temporal runtime stop

temporal-status:
    di-effect repo temporal runtime status --require-running --require-healthy

temporal-doctor:
    di-effect repo temporal runtime doctor --require-running --require-healthy

temporal-report:
    di-effect repo temporal runtime doctor --require-running --require-healthy --probe-workflow-status --max-runtime-fact-rows 100

temporal-recover:
    di-effect repo temporal runtime recover

# ==============================================================================
# Container CI Parity
# ==============================================================================
autonomy-tmux:
    just docker-gate-up
    docker compose --env-file {{ docker_tools_env_file }} --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} exec {{ docker_gate_runtime_service }} bash

docker-ci-fast:
    docker compose --env-file {{ docker_tools_env_file }} --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} exec {{ docker_gate_runtime_service }} di-effect ci pipeline --mode fast

docker-ci-full:
    docker compose --env-file {{ docker_tools_env_file }} --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} exec {{ docker_gate_runtime_service }} di-effect ci pipeline --mode full

docker-ci-emulators-check:
    docker compose --env-file {{ docker_tools_env_file }} --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} exec {{ docker_gate_runtime_service }} di-effect ci emulation --mode check

docker-ci-emulators:
    docker compose --env-file {{ docker_tools_env_file }} --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} exec {{ docker_gate_runtime_service }} di-effect ci emulation --mode both

docker-ci-emulators-matrix:
    docker compose --env-file {{ docker_tools_env_file }} --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} exec {{ docker_gate_runtime_service }} di-effect ci emulation --mode both --act-workflow .config/ci/act.local.matrix.yml --gitlab-pipeline-file .config/ci/gitlab-ci.local.matrix.yml

docker-ci-emulators-github-matrix:
    docker compose --env-file {{ docker_tools_env_file }} --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} exec {{ docker_gate_runtime_service }} di-effect ci emulation --mode github --act-workflow .config/ci/act.local.matrix.yml

docker-ci-emulators-github-dry-run:
    docker compose --env-file {{ docker_tools_env_file }} --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} exec {{ docker_gate_runtime_service }} di-effect ci emulation --mode github --act-dry-run

docker-ci-emulators-gitlab-matrix:
    docker compose --env-file {{ docker_tools_env_file }} --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} exec {{ docker_gate_runtime_service }} di-effect ci emulation --mode gitlab --gitlab-pipeline-file .config/ci/gitlab-ci.local.matrix.yml

docker-ci-emulators-gitlab-list-jobs:
    docker compose --env-file {{ docker_tools_env_file }} --project-name {{ docker_gate_project_name }} -f {{ docker_gate_compose_file }} exec {{ docker_gate_runtime_service }} di-effect ci emulation --mode gitlab --gitlab-list-jobs

# ==============================================================================
# Temporal Governance Shortest Path
# ==============================================================================
temporal-process-inventory:
    di-effect repo autonomy lifecycle-audit --strict

temporal-capacity-report:
    di-effect repo temporal runtime doctor --require-running --require-healthy --probe-workflow-status --max-runtime-fact-rows 500 --report-path var/artifacts/autonomy/temporal_capacity_report.json

rollout-temporal-governance:
    just docker-gate-up gate-ci
    just docker-gate-exec gate-ci args="di-effect repo check runtime temporal governance"
    just docker-gate-exec gate-ci args="di-effect repo check boundaries execution"
    just docker-gate-exec gate-ci args="di-effect repo openspec check spec-deltas"

rollout-temporal-resilience:
    di-effect repo temporal runtime recover
    di-effect repo temporal runtime doctor --require-running --require-healthy --probe-workflow-status

rollout-temporal-capacity:
    di-effect repo temporal runtime doctor --require-running --require-healthy --probe-workflow-status --max-runtime-fact-rows 500 --report-path var/artifacts/autonomy/temporal_runtime_report.json
    just temporal-capacity-report

rollout-temporal-observability:
    just temporal-process-inventory
    di-effect repo temporal runtime doctor --require-running --require-healthy --probe-workflow-status

rollout-temporal-governance-cycle profile='unattended':
    di-effect repo temporal cycle --profile "{{ profile }}"

rollout-temporal-shortest-path:
    just rollout-temporal-governance
    just rollout-temporal-resilience
    just rollout-temporal-capacity
    just rollout-temporal-observability
    just rollout-temporal-governance-cycle

rollout-temporal-shortest-path-script profile='unattended':
    di-effect repo temporal cycle --profile "{{ profile }}"

# ==============================================================================
# Autonomy Foundation Rollout Lanes
# ==============================================================================
rollout-autonomy-baseline:
    just autonomy-start
    just autonomy-doctor

rollout-autonomy-opportunity-scan:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo opportunity refactor-scan"
    just docker-gate-exec args="di-effect repo opportunity skill-scan"

rollout-autonomy-refactor-sync:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo opportunity refactor-sync --apply"

rollout-autonomy-architecture-abstraction:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo opportunity refactor-graph-index"
    just docker-gate-exec args="di-effect repo opportunity refactor-recommendations"

rollout-autonomy-runtime-matrix:
    just docker-ci-emulators-matrix
    just tox-matrix-docker

rollout-autonomy-learning-loop:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo opportunity skill-tune-weights --profile unattended"
    just docker-gate-exec args="di-effect repo opportunity skill-sync --apply"

rollout-autonomy-governance-consistency:
    just collab-health
    just section-scaffold-changed
    just docker-gate-up
    just docker-gate-exec args="di-effect repo governance report compliance --check"
    just docker-gate-exec args="di-effect repo governance report handoff-recovery --check"
    just policy

rollout-autonomy-foundation:
    just rollout-autonomy-baseline
    just rollout-autonomy-opportunity-scan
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
    just docker-gate-exec args="di-effect repo autonomy single-agent --profile weekly --stage scout --verify-mode fast"
    just docker-gate-exec args="di-effect repo autonomy single-agent --profile weekly --stage architect --verify-mode fast"

rollout-autonomy-runtime-hardening:
    just autonomy-doctor
    just docker-gate-up
    just docker-gate-exec args="di-effect repo autonomy lifecycle-audit --strict"

rollout-autonomy-format-governance:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo check quality format-selection"
    just docker-gate-exec args="di-effect repo check governance sections --check"
    just docker-gate-exec args="di-effect repo check governance residue-boundary --full-scope"

rollout-autonomy-ci-parity-hardening:
    just python312-portability-fast
    just ci-strict
    just ci-emulators-matrix

rollout-autonomy-memory-learning:
    just docker-gate-up
    just docker-gate-exec args="di-effect repo autonomy single-agent --profile weekly --stage curator --enable-opportunity-discovery --verify-mode fast --dry-run"
    just docker-gate-exec args="di-effect repo opportunity skill-tune-sync-policy --profile unattended"

rollout-autonomy-task-sync:
    just refactor-opportunities-sync
    just docker-gate-up
    just docker-gate-exec args="di-effect repo opportunity skill-sync --apply"

rollout-autonomy-convergence-gate:
    just docker-gate-up
    just docker-gate-exec args="di-effect policy run --mode full --working-tree-scope"
    just docker-gate-exec args="di-effect test changed --working-tree-scope"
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
    just docker-gate-exec args="di-effect repo autonomy single-agent --profile {{ profile }} --stage full --verify-mode fast"

rollout-autonomy-smoke-script:
    just rollout-autonomy-full-script profile='smoke'

rollout-autonomy-fast-script:
    just rollout-autonomy-full-script profile='fast'

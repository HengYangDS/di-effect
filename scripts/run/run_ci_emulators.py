"""Run CI emulators (act and gitlab-ci-local) with readiness checks."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import resolve_npx_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_CI_GATE_SERVICE
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_REL
from scripts.maintenance import gitlab_ci_validation
from scripts.run import run_act
from scripts.run import run_gitlab_ci_local

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
VALID_MODES = frozenset({'check', 'github', 'gitlab', 'both'})
ALLOW_HOST_GATES_ENV = 'DI_EFFECT_ALLOW_HOST_GATES'
DOCKER_GATE_MARKER_ENV = 'DI_EFFECT_IN_DOCKER_GATE'
DOCKER_GATE_SERVICE = AUTONOMY_CI_GATE_SERVICE
DOCKER_GATE_PROJECT_NAME = AUTONOMY_COMPOSE_PROJECT_NAME
DOCKER_GATE_COMPOSE_FILE = AUTONOMY_COMPOSE_REL
_DEFAULTS = SimpleNamespace(
    mode='check',
    act_event='push',
    act_workflow='.config/ci/act.local.yml',
    act_job='',
    act_verbose=False,
    act_pull=False,
    act_dry_run=False,
    act_actor='',
    act_platform_image='ubuntu-latest=ghcr.io/catthehacker/ubuntu:act-latest',
    gitlab_pipeline_file='.config/ci/gitlab-ci.local.yml',
    gitlab_job='',
    gitlab_list_jobs=False,
    gitlab_dry_run=False,
    act_extra_args=None,
    gitlab_extra_args=None,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run CI emulators with readiness checks.', add_completion=False)
ACT_EXTRA_ARGS_OPTION = typer.Option(
    _DEFAULTS.act_extra_args,
    '--act-extra-arg',
    help='Additional arg for act (repeatable).',
)
GITLAB_EXTRA_ARGS_OPTION = typer.Option(
    _DEFAULTS.gitlab_extra_args,
    '--gitlab-extra-arg',
    help='Additional arg for gitlab-ci-local (repeatable).',
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    mode: str = typer.Option(
        _DEFAULTS.mode,
        '--mode',
        help='Mode: check|github|gitlab|both.',
    ),
    act_event: str = typer.Option(_DEFAULTS.act_event, '--act-event'),
    act_workflow: str = typer.Option(_DEFAULTS.act_workflow, '--act-workflow'),
    act_job: str = typer.Option(_DEFAULTS.act_job, '--act-job'),
    act_verbose: bool = typer.Option(_DEFAULTS.act_verbose, '--act-verbose'),
    act_pull: bool = typer.Option(_DEFAULTS.act_pull, '--act-pull'),
    act_dry_run: bool = typer.Option(_DEFAULTS.act_dry_run, '--act-dry-run'),
    act_actor: str = typer.Option(_DEFAULTS.act_actor, '--act-actor'),
    act_platform_image: str = typer.Option(
        _DEFAULTS.act_platform_image,
        '--act-platform-image',
    ),
    gitlab_pipeline_file: str = typer.Option(
        _DEFAULTS.gitlab_pipeline_file,
        '--gitlab-pipeline-file',
    ),
    gitlab_job: str = typer.Option(_DEFAULTS.gitlab_job, '--gitlab-job'),
    gitlab_list_jobs: bool = typer.Option(_DEFAULTS.gitlab_list_jobs, '--gitlab-list-jobs'),
    gitlab_dry_run: bool = typer.Option(_DEFAULTS.gitlab_dry_run, '--gitlab-dry-run'),
    act_extra_args: Optional[List[str]] = ACT_EXTRA_ARGS_OPTION,
    gitlab_extra_args: Optional[List[str]] = GITLAB_EXTRA_ARGS_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run CI emulators according to selected mode."""
    args = SimpleNamespace(
        mode=mode,
        act_event=act_event,
        act_workflow=act_workflow,
        act_job=act_job,
        act_verbose=act_verbose,
        act_pull=act_pull,
        act_dry_run=act_dry_run,
        act_actor=act_actor,
        act_platform_image=act_platform_image,
        gitlab_pipeline_file=gitlab_pipeline_file,
        gitlab_job=gitlab_job,
        gitlab_list_jobs=gitlab_list_jobs,
        gitlab_dry_run=gitlab_dry_run,
        act_extra_args=act_extra_args,
        gitlab_extra_args=gitlab_extra_args,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Run CI emulator flow for selected mode."""
    mode = str(args.mode).strip().lower()
    if mode not in VALID_MODES:
        raise typer.BadParameter('mode must be one of: check, github, gitlab, both')
    _enforce_docker_gate_policy()

    readiness = _collect_readiness()
    _emit_readiness(readiness)
    if mode == 'check':
        return 0 if bool(readiness.get('both_ready')) else 1

    if mode in {'github', 'both'}:
        workflow_path = resolve_repo_path(
            SCRIPT_ROOT, str(args.act_workflow).strip() or _DEFAULTS.act_workflow
        )
        if (
            not workflow_path.exists()
            and str(args.act_workflow).strip() in {'', _DEFAULTS.act_workflow}
            and not _sync_hosted_ci_templates(target='github')
        ):
            return 1
    if mode in {'gitlab', 'both'}:
        pipeline_path = resolve_repo_path(
            SCRIPT_ROOT, str(args.gitlab_pipeline_file).strip() or _DEFAULTS.gitlab_pipeline_file
        )
        if (
            not pipeline_path.exists()
            and str(args.gitlab_pipeline_file).strip() in {'', _DEFAULTS.gitlab_pipeline_file}
            and not _sync_hosted_ci_templates(target='gitlab')
        ):
            return 1

    if mode in {'github', 'both'} and not bool(readiness.get('act_ready')):
        emit_line('act lane is not ready; run --mode check for details.')
        return 1
    if mode in {'gitlab', 'both'} and not bool(readiness.get('gitlab_ready')):
        emit_line('gitlab-ci-local lane is not ready; run --mode check for details.')
        return 1

    if mode in {'github', 'both'}:
        act_args = SimpleNamespace(
            event=str(args.act_event),
            workflow=str(args.act_workflow),
            job=str(args.act_job),
            dry_run=bool(args.act_dry_run),
            verbose=bool(args.act_verbose),
            actor=str(args.act_actor),
            pull=bool(args.act_pull),
            platform_image=str(args.act_platform_image),
            extra_args=list(args.act_extra_args or []),
        )
        act_code = int(run_act._run(act_args))  # noqa: SLF001
        if act_code != 0:
            return act_code

    if mode in {'gitlab', 'both'}:
        gitlab_args = SimpleNamespace(
            pipeline_file=str(args.gitlab_pipeline_file),
            job=str(args.gitlab_job),
            list_jobs=bool(args.gitlab_list_jobs),
            dry_run=bool(args.gitlab_dry_run),
            extra_args=list(args.gitlab_extra_args or []),
        )
        return int(run_gitlab_ci_local._run(gitlab_args))  # noqa: SLF001

    return 0


def _collect_readiness() -> Dict[str, object]:
    """Collect tool readiness for CI emulation lanes."""
    docker_available = bool(find_executable('docker'))
    docker_daemon_ready = False
    docker_error = ''
    if docker_available:
        docker_result = run_command(
            ['docker', 'info'],
            cwd=SCRIPT_ROOT,
            check=False,
            capture_output=True,
        )
        docker_daemon_ready = int(docker_result.returncode) == 0
        if not docker_daemon_ready:
            docker_error = str(docker_result.stderr or docker_result.stdout or '').strip()

    act_available = bool(find_executable('act'))
    gitlab_available = _gitlab_ci_local_available()
    gitlab_validator_backends = list(gitlab_ci_validation.available_gitlab_validators())
    act_ready = bool(act_available and docker_available and docker_daemon_ready)
    gitlab_ready = bool(gitlab_available and docker_available and docker_daemon_ready)
    return {
        'docker_available': docker_available,
        'docker_daemon_ready': docker_daemon_ready,
        'docker_error': docker_error,
        'act_available': act_available,
        'gitlab_ci_local_available': gitlab_available,
        'gitlab_validator_available': bool(gitlab_validator_backends),
        'gitlab_validator_backends': gitlab_validator_backends,
        'act_ready': act_ready,
        'gitlab_ready': gitlab_ready,
        'both_ready': bool(act_ready and gitlab_ready),
    }


def _gitlab_ci_local_available() -> bool:
    """Return True when any supported gitlab-ci-local launcher is available."""
    if find_executable('gitlab-ci-local') or find_executable('glci'):
        return True
    return (
        resolve_npx_command(
            'gitlab-ci-local',
            install_hint='Install with `npm i -g gitlab-ci-local`.',
            required=False,
        )
        is not None
    )


def _is_hosted_ci_environment() -> bool:
    """Return True when running in hosted CI providers."""
    return (
        os.environ.get('CI') == 'true'
        or os.environ.get('GITHUB_ACTIONS') == 'true'
        or os.environ.get('GITLAB_CI') == 'true'
    )


def _enforce_docker_gate_policy() -> None:
    """Enforce docker-gate execution for local developer invocations."""
    if os.environ.get(ALLOW_HOST_GATES_ENV) == '1':
        return
    if os.environ.get(DOCKER_GATE_MARKER_ENV) == '1':
        return
    if _is_hosted_ci_environment():
        return

    compose_hint = (
        'docker compose --project-name '
        f'{DOCKER_GATE_PROJECT_NAME} -f {DOCKER_GATE_COMPOSE_FILE} up -d {DOCKER_GATE_SERVICE}'
    )
    exec_hint = (
        'docker compose --project-name '
        f'{DOCKER_GATE_PROJECT_NAME} -f {DOCKER_GATE_COMPOSE_FILE} exec -T '
        f'{DOCKER_GATE_SERVICE} python -m scripts.run.run_ci_emulators --mode check'
    )
    raise RuntimeError(
        'Local CI emulators must run inside Docker gate. '
        f'Start gate with: {compose_hint} ; then execute: {exec_hint} . '
        f'Break-glass: set {ALLOW_HOST_GATES_ENV}=1 for this invocation.'
    )


def _sync_hosted_ci_templates(*, target: str) -> bool:
    """Materialize hosted CI files from repository templates when missing."""
    command = [
        sys.executable,
        '-m',
        'scripts.sync.sync_ci_templates',
        '--target',
        target,
        '--force',
    ]
    result = run_command(command, cwd=SCRIPT_ROOT, check=False, capture_output=True)
    if int(result.returncode) == 0:
        emit_line('Synced hosted CI template for target={0}.'.format(target))
        return True
    emit_line(
        'Failed to sync hosted CI template for target={0}: {1}'.format(
            target,
            str(result.stderr or result.stdout or '').strip(),
        )
    )
    return False


def _emit_readiness(readiness: Dict[str, object]) -> None:
    """Emit concise readiness summary."""
    emit_line(
        (
            'CI emulators readiness: docker={0}/{1} act={2} gitlab-ci-local={3} '
            'gitlab-validator={4} act_ready={5} gitlab_ready={6}'
        ).format(
            readiness.get('docker_available'),
            readiness.get('docker_daemon_ready'),
            readiness.get('act_available'),
            readiness.get('gitlab_ci_local_available'),
            ','.join(list(readiness.get('gitlab_validator_backends') or [])) or 'none',
            readiness.get('act_ready'),
            readiness.get('gitlab_ready'),
        )
    )
    docker_error = str(readiness.get('docker_error') or '').strip()
    if docker_error:
        emit_line('Docker check error: {0}'.format(docker_error))


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

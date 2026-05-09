"""Package-owned CI emulation CLI and runtime.

Responsibility: expose the canonical local CI emulation CLI,
coordinate readiness checks, hosted-template materialization, and lane execution.
Usage: invoke via `di-effect ci emulation`
or call `run(args)` from package workflows/tests.
Boundary: CLI binding plus orchestration only; lane execution lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.root import repo_root

from . import act as act_emulation
from . import gitlab_local as gitlab_local_emulation
from .readiness import VALID_MODES
from .readiness import collect_readiness
from .readiness import emit_readiness
from .readiness import enforce_docker_gate_policy
from .readiness import sync_hosted_ci_templates

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_MODE = 'check'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run CI emulators with readiness checks.', add_completion=False)

ACT_EXTRA_ARGS_OPTION = typer.Option(
    act_emulation.DEFAULTS.extra_args,
    '--act-extra-arg',
    help='Additional arg for act (repeatable).',
)

GITLAB_EXTRA_ARGS_OPTION = typer.Option(
    gitlab_local_emulation.DEFAULTS.extra_args,
    '--gitlab-extra-arg',
    help='Additional arg for gitlab-ci-local (repeatable).',
)


@app.command('run')
# The CLI surface intentionally mirrors the tracked option contract.


def command(  # noqa: PLR0913
    ctx: typer.Context,
    mode: str = typer.Option(
        DEFAULT_MODE,
        '--mode',
        help='Mode: check|github|gitlab|both.',
    ),
    act_event: str = typer.Option(act_emulation.DEFAULTS.event, '--act-event'),
    act_workflow: str = typer.Option(act_emulation.DEFAULTS.workflow, '--act-workflow'),
    act_job: str = typer.Option(act_emulation.DEFAULTS.job, '--act-job'),
    act_verbose: bool = typer.Option(act_emulation.DEFAULTS.verbose, '--act-verbose'),
    act_pull: bool = typer.Option(act_emulation.DEFAULTS.pull, '--act-pull'),
    act_dry_run: bool = typer.Option(act_emulation.DEFAULTS.dry_run, '--act-dry-run'),
    act_actor: str = typer.Option(act_emulation.DEFAULTS.actor, '--act-actor'),
    act_platform_image: str = typer.Option(
        act_emulation.DEFAULTS.platform_image,
        '--act-platform-image',
    ),
    gitlab_pipeline_file: str = typer.Option(
        gitlab_local_emulation.DEFAULTS.pipeline_file,
        '--gitlab-pipeline-file',
    ),
    gitlab_job: str = typer.Option(gitlab_local_emulation.DEFAULTS.job, '--gitlab-job'),
    gitlab_list_jobs: bool = typer.Option(
        gitlab_local_emulation.DEFAULTS.list_jobs,
        '--gitlab-list-jobs',
    ),
    gitlab_dry_run: bool = typer.Option(
        gitlab_local_emulation.DEFAULTS.dry_run,
        '--gitlab-dry-run',
    ),
    act_extra_args: Optional[List[str]] = ACT_EXTRA_ARGS_OPTION,
    gitlab_extra_args: Optional[List[str]] = GITLAB_EXTRA_ARGS_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run CI emulators according to selected mode."""
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: RuntimeNamespace) -> int:
    """Run local CI emulators according to the selected mode."""
    mode = str(getattr(args, 'mode', '') or '').strip().lower()
    if mode not in VALID_MODES:
        message = 'mode must be one of: check, github, gitlab, both'
        raise typer.BadParameter(message)

    enforce_docker_gate_policy()
    root = repo_root()
    readiness = collect_readiness(root=root)
    emit_readiness(readiness)
    if mode == 'check':
        return 0 if bool(readiness.get('both_ready')) else 1

    if _github_lane_selected(mode) and not _ensure_hosted_ci_file(
        root=root,
        requested_path=str(getattr(args, 'act_workflow', '') or ''),
        default_path=str(act_emulation.DEFAULTS.workflow),
        target='github',
    ):
        return 1
    if _gitlab_lane_selected(mode) and not _ensure_hosted_ci_file(
        root=root,
        requested_path=str(getattr(args, 'gitlab_pipeline_file', '') or ''),
        default_path=str(gitlab_local_emulation.DEFAULTS.pipeline_file),
        target='gitlab',
    ):
        return 1

    if _github_lane_selected(mode) and not bool(readiness.get('act_ready')):
        emit_line('act lane is not ready; run --mode check for details.')
        return 1
    if _gitlab_lane_selected(mode) and not bool(readiness.get('gitlab_ready')):
        emit_line('gitlab-ci-local lane is not ready; run --mode check for details.')
        return 1

    if _github_lane_selected(mode):
        act_code = int(act_emulation.run(_build_act_args(args)))
        if act_code != 0:
            return act_code

    if _gitlab_lane_selected(mode):
        return int(gitlab_local_emulation.run(_build_gitlab_local_args(args)))

    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _github_lane_selected(mode: str) -> bool:
    return mode in {'github', 'both'}


def _gitlab_lane_selected(mode: str) -> bool:
    return mode in {'gitlab', 'both'}


def _ensure_hosted_ci_file(
    *,
    root: Path,
    requested_path: str,
    default_path: str,
    target: str,
) -> bool:
    resolved = resolve_repo_path(root, requested_path.strip() or default_path)
    if resolved.exists():
        return True
    if requested_path.strip() not in {'', default_path}:
        return True
    return sync_hosted_ci_templates(root=root, target=target)


def _build_act_args(args: RuntimeNamespace) -> RuntimeNamespace:
    return RuntimeNamespace(
        event=str(getattr(args, 'act_event', act_emulation.DEFAULTS.event)),
        workflow=str(getattr(args, 'act_workflow', act_emulation.DEFAULTS.workflow)),
        job=str(getattr(args, 'act_job', '')),
        dry_run=bool(getattr(args, 'act_dry_run', False)),
        verbose=bool(getattr(args, 'act_verbose', False)),
        actor=str(getattr(args, 'act_actor', '')),
        pull=bool(getattr(args, 'act_pull', False)),
        platform_image=str(
            getattr(args, 'act_platform_image', act_emulation.DEFAULTS.platform_image)
        ),
        extra_args=list(getattr(args, 'act_extra_args', []) or []),
    )


def _build_gitlab_local_args(args: RuntimeNamespace) -> RuntimeNamespace:
    return RuntimeNamespace(
        pipeline_file=str(
            getattr(args, 'gitlab_pipeline_file', gitlab_local_emulation.DEFAULTS.pipeline_file)
        ),
        job=str(getattr(args, 'gitlab_job', '')),
        list_jobs=bool(getattr(args, 'gitlab_list_jobs', False)),
        dry_run=bool(getattr(args, 'gitlab_dry_run', False)),
        extra_args=list(getattr(args, 'gitlab_extra_args', []) or []),
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

# ruff: noqa: E402, I001

"""Shared hosted CI validation helpers for GitHub and GitLab definitions."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

_SCRIPT_BOOTSTRAP_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT_BOOTSTRAP_ROOT_VALUE = str(_SCRIPT_BOOTSTRAP_ROOT)
if _SCRIPT_BOOTSTRAP_ROOT_VALUE not in sys.path:
    sys.path.insert(0, _SCRIPT_BOOTSTRAP_ROOT_VALUE)
import scripts  # noqa: F401

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.external_quality_tool_catalog import list_gitlab_ci_targets
from di_effect_tooling.repo.external_quality_tool_catalog import list_workflow_style_targets
from di_effect_tooling.repo.gitlab_ci_validation_runtime import run_gitlab_validation
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

VALID_HOSTED_CI_TARGETS = frozenset({'all', 'github', 'gitlab'})

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Validate hosted CI definitions with actionlint and glab ci lint.',
    add_completion=False,
)
GITHUB_WORKFLOW_OPTION = typer.Option(
    None,
    '--github-workflow',
    help='GitHub workflow file to validate (repeatable). Defaults to discovered workflows.',
)
GITHUB_EXTRA_ARGS_OPTION = typer.Option(
    None,
    '--github-extra-arg',
    help='Additional actionlint arg (repeatable).',
)
GITLAB_PIPELINE_OPTION = typer.Option(
    None,
    '--gitlab-pipeline-file',
    help='GitLab pipeline file to validate (repeatable). Defaults to discovered targets.',
)
GITLAB_EXTRA_ARGS_OPTION = typer.Option(
    None,
    '--gitlab-extra-arg',
    help='Additional glab ci lint arg (repeatable).',
)


@app.command()
def run(
    ctx: typer.Context,
    target: str = typer.Option(
        'all',
        '--target',
        help='Validation target: all|github|gitlab.',
    ),
    github_workflow: Optional[List[str]] = GITHUB_WORKFLOW_OPTION,
    github_extra_args: Optional[List[str]] = GITHUB_EXTRA_ARGS_OPTION,
    gitlab_pipeline_file: Optional[List[str]] = GITLAB_PIPELINE_OPTION,
    gitlab_validator: str = typer.Option(
        'auto',
        '--gitlab-validator',
        help='GitLab validator backend: auto|glab|gitlab-ci-local|none.',
    ),
    gitlab_dry_run: bool = typer.Option(
        False,
        '--gitlab-dry-run',
        help='Use official dry-run simulation output for GitLab validation.',
    ),
    gitlab_include_jobs: bool = typer.Option(
        False,
        '--gitlab-include-jobs',
        help='Include resolved jobs in GitLab validator output.',
    ),
    gitlab_ref: str = typer.Option(
        '',
        '--gitlab-ref',
        help='Git ref for glab ci lint.',
    ),
    gitlab_extra_args: Optional[List[str]] = GITLAB_EXTRA_ARGS_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Validate hosted CI definitions for selected providers."""
    args = SimpleNamespace(
        target=target,
        github_workflow=github_workflow,
        github_extra_args=github_extra_args,
        gitlab_pipeline_file=gitlab_pipeline_file,
        gitlab_validator=gitlab_validator,
        gitlab_dry_run=gitlab_dry_run,
        gitlab_include_jobs=gitlab_include_jobs,
        gitlab_ref=gitlab_ref,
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
    return _run_cli(args)


# ============================================================================
# Helpers
# ============================================================================


def _resolve_target_selection(raw_target: str) -> Tuple[str, ...]:
    """Normalize hosted CI target selection."""
    normalized = str(raw_target or '').strip().lower() or 'all'
    if normalized not in VALID_HOSTED_CI_TARGETS:
        raise ValueError('target must be one of: all, github, gitlab')
    if normalized == 'all':
        return ('github', 'gitlab')
    return (normalized,)


def _normalize_relative_targets(raw_targets: Optional[Sequence[str]]) -> List[str]:
    """Normalize target inputs to stable slash-separated paths."""
    targets: List[str] = []
    for item in list(raw_targets or []):
        token = str(item or '').strip()
        if token:
            targets.append(Path(token).as_posix())
    return targets


def _resolve_github_workflow_targets(
    root: Path,
    raw_workflows: Optional[Sequence[str]],
) -> List[str]:
    """Resolve workflow targets or fall back to discovered GitHub workflows."""
    normalized = _normalize_relative_targets(raw_workflows)
    if normalized:
        return normalized
    return [path.as_posix() for path in list_workflow_style_targets(root)]


def _resolve_gitlab_pipeline_targets(
    root: Path,
    raw_pipelines: Optional[Sequence[str]],
) -> List[str]:
    """Resolve pipeline targets or fall back to discovered GitLab pipelines."""
    normalized = _normalize_relative_targets(raw_pipelines)
    if normalized:
        return normalized
    return [path.as_posix() for path in list_gitlab_ci_targets(root)]


def _build_github_validation_command(
    *,
    root: Path,
    workflow_files: Sequence[str],
    extra_args: Optional[Sequence[str]] = None,
) -> List[str]:
    """Build actionlint command for one or more workflow targets."""
    executable = find_executable('actionlint')
    if not executable:
        raise SystemExit(127)
    command = [executable]
    for workflow in workflow_files:
        path = Path(str(workflow).strip())
        if not path.is_absolute():
            path = root / path
        command.append(str(path.resolve()))
    for item in list(extra_args or []):
        token = str(item).strip()
        if token:
            command.append(token)
    return command


def _run_github_validation(
    *,
    root: Path,
    workflow_files: Sequence[str],
    extra_args: Optional[Sequence[str]] = None,
) -> int:
    """Execute actionlint against selected workflow targets."""
    command = _build_github_validation_command(
        root=root,
        workflow_files=workflow_files,
        extra_args=extra_args,
    )
    result = run_command(command, cwd=root, check=False)
    return int(result.returncode)


def _run_gitlab_validation_targets(
    *,
    root: Path,
    pipeline_files: Sequence[str],
    validator: str,
    dry_run: bool,
    include_jobs: bool,
    ref: str,
    extra_args: Optional[Sequence[str]] = None,
) -> int:
    """Execute GitLab validation across resolved pipeline targets."""
    for pipeline_file in pipeline_files:
        exit_code = run_gitlab_validation(
            root=root,
            validator=validator,
            pipeline_file=pipeline_file,
            dry_run=dry_run,
            include_jobs=include_jobs,
            ref=ref,
            extra_args=extra_args,
        )
        if exit_code != 0:
            return exit_code
    return 0


def _run_cli(args: SimpleNamespace) -> int:
    """Execute hosted CI validation for selected providers."""
    root = repo_root()
    github_count = 0
    gitlab_count = 0
    try:
        selected_targets = _resolve_target_selection(getattr(args, 'target', 'all'))
        if 'github' in selected_targets:
            workflows = _resolve_github_workflow_targets(
                root, getattr(args, 'github_workflow', None)
            )
            if not workflows:
                emit_line('GitHub workflow validation skipped (no workflow targets).')
            else:
                exit_code = _run_github_validation(
                    root=root,
                    workflow_files=workflows,
                    extra_args=list(getattr(args, 'github_extra_args', []) or []),
                )
                if exit_code != 0:
                    return exit_code
                github_count = len(workflows)
        if 'gitlab' in selected_targets:
            validator = str(getattr(args, 'gitlab_validator', 'auto') or 'auto').strip().lower()
            if validator == 'none':
                emit_line('GitLab CI validation skipped (validator=none).')
            else:
                pipelines = _resolve_gitlab_pipeline_targets(
                    root,
                    getattr(args, 'gitlab_pipeline_file', None),
                )
                if not pipelines:
                    emit_line('GitLab CI validation skipped (no pipeline targets).')
                else:
                    try:
                        exit_code = _run_gitlab_validation_targets(
                            root=root,
                            pipeline_files=pipelines,
                            validator=validator,
                            dry_run=bool(getattr(args, 'gitlab_dry_run', False)),
                            include_jobs=bool(getattr(args, 'gitlab_include_jobs', False)),
                            ref=str(getattr(args, 'gitlab_ref', '') or ''),
                            extra_args=list(getattr(args, 'gitlab_extra_args', []) or []),
                        )
                    except SystemExit as exc:
                        exit_code = int(exc.code or 1)
                        if _should_skip_unavailable_gitlab_validation(
                            validator=validator,
                            exit_code=exit_code,
                        ):
                            emit_line(
                                'GitLab CI validation skipped '
                                '(no CI-safe validator backend available in hosted CI).'
                            )
                        else:
                            return exit_code
                    else:
                        if exit_code != 0:
                            return exit_code
                        gitlab_count = len(pipelines)
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    except SystemExit as exc:
        return int(exc.code or 1)
    if github_count == 0 and gitlab_count == 0:
        emit_line('Hosted CI validation skipped (no validation targets executed).')
        return 0
    emit_line(
        'Hosted CI validation passed (github={0}, gitlab={1}).'.format(
            github_count,
            gitlab_count,
        )
    )
    return 0


def _should_skip_unavailable_gitlab_validation(*, validator: str, exit_code: int) -> bool:
    """Return whether hosted CI should skip unavailable auto GitLab validation."""
    return (
        str(validator or '').strip().lower() == 'auto'
        and exit_code == 127
        and _is_hosted_ci_environment()
    )


def _is_hosted_ci_environment() -> bool:
    """Return whether the current process is running in hosted CI."""
    return (
        os.environ.get('CI') == 'true'
        or os.environ.get('GITHUB_ACTIONS') == 'true'
        or os.environ.get('GITLAB_CI') == 'true'
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

# ruff: noqa: E402, I001

"""Validate GitLab CI definitions with shared runtime helpers."""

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
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.external_quality_tool_catalog import list_gitlab_ci_targets
from di_effect_tooling.repo.gitlab_ci_validation_runtime import run_gitlab_validation
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Validate GitLab CI definitions with glab ci lint.', add_completion=False)
PIPELINE_FILE_OPTION = typer.Option(
    None,
    '--pipeline-file',
    help='Pipeline file to validate (repeatable). Defaults to discovered GitLab CI targets.',
)
EXTRA_ARGS_OPTION = typer.Option(
    None,
    '--extra-arg',
    help='Additional glab ci lint arg (repeatable).',
)


@app.command()
def run(
    ctx: typer.Context,
    pipeline_file: Optional[List[str]] = PIPELINE_FILE_OPTION,
    validator: str = typer.Option(
        'auto',
        '--validator',
        help='Validator backend: auto|glab|gitlab-ci-local|none.',
    ),
    dry_run: bool = typer.Option(
        False,
        '--dry-run',
        help='Use official dry-run simulation output.',
    ),
    include_jobs: bool = typer.Option(
        False,
        '--include-jobs',
        help='Include resolved jobs in validator output.',
    ),
    ref: str = typer.Option(
        '',
        '--ref',
        help='Git ref for glab ci lint.',
    ),
    extra_args: Optional[List[str]] = EXTRA_ARGS_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Validate one or more GitLab CI pipeline files."""
    args = SimpleNamespace(
        pipeline_file=pipeline_file,
        validator=validator,
        dry_run=dry_run,
        include_jobs=include_jobs,
        ref=ref,
        extra_args=extra_args,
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


def _resolve_pipeline_targets(root: Path, raw_pipeline_files: Optional[Sequence[str]]) -> List[str]:
    """Resolve pipeline-file inputs or fall back to discovered GitLab CI targets."""
    targets: List[str] = []
    if raw_pipeline_files:
        for item in list(raw_pipeline_files):
            token = str(item or '').strip()
            if token:
                targets.append(Path(token).as_posix())
        return targets
    return [path.as_posix() for path in list_gitlab_ci_targets(root)]


def _run_cli(args: SimpleNamespace) -> int:
    """Execute validation across resolved GitLab CI targets."""
    root = repo_root()
    validator = str(getattr(args, 'validator', 'auto') or 'auto').strip().lower() or 'auto'
    if validator == 'none':
        emit_line('GitLab CI validation skipped (validator=none).')
        return 0
    targets = _resolve_pipeline_targets(root, getattr(args, 'pipeline_file', None))
    if not targets:
        emit_line('GitLab CI validation skipped (no pipeline targets).')
        return 0
    try:
        for pipeline_file in targets:
            exit_code = run_gitlab_validation(
                root=root,
                validator=validator,
                pipeline_file=pipeline_file,
                dry_run=bool(getattr(args, 'dry_run', False)),
                include_jobs=bool(getattr(args, 'include_jobs', False)),
                ref=str(getattr(args, 'ref', '') or ''),
                extra_args=list(getattr(args, 'extra_args', []) or []),
            )
            if exit_code != 0:
                return exit_code
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    except SystemExit as exc:
        exit_code = int(exc.code or 1)
        if _should_skip_unavailable_gitlab_validation(validator=validator, exit_code=exit_code):
            emit_line(
                'GitLab CI validation skipped (no CI-safe validator backend available in hosted CI).'
            )
            return 0
        return exit_code
    emit_line('GitLab CI validation passed for {0} target(s).'.format(len(targets)))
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

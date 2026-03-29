"""Run advisory quality audits for gaps outside primary policy chain."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.lint.gate_policy import QUALITY_ADVISORY_DIFF_COVERAGE_JSON
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.steps import run_labeled_command
from scripts.maintenance import gitlab_ci_validation
from scripts.maintenance import style_opportunity_autopilot as style_tools

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_DEFAULTS = SimpleNamespace(
    warn_only=True,
    diff_coverage_json=QUALITY_ADVISORY_DIFF_COVERAGE_JSON,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run advisory quality audits.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    warn_only: bool = typer.Option(
        _DEFAULTS.warn_only,
        '--warn-only/--strict-fail',
        help='Report advisory findings without failing.',
    ),
    diff_coverage_json: str = typer.Option(
        _DEFAULTS.diff_coverage_json,
        '--diff-coverage-json',
        help='Coverage JSON path for diff coverage advisory audit.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run advisory-quality audits."""
    args = SimpleNamespace(
        warn_only=warn_only,
        diff_coverage_json=diff_coverage_json,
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
    """Execute advisory audits."""
    root = repo_root()
    failures = []

    commit_exit = run_labeled_command(
        'Advisory: commit message convention',
        [sys.executable, 'scripts/checks/check_commit_messages.py'],
        cwd=root,
    )
    if commit_exit != 0:
        failures.append(('commit_messages', commit_exit))

    coverage_path = Path(args.diff_coverage_json)
    if not coverage_path.is_absolute():
        coverage_path = root / coverage_path
    if coverage_path.exists():
        diff_exit = run_labeled_command(
            'Advisory: diff coverage',
            [
                sys.executable,
                'scripts/checks/check_diff_coverage.py',
                '--coverage-json',
                coverage_path.as_posix(),
            ],
            cwd=root,
        )
        if diff_exit != 0:
            failures.append(('diff_coverage', diff_exit))
    else:
        emit_line(
            'Advisory: diff coverage skipped (coverage JSON missing: {0})'.format(coverage_path)
        )

    section_exit = run_labeled_command(
        'Advisory: root section headers',
        [
            sys.executable,
            '-m',
            'scripts.checks.check_section_governance',
            '--check',
            '--warn-only',
            '--profile',
            'root-critical',
        ],
        cwd=root,
    )
    if section_exit != 0:
        failures.append(('section_headers', section_exit))

    for label, command, failure_name in _optional_external_audits(root):
        exit_code = run_labeled_command(label, command, cwd=root)
        if exit_code != 0:
            failures.append((failure_name, exit_code))

    if not failures:
        emit_line('Advisory quality audits passed.')
        return 0
    emit_line('Advisory quality audits reported findings:')
    for name, exit_code in failures:
        emit_line('- {0}: exit={1}'.format(name, exit_code))
    if args.warn_only:
        emit_line('warn-only enabled; advisory findings are non-blocking.')
        return 0
    return 1


def _optional_external_audits(root: Path) -> List[tuple]:
    """Build optional mature-tool advisory checks when tools and targets exist."""
    audits = []

    workflow_targets = style_tools._list_workflow_style_targets(root)  # noqa: SLF001
    if not workflow_targets:
        emit_line('Advisory: GitHub workflow lint skipped (no workflow targets).')
    elif shutil.which('actionlint') is None:
        emit_line('Advisory: GitHub workflow lint skipped (actionlint unavailable).')
    else:
        audits.append(
            (
                'Advisory: GitHub workflow lint',
                ['actionlint', *[str(root / rel) for rel in workflow_targets]],
                'actionlint',
            )
        )

    docker_targets = style_tools._list_dockerfile_style_targets(root)  # noqa: SLF001
    if not docker_targets:
        emit_line('Advisory: Dockerfile lint skipped (no Dockerfile targets).')
    elif shutil.which('hadolint') is None:
        emit_line('Advisory: Dockerfile lint skipped (hadolint unavailable).')
    else:
        for rel in docker_targets:
            audits.append(
                (
                    'Advisory: Dockerfile lint ({0})'.format(rel.as_posix()),
                    ['hadolint', str(root / rel)],
                    'hadolint:{0}'.format(rel.as_posix()),
                )
            )

    shell_targets = style_tools._list_shell_style_targets(root)  # noqa: SLF001
    if not shell_targets:
        emit_line('Advisory: shell format drift skipped (no shell targets).')
    elif shutil.which('shfmt') is None:
        emit_line('Advisory: shell format drift skipped (shfmt unavailable).')
    else:
        audits.append(
            (
                'Advisory: shell format drift',
                ['shfmt', '-d', *[str(root / rel) for rel in shell_targets]],
                'shfmt',
            )
        )

    gitlab_targets = gitlab_ci_validation.list_gitlab_ci_targets(root)
    available_gitlab = gitlab_ci_validation.available_gitlab_validators()
    if not gitlab_targets:
        emit_line('Advisory: GitLab CI validation skipped (no pipeline targets).')
    elif not available_gitlab:
        emit_line('Advisory: GitLab CI validation skipped (glab unavailable).')
    else:
        for rel in gitlab_targets:
            audits.append(
                (
                    'Advisory: GitLab CI validation ({0})'.format(rel.as_posix()),
                    gitlab_ci_validation.build_gitlab_validation_command(
                        root=root,
                        validator='glab',
                        pipeline_file=rel.as_posix(),
                        dry_run=True,
                        include_jobs=True,
                        ref='',
                        extra_args=(),
                    ),
                    'gitlab-ci-validate:{0}'.format(rel.as_posix()),
                )
            )

    return audits


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

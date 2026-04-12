"""Run differential validation gates for changed files."""

# ============================================================================
# Imports
# ============================================================================

import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_DIFF_VALIDATION_REPORT_JSON
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PROFILE_ENV = 'DI_EFFECT_RUN_DIFF_VALIDATION_PROFILE_PATH'
_PROFILE_DEFAULT_REL = Path('.config/tooling/automation/run_diff_validation.toml')
_PROFILE_PKGDATA_REL = ('pkgdata', 'profiles', 'automation', 'run_diff_validation.toml')

_PROFILE = load_toml_pkgdata_profile_strict(
    package='di_effect_tooling',
    pkgdata_rel=_PROFILE_PKGDATA_REL,
    default_rel=_PROFILE_DEFAULT_REL,
    env_key=_PROFILE_ENV,
)


def _optional_profile_text(value: object) -> Optional[str]:
    """Normalize one profile string field to ``None`` when blank."""
    text = str(value or '').strip()
    return text or None


_DEFAULTS = SimpleNamespace(
    run_policy=bool(_PROFILE['defaults']['run_policy']),
    run_tests=bool(_PROFILE['defaults']['run_tests']),
    tests_fast=bool(_PROFILE['defaults']['tests_fast']),
    tests_workers=int(_PROFILE['defaults']['tests_workers']),
    tests_fallback=str(_PROFILE['defaults']['tests_fallback']),
    tests_working_tree_scope=bool(_PROFILE['defaults']['tests_working_tree_scope']),
    tests_changed_files_manifest=_optional_profile_text(
        _PROFILE['defaults']['tests_changed_files_manifest']
    ),
    changed_only=bool(_PROFILE['defaults']['changed_only']),
    report_path=str(_PROFILE['defaults']['report_path'] or AUTONOMY_DIFF_VALIDATION_REPORT_JSON),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run diff-scoped validation gates.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    run_policy: bool = typer.Option(
        _DEFAULTS.run_policy,
        '--run-policy/--skip-policy',
        help='Run policy gate in changed-only mode.',
    ),
    run_tests: bool = typer.Option(
        _DEFAULTS.run_tests,
        '--run-tests/--skip-tests',
        help='Run changed test suite.',
    ),
    tests_fast: bool = typer.Option(
        _DEFAULTS.tests_fast,
        '--tests-fast/--tests-full',
        help='Run changed tests in fast mode.',
    ),
    tests_workers: int = typer.Option(
        _DEFAULTS.tests_workers,
        '--tests-workers',
        min=1,
        help='Worker count for changed tests.',
    ),
    tests_fallback: str = typer.Option(
        _DEFAULTS.tests_fallback,
        '--tests-fallback',
        help='Fallback selection forwarded to run_changed_tests (unit/tests/none).',
    ),
    tests_working_tree_scope: bool = typer.Option(
        _DEFAULTS.tests_working_tree_scope,
        '--tests-working-tree-scope/--tests-upstream-scope',
        help='Use working tree changed files for changed-tests scope.',
    ),
    tests_changed_files_manifest: Optional[str] = typer.Option(
        _DEFAULTS.tests_changed_files_manifest,
        '--tests-changed-files-manifest',
        help='Path to changed-files manifest forwarded to run_changed_tests.',
    ),
    changed_only: bool = typer.Option(
        _DEFAULTS.changed_only,
        '--changed-only/--full-scope',
        help='Run checks in changed-only scope when supported.',
    ),
    report_path: str = typer.Option(
        _DEFAULTS.report_path,
        '--report-path',
        help='Output JSON report path.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Execute differential validation workflow."""
    args = prepare_cli_args(
        ctx,
        run_policy=run_policy,
        run_tests=run_tests,
        tests_fast=tests_fast,
        tests_workers=tests_workers,
        tests_fallback=tests_fallback,
        tests_working_tree_scope=tests_working_tree_scope,
        tests_changed_files_manifest=tests_changed_files_manifest,
        changed_only=changed_only,
        report_path=report_path,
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
    """Run diff validation commands and emit report."""
    root = repo_root()
    report_path = resolve_repo_path(root, str(args.report_path))
    steps: List[Dict[str, object]] = []
    if bool(args.run_policy):
        command = [sys.executable, '-m', 'scripts.run.run_policy']
        if bool(args.changed_only):
            command.append('--changed-only')
        steps.append(_exec_step(root=root, name='policy', command=command))
    if bool(args.run_tests):
        command = [sys.executable, '-m', 'scripts.run.run_changed_tests']
        if bool(args.tests_fast):
            command.append('--fast')
        workers = max(1, int(getattr(args, 'tests_workers', _DEFAULTS.tests_workers)))
        command.extend(['--workers', str(workers)])
        fallback = str(getattr(args, 'tests_fallback', _DEFAULTS.tests_fallback)).strip().lower()
        if fallback:
            command.extend(['--fallback', fallback])
        if bool(getattr(args, 'tests_working_tree_scope', _DEFAULTS.tests_working_tree_scope)):
            command.append('--working-tree-scope')
        manifest = str(
            getattr(args, 'tests_changed_files_manifest', _DEFAULTS.tests_changed_files_manifest)
            or ''
        ).strip()
        if manifest:
            command.extend(['--changed-files-manifest', manifest])
        steps.append(_exec_step(root=root, name='changed_tests', command=command))
    failed = [step for step in steps if int(step.get('exit_code', 0)) != 0]
    payload = {
        'generated_at': _utc_now(),
        'status': 'ok' if not failed else 'failed',
        'failed_steps': len(failed),
        'steps': steps,
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document(
        report_path,
        payload,
        indent=2,
        ensure_ascii=True,
        encoding='utf-8',
    )
    emit_line(
        'Diff validation: steps={0} failed={1} report={2}'.format(
            len(steps),
            len(failed),
            report_path,
        )
    )
    return 1 if failed else 0


def _exec_step(*, root: Path, name: str, command: List[str]) -> Dict[str, object]:
    """Run one command step."""
    started = _utc_now()
    result = run_command(command, cwd=root, check=False, capture_output=True)
    return {
        'name': name,
        'started_at': started,
        'finished_at': _utc_now(),
        'command': command,
        'exit_code': int(result.returncode),
        'stdout': _truncate(result.stdout or ''),
        'stderr': _truncate(result.stderr or ''),
    }


def _truncate(value: str, *, limit: int = 3000) -> str:
    """Truncate report text field."""
    if len(value) <= limit:
        return value
    return value[:limit] + '\n...[truncated]...'


def _utc_now() -> str:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

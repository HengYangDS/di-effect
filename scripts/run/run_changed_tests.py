"""Run tests based on git changes."""

import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

import click

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._config import CONFIG_OPTION  # noqa: E402
from scripts._shared._config import CONFIG_SECTION_OPTION  # noqa: E402
from scripts._shared._config import LOG_JSON_OPTION  # noqa: E402
from scripts._shared._config import apply_cli_options  # noqa: E402
from scripts._shared._evidence import EVIDENCE_DIR_OPTION  # noqa: E402
from scripts._shared._evidence import EVIDENCE_TAG_OPTION  # noqa: E402
from scripts._shared._evidence import EvidenceSession  # noqa: E402
from scripts._shared._evidence import record_assumption  # noqa: E402
from scripts._shared._evidence import validate_evidence_options  # noqa: E402
from scripts._shared._run_tests_args import append_run_tests_args  # noqa: E402
from scripts._shared._script_utils import as_list  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run tests impacted by git changes.',
    add_completion=False,
    context_settings={'allow_extra_args': True, 'ignore_unknown_options': True},
)

PYTEST_ARGS_OPTION = typer.Option(None, '--pytest-args', help='Extra pytest arguments.')


# ============================================================================
# Helpers
# ============================================================================


def _git_ref_exists(root: Path, ref: str) -> bool:
    result = subprocess.run(
        ['git', 'rev-parse', '--verify', ref],
        cwd=str(root),
        check=False,
        capture_output=True,
        universal_newlines=True,
    )
    return result.returncode == 0


def _resolve_base(root: Path, base: Optional[str]) -> str:
    if base:
        return base
    env_base = os.getenv('DI_EFFECT_DIFF_BASE')
    if env_base:
        return env_base
    for candidate in ('origin/master', 'origin/main', 'master', 'main', 'HEAD~1'):
        if _git_ref_exists(root, candidate):
            return candidate
    return 'HEAD'


def _git_changed_files(root: Path, base: str, head: str) -> List[str]:
    result = subprocess.run(
        ['git', 'diff', '--name-only', f'{base}...{head}'],
        cwd=str(root),
        check=False,
        capture_output=True,
        universal_newlines=True,
    )
    if result.returncode != 0:
        return []
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def _normalize_path(path: str) -> str:
    return path.replace('\\', '/')


def _map_package_tests(root: Path, package_name: str) -> List[Path]:
    if not package_name.startswith('di-effect-'):
        return []
    module = package_name.replace('di-effect-', 'di_effect_')
    candidates = [
        root / 'tests' / 'unit' / module,
        root / 'tests' / 'property' / module,
    ]
    return [path for path in candidates if path.exists()]


def _collect_tests(  # noqa: C901
    root: Path,
    files: Sequence[str],
    include_integration: bool,
    include_e2e: bool,
) -> Set[Path]:
    selected: Set[Path] = set()
    for raw_path in files:
        path = _normalize_path(raw_path)
        if path.startswith('tests/'):
            candidate = root / Path(path)
            if candidate.exists():
                if candidate.is_file() and candidate.suffix != '.py':
                    continue
                selected.add(candidate)
            continue
        if path.startswith('examples/'):
            integration_path = root / 'tests' / 'integration'
            if integration_path.exists():
                selected.add(integration_path)
            continue
        if path.startswith('packages/'):
            parts = path.split('/')
            if len(parts) > 1:
                selected.update(_map_package_tests(root, parts[1]))
            continue
    if include_integration:
        selected.add(root / 'tests' / 'integration')
    if include_e2e:
        selected.add(root / 'tests' / 'e2e')
    return {path for path in selected if path.exists()}


def _fallback_paths(root: Path, fallback: str) -> List[Path]:
    if fallback == 'none':
        return []
    if fallback == 'tests':
        return [root / 'tests']
    return [root / 'tests' / 'unit']


def _requires_property_tests(paths: Sequence[Path]) -> bool:
    for path in paths:
        parts = {part.lower() for part in path.parts}
        if 'property' in parts:
            return True
    return False


# ============================================================================
# Commands
# ============================================================================


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    base: Optional[str] = typer.Option(None, '--base', help='Base git ref.'),
    head: str = typer.Option('HEAD', '--head', help='Head git ref.'),
    fallback: str = typer.Option(
        'unit',
        '--fallback',
        click_type=click.Choice(['unit', 'tests', 'none']),
        help='Fallback when no tests are selected.',
    ),
    include_integration: bool = typer.Option(
        False, '--include-integration', help='Include integration tests.'
    ),
    include_e2e: bool = typer.Option(False, '--include-e2e', help='Include e2e tests.'),
    print_only: bool = typer.Option(False, '--print-only', help='Print selected tests only.'),
    pytest_args: Optional[List[str]] = PYTEST_ARGS_OPTION,
    fast: bool = typer.Option(False, '--fast', help='Run tests in fast mode.'),
    no_coverage: bool = typer.Option(False, '--no-coverage', help='Disable coverage.'),
    cov_fail_under: Optional[float] = typer.Option(
        None, '--cov-fail-under', help='Coverage fail under threshold.'
    ),
    no_cov_fail: bool = typer.Option(False, '--no-cov-fail', help='Disable coverage fail gate.'),
    workers: Optional[int] = typer.Option(None, '--workers', help='xdist worker count.'),
    maxfail: Optional[int] = typer.Option(None, '--maxfail', help='Stop after N failures.'),
    durations: Optional[int] = typer.Option(None, '--durations', help='Show slowest N tests.'),
    env_file: Optional[str] = typer.Option(
        None, '--env-file', help='Env file for integration tests.'
    ),
    no_env_file: bool = typer.Option(False, '--no-env-file', help='Disable env file loading.'),
    skip_registry_sync: bool = typer.Option(
        False, '--skip-registry-sync', help='Skip registry sync.'
    ),
    verbose_output: bool = typer.Option(False, '--verbose-output', help='Print extra diagnostics.'),
    report_dir: Optional[str] = typer.Option(None, '--report-dir', help='Report output directory.'),
    report_name: Optional[str] = typer.Option(None, '--report-name', help='Report name.'),
    no_report: bool = typer.Option(False, '--no-report', help='Disable report generation.'),
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    remainder = list(ctx.args)
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    args = SimpleNamespace(
        base=base,
        head=head,
        fallback=fallback,
        include_integration=include_integration,
        include_e2e=include_e2e,
        print_only=print_only,
        pytest_args=pytest_args,
        fast=fast,
        no_coverage=no_coverage,
        cov_fail_under=cov_fail_under,
        no_cov_fail=no_cov_fail,
        workers=workers,
        maxfail=maxfail,
        durations=durations,
        env_file=env_file,
        no_env_file=no_env_file,
        skip_registry_sync=skip_registry_sync,
        verbose_output=verbose_output,
        report_dir=report_dir,
        report_name=report_name,
        no_report=no_report,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    return _run(args, remainder)


def _run(args, remainder: List[str]) -> int:
    root = repo_root()
    run_tests = root / 'scripts' / 'run' / 'run_tests.py'
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='changed-tests.log',
        metadata={'tool': 'run_changed_tests'},
    )

    base = _resolve_base(root, args.base)
    if args.base is None and evidence.evidence_dir:
        record_assumption(
            evidence.evidence_dir,
            context='base ref not provided',
            decision=f'use auto base ref {base}',
            alternatives=['explicit --base'],
            reason='ensure diff-based selection without manual input',
        )
    files = _git_changed_files(root, base, args.head)
    selected = sorted(_collect_tests(root, files, args.include_integration, args.include_e2e))

    pytest_args: List[str] = []
    pytest_args.extend(str(path) for path in selected)
    pytest_args.extend(as_list(args.pytest_args))
    pytest_args.extend(remainder)

    if not pytest_args:
        pytest_args.extend(str(path) for path in _fallback_paths(root, args.fallback))

    if args.print_only:
        evidence.emit('Selected tests:')
        for path in pytest_args:
            evidence.emit(f'- {path}')
        evidence.record_latest(
            'changed_tests',
            extra={'status': 'success', 'exit_code': 0, 'base': base, 'head': args.head},
        )
        evidence.close(status='success', exit_code=0)
        return 0

    run_args: List[str] = [sys.executable, str(run_tests)]
    append_run_tests_args(
        run_args,
        no_env_file=args.no_env_file,
        env_file=args.env_file,
        skip_registry_sync=args.skip_registry_sync,
        verbose_output=args.verbose_output,
        fast=args.fast,
        no_coverage=args.no_coverage,
        no_cov_fail=args.no_cov_fail,
        cov_fail_under=args.cov_fail_under,
        workers=args.workers,
        maxfail=args.maxfail,
        durations=args.durations,
        report_dir=args.report_dir,
        report_name=args.report_name,
        no_report=args.no_report,
        pytest_args=pytest_args,
    )
    if evidence.evidence_dir:
        run_args.extend(['--evidence-dir', str(evidence.evidence_dir / 'tests')])

    env = dict(os.environ)
    env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    if _requires_property_tests(selected):
        env['DI_EFFECT_PROPERTY_TESTS'] = '1'
    exit_code = evidence.run_command(run_args, env=env, cwd=root)
    status = 'success' if exit_code == 0 else 'failed'
    evidence.record_latest(
        'changed_tests',
        extra={'status': status, 'exit_code': exit_code, 'base': base, 'head': args.head},
    )
    evidence.close(status=status, exit_code=exit_code)
    return exit_code


# ============================================================================
# Entry Point
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

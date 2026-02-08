"""Run tests based on git changes."""

import argparse
import os
import subprocess
import sys
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._evidence import EvidenceSession  # noqa: E402
from scripts._shared._evidence import add_evidence_args  # noqa: E402
from scripts._shared._evidence import validate_evidence_args  # noqa: E402
from scripts._shared._script_utils import as_list  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._run_tests_args import append_run_tests_args  # noqa: E402


def parse_args() -> Tuple[argparse.Namespace, List[str]]:
    parser = argparse.ArgumentParser(description='Run tests impacted by git changes.')
    parser.add_argument('--base', default=None)
    parser.add_argument('--head', default='HEAD')
    parser.add_argument('--fallback', choices=['unit', 'tests', 'none'], default='unit')
    parser.add_argument('--include-integration', action='store_true')
    parser.add_argument('--include-e2e', action='store_true')
    parser.add_argument('--print-only', action='store_true')
    parser.add_argument('--pytest-args', nargs='*', default=None)
    parser.add_argument('--fast', action='store_true')
    parser.add_argument('--no-coverage', action='store_true')
    parser.add_argument('--cov-fail-under', type=float, default=None)
    parser.add_argument('--no-cov-fail', action='store_true')
    parser.add_argument('--workers', type=int, default=None)
    parser.add_argument('--maxfail', type=int, default=None)
    parser.add_argument('--durations', type=int, default=None)
    parser.add_argument('--env-file', default=None)
    parser.add_argument('--no-env-file', action='store_true')
    parser.add_argument('--skip-registry-sync', action='store_true')
    parser.add_argument('--verbose-output', action='store_true')
    parser.add_argument('--report-dir', default=None)
    parser.add_argument('--report-name', default=None)
    parser.add_argument('--no-report', action='store_true')
    add_evidence_args(parser)
    args, remainder = parser.parse_known_args()
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    validate_evidence_args(args, parser)
    return args, remainder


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


def _collect_tests(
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


def main() -> int:
    args, remainder = parse_args()
    root = repo_root()
    run_tests = root / 'scripts' / 'run' / 'run_tests.py'
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='changed-tests.log',
        metadata={'tool': 'run_changed_tests'},
    )

    base = _resolve_base(root, args.base)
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


if __name__ == '__main__':
    raise SystemExit(main())

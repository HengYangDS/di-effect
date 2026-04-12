"""Run tests based on git changes."""

# ============================================================================
# Imports
# ============================================================================

import sys
from fnmatch import fnmatch
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_stdlib.config.loaders.files import load_json_mapping
from di_effect_stdlib.config.loaders.files import load_toml_file
from di_effect_stdlib.config.loaders.files import parse_json_document
from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.package_metadata_runtime import (
    collect_package_records_or_raise_cli_error,
)
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import git_diff_files
from di_effect_tooling.git.commands import resolve_diff_base
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.layout import EXAMPLES_DIRNAME
from di_effect_tooling.repo.layout import PACKAGES_DIRNAME
from di_effect_tooling.repo.layout import TESTS_DIRNAME
from di_effect_tooling.repo.package_catalog import PackageRecord
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.tests.run_args import append_run_tests_args
from di_effect_tooling.workflow.evidence import make_evidence_execute
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_DEFAULTS = SimpleNamespace(
    base=None,
    head='HEAD',
    working_tree_scope=False,
    changed_files_manifest=None,
    fallback='unit',
    include_integration=False,
    include_e2e=False,
    print_only=False,
    pytest_args=None,
    fast=False,
    no_coverage=False,
    cov_fail_under=None,
    cov_epsilon=None,
    no_cov_fail=False,
    workers=None,
    maxfail=None,
    durations=None,
    env_file=None,
    no_env_file=False,
    skip_registry_sync=False,
    verbose_output=False,
    report_dir=None,
    report_name=None,
    no_report=False,
    evidence_dir=None,
    evidence_tag=None,
)

_IMPACT_MAP_TOML = SCRIPT_ROOT / '.config' / 'ci' / 'test-impact-map.toml'
_IMPACT_MAP_JSON = SCRIPT_ROOT / '.config' / 'ci' / 'test-impact-map.json'
_CHANGED_FILES_MANIFEST_ENV = 'DI_EFFECT_CHANGED_FILES_MANIFEST'
_RUN_TESTS_BASETEMP = str(Path('var') / 'tmp' / 'pytest')
_TEST_ENV_STRIP_NAMES = (
    _CHANGED_FILES_MANIFEST_ENV,
    'DI_EFFECT_SKIP_PRE_COMMIT',
    'DI_EFFECT_SKIP_PRE_PUSH',
)
_TEST_ENV_STRIP_PREFIXES = (
    'DI_EFFECT_PRE_COMMIT_',
    'DI_EFFECT_PRE_PUSH_',
)
_HOOK_PRE_COMMIT_TESTS = (Path('tests') / 'unit' / 'scripts' / 'test_pre_commit_hook.py',)
_HOOK_PRE_PUSH_TESTS = (Path('tests') / 'unit' / 'scripts' / 'test_pre_push_hook.py',)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run tests impacted by git changes.',
    add_completion=False,
    context_settings={'allow_extra_args': True, 'ignore_unknown_options': True},
)

PYTEST_ARGS_OPTION = typer.Option(
    _DEFAULTS.pytest_args,
    '--pytest-args',
    help='Additional pytest args (repeatable).',
)


@app.command()
def run(  # noqa: PLR0913 - CLI options surface
    ctx: typer.Context,
    base: Optional[str] = typer.Option(
        _DEFAULTS.base,
        '--base',
        help='Base git ref for diff.',
    ),
    head: str = typer.Option(
        _DEFAULTS.head,
        '--head',
        help='Head git ref for diff.',
    ),
    working_tree_scope: bool = typer.Option(
        _DEFAULTS.working_tree_scope,
        '--working-tree-scope',
        help='Use working tree / manifest changed files instead of base...head diff.',
    ),
    changed_files_manifest: Optional[str] = typer.Option(
        _DEFAULTS.changed_files_manifest,
        '--changed-files-manifest',
        help='Path to newline or JSON changed-files manifest (overrides git diff scope).',
    ),
    fallback: str = typer.Option(
        _DEFAULTS.fallback,
        '--fallback',
        help='Fallback selection: unit, tests, or none.',
    ),
    include_integration: bool = typer.Option(
        _DEFAULTS.include_integration,
        '--include-integration',
        help='Include integration tests when changes touch examples.',
    ),
    include_e2e: bool = typer.Option(
        _DEFAULTS.include_e2e,
        '--include-e2e',
        help='Include e2e tests when changes touch examples.',
    ),
    print_only: bool = typer.Option(
        _DEFAULTS.print_only,
        '--print-only',
        help='Only print selected tests.',
    ),
    pytest_args: Optional[List[str]] = PYTEST_ARGS_OPTION,
    fast: bool = typer.Option(
        _DEFAULTS.fast,
        '--fast',
        help='Run tests in fast mode.',
    ),
    no_coverage: bool = typer.Option(
        _DEFAULTS.no_coverage,
        '--no-coverage',
        help='Disable coverage collection.',
    ),
    cov_fail_under: Optional[float] = typer.Option(
        _DEFAULTS.cov_fail_under,
        '--cov-fail-under',
        help='Coverage fail-under threshold.',
    ),
    cov_epsilon: Optional[float] = typer.Option(
        _DEFAULTS.cov_epsilon,
        '--cov-epsilon',
        help='Coverage epsilon tolerance for fail-under comparison.',
    ),
    no_cov_fail: bool = typer.Option(
        _DEFAULTS.no_cov_fail,
        '--no-cov-fail',
        help='Do not fail on coverage shortfall.',
    ),
    workers: Optional[int] = typer.Option(
        _DEFAULTS.workers,
        '--workers',
        help='xdist worker count.',
    ),
    maxfail: Optional[int] = typer.Option(
        _DEFAULTS.maxfail,
        '--maxfail',
        help='Fail after this many test failures.',
    ),
    durations: Optional[int] = typer.Option(
        _DEFAULTS.durations,
        '--durations',
        help='Report N slowest test durations.',
    ),
    env_file: Optional[str] = typer.Option(
        _DEFAULTS.env_file,
        '--env-file',
        help='Environment file to load.',
    ),
    no_env_file: bool = typer.Option(
        _DEFAULTS.no_env_file,
        '--no-env-file',
        help='Skip loading environment file.',
    ),
    skip_registry_sync: bool = typer.Option(
        _DEFAULTS.skip_registry_sync,
        '--skip-registry-sync',
        help='Skip registry sync before tests.',
    ),
    verbose_output: bool = typer.Option(
        _DEFAULTS.verbose_output,
        '--verbose-output',
        help='Emit verbose output.',
    ),
    report_dir: Optional[str] = typer.Option(
        _DEFAULTS.report_dir,
        '--report-dir',
        help='Report output directory.',
    ),
    report_name: Optional[str] = typer.Option(
        _DEFAULTS.report_name,
        '--report-name',
        help='Report file name.',
    ),
    no_report: bool = typer.Option(
        _DEFAULTS.no_report,
        '--no-report',
        help='Disable report generation.',
    ),
    evidence_dir: Optional[str] = typer.Option(
        _DEFAULTS.evidence_dir,
        '--evidence-dir',
        help='Evidence directory override.',
    ),
    evidence_tag: Optional[str] = typer.Option(
        _DEFAULTS.evidence_tag,
        '--evidence-tag',
        help='Evidence tag override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    _, remainder = _split_args(list(getattr(ctx, 'args', []) or []))
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        base=base,
        head=head,
        working_tree_scope=working_tree_scope,
        changed_files_manifest=changed_files_manifest,
        fallback=fallback,
        include_integration=include_integration,
        include_e2e=include_e2e,
        print_only=print_only,
        pytest_args=pytest_args,
        fast=fast,
        no_coverage=no_coverage,
        cov_fail_under=cov_fail_under,
        cov_epsilon=cov_epsilon,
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
        remainder=remainder,
    )
    _validate_fallback(args.fallback)
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    return _run(args, args.remainder)


# ============================================================================
# Helpers
# ============================================================================


def _resolve_base(root: Path, base: Optional[str]) -> str:
    """Resolve base."""
    return resolve_diff_base(root, base, use_upstream=True)


def _normalize_path(path: str) -> str:
    """Normalize path."""
    return normalize_slash_path(path)


def _load_changed_files_manifest(root: Path, manifest_path: str) -> List[str]:
    """Load normalized changed-file list from newline or JSON manifest."""
    candidate = Path(str(manifest_path).strip())
    if not candidate.is_absolute():
        candidate = root / candidate
    if not candidate.exists():
        return []

    payload_text, payload_lines = read_text_lines(candidate, encoding='utf-8')
    rows: List[str] = []
    if candidate.suffix.lower() == '.json':
        try:
            payload = parse_json_document(payload_text)
        except ValueError:
            payload = None
        if isinstance(payload, list):
            rows = [str(item) for item in payload]
        elif isinstance(payload, dict):
            files = payload.get('files') or payload.get('changed_files') or []
            if isinstance(files, list):
                rows = [str(item) for item in files]
    if not rows:
        rows = [line.strip() for line in payload_lines]

    seen: Set[str] = set()
    normalized: List[str] = []
    for row in rows:
        token = _normalize_path(str(row).strip())
        if not token or token in seen:
            continue
        seen.add(token)
        normalized.append(token)
    return normalized


def _load_impact_map() -> List[dict]:
    """Load optional test impact mappings."""
    if _IMPACT_MAP_TOML.exists():
        path = _IMPACT_MAP_TOML
    elif _IMPACT_MAP_JSON.exists():
        path = _IMPACT_MAP_JSON
    else:
        return []
    data = load_toml_file(str(path)) if path.suffix == '.toml' else load_json_mapping(path)
    mappings = data.get('mappings', [])
    normalized: List[dict] = []
    for entry in mappings:
        if not isinstance(entry, dict):
            continue
        match = entry.get('match')
        tests = entry.get('tests')
        if not match or not tests:
            continue
        normalized.append(
            {
                'match': match,
                'tests': list(tests),
                'fallback': bool(entry.get('fallback', False)),
            }
        )
    return normalized


def _unique_existing_paths(paths: Sequence[Path]) -> List[Path]:
    """Return unique existing paths while preserving order."""
    selected: List[Path] = []
    seen: Set[Path] = set()
    for path in paths:
        if path in seen or not path.exists():
            continue
        seen.add(path)
        selected.append(path)
    return selected


def _collect_from_impact_map(
    root: Path,
    path: str,
    mappings: List[dict],
    *,
    fallback: bool,
) -> List[Path]:
    """Collect from impact map."""
    selected: List[Path] = []
    if not mappings:
        return selected
    for mapping in mappings:
        if bool(mapping.get('fallback', False)) != fallback:
            continue
        pattern = mapping.get('match')
        tests = mapping.get('tests', [])
        if not pattern or not tests:
            continue
        if fnmatch(path, pattern):
            for test in tests:
                candidate = root / test
                if candidate.exists():
                    selected.append(candidate)
    return _unique_existing_paths(selected)


def _collect_test_path_targets(root: Path, path: str) -> List[Path]:
    """Collect direct targets for files already under tests/."""
    if not path.startswith(f'{TESTS_DIRNAME}/'):
        return []
    candidate = root / Path(path)
    if not candidate.exists():
        return []
    if candidate.is_dir():
        return [candidate]
    if candidate.suffix != '.py':
        return []
    if candidate.name.startswith('test_'):
        return [candidate]
    return [candidate.parent]


def _script_test_stems(path: str) -> List[str]:
    """Return candidate script test stems from a repo-relative script path."""
    if not path.startswith('scripts/') or not path.endswith('.py'):
        return []
    script_parts = Path(path).with_suffix('').parts[1:]
    if not script_parts:
        return []
    candidates = [script_parts[-1], '_'.join(script_parts)]
    seen: Set[str] = set()
    normalized: List[str] = []
    for candidate in candidates:
        token = str(candidate).strip()
        if not token or token in seen:
            continue
        seen.add(token)
        normalized.append(token)
    return normalized


def _collect_script_tests(root: Path, path: str) -> List[Path]:
    """Collect precise mirrored tests for script changes."""
    selected: List[Path] = []
    for stem in _script_test_stems(path):
        candidate = root / 'tests' / 'unit' / 'scripts' / f'test_{stem}.py'
        if candidate.exists():
            selected.append(candidate)
    return _unique_existing_paths(selected)


def _collect_hook_tests(root: Path, path: str) -> List[Path]:
    """Collect precise hook tests for tracked .githooks modules."""
    if not path.startswith('.githooks/'):
        return []
    basename = Path(path).name
    selected: List[Path] = []
    if (
        basename == 'pre-commit'
        or basename.startswith('_pre_commit')
        or path.startswith('.githooks/_pre_commit/')
    ):
        selected.extend(root / relative for relative in _HOOK_PRE_COMMIT_TESTS)
    if (
        basename == 'pre-push'
        or basename.startswith('_pre_push')
        or path.startswith('.githooks/_pre_push/')
    ):
        selected.extend(root / relative for relative in _HOOK_PRE_PUSH_TESTS)
    if path.startswith('.githooks/_hook/') or basename.startswith('_hook_'):
        selected.extend(root / relative for relative in _HOOK_PRE_COMMIT_TESTS)
        selected.extend(root / relative for relative in _HOOK_PRE_PUSH_TESTS)
    if basename == '_hook_steps.py' or path == '.githooks/_hook/steps.py':
        selected.append(root / 'tests' / 'unit' / 'scripts' / 'test_hook_steps.py')
    if basename == '_tool_stack_defaults.py':
        selected.append(
            root / 'tests' / 'unit' / 'scripts' / 'test_tool_stack_defaults_hook_module.py'
        )
    if basename == '_cleanup_branches.py':
        selected.append(root / 'tests' / 'unit' / 'scripts' / 'test_cleanup_branches_hook.py')
    return _unique_existing_paths(selected)


@lru_cache(maxsize=None)
def _package_test_records(root: Path) -> Tuple[PackageRecord, ...]:
    """Return tracked package records for package-test resolution."""
    return tuple(
        collect_package_records_or_raise_cli_error(
            root=root,
            message_prefix='changed test package metadata load failed',
        )
    )


def _resolve_package_test_record(root: Path, package_token: str) -> Optional[PackageRecord]:
    """Resolve one package token to the tracked package record."""
    normalized = str(package_token or '').strip().lower()
    if not normalized:
        return None
    for package in _package_test_records(root):
        if normalized in {package.name.lower(), package.directory_name.lower()}:
            return package
    return None


def _package_test_roots(root: Path, package_name: str) -> List[Path]:
    """Return unit/property test roots for one tracked package."""
    package = _resolve_package_test_record(root, package_name)
    if package is None:
        return []
    candidates = [
        root / 'tests' / 'unit' / package.module_name,
        root / 'tests' / 'property' / package.module_name,
    ]
    return [path for path in candidates if path.exists()]


def _package_test_stems(root: Path, path: str) -> Tuple[str, List[str]]:
    """Return candidate package test stems from a repo-relative package path."""
    parts = path.split('/')
    if len(parts) < 5 or parts[0] != PACKAGES_DIRNAME:
        return '', []
    package = _resolve_package_test_record(root, parts[1])
    if package is None:
        return parts[1], []
    try:
        src_index = parts.index('src')
    except ValueError:
        return package.name, []
    if src_index + 1 >= len(parts) or parts[src_index + 1] != package.module_name:
        return package.name, []
    module_parts = parts[src_index + 2 :]
    if not module_parts or not module_parts[-1].endswith('.py'):
        return package.name, []
    module_parts = [*module_parts[:-1], Path(module_parts[-1]).stem]
    candidates = [module_parts[-1], '_'.join(module_parts)]
    if len(module_parts) >= 2:
        candidates.append('_'.join(module_parts[-2:]))
    seen: Set[str] = set()
    normalized: List[str] = []
    for candidate in candidates:
        token = str(candidate).strip()
        if not token or token in seen:
            continue
        seen.add(token)
        normalized.append(token)
    return package.name, normalized


def _collect_package_test_files(root: Path, path: str) -> List[Path]:
    """Collect precise mirrored tests for package source changes."""
    package_name, stems = _package_test_stems(root, path)
    if not package_name or not stems:
        return []
    selected: List[Path] = []
    for test_root in _package_test_roots(root, package_name):
        for stem in stems:
            candidate = test_root / f'test_{stem}.py'
            if candidate.exists():
                selected.append(candidate)
    return _unique_existing_paths(selected)


def _map_package_tests(root: Path, package_name: str) -> List[Path]:
    """Map package tests."""
    return _package_test_roots(root, package_name)


def _collect_precise_targets(root: Path, path: str) -> List[Path]:
    """Collect precise direct targets for one changed path."""
    selected: List[Path] = []
    selected.extend(_collect_test_path_targets(root, path))
    selected.extend(_collect_script_tests(root, path))
    selected.extend(_collect_hook_tests(root, path))
    selected.extend(_collect_package_test_files(root, path))
    return _unique_existing_paths(selected)


def _collect_fallback_targets(root: Path, path: str) -> List[Path]:
    """Collect conservative fallback targets for one changed path."""
    if path.startswith(f'{EXAMPLES_DIRNAME}/'):
        integration_path = root / TESTS_DIRNAME / 'integration'
        return [integration_path] if integration_path.exists() else []
    if path.startswith(f'{PACKAGES_DIRNAME}/'):
        parts = path.split('/')
        if len(parts) > 1:
            return _map_package_tests(root, parts[1])
    return []


def _collect_tests(
    root: Path,
    files: Sequence[str],
    include_integration: bool,
    include_e2e: bool,
    impact_map: List[dict],
) -> Set[Path]:
    """Return collect tests."""
    selected: Set[Path] = set()
    for raw_path in files:
        path = _normalize_path(raw_path)
        precise_targets = _collect_precise_targets(root, path)
        mapped_targets = _collect_from_impact_map(root, path, impact_map, fallback=False)
        if precise_targets or mapped_targets:
            selected.update(precise_targets)
            selected.update(mapped_targets)
            continue
        fallback_targets = _collect_from_impact_map(root, path, impact_map, fallback=True)
        if fallback_targets:
            selected.update(fallback_targets)
            continue
        selected.update(_collect_fallback_targets(root, path))
    if include_integration:
        selected.add(root / TESTS_DIRNAME / 'integration')
    if include_e2e:
        selected.add(root / TESTS_DIRNAME / 'e2e')
    return {path for path in selected if path.exists()}


def _fallback_paths(root: Path, fallback: str) -> List[Path]:
    """Return fallback paths."""
    if fallback == 'none':
        return []
    if fallback == 'tests':
        return [root / TESTS_DIRNAME]
    return [root / TESTS_DIRNAME / 'unit']


def _requires_property_tests(paths: Sequence[Path]) -> bool:
    """Return requires property tests."""
    for path in paths:
        parts = {part.lower() for part in path.parts}
        if 'property' in parts:
            return True
    return False


def _build_test_env(*, root: Path, selected: Sequence[Path]) -> Dict[str, str]:
    """Build test subprocess env without leaking changed-file selection state.

    Args:
        root (Path): Repository root used to resolve PYTHONPATH additions.
        selected (Sequence[Path]): Selected test targets.

    Returns:
        Dict[str, str]: Environment for the delegated run_tests invocation.
    """
    env = apply_pythonpath(root=root)
    for key in list(env):
        if key in _TEST_ENV_STRIP_NAMES or key.startswith(_TEST_ENV_STRIP_PREFIXES):
            env.pop(key, None)
    if _requires_property_tests(selected):
        env['DI_EFFECT_PROPERTY_TESTS'] = '1'
    return env


def _split_args(args: List[str]) -> Tuple[List[str], List[str]]:
    """Return split args."""
    if '--' not in args:
        return args, []
    idx = args.index('--')
    return args[:idx], args[idx + 1 :]


def _validate_fallback(value: str) -> None:
    """Validate fallback."""
    if value not in {'unit', 'tests', 'none'}:
        raise ValueError('fallback must be one of: unit, tests, none')


def _run(args, remainder: List[str]) -> int:
    """Run."""
    root = repo_root()
    run_tests = root / 'scripts' / 'run' / 'run_tests.py'
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='changed-tests.log',
        metadata={'tool': 'run_changed_tests'},
    )

    manifest_path = str(getattr(args, 'changed_files_manifest', '') or '').strip()
    use_working_tree_scope = bool(getattr(args, 'working_tree_scope', False))
    base = ''
    head = ''
    if manifest_path:
        files = _load_changed_files_manifest(root, manifest_path)
        base = 'MANIFEST'
        head = 'MANIFEST'
    elif use_working_tree_scope:
        files = git_changed_files(root, base=None, head=None, include_untracked=True) or []
        base = 'WORKTREE'
        head = 'WORKTREE'
    else:
        base = _resolve_base(root, args.base)
        head = str(getattr(args, 'head', _DEFAULTS.head))
        if args.base is None and evidence.evidence_dir:
            record_assumption(
                evidence.evidence_dir,
                context='base ref not provided',
                decision=f'use auto base ref {base}',
                alternatives=['explicit --base'],
                reason='ensure diff-based selection without manual input',
            )
        files = git_diff_files(root, base, head, merge_base=True) or []
    impact_map = _load_impact_map()
    selected = sorted(
        _collect_tests(
            root,
            files,
            args.include_integration,
            args.include_e2e,
            impact_map,
        )
    )

    pytest_args: List[str] = []
    pytest_args.extend(str(path) for path in selected)
    if args.pytest_args:
        pytest_args.extend(args.pytest_args)
    pytest_args.extend(remainder)

    if not pytest_args:
        pytest_args.extend(str(path) for path in _fallback_paths(root, args.fallback))

    if not pytest_args and args.fallback == 'none' and not args.print_only:
        evidence.emit('No impacted tests selected; skipping test run.')
        evidence.record_latest(
            'changed_tests',
            extra={'status': 'success', 'exit_code': 0, 'base': base, 'head': head},
        )
        evidence.close(status='success', exit_code=0)
        return 0

    if args.print_only:
        evidence.emit('Selected tests:')
        for path in pytest_args:
            evidence.emit(f'- {path}')
        evidence.record_latest(
            'changed_tests',
            extra={'status': 'success', 'exit_code': 0, 'base': base, 'head': head},
        )
        evidence.close(status='success', exit_code=0)
        return 0

    run_args: List[str] = [sys.executable, str(run_tests)]
    append_run_tests_args(run_args, args, pytest_args=pytest_args)
    run_args.extend(['--basetemp', _RUN_TESTS_BASETEMP])
    if evidence.evidence_dir:
        run_args.extend(['--evidence-dir', str(evidence.evidence_dir / 'tests')])

    env = _build_test_env(root=root, selected=selected)
    execute = make_evidence_execute(evidence)
    exit_code = run_labeled_command(
        'Running changed tests',
        run_args,
        cwd=root,
        env=env,
        emit=evidence.emit,
        execute=execute,
        emit_failure=False,
    )
    status = 'success' if exit_code == 0 else 'failed'
    evidence.record_latest(
        'changed_tests',
        extra={'status': status, 'exit_code': exit_code, 'base': base, 'head': head},
    )
    evidence.close(status=status, exit_code=exit_code)
    return exit_code


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

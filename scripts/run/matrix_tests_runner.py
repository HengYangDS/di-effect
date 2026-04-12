"""Execution and reporting helpers for matrix test runner."""

# ============================================================================
# Imports
# ============================================================================

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Callable
from typing import Dict
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import TextIO
from typing import Tuple

from di_effect_stdlib.config.loaders.files import load_optional_json_mapping
from di_effect_stdlib.config.loaders.files import write_json_mapping
from di_effect_stdlib.io.text import open_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.process.commands import TimedCommandResult
from di_effect_tooling.process.commands import run_timed_command
from di_effect_tooling.repo.env import INTEGRATION_ENV_LOCAL_REL
from di_effect_tooling.repo.env import load_runtime_env
from di_effect_tooling.repo.env import resolve_env_file_layers
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.tests.run_args import append_run_tests_args
from scripts.run import matrix_tests_env as env_helpers

# ============================================================================
# Helpers
# ============================================================================


def _run_with_tee(
    command: List[str],
    env: dict,
    cwd: Path,
    log_path: Path,
    evidence: Optional[EvidenceSession] = None,
) -> int:
    """Run a command while teeing output to a log file."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open_text(log_path, mode='w', encoding='utf-8', newline='\n') as handle:
        try:
            process = subprocess.Popen(
                command,
                cwd=str(cwd),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
            )
        except OSError as exc:
            message = f'Failed to start {command[0]}: {exc}\n'
            _write_logs(message, log_handle=handle, evidence=evidence)
            return 1
        assert process.stdout is not None
        for line in process.stdout:
            _write_logs(line, log_handle=handle, evidence=evidence)
    return process.wait()


def _write_logs(
    message: str,
    *,
    log_handle: Optional[TextIO] = None,
    evidence: Optional[EvidenceSession] = None,
) -> None:
    """Mirror a message to stdout, log file, and evidence log."""
    sys.stdout.write(message)
    if log_handle is not None:
        log_handle.write(message)
    if evidence and evidence.log_handle:
        evidence.log_handle.write(message)
        evidence.log_handle.flush()


def _append_log_message(
    log_path: Path,
    message: str,
    *,
    mode: str = 'a',
    evidence: Optional[EvidenceSession] = None,
) -> None:
    """Write a message to a log path and mirror it to output channels."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open_text(log_path, mode=mode, encoding='utf-8', newline='\n') as handle:
        _write_logs(message, log_handle=handle, evidence=evidence)


def _run_timed_probe(
    command: List[str],
    *,
    env: Dict[str, str],
    cwd: Path,
    log_path: Path,
    error_prefix: str,
    evidence: Optional[EvidenceSession] = None,
    command_runner: Optional[Callable[..., TimedCommandResult]] = None,
) -> Optional[TimedCommandResult]:
    """Run a timed probe command and log startup failures consistently."""
    runner = command_runner or run_timed_command
    try:
        return runner(command, env=env, cwd=cwd)
    except OSError as exc:
        _append_log_message(log_path, f'{error_prefix}: {exc}\n', evidence=evidence)
        return None


def _check_ssl_module(
    python_exe: str,
    env: dict,
    cwd: Path,
    log_path: Path,
    evidence: Optional[EvidenceSession] = None,
) -> bool:
    """Check whether the target interpreter can import ``ssl``."""
    command = [python_exe, '-c', 'import ssl, sys; sys.stdout.write(ssl.OPENSSL_VERSION)']
    result = _run_timed_probe(
        command,
        env=env,
        cwd=cwd,
        log_path=log_path,
        error_prefix=f'Failed to check ssl for {python_exe}',
        evidence=evidence,
    )
    if result is None:
        return False
    output = result.stdout or ''
    if result.returncode == 0:
        return True
    message = (
        'Python ssl module is unavailable; pip cannot fetch dependencies.\n'
        f'Interpreter: {python_exe}\n'
        f'Output: {output}\n'
    )
    _append_log_message(log_path, message, evidence=evidence)
    return False


def _get_python_version(
    python_exe: str,
    env: dict,
    cwd: Path,
    log_path: Path,
    evidence: Optional[EvidenceSession] = None,
) -> Optional[Tuple[int, int]]:
    """Return the (major, minor) version for a Python executable."""
    command = [
        python_exe,
        '-c',
        'import sys; sys.stdout.write(f"{sys.version_info[0]}.{sys.version_info[1]}")',
    ]
    result = _run_timed_probe(
        command,
        env=env,
        cwd=cwd,
        log_path=log_path,
        error_prefix=f'Failed to detect python version for {python_exe}',
        evidence=evidence,
    )
    if result is None:
        return None
    output = (result.stdout or '').strip()
    if result.returncode != 0:
        message = (
            f'Failed to detect python version for {python_exe} (exit {result.returncode}).\n'
            f'Output: {output}\n'
        )
        _append_log_message(log_path, message, evidence=evidence)
        return None
    if output:
        parsed = env_helpers._parse_version_tuple(output.splitlines()[-1].strip())
        if parsed:
            return parsed
    message = f'Unable to parse python version for {python_exe}: {output}\n'
    _append_log_message(log_path, message, evidence=evidence)
    return None


def _maybe_upgrade_pip(
    python_exe: str,
    env: dict,
    cwd: Path,
    log_path: Path,
    evidence: Optional[EvidenceSession] = None,
) -> int:
    """Upgrade pip to a compatible version when needed."""
    version = _get_python_version(python_exe, env, cwd, log_path, evidence)
    if version is None:
        return 0
    pip_spec = 'pip<24' if version <= (3, 7) else 'pip'
    command = [
        python_exe,
        '-m',
        'pip',
        'install',
        '--disable-pip-version-check',
        '--upgrade',
        pip_spec,
    ]
    return _run_with_tee(command, env, cwd, log_path, evidence)


def _bootstrap_requirements(
    python_exe: str,
    env: dict,
    cwd: Path,
    log_path: Path,
    requirements: Path,
    evidence: Optional[EvidenceSession] = None,
) -> int:
    """Install bootstrap requirements for a Python executable."""
    if not requirements.exists():
        message = f'Requirements file not found: {requirements}\n'
        _append_log_message(log_path, message, mode='w', evidence=evidence)
        return 1
    if not _check_ssl_module(python_exe, env, cwd, log_path, evidence):
        return 1
    upgrade_exit = _maybe_upgrade_pip(python_exe, env, cwd, log_path, evidence)
    if upgrade_exit != 0:
        return upgrade_exit
    command = [
        python_exe,
        '-m',
        'pip',
        'install',
        '--disable-pip-version-check',
        '-r',
        str(requirements),
    ]
    return _run_with_tee(command, env, cwd, log_path, evidence)


def _format_timestamp(ts: float) -> str:
    """Format timestamp."""
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(ts))


def _load_summary(path: Path) -> Optional[Dict[str, object]]:
    """Load summary."""
    try:
        return load_optional_json_mapping(path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return None


def _render_matrix_markdown(payload: Dict[str, object]) -> str:
    """Render matrix markdown."""
    lines = ['# Matrix Summary', '']
    lines.append(f'- Generated: {payload.get("generated_at")}')
    lines.append(f'- Reports root: {payload.get("reports_root")}')
    lines.append(f'- Total environments: {payload.get("total_envs")}')
    lines.append('')
    lines.append(
        '| env | status | exit | python | duration_s | selected | failed | error | log | report | allure |'
    )
    lines.append('| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | --- | --- | --- |')
    for entry in payload.get('results', []):
        summary = entry.get('summary') or {}
        outcomes = summary.get('outcomes') or {}
        artifacts = summary.get('artifacts') or {}
        duration = summary.get('duration_s')
        selected = summary.get('selected')
        failed = outcomes.get('failed')
        error = outcomes.get('error')
        python_exe = entry.get('python') or '-'
        log_path = entry.get('log') or '-'
        report_md = entry.get('report_md') or '-'
        allure_report = artifacts.get('allure_report_dir') or '-'
        lines.append(
            f'| `{entry.get("env")}` | {entry.get("status")} | {entry.get("exit_code")} | '
            f'`{python_exe}` | {duration if duration is not None else "-"} | '
            f'{selected if selected is not None else "-"} | {failed if failed is not None else "-"} | '
            f'{error if error is not None else "-"} | `{log_path}` | `{report_md}` | `{allure_report}` |'
        )
    lines.append('')
    return '\n'.join(lines)


def _write_matrix_summary(reports_root: Path, results: List[Dict[str, object]]) -> None:
    """Write matrix summary."""
    status_counts: Dict[str, int] = {}
    for entry in results:
        status = entry.get('status') or 'unknown'
        status_counts[status] = status_counts.get(status, 0) + 1
    payload = {
        'schema_version': 1,
        'generated_at': _format_timestamp(time.time()),
        'reports_root': str(reports_root),
        'total_envs': len(results),
        'status_counts': status_counts,
        'results': results,
    }
    json_path = reports_root / 'matrix-summary.json'
    md_path = reports_root / 'matrix-summary.md'
    write_json_mapping(json_path, payload, ensure_parent=True)
    write_text(md_path, _render_matrix_markdown(payload), encoding='utf-8', newline='\n')


def _copy_matrix_summary(reports_root: Path, evidence_dir: Optional[Path]) -> None:
    """Return copy matrix summary."""
    if not evidence_dir:
        return
    for name in ('matrix-summary.json', 'matrix-summary.md'):
        source = reports_root / name
        if not source.exists():
            continue
        destination = evidence_dir / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)


class _RunContext(NamedTuple):
    """Run context."""

    python_exe: str
    run_tests: Path
    report_dir: Path
    reports_root: Path
    pytest_args: List[str]
    first: bool
    evidence_dir: Optional[Path]
    env_name: str


def _prepare_reports_root(root: Path, args: SimpleNamespace, evidence: EvidenceSession) -> Path:
    """Prepare reports root."""
    reports_root = normalize_path(Path(args.reports_dir), root)
    reports_root.mkdir(parents=True, exist_ok=True)
    evidence.emit(f'reports_dir={reports_root}')
    if evidence.evidence_dir:
        evidence.emit(f'evidence_dir={evidence.evidence_dir}')
    return reports_root


def _finalize_matrix(evidence: EvidenceSession, reports_root: Path, code: int) -> int:
    """Return finalize matrix."""
    status = 'success' if code == 0 else 'failed'
    evidence.record_latest(
        'matrix_tests',
        extra={
            'status': status,
            'exit_code': code,
            'reports_dir': str(reports_root),
            'summary_json': str(reports_root / 'matrix-summary.json'),
            'summary_md': str(reports_root / 'matrix-summary.md'),
        },
    )
    evidence.close(status=status, exit_code=code)
    return code


def _prepare_pytest_args(args: SimpleNamespace, remainder: List[str]) -> List[str]:
    """Prepare pytest args."""
    pytest_args = list(args.pytest_args or [])
    if remainder:
        pytest_args.extend(remainder)
    return pytest_args


def _prepare_base_env(args: SimpleNamespace, root: Path, evidence: EvidenceSession) -> dict:
    """Prepare base env."""
    base_env, env_file = load_runtime_env(
        root=root,
        base_env=os.environ,
        env_file=args.env_file,
        no_env_file=bool(args.no_env_file),
        default_env_file=INTEGRATION_ENV_LOCAL_REL,
        require_existing_env_file=True,
        resolver=resolve_env_file_layers,
    )
    base_env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    if args.no_env_file:
        return base_env
    if env_file:
        if args.verbose_output:
            evidence.emit(f'E2E env loaded from {env_file}')
        return base_env
    record_assumption(
        evidence.evidence_dir,
        context='env file not found',
        decision='use environment variables only',
        alternatives=['explicit --env-file', '--no-env-file'],
        reason='continue matrix run without blocking on env file discovery',
        revisit=True,
    )
    return base_env


def _missing_python_entry(name: str, python_exe: Optional[str]) -> Dict[str, object]:
    """Build missing python entry."""
    return {
        'env': name,
        'python': python_exe,
        'status': 'missing',
        'exit_code': 1,
        'log': None,
        'report_dir': None,
        'report_md': None,
        'summary': None,
    }


def _apply_env_defaults(
    name: str,
    python_exe: str,
    base_env: dict,
    root: Path,
) -> dict:
    """Apply env defaults."""
    env = env_helpers._build_env_for_python(python_exe, base_env)
    if env.get('DI_EFFECT_IT_DUCKDB_PATH'):
        env['DI_EFFECT_IT_DUCKDB_PATH'] = ':memory:'
    if name == 'py37':
        env['PYTEST_XDIST_AUTO_NUM_WORKERS'] = '2'
    env.setdefault('DI_EFFECT_PROPERTY_TESTS', '1')
    return apply_pythonpath(env, root)


def _maybe_bootstrap_env(
    *,
    name: str,
    python_exe: str,
    env: dict,
    root: Path,
    reports_root: Path,
    requirements_path: Path,
    evidence: EvidenceSession,
    bootstrap: bool,
) -> Optional[Dict[str, object]]:
    """Return maybe bootstrap env."""
    if not bootstrap:
        return None
    bootstrap_log = reports_root / (name + '-bootstrap.log')
    evidence.emit(f'--- [{name}] bootstrap: {requirements_path} ---')
    bootstrap_exit = _bootstrap_requirements(
        python_exe,
        env,
        root,
        bootstrap_log,
        requirements_path,
        evidence,
    )
    if bootstrap_exit == 0:
        return None
    return {
        'env': name,
        'python': python_exe,
        'status': 'bootstrap_failed',
        'exit_code': bootstrap_exit,
        'log': str(bootstrap_log),
        'report_dir': None,
        'report_md': None,
        'summary': None,
    }


def _build_run_args(ctx: _RunContext, args: SimpleNamespace) -> List[str]:
    """Build run args."""
    run_args = [ctx.python_exe, str(ctx.run_tests)]
    overrides = {
        'no_env_file': True,
        'skip_registry_sync': args.skip_registry_sync or not ctx.first,
        'report_dir': str(ctx.report_dir),
        'report_name': 'summary',
    }
    if args.allure:
        overrides['allure_results_dir'] = str(ctx.reports_root / ('allure-results-' + ctx.env_name))
        overrides['allure_report_dir'] = str(ctx.reports_root / ('allure-report-' + ctx.env_name))
        overrides['allure_single_file'] = args.allure_single_file
    append_run_tests_args(run_args, args, overrides=overrides, pytest_args=ctx.pytest_args)
    if ctx.evidence_dir:
        env_evidence_dir = ctx.evidence_dir / 'matrix' / ctx.env_name
        run_args.extend(['--evidence-dir', str(env_evidence_dir)])
    return run_args


def _load_run_summary(report_dir: Path) -> Optional[Dict[str, object]]:
    """Load run summary."""
    summary_path = report_dir / 'summary.json'
    summary_payload = _load_summary(summary_path)
    if not summary_payload:
        return None
    return {
        'status': summary_payload.get('status'),
        'duration_s': summary_payload.get('run', {}).get('duration_s'),
        'selected': summary_payload.get('collection', {}).get('selected'),
        'outcomes': summary_payload.get('outcomes', {}),
        'artifacts': summary_payload.get('artifacts', {}),
    }


def _record_env_result(
    *,
    name: str,
    python_exe: str,
    exit_code: int,
    log_path: Path,
    report_dir: Path,
) -> Dict[str, object]:
    """Return record env result."""
    status = 'passed' if exit_code == 0 else 'failed'
    return {
        'env': name,
        'python': python_exe,
        'status': status,
        'exit_code': exit_code,
        'log': str(log_path),
        'report_dir': str(report_dir),
        'report_md': str(report_dir / 'summary.md'),
        'summary': _load_run_summary(report_dir),
    }


def _emit_matrix_summary(evidence: EvidenceSession, results: List[Dict[str, object]]) -> None:
    """Emit matrix summary."""
    evidence.emit('')
    evidence.emit('Matrix summary:')
    for entry in results:
        evidence.emit(
            f'{entry.get("env"):<6} {entry.get("status"):<7} '
            f'exit={entry.get("exit_code")} log={entry.get("log")}'
        )


def _run_matrix(args: SimpleNamespace, remainder: List[str]) -> int:
    """Run test matrix across configured Python versions."""
    root = repo_root()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='matrix-tests.log',
        metadata={'tool': 'run_matrix_tests'},
    )
    supported_min, supported_max = env_helpers._resolve_supported_range(root)
    run_tests = root / 'scripts' / 'run' / 'run_tests.py'
    reports_root = _prepare_reports_root(root, args, evidence)
    pytest_args = _prepare_pytest_args(args, remainder)
    base_env = _prepare_base_env(args, root, evidence)
    envlist = env_helpers._resolve_envlist(root, args, evidence)
    explicit_map = env_helpers._explicit_python_map(args)
    matrix = env_helpers._build_matrix(
        envlist,
        root,
        supported_min,
        supported_max,
        explicit_map,
        evidence,
    )

    results: List[Dict[str, object]] = []
    first = True
    requirements_path = normalize_path(Path(args._bootstrap_requirements), root)

    for name, _version, python_exe in matrix:
        if not python_exe or not Path(python_exe).exists():
            message = f'Missing python executable for {name}: {python_exe or "<unset>"}'
            evidence.emit(message)
            results.append(_missing_python_entry(name, python_exe))
            if not args.continue_on_missing:
                return _finalize_matrix(evidence, reports_root, 1)
            first = False
            continue

        env = _apply_env_defaults(name, python_exe, base_env, root)
        log_path = reports_root / (name + '.log')
        report_dir = reports_root / name

        bootstrap_entry = _maybe_bootstrap_env(
            name=name,
            python_exe=python_exe,
            env=env,
            root=root,
            reports_root=reports_root,
            requirements_path=requirements_path,
            evidence=evidence,
            bootstrap=args.bootstrap,
        )
        if bootstrap_entry:
            results.append(bootstrap_entry)
            if args.stop_on_failure:
                _write_matrix_summary(reports_root, results)
                _copy_matrix_summary(reports_root, evidence.evidence_dir)
                return _finalize_matrix(evidence, reports_root, bootstrap_entry['exit_code'])
            first = False
            continue

        evidence.emit(f'=== [{name}] python: {python_exe} ===')
        run_ctx = _RunContext(
            python_exe=python_exe,
            run_tests=run_tests,
            report_dir=report_dir,
            reports_root=reports_root,
            pytest_args=pytest_args,
            first=first,
            evidence_dir=evidence.evidence_dir,
            env_name=name,
        )
        run_args = _build_run_args(run_ctx, args)
        exit_code = _run_with_tee(run_args, env, root, log_path, evidence)
        results.append(
            _record_env_result(
                name=name,
                python_exe=python_exe,
                exit_code=exit_code,
                log_path=log_path,
                report_dir=report_dir,
            )
        )

        if exit_code != 0 and args.stop_on_failure:
            _write_matrix_summary(reports_root, results)
            _copy_matrix_summary(reports_root, evidence.evidence_dir)
            return _finalize_matrix(evidence, reports_root, exit_code)

        first = False

    _emit_matrix_summary(evidence, results)

    _write_matrix_summary(reports_root, results)
    _copy_matrix_summary(reports_root, evidence.evidence_dir)

    if any(entry.get('status') != 'passed' for entry in results):
        return _finalize_matrix(evidence, reports_root, 1)
    return _finalize_matrix(evidence, reports_root, 0)

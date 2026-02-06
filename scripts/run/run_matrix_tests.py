"""Run test matrix across multiple Python versions."""

import argparse
import configparser
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._script_utils import apply_pythonpath  # noqa: E402
from scripts._shared._script_utils import as_list  # noqa: E402
from scripts._shared._script_utils import load_env_file  # noqa: E402
from scripts._shared._script_utils import normalize_path  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._script_utils import resolve_env_file  # noqa: E402

_DEFAULT_ENVLIST = [
    'py36',
    'py37',
    'py38',
    'py39',
    'py310',
    'py311',
    'py312',
    'py313',
]
_PYTHON_SHORT_LEN = 2
_CONDA_ROOTS: Optional[List[Path]] = None


def _normalize_root(value: Optional[Path]) -> Optional[Path]:
    if value is None:
        return None
    try:
        resolved = value.expanduser().resolve()
    except OSError:
        return None
    return resolved if resolved.exists() else None


def _conda_root_from_exe(path: Path) -> Optional[Path]:
    name = path.name.lower()
    if not name.startswith('conda') and not name.startswith('mamba'):
        return None
    root = path.parent
    if root.name.lower() in ('scripts', 'condabin', 'bin'):
        root = root.parent
    return _normalize_root(root)


def _conda_roots_from_env() -> List[Path]:
    roots: List[Path] = []
    for key in ('CONDA_EXE', 'MAMBA_EXE', 'MICROMAMBA_EXE'):
        value = os.environ.get(key)
        if not value:
            continue
        root = _conda_root_from_exe(Path(value))
        if root is not None:
            roots.append(root)

    prefix = os.environ.get('CONDA_PREFIX')
    if prefix:
        prefix_path = _normalize_root(Path(prefix))
        if prefix_path is not None:
            if prefix_path.parent.name.lower() == 'envs':
                roots.append(prefix_path.parent.parent)
            else:
                roots.append(prefix_path)

    mamba_root = os.environ.get('MAMBA_ROOT_PREFIX')
    if mamba_root:
        root = _normalize_root(Path(mamba_root))
        if root is not None:
            roots.append(root)
    return roots


def _conda_roots_from_cmd() -> List[Path]:
    roots: List[Path] = []
    for exe in ('conda', 'mamba', 'micromamba'):
        if not shutil.which(exe):
            continue
        try:
            output = subprocess.check_output(
                [exe, 'info', '--base'],
                text=True,
                stderr=subprocess.DEVNULL,
            ).strip()
        except (OSError, subprocess.SubprocessError):
            continue
        root = _normalize_root(Path(output))
        if root is not None:
            roots.append(root)
    return roots


def _get_conda_roots() -> List[Path]:
    global _CONDA_ROOTS
    if _CONDA_ROOTS is not None:
        return list(_CONDA_ROOTS)
    roots: List[Path] = []
    for root in _conda_roots_from_env():
        if root not in roots:
            roots.append(root)
    for root in _conda_roots_from_cmd():
        if root not in roots:
            roots.append(root)
    _CONDA_ROOTS = roots
    return list(_CONDA_ROOTS)


def parse_args() -> Tuple[argparse.Namespace, List[str]]:
    parser = argparse.ArgumentParser(description='Run di-effect tests across a Python matrix.')
    parser.add_argument('--python36', default=None)
    parser.add_argument('--python37', default=None)
    parser.add_argument('--python38', default=None)
    parser.add_argument('--python39', default=None)
    parser.add_argument('--python310', default=None)
    parser.add_argument('--python311', default=None)
    parser.add_argument('--python312', default=None)
    parser.add_argument('--python313', default=None)
    parser.add_argument('--pytest-args', nargs='*', default=None)
    parser.add_argument('--verbose-output', action='store_true')
    parser.add_argument('--skip-registry-sync', action='store_true')
    parser.add_argument('--allure', action='store_true')
    parser.add_argument('--reports-dir', default='var/reports/tests/matrix')
    parser.add_argument('--allure-single-file', action='store_true')
    parser.add_argument('--sync-ssot', action='store_true')
    parser.add_argument('--stop-on-failure', action='store_true')
    parser.add_argument('--continue-on-missing', action='store_true')
    parser.add_argument('--no-coverage', action='store_true')
    parser.add_argument('--workers', type=int, default=None)
    parser.add_argument('--maxfail', type=int, default=None)
    parser.add_argument('--durations', type=int, default=None)
    parser.add_argument('--fast', action='store_true')
    parser.add_argument('--cov-fail-under', type=float, default=None)
    parser.add_argument('--no-cov-fail', action='store_true')
    parser.add_argument('--env-file', default=None)
    parser.add_argument('--no-env-file', action='store_true')
    parser.add_argument('--bootstrap', dest='bootstrap', action='store_true', default=True)
    parser.add_argument('--no-bootstrap', dest='bootstrap', action='store_false')
    parser.add_argument('--bootstrap-requirements', default='requirements-dev.txt')
    args, remainder = parser.parse_known_args()
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    return args, remainder


def _parse_envlist(value: str) -> List[str]:
    tokens = re.split(r'[,\s]+', value.strip())
    return [token for token in tokens if token]


def _load_tox_envlist(root: Path) -> List[str]:
    tox_path = root / 'tox.ini'
    if not tox_path.exists():
        return list(_DEFAULT_ENVLIST)
    parser = configparser.ConfigParser()
    parser.read(str(tox_path), encoding='utf-8')
    envlist = parser.get('tox', 'envlist', fallback='').strip()
    if not envlist:
        return list(_DEFAULT_ENVLIST)
    parsed = _parse_envlist(envlist)
    return parsed or list(_DEFAULT_ENVLIST)


def _env_to_version(env_name: str) -> Optional[str]:
    if not env_name.startswith('py'):
        return None
    digits = env_name[2:]
    if not digits.isdigit():
        return None
    if len(digits) == _PYTHON_SHORT_LEN:
        major = digits[0]
        minor = digits[1]
    else:
        major = digits[0]
        minor = digits[1:]
    return f'{major}.{minor}'


def resolve_python(explicit: Optional[str], candidates: Iterable[str]) -> Optional[str]:
    if explicit:
        return explicit
    for candidate in candidates:
        if os.path.isabs(candidate) or os.path.sep in candidate:
            if os.path.exists(candidate):
                return candidate
        else:
            found = shutil.which(candidate)
            if found:
                return found
    return None


def build_candidates(version: str, root: Path) -> List[str]:
    short = version.replace('.', '')
    candidates = []
    conda_env_names = ('py' + short, 'test-py' + short)
    if os.name == 'nt':
        home = Path.home()
        conda_envs = [
            home / '.conda' / 'envs',
            Path('C:/ProgramData/Miniconda3/envs'),
            Path('D:/ProgramData/Miniconda3/envs'),
            Path('D:/Miniconda3/envs'),
            Path('D:/Anaconda3/envs'),
        ]
        for base in _get_conda_roots():
            conda_envs.append(base / 'envs')
        for base in conda_envs:
            for env_name in conda_env_names:
                candidates.append(str(base / env_name / 'python.exe'))
        candidates.append(str(root / ('.python' + short) / 'python.exe'))
    else:
        conda_envs = [
            Path.home() / 'miniconda3' / 'envs',
            Path.home() / 'anaconda3' / 'envs',
        ]
        for base in _get_conda_roots():
            conda_envs.append(base / 'envs')
        for base in conda_envs:
            for env_name in conda_env_names:
                candidates.append(str(base / env_name / 'bin' / 'python'))
        candidates.append(str(root / ('.python' + short) / 'bin' / 'python'))
    candidates.extend(['python' + version, 'python' + short])
    return candidates


def build_env_for_python(python_exe: str, base_env: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    env = dict(base_env or os.environ)
    python_dir = Path(python_exe).resolve().parent
    path_entries = [str(python_dir)]
    candidate_paths = [
        python_dir / 'Scripts',
        python_dir / 'Library' / 'bin',
        python_dir / 'Library' / 'mingw-w64' / 'bin',
        python_dir / 'Library' / 'usr' / 'bin',
        python_dir / 'DLLs',
    ]
    for candidate in candidate_paths:
        if candidate.exists():
            path_entries.append(str(candidate))
    existing_path = env.get('PATH', '')
    env['PATH'] = os.pathsep.join([*path_entries, existing_path])

    if (python_dir / 'conda-meta').exists():
        env['CONDA_PREFIX'] = str(python_dir)
        env['CONDA_DEFAULT_ENV'] = python_dir.name
    else:
        env.pop('CONDA_PREFIX', None)
        env.pop('CONDA_DEFAULT_ENV', None)

    env.pop('PYTHONHOME', None)
    env['PYTHONNOUSERSITE'] = '1'
    return env


def run_with_tee(command: List[str], env: dict, cwd: Path, log_path: Path) -> int:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open('w', encoding='utf-8') as handle:
        try:
            process = subprocess.Popen(
                command,
                cwd=str(cwd),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
        except OSError as exc:
            message = f'Failed to start {command[0]}: {exc}\n'
            sys.stdout.write(message)
            handle.write(message)
            return 1
        assert process.stdout is not None
        for line in process.stdout:
            sys.stdout.write(line)
            handle.write(line)
    return process.wait()


def bootstrap_requirements(
    python_exe: str,
    env: dict,
    cwd: Path,
    log_path: Path,
    requirements: Path,
) -> int:
    if not requirements.exists():
        message = f'Requirements file not found: {requirements}\n'
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open('w', encoding='utf-8') as handle:
            sys.stdout.write(message)
            handle.write(message)
        return 1
    command = [
        python_exe,
        '-m',
        'pip',
        'install',
        '--disable-pip-version-check',
        '-r',
        str(requirements),
    ]
    return run_with_tee(command, env, cwd, log_path)


def _format_timestamp(ts: float) -> str:
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(ts))


def _load_summary(path: Path) -> Optional[Dict[str, object]]:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return None


def _render_matrix_markdown(payload: Dict[str, object]) -> str:
    lines = ['# Matrix Summary', '']
    lines.append(f"- Generated: {payload.get('generated_at')}")
    lines.append(f"- Reports root: {payload.get('reports_root')}")
    lines.append(f"- Total environments: {payload.get('total_envs')}")
    lines.append('')
    lines.append('| env | status | exit | python | duration_s | selected | failed | error | log | report |')
    lines.append('| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | --- | --- |')
    for entry in payload.get('results', []):
        summary = entry.get('summary') or {}
        outcomes = summary.get('outcomes') or {}
        duration = summary.get('duration_s')
        selected = summary.get('selected')
        failed = outcomes.get('failed')
        error = outcomes.get('error')
        python_exe = entry.get('python') or '-'
        log_path = entry.get('log') or '-'
        report_md = entry.get('report_md') or '-'
        lines.append(
            f"| `{entry.get('env')}` | {entry.get('status')} | {entry.get('exit_code')} | "
            f"`{python_exe}` | {duration if duration is not None else '-'} | "
            f"{selected if selected is not None else '-'} | {failed if failed is not None else '-'} | "
            f"{error if error is not None else '-'} | `{log_path}` | `{report_md}` |"
        )
    lines.append('')
    return '\n'.join(lines)


def _write_matrix_summary(reports_root: Path, results: List[Dict[str, object]]) -> None:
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
    json_path.write_text(json.dumps(payload, indent=2), encoding='utf-8')
    md_path.write_text(_render_matrix_markdown(payload), encoding='utf-8')


def main() -> int:
    args, remainder = parse_args()
    root = repo_root()
    run_tests = root / 'scripts' / 'run' / 'run_tests.py'
    reports_root = normalize_path(Path(args.reports_dir), root)
    reports_root.mkdir(parents=True, exist_ok=True)

    pytest_args = as_list(args.pytest_args)
    if remainder:
        pytest_args.extend(remainder)

    base_env = dict(os.environ)
    if not args.no_env_file:
        env_file = resolve_env_file(root, args.env_file)
        if env_file:
            base_env.update(load_env_file(env_file))
            if args.verbose_output:
                print(f'E2E env loaded from {env_file}')

    explicit_map = {
        'py36': args.python36,
        'py37': args.python37,
        'py38': args.python38,
        'py39': args.python39,
        'py310': args.python310,
        'py311': args.python311,
        'py312': args.python312,
        'py313': args.python313,
    }
    matrix = []
    for env_name in _load_tox_envlist(root):
        version = _env_to_version(env_name)
        if not version:
            continue
        explicit = explicit_map.get(env_name)
        python_exe = resolve_python(explicit, build_candidates(version, root))
        matrix.append((env_name, version, python_exe))

    results: List[Dict[str, object]] = []
    first = True

    for name, _version, python_exe in matrix:
        if not python_exe or not Path(python_exe).exists():
            message = f'Missing python executable for {name}: {python_exe or "<unset>"}'
            print(message)
            results.append(
                {
                    'env': name,
                    'python': python_exe,
                    'status': 'missing',
                    'exit_code': 1,
                    'log': None,
                    'report_dir': None,
                    'report_md': None,
                    'summary': None,
                }
            )
            if not args.continue_on_missing:
                return 1
            first = False
            continue

        env = build_env_for_python(python_exe, base_env)
        if env.get('DI_EFFECT_IT_DUCKDB_PATH'):
            env['DI_EFFECT_IT_DUCKDB_PATH'] = ':memory:'
        if name == 'py37':
            env['PYTEST_XDIST_AUTO_NUM_WORKERS'] = '2'
        env.setdefault('DI_EFFECT_PROPERTY_TESTS', '1')
        env.setdefault('DI_EFFECT_LEGACY_TESTS', '1')
        env = apply_pythonpath(env, root)
        log_path = reports_root / (name + '.log')
        report_dir = reports_root / name
        bootstrap_log = reports_root / (name + '-bootstrap.log')

        if args.bootstrap:
            requirements_path = normalize_path(Path(args.bootstrap_requirements), root)
            print(f'--- [{name}] bootstrap: {requirements_path} ---', flush=True)
            bootstrap_exit = bootstrap_requirements(
                python_exe,
                env,
                root,
                bootstrap_log,
                requirements_path,
            )
            if bootstrap_exit != 0:
                results.append(
                    {
                        'env': name,
                        'python': python_exe,
                        'status': 'bootstrap_failed',
                        'exit_code': bootstrap_exit,
                        'log': str(bootstrap_log),
                        'report_dir': None,
                        'report_md': None,
                        'summary': None,
                    }
                )
                if args.stop_on_failure:
                    _write_matrix_summary(reports_root, results)
                    return bootstrap_exit
                first = False
                continue

        print(f'=== [{name}] python: {python_exe} ===', flush=True)
        run_args = [python_exe, str(run_tests)]
        run_args.append('--no-env-file')
        if args.verbose_output:
            run_args.append('--verbose-output')
        if args.skip_registry_sync or not first:
            run_args.append('--skip-registry-sync')
        if args.sync_ssot and first:
            run_args.append('--sync-ssot')
        if args.fast:
            run_args.append('--fast')
        if args.no_coverage:
            run_args.append('--no-coverage')
        if args.no_cov_fail:
            run_args.append('--no-cov-fail')
        if args.cov_fail_under is not None:
            run_args.extend(['--cov-fail-under', str(args.cov_fail_under)])
        if args.workers is not None:
            run_args.extend(['--workers', str(args.workers)])
        if args.maxfail is not None:
            run_args.extend(['--maxfail', str(args.maxfail)])
        if args.durations is not None:
            run_args.extend(['--durations', str(args.durations)])
        if args.allure:
            run_args.append('--allure')
            run_args.extend(['--allure-results-dir', str(reports_root / ('allure-results-' + name))])
            run_args.extend(['--allure-report-dir', str(reports_root / ('allure-report-' + name))])
            if args.allure_single_file:
                run_args.append('--allure-single-file')
        run_args.extend(['--report-dir', str(report_dir), '--report-name', 'summary'])
        if pytest_args:
            run_args.append('--pytest-args')
            run_args.extend(pytest_args)

        exit_code = run_with_tee(run_args, env, root, log_path)
        status = 'passed' if exit_code == 0 else 'failed'
        summary_path = report_dir / 'summary.json'
        summary_payload = _load_summary(summary_path)
        summary = None
        if summary_payload:
            summary = {
                'status': summary_payload.get('status'),
                'duration_s': summary_payload.get('run', {}).get('duration_s'),
                'selected': summary_payload.get('collection', {}).get('selected'),
                'outcomes': summary_payload.get('outcomes', {}),
            }
        results.append(
            {
                'env': name,
                'python': python_exe,
                'status': status,
                'exit_code': exit_code,
                'log': str(log_path),
                'report_dir': str(report_dir),
                'report_md': str(report_dir / 'summary.md'),
                'summary': summary,
            }
        )

        if exit_code != 0 and args.stop_on_failure:
            _write_matrix_summary(reports_root, results)
            return exit_code

        first = False

    print('')
    print('Matrix summary:')
    for entry in results:
        print(
            f"{entry.get('env'):<6} {entry.get('status'):<7} "
            f"exit={entry.get('exit_code')} log={entry.get('log')}"
        )

    _write_matrix_summary(reports_root, results)

    if any(entry.get('status') != 'passed' for entry in results):
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

"""Cross-platform test runner for di-effect."""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _script_utils import apply_pythonpath  # noqa: E402
from _script_utils import as_list  # noqa: E402
from _script_utils import ensure_duckdb_path  # noqa: E402
from _script_utils import load_env_file  # noqa: E402
from _script_utils import repo_root  # noqa: E402
from _script_utils import resolve_env_file  # noqa: E402


def parse_args() -> Tuple[argparse.Namespace, List[str]]:
    parser = argparse.ArgumentParser(description='Run di-effect tests.')
    parser.add_argument('--pytest-args', nargs='*', default=None)
    parser.add_argument('--verbose-output', action='store_true')
    parser.add_argument('--skip-registry-sync', action='store_true')
    parser.add_argument('--allure', action='store_true')
    parser.add_argument('--allure-results-dir', default='allure-results')
    parser.add_argument('--allure-report-dir', default='allure-report')
    parser.add_argument('--allure-single-file', action='store_true')
    parser.add_argument('--env-file', default=None)
    parser.add_argument('--no-env-file', action='store_true')
    parser.add_argument('--sync-ssot', action='store_true')
    parser.add_argument('--basetemp', default=None)
    args, remainder = parser.parse_known_args()
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    return args, remainder


def run_command(command: List[str], env: dict, cwd: Path) -> int:
    result = subprocess.run(command, check=False, env=env, cwd=str(cwd))
    return result.returncode


def resolve_allure_command(root: Path) -> Optional[List[str]]:
    env_path = os.environ.get('ALLURE_BIN')
    if env_path:
        return [env_path]
    which = shutil.which('allure')
    if which:
        return [which]
    tools_root = root / 'tools' / 'allure'
    if not tools_root.exists():
        return None
    candidates: List[Path] = []
    for entry in sorted(tools_root.iterdir()):
        if not entry.is_dir():
            continue
        for name in ('allure.bat', 'allure'):
            candidate = entry / 'bin' / name
            if candidate.exists():
                candidates.append(candidate)
    if not candidates:
        return None
    return [str(candidates[-1])]


def _write_allure_environment(results_dir: Path, root: Path) -> None:
    def _run_git(args: List[str]) -> Optional[str]:
        try:
            result = subprocess.run(
                ['git', *args],
                cwd=str(root),
                check=False,
                capture_output=True,
                text=True,
            )
        except OSError:
            return None
        if result.returncode != 0:
            return None
        return result.stdout.rstrip()

    entries = {
        'python.version': sys.version.split()[0],
        'platform': platform.platform(),
        'os': platform.system(),
        'cwd': str(root),
    }
    branch = _run_git(['rev-parse', '--abbrev-ref', 'HEAD'])
    if branch:
        entries['git.branch'] = branch
    commit = _run_git(['rev-parse', '--short', 'HEAD'])
    if commit:
        entries['git.commit'] = commit
    dirty = _run_git(['status', '--porcelain'])
    if dirty is not None:
        entries['git.dirty'] = 'true' if dirty else 'false'
    lines = [f'{key}={value}' for key, value in entries.items()]
    (results_dir / 'environment.properties').write_text('\n'.join(lines) + '\n', encoding='utf-8')


def _write_allure_executor(results_dir: Path) -> None:
    payload = {
        'name': os.environ.get('CI_JOB_NAME') or os.environ.get('USERNAME') or 'local',
        'type': 'local' if not os.environ.get('CI') else 'ci',
        'buildName': os.environ.get('BUILD_NAME') or os.environ.get('GIT_BRANCH') or 'local',
        'buildOrder': os.environ.get('BUILD_NUMBER') or os.environ.get('GITHUB_RUN_NUMBER'),
        'url': os.environ.get('BUILD_URL') or os.environ.get('GITHUB_SERVER_URL'),
        'reportName': 'di-effect test report',
    }
    cleaned = {key: value for key, value in payload.items() if value}
    if not cleaned:
        return
    (results_dir / 'executor.json').write_text(json.dumps(cleaned, indent=2), encoding='utf-8')


def _copy_allure_categories(results_dir: Path, root: Path) -> None:
    source = root / 'tests' / 'allure_categories.json'
    if not source.exists():
        return
    shutil.copy2(str(source), str(results_dir / 'categories.json'))


def _copy_allure_history(results_dir: Path, report_dir: Path) -> None:
    history_src = report_dir / 'history'
    if not history_src.exists():
        return
    history_dst = results_dir / 'history'
    if history_dst.exists():
        shutil.rmtree(str(history_dst))
    shutil.copytree(str(history_src), str(history_dst))


def prepare_allure_results(results_dir: Path, report_dir: Path, root: Path) -> None:
    results_dir.mkdir(parents=True, exist_ok=True)
    _write_allure_environment(results_dir, root)
    _write_allure_executor(results_dir)
    _copy_allure_categories(results_dir, root)
    _copy_allure_history(results_dir, report_dir)


def run_registry_sync(env: dict, root: Path) -> int:
    steps = [
        ('Validating policy registry...', [sys.executable, 'scripts/validate_policy_registry.py']),
        ('Exporting policy registry JSON...', [sys.executable, 'scripts/export_policy_registry_json.py']),
        ('Updating policy appendix...', [sys.executable, 'scripts/generate_policy_appendix.py']),
    ]
    for message, command in steps:
        print(message)
        exit_code = run_command(command, env, root)
        if exit_code != 0:
            return exit_code
    return 0


def build_pytest_args(args: argparse.Namespace, remainder: List[str], root: Path) -> List[str]:
    pytest_args = as_list(args.pytest_args)
    if remainder:
        pytest_args.extend(remainder)

    basetemp = Path(args.basetemp) if args.basetemp else root / 'test-reports' / 'pytest-temp' / str(os.getpid())
    basetemp.parent.mkdir(parents=True, exist_ok=True)
    pytest_args = ['--basetemp', str(basetemp), *pytest_args]

    if args.allure:
        results_dir = Path(args.allure_results_dir)
        results_dir.mkdir(parents=True, exist_ok=True)
        pytest_args = [
            '--alluredir',
            args.allure_results_dir,
            '--clean-alluredir',
            *pytest_args,
        ]
        pytest_args.extend(['-n', '0'])
    return pytest_args


def run_allure_report(args: argparse.Namespace, env: dict, root: Path) -> int:
    print('Generating Allure report...')
    allure_cmd = resolve_allure_command(root)
    if allure_cmd is None:
        print('ERROR: Allure CLI not found. Set ALLURE_BIN or install the CLI.', file=sys.stderr)
        return 1
    allure_args = [
        *allure_cmd,
        'generate',
        args.allure_results_dir,
        '-o',
        args.allure_report_dir,
        '--clean',
    ]
    if args.allure_single_file:
        allure_args.append('--single-file')
    exit_code = run_command(allure_args, env, root)
    if exit_code != 0:
        return exit_code
    if not args.allure_single_file:
        print(f'Open the report with: allure open {args.allure_report_dir}')
    return 0


def main() -> int:
    args, remainder = parse_args()
    root = repo_root()
    if args.allure:
        results_dir = Path(args.allure_results_dir)
        report_dir = Path(args.allure_report_dir)
        if not results_dir.is_absolute():
            results_dir = root / results_dir
        if not report_dir.is_absolute():
            report_dir = root / report_dir
        args.allure_results_dir = str(results_dir)
        args.allure_report_dir = str(report_dir)
    env = apply_pythonpath()
    if not args.no_env_file:
        env_file = resolve_env_file(root, args.env_file)
        if env_file:
            env.update(load_env_file(env_file))
            ensure_duckdb_path(env, root)
            if args.verbose_output:
                print(f'E2E env loaded from {env_file}')
    os.environ.update(env)

    if args.verbose_output:
        print(f'PYTHONPATH={env["PYTHONPATH"]}')

    if not args.skip_registry_sync:
        exit_code = run_registry_sync(env, root)
        if exit_code != 0:
            return exit_code

    pytest_args = build_pytest_args(args, remainder, root)
    print('Running pytest...')
    exit_code = run_command([sys.executable, '-m', 'pytest', *pytest_args], env, root)
    if exit_code != 0:
        return exit_code

    if args.allure:
        prepare_allure_results(
            Path(args.allure_results_dir),
            Path(args.allure_report_dir),
            root,
        )
        exit_code = run_allure_report(args, env, root)
        if exit_code != 0:
            return exit_code

    if args.sync_ssot:
        print('Syncing SSOT...')
        exit_code = run_command([sys.executable, 'scripts/sync_ssot.py', '--clean'], env, root)
        if exit_code != 0:
            return exit_code

    return 0


if __name__ == '__main__':
    raise SystemExit(main())

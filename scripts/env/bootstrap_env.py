"""Print environment bootstrap commands for common tooling."""

import argparse
import os
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._script_utils import repo_root


def _format_header(title: str) -> str:
    return f'== {title} =='


def _format_lines(lines: Iterable[str]) -> str:
    return '\n'.join(lines)


def _run_commands(lines: List[str], cwd: Path) -> int:
    current_cwd = cwd
    env = dict(os.environ)
    env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    for line in lines:
        if not line or line.lstrip().startswith('#'):
            continue
        if line.startswith('cd '):
            args = shlex.split(line)
            if len(args) >= 2:
                target = Path(args[1])
                if not target.is_absolute():
                    target = (current_cwd / target).resolve()
                current_cwd = target
            continue
        args = shlex.split(line)
        if not args:
            continue
        result = subprocess.run(args, cwd=str(current_cwd), check=False, env=env)
        if result.returncode != 0:
            return result.returncode
    return 0


def _poetry_path(root: Path, override: Optional[str]) -> Path:
    if override:
        return Path(override)
    return root / 'var' / 'venvs' / 'poetry-dev'


def _venv_path(root: Path, override: Optional[str]) -> Path:
    if override:
        return Path(override)
    return root / 'var' / 'venvs' / 'dev'


def _pip_section(root: Path, venv_dir: Optional[str]) -> Tuple[str, List[str]]:
    venv_path = _venv_path(root, venv_dir).as_posix()
    return (
        'pip + venv',
        [
            f'python -m venv {venv_path}',
            '# activate the venv before installing',
            'python -m pip install --upgrade pip',
            'python -m pip install -r requirements-dev.txt',
        ],
    )


def _uv_section(root: Path, venv_dir: Optional[str], python: Optional[str]) -> Tuple[str, List[str]]:
    venv_path = _venv_path(root, venv_dir).as_posix()
    venv_cmd = f'uv venv {venv_path}'
    if python:
        venv_cmd = f'{venv_cmd} --python {python}'
    return (
        'uv',
        [
            venv_cmd,
            'uv pip sync requirements.lock',
            '# optional: uv pip install -r requirements-optional-pydantic2.txt',
            '# optional: uv pip install -r requirements-optional-pydantic1.txt',
            '# optional: uv pip compile requirements-dev.txt -o requirements.lock',
        ],
    )


def _conda_section() -> Tuple[str, List[str]]:
    return (
        'conda',
        [
            'conda env create -f environment.yml',
            '# activate the env before installing optional deps',
            '# conda activate di-effect',
            '# optional: python -m pip install -r requirements-optional-pydantic2.txt',
        ],
    )


def _poetry_section(root: Path, poetry_dir: Optional[str], python: Optional[str]) -> Tuple[str, List[str]]:
    rel_path = _poetry_path(root, poetry_dir).as_posix()
    target_python = python or '3.11'
    return (
        'poetry',
        [
            f'poetry new {rel_path}/di-effect-dev',
            f'cd {rel_path}/di-effect-dev',
            f'poetry env use {target_python}',
            f'poetry add --editable {root.as_posix()}/packages/di-effect-core',
            f'poetry add --editable {root.as_posix()}/packages/di-effect-compat',
            '# add more packages as needed',
        ],
    )


def _sections(
    root: Path,
    venv_dir: Optional[str],
    poetry_dir: Optional[str],
    python: Optional[str],
) -> List[Tuple[str, List[str]]]:
    return [
        _pip_section(root, venv_dir),
        _uv_section(root, venv_dir, python),
        _conda_section(),
        _poetry_section(root, poetry_dir, python),
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Print environment bootstrap commands.')
    parser.add_argument(
        '--tool',
        choices=['pip', 'uv', 'conda', 'poetry', 'all'],
        default='all',
    )
    parser.add_argument(
        '--python',
        default=None,
        help='Python version or interpreter path for uv/poetry.',
    )
    parser.add_argument(
        '--venv-dir',
        default=None,
        help='Override venv location for pip/uv sections.',
    )
    parser.add_argument(
        '--poetry-dir',
        default=None,
        help='Override base directory for the poetry project.',
    )
    parser.add_argument('--apply', action='store_true')
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = repo_root()
    sections = _sections(root, args.venv_dir, args.poetry_dir, args.python)
    filtered: List[Tuple[str, List[str]]] = []
    for name, lines in sections:
        if args.tool != 'all' and args.tool != name.split()[0]:
            continue
        filtered.append((name, lines))

    if not filtered:
        print('No matching tool sections found.')
        return 1

    for idx, (name, lines) in enumerate(filtered):
        if idx:
            print('')
        print(_format_header(name))
        print(_format_lines(lines))

    if args.apply:
        for name, lines in filtered:
            print('')
            print(f'Applying {name} commands...')
            exit_code = _run_commands(lines, root)
            if exit_code != 0:
                return exit_code
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

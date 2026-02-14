"""Print environment bootstrap commands for common tooling."""

# ============================================================================
# Imports
# ============================================================================

import os
import shlex
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

import click

# ============================================================================
# Bootstrap
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

# ============================================================================
# Local Imports
# ============================================================================

from scripts._shared._config import CONFIG_OPTION  # noqa: E402
from scripts._shared._config import CONFIG_SECTION_OPTION  # noqa: E402
from scripts._shared._config import LOG_JSON_OPTION  # noqa: E402
from scripts._shared._config import apply_cli_options  # noqa: E402
from scripts._shared._python_config import get_python_default  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402

# ============================================================================
# Formatting Helpers
# ============================================================================

MIN_CD_ARGS = 2


def _format_header(title: str) -> str:
    return f'== {title} =='


def _format_lines(lines: Iterable[str]) -> str:
    return '\n'.join(lines)


# ============================================================================
# Execution Helpers
# ============================================================================


def _run_commands(lines: List[str], cwd: Path) -> int:
    current_cwd = cwd
    env = dict(os.environ)
    env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    for line in lines:
        if not line or line.lstrip().startswith('#'):
            continue
        if line.startswith('cd '):
            args = shlex.split(line)
            if len(args) >= MIN_CD_ARGS:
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


# ============================================================================
# Path Helpers
# ============================================================================


def _poetry_path(root: Path, override: Optional[str]) -> Path:
    if override:
        return Path(override)
    return root / 'var' / 'venvs' / 'poetry-dev'


def _venv_path(root: Path, override: Optional[str]) -> Path:
    if override:
        return Path(override)
    return root / 'var' / 'venvs' / 'dev'


# ============================================================================
# Section Builders
# ============================================================================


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


def _uv_section(
    root: Path,
    venv_dir: Optional[str],
    python: Optional[str],
    default_python: str,
) -> Tuple[str, List[str]]:
    venv_path = _venv_path(root, venv_dir).as_posix()
    target_python = python or default_python
    venv_cmd = f'uv venv {venv_path} --python {target_python}'
    return (
        'uv',
        [
            venv_cmd,
            'uv pip sync requirements-dev.lock',
            '# optional: uv pip install -r requirements-optional-pydantic2.txt',
            '# optional: uv pip install -r requirements-optional-pydantic1.txt',
            f'# optional: uv pip compile --python {target_python} requirements-dev.txt -o requirements-dev.lock',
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


def _poetry_section(
    root: Path,
    poetry_dir: Optional[str],
    python: Optional[str],
    default_python: str,
) -> Tuple[str, List[str]]:
    rel_path = _poetry_path(root, poetry_dir).as_posix()
    target_python = python or default_python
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
    default_python: str,
) -> List[Tuple[str, List[str]]]:
    return [
        _pip_section(root, venv_dir),
        _uv_section(root, venv_dir, python, default_python),
        _conda_section(),
        _poetry_section(root, poetry_dir, python, default_python),
    ]


# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Print environment bootstrap commands.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    tool: str = typer.Option(
        'all',
        '--tool',
        click_type=click.Choice(['pip', 'uv', 'conda', 'poetry', 'all']),
        help='Tool section to print.',
    ),
    python: Optional[str] = typer.Option(
        None,
        '--python',
        help='Python version or interpreter path for uv/poetry.',
    ),
    venv_dir: Optional[str] = typer.Option(
        None,
        '--venv-dir',
        help='Override venv location for pip/uv sections.',
    ),
    poetry_dir: Optional[str] = typer.Option(
        None,
        '--poetry-dir',
        help='Override base directory for the poetry project.',
    ),
    apply: bool = typer.Option(False, '--apply', help='Run the commands after printing.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        tool=tool,
        python=python,
        venv_dir=venv_dir,
        poetry_dir=poetry_dir,
        apply=apply,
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


def _run(args) -> int:
    root = repo_root()
    default_python = get_python_default(root)
    sections = _sections(
        root,
        args.venv_dir,
        args.poetry_dir,
        args.python,
        default_python,
    )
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


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

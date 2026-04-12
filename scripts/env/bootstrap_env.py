"""Print environment bootstrap commands for common tooling."""

# ============================================================================
# Imports
# ============================================================================

import os
import shlex
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.python.policy import get_python_default
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.layout import COMPAT_PACKAGE
from di_effect_tooling.repo.layout import CORE_PACKAGE
from di_effect_tooling.repo.packages import package_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


MIN_CD_ARGS = 2

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Print environment bootstrap commands.', add_completion=False)


_DEFAULTS = SimpleNamespace(
    tool='all',
    python=None,
    venv_dir=None,
    poetry_dir=None,
    apply=False,
)


@app.command()
def run(
    ctx: typer.Context,
    tool: str = typer.Option(
        _DEFAULTS.tool,
        '--tool',
        help='Tool section to emit (pip, uv, conda, poetry, all).',
    ),
    python: Optional[str] = typer.Option(
        _DEFAULTS.python,
        '--python',
        help='Python interpreter (overrides default).',
    ),
    venv_dir: Optional[str] = typer.Option(
        _DEFAULTS.venv_dir,
        '--venv-dir',
        help='Virtualenv directory override.',
    ),
    poetry_dir: Optional[str] = typer.Option(
        _DEFAULTS.poetry_dir,
        '--poetry-dir',
        help='Poetry workspace directory override.',
    ),
    apply: bool = typer.Option(
        _DEFAULTS.apply,
        '--apply',
        help='Run commands instead of printing them.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = prepare_cli_args(
        ctx,
        tool=tool,
        python=python,
        venv_dir=venv_dir,
        poetry_dir=poetry_dir,
        apply=apply,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _format_header(title: str) -> str:
    """Format header."""
    return f'== {title} =='


def _format_lines(lines: Iterable[str]) -> str:
    """Format lines."""
    return '\n'.join(lines)


def _run_commands(lines: List[str], cwd: Path) -> int:
    """Run commands."""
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
        result = run_command(args, cwd=current_cwd, env=env)
        if result.returncode != 0:
            return result.returncode
    return 0


def _venv_python_path(venv_path: Path) -> Path:
    """Return the canonical Python executable path for one virtualenv."""
    if os.name == 'nt':
        return venv_path / 'Scripts' / 'python.exe'
    return venv_path / 'bin' / 'python'


def _poetry_path(root: Path, override: Optional[str]) -> Path:
    """Return poetry path."""
    if override:
        return Path(override)
    return root / 'var' / 'venvs' / 'poetry-dev'


def _venv_path(root: Path, override: Optional[str]) -> Path:
    """Return venv path."""
    if override:
        return Path(override)
    return root / 'var' / 'venvs' / 'dev'


def _pip_section(
    root: Path,
    venv_dir: Optional[str],
    python: Optional[str],
    default_python: str,
) -> Tuple[str, List[str]]:
    """Return pip section."""
    venv_root = _venv_path(root, venv_dir)
    venv_path = venv_root.as_posix()
    venv_python = _venv_python_path(venv_root).as_posix()
    target_python = python or default_python
    pip_spec = 'pip<24' if sys.version_info < (3, 8) else 'pip'
    pip_upgrade = (
        f'{venv_python} -m pip install --upgrade "{pip_spec}"'
        if pip_spec != 'pip'
        else f'{venv_python} -m pip install --upgrade pip'
    )
    dev_install = (
        f'{venv_python} -c "from pathlib import Path; import subprocess, sys; '
        "lock=Path('.config/requirements/requirements-dev.lock'); "
        "req=str(lock if lock.is_file() else Path('.config/requirements/requirements-dev.txt')); "
        "subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', req])\""
    )
    return (
        'pip + venv',
        [
            f'{target_python} -m venv {venv_path}',
            '# optional: activate the venv after bootstrap for interactive work',
            pip_upgrade,
            dev_install,
            f'{venv_python} -m scripts.checks.check_dev_toolchain_runtime',
        ],
    )


def _uv_section(
    root: Path,
    venv_dir: Optional[str],
    python: Optional[str],
    default_python: str,
) -> Tuple[str, List[str]]:
    """Return uv section."""
    venv_root = _venv_path(root, venv_dir)
    venv_path = venv_root.as_posix()
    venv_python = _venv_python_path(venv_root).as_posix()
    target_python = python or default_python
    venv_cmd = f'uv venv {venv_path} --python {target_python}'
    return (
        'uv',
        [
            venv_cmd,
            f'uv pip sync --python {venv_python} .config/requirements/requirements-dev.lock',
            f'{venv_python} -m scripts.checks.check_dev_toolchain_runtime',
            '# optional: uv pip install -r .config/requirements/requirements-optional-pydantic2.lock',
            '# optional: uv pip install -r .config/requirements/requirements-optional-pydantic2-orchestration.lock',
            '# optional: uv pip install -r .config/requirements/requirements-optional-pydantic2-governance.lock',
            '# optional: uv pip install -r .config/requirements/requirements-optional-pydantic2-db.lock',
            '# optional: uv pip install -r .config/requirements/requirements-optional-pydantic2-dataeng.lock',
            '# optional: uv pip install -r .config/requirements/requirements-optional-pydantic1.lock',
            f'# optional: uv pip compile --python {target_python} --universal --no-strip-markers .config/requirements/requirements-dev.txt -o .config/requirements/requirements-dev.lock',
        ],
    )


def _conda_section() -> Tuple[str, List[str]]:
    """Return conda section."""
    return (
        'conda',
        [
            'conda env create -f .config/tooling/conda/environment.yml',
            '# activate the env before installing optional deps',
            '# conda activate di-effect',
            '# optional: python -m pip install -r .config/requirements/requirements-optional-pydantic2.lock',
            '# optional: python -m pip install -r .config/requirements/requirements-optional-pydantic2-orchestration.lock',
            '# optional: python -m pip install -r .config/requirements/requirements-optional-pydantic2-governance.lock',
            '# optional: python -m pip install -r .config/requirements/requirements-optional-pydantic2-db.lock',
            '# optional: python -m pip install -r .config/requirements/requirements-optional-pydantic2-dataeng.lock',
        ],
    )


def _poetry_section(
    root: Path,
    poetry_dir: Optional[str],
    python: Optional[str],
    default_python: str,
) -> Tuple[str, List[str]]:
    """Return poetry section."""
    rel_path = _poetry_path(root, poetry_dir).as_posix()
    target_python = python or default_python
    return (
        'poetry',
        [
            f'poetry new {rel_path}/di-effect-dev',
            f'cd {rel_path}/di-effect-dev',
            f'poetry env use {target_python}',
            f'poetry add --editable {package_path(CORE_PACKAGE, root).as_posix()}',
            f'poetry add --editable {package_path(COMPAT_PACKAGE, root).as_posix()}',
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
    """Return sections."""
    return [
        _pip_section(root, venv_dir, python, default_python),
        _uv_section(root, venv_dir, python, default_python),
        _conda_section(),
        _poetry_section(root, poetry_dir, python, default_python),
    ]


def _run(args) -> int:
    """Run."""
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
        emit_line('No matching tool sections found.')
        return 1

    for idx, (name, lines) in enumerate(filtered):
        if idx:
            emit_line('')
        emit_line(_format_header(name))
        emit_line(_format_lines(lines))

    if args.apply:
        for name, lines in filtered:
            emit_line('')
            emit_line(f'Applying {name} commands...')
            exit_code = _run_commands(lines, root)
            if exit_code != 0:
                return exit_code
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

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
from di_effect_tooling.cli.config import apply_cli_options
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
from scripts.env.host_env_contract import load_host_env_contract

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


MIN_CD_ARGS = 2
_LEGACY_TOOL_KEYS = frozenset(('pip', 'uv', 'conda', 'poetry'))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Print environment bootstrap commands.', add_completion=False)


_DEFAULTS = SimpleNamespace(
    tool='host',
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
        help='Tool section to emit (host, legacy, pip, uv, conda, poetry, all).',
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


def _host_section(root: Path) -> Tuple[str, List[str]]:
    """Return the canonical host environment section."""
    contract = load_host_env_contract(root)
    return (
        'canonical host env',
        [
            '# canonical baseline: {0} (Python {1})'.format(
                contract.env_name,
                contract.python_version,
            ),
            'python -m scripts.ops.bootstrap_local_workspace apply',
            '# resolve the canonical interpreter path without relying on shell activation',
            'python -m scripts.env.manage_host_env python --ensure',
            '# legacy compatibility recipes remain available only via --tool legacy or explicit tool keys',
        ],
    )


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


def _venv_python_path(venv_path: Path) -> str:
    """Return the Python executable inside the virtualenv."""
    if sys.platform.startswith('win'):
        return (venv_path / 'Scripts' / 'python.exe').as_posix()
    return (venv_path / 'bin' / 'python').as_posix()


def _pip_section(root: Path, venv_dir: Optional[str]) -> Tuple[str, List[str]]:
    """Return pip section."""
    venv_root = _venv_path(root, venv_dir)
    venv_path = venv_root.as_posix()
    venv_python = shlex.quote(_venv_python_path(venv_root))
    return (
        'pip + venv',
        [
            f'python -m venv {venv_path}',
            '# optional: activate the venv; the install command already targets it directly',
            '# resolves .config/requirements/requirements-dev.lock (fallback: .config/requirements/requirements-dev.txt)',
            f'python -m scripts.env.install_requirements --group dev --upgrade-pip --python {venv_python}',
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
    venv_python = shlex.quote(_venv_python_path(venv_root))
    target_python = python or default_python
    venv_cmd = f'uv venv {venv_path} --python {target_python}'
    return (
        'uv',
        [
            venv_cmd,
            f'python -m scripts.env.install_requirements --group dev --installer uv-sync --require-lock --python {venv_python}',
            f'# optional: python -m scripts.env.install_requirements --group optional-pydantic2 --installer uv-install --require-lock --python {venv_python}',
            f'# optional: python -m scripts.env.install_requirements --group optional-pydantic2-orchestration --installer uv-install --require-lock --python {venv_python}',
            f'# optional: python -m scripts.env.install_requirements --group optional-pydantic2-governance --installer uv-install --require-lock --python {venv_python}',
            f'# optional: python -m scripts.env.install_requirements --group optional-pydantic2-db --installer uv-install --require-lock --python {venv_python}',
            f'# optional: python -m scripts.env.install_requirements --group optional-pydantic2-dataeng --installer uv-install --require-lock --python {venv_python}',
            f'# optional: python -m scripts.env.install_requirements --group optional-pydantic1 --installer uv-install --require-lock --python {venv_python}',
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
            '# optional: python -m scripts.env.install_requirements --group optional-pydantic2 --require-lock',
            '# optional: python -m scripts.env.install_requirements --group optional-pydantic2-orchestration --require-lock',
            '# optional: python -m scripts.env.install_requirements --group optional-pydantic2-governance --require-lock',
            '# optional: python -m scripts.env.install_requirements --group optional-pydantic2-db --require-lock',
            '# optional: python -m scripts.env.install_requirements --group optional-pydantic2-dataeng --require-lock',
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
) -> List[Tuple[str, str, List[str]]]:
    """Return sections."""
    host_name, host_lines = _host_section(root)
    pip_name, pip_lines = _pip_section(root, venv_dir)
    uv_name, uv_lines = _uv_section(root, venv_dir, python, default_python)
    conda_name, conda_lines = _conda_section()
    poetry_name, poetry_lines = _poetry_section(root, poetry_dir, python, default_python)
    return [
        ('host', host_name, host_lines),
        ('pip', pip_name, pip_lines),
        ('uv', uv_name, uv_lines),
        ('conda', conda_name, conda_lines),
        ('poetry', poetry_name, poetry_lines),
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
    tool = str(args.tool or '').strip().lower() or 'host'
    filtered: List[Tuple[str, str, List[str]]] = []
    for key, name, lines in sections:
        if tool == 'all':
            filtered.append((key, name, lines))
            continue
        if tool == 'legacy' and key in _LEGACY_TOOL_KEYS:
            filtered.append((key, name, lines))
            continue
        if tool == key:
            filtered.append((key, name, lines))

    if not filtered:
        emit_line('No matching tool sections found.')
        return 1

    for idx, (_key, name, lines) in enumerate(filtered):
        if idx:
            emit_line('')
        emit_line(_format_header(name))
        emit_line(_format_lines(lines))

    if args.apply:
        legacy_apply = [name for key, name, _lines in filtered if key in _LEGACY_TOOL_KEYS]
        if legacy_apply:
            emit_line('')
            emit_line(
                'Legacy compatibility recipes are print-only. Use the canonical host env entrypoint instead.'
            )
            return 2
        for _key, name, lines in filtered:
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

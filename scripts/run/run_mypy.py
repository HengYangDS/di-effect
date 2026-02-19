"""Run mypy with SSOT Python target."""
# ruff: noqa: E402

# ============================================================================
# Imports
# ============================================================================

import os
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional
from typing import Tuple

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._python_config import load_python_config
from scripts._shared._script_utils import apply_pythonpath
from scripts._shared._script_utils import repo_root
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(help='Run mypy with SSOT Python target.', add_completion=False)

# ============================================================================
# Config
# ============================================================================

configure_pycache_prefix(SCRIPT_ROOT)


MYPY_ENV_OVERRIDE = 'DI_EFFECT_MYPY_PYTHON'
MYPY_ENV_ROOT = '.conda/envs'
PREFERRED_ENV_NAMES = (
    'py312',
    'py311',
    'py310',
    'py39',
    'py38',
    'py37',
    'py36',
    'py313',
    'py314',
)

# ============================================================================
# Helpers
# ============================================================================


def _load_target(root: Path) -> str:
    """Load target."""
    config = load_python_config(root)
    target = config.get('mypy') or config.get('default')
    if not target:
        print('tool.di_effect.python.mypy is required', file=sys.stderr)
        raise SystemExit(1)
    return target


def _parse_python_version(value: str) -> Tuple[int, int]:
    """Parse python version."""
    parts = [int(item) for item in re.findall(r'\d+', value)[:2]]
    if not parts:
        print('Invalid python version in tool.di_effect.python.mypy', file=sys.stderr)
        raise SystemExit(1)
    if len(parts) == 1:
        parts.append(0)
    return parts[0], parts[1]


def _requires_typed_ast(target: Tuple[int, int]) -> bool:
    """Internal helper for requires typed ast."""
    return target < (3, 8)


def _has_typed_ast(python_exe: Path) -> bool:
    """Return whether typed ast."""
    result = subprocess.run(
        [str(python_exe), '-c', 'import typed_ast'],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0


def _python_env_executable(env_root: Path, name: str) -> Path:
    """Internal helper for python env executable."""
    if os.name == 'nt':
        return env_root / name / 'python.exe'
    return env_root / name / 'bin' / 'python'


def _candidate_python_paths() -> Tuple[Path, ...]:
    """Internal helper for candidate python paths."""
    candidates = [Path(sys.executable)]
    env_root = Path.home() / MYPY_ENV_ROOT
    if env_root.exists():
        for name in PREFERRED_ENV_NAMES:
            candidate = _python_env_executable(env_root, name)
            if candidate.exists():
                candidates.append(candidate)
    return tuple(dict.fromkeys(candidates))


def _select_python_exe() -> Path:
    """Select python exe."""
    override = os.environ.get(MYPY_ENV_OVERRIDE)
    if override:
        path = Path(override).expanduser()
        if not path.exists():
            print(f'{MYPY_ENV_OVERRIDE}={override} does not exist', file=sys.stderr)
            raise SystemExit(1)
        return path
    return Path(sys.executable)


def _probe_mypy(python_exe: Path) -> None:
    """Internal helper for probe mypy."""
    result = subprocess.run(
        [str(python_exe), '-m', 'mypy', '--version'],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        combined = (result.stdout or '') + (result.stderr or '')
        if 'typed_ast' in combined:
            return
        print(
            'mypy is not available for the selected interpreter. '
            f'Set {MYPY_ENV_OVERRIDE} to a python with mypy installed.',
            file=sys.stderr,
        )
        raise SystemExit(1)


def _run_mypy(root: Path, env: dict, python_exe: Path) -> int:
    """Internal helper for run mypy."""
    result = subprocess.run(
        [str(python_exe), '-m', 'mypy'],
        cwd=str(root),
        env=env,
        check=False,
    )
    return result.returncode


@app.command()
def run(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace()
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    target = _parse_python_version(_load_target(root))
    python_exe = _select_python_exe()
    if os.environ.get(MYPY_ENV_OVERRIDE):
        _probe_mypy(python_exe)
        if _requires_typed_ast(target) and not _has_typed_ast(python_exe):
            print(
                'typed_ast is required for python_version {0}.{1}. '
                'Install typed-ast or set {2} to a python with typed-ast installed.'.format(
                    target[0],
                    target[1],
                    MYPY_ENV_OVERRIDE,
                ),
                file=sys.stderr,
            )
            raise SystemExit(1)
    else:
        selected = None
        for candidate in _candidate_python_paths():
            try:
                _probe_mypy(candidate)
            except SystemExit:
                continue
            if _requires_typed_ast(target) and not _has_typed_ast(candidate):
                continue
            selected = candidate
            break
        if selected is None:
            print(
                'No compatible python interpreter with mypy found. '
                f'Set {MYPY_ENV_OVERRIDE} to a python with mypy and typed-ast installed.',
                file=sys.stderr,
            )
            raise SystemExit(1)
        python_exe = selected
    env = apply_pythonpath()
    return _run_mypy(root, env, python_exe)


def main() -> int:
    return run_app(app)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

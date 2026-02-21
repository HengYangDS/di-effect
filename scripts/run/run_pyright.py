"""Run pyright for the repo."""
# ruff: noqa: E402

# ============================================================================
# Imports
# ============================================================================

import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional
from typing import Sequence

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import apply_pythonpath
from scripts._shared._script_utils import repo_root
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(help='Run pyright for the repo.', add_completion=False)

# ============================================================================
# Config
# ============================================================================

configure_pycache_prefix(SCRIPT_ROOT)

# ============================================================================
# Helpers
# ============================================================================


def _probe_pyright(cmd: Sequence[str]) -> bool:
    result = subprocess.run(
        [*cmd, '--version'],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0


def _select_command() -> Sequence[str]:
    candidates = [
        ['pyright'],
        [sys.executable, '-m', 'pyright'],
    ]
    for cmd in candidates:
        if _probe_pyright(cmd):
            return cmd
    print(
        'pyright is not available. Install pyright or add it to dev requirements.',
        file=sys.stderr,
    )
    raise SystemExit(1)


def _run_pyright(root: Path, env: dict) -> int:
    cmd = _select_command()
    result = subprocess.run(cmd, cwd=str(root), env=env, check=False)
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
    env = apply_pythonpath()
    return _run_pyright(root, env)


def main() -> int:
    return run_app(app)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

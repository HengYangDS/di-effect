"""Run LikeC4 CLI with repo-standard tooling layout."""

# ============================================================================
# Imports
# ============================================================================

import os
import shutil
import subprocess
from pathlib import Path
from typing import List
from typing import Optional

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
TOOLS_ROOT = SCRIPT_ROOT / 'tools' / 'likec4'
STATE_ROOT = SCRIPT_ROOT / 'var' / 'tools' / 'likec4'
CACHE_ROOT = SCRIPT_ROOT / 'var' / 'tools' / 'npm-cache'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run LikeC4 CLI with repo-standard paths.', add_completion=False)

_CWD_OPTION = typer.Option(
    None,
    '--cwd',
    help='Working directory for LikeC4 (defaults to repo root).',
)
_INSTALL_OPTION = typer.Option(
    True,
    '--install/--no-install',
    help='Install LikeC4 when missing.',
)
_FORCE_INSTALL_OPTION = typer.Option(
    False,
    '--force-install',
    help='Force reinstall of LikeC4.',
)
_COMMAND_ARG = typer.Argument(
    None,
    help='Arguments passed to LikeC4 CLI.',
)


@app.command()
def run(
    cwd: Optional[Path] = _CWD_OPTION,
    install: bool = _INSTALL_OPTION,
    force_install: bool = _FORCE_INSTALL_OPTION,
    command: List[str] = _COMMAND_ARG,
) -> int:
    cwd_value = (cwd or SCRIPT_ROOT).resolve()
    if not cwd_value.exists():
        typer.echo(f'Working directory does not exist: {cwd_value}')
        return 1

    install_rc = _ensure_installed(install=install, force=force_install)
    if install_rc is not None:
        return install_rc

    tool_bin = _likec4_bin_path(STATE_ROOT)
    if not tool_bin.exists():
        typer.echo('LikeC4 binary not found after install.')
        return 1

    args = command or ['--help']
    return subprocess.run([str(tool_bin), *args], cwd=cwd_value, check=False).returncode


# ============================================================================
# Helpers
# ============================================================================


def _likec4_bin_path(state_root: Path) -> Path:
    name = 'likec4.cmd' if os.name == 'nt' else 'likec4'
    return state_root / 'node_modules' / '.bin' / name


def _sync_tool_config(state_root: Path) -> None:
    state_root.mkdir(parents=True, exist_ok=True)
    for filename in ('package.json', 'package-lock.json'):
        source = TOOLS_ROOT / filename
        if not source.is_file():
            raise FileNotFoundError(f'Missing {source}')
        shutil.copy2(source, state_root / filename)


def _ensure_installed(*, install: bool, force: bool) -> Optional[int]:
    tool_bin = _likec4_bin_path(STATE_ROOT)
    if tool_bin.exists() and not force:
        return None
    if not install:
        typer.echo('LikeC4 is not installed and --no-install was set.')
        return 1
    npm = shutil.which('npm')
    if not npm:
        typer.echo('npm is not available on PATH. Install Node first.')
        return 1
    _sync_tool_config(STATE_ROOT)
    env = os.environ.copy()
    env['NPM_CONFIG_CACHE'] = str(CACHE_ROOT)
    env['NPM_CONFIG_AUDIT'] = 'false'
    env['NPM_CONFIG_FUND'] = 'false'
    env['NPM_CONFIG_UPDATE_NOTIFIER'] = 'false'
    result = subprocess.run(
        [npm, 'ci', '--no-audit', '--no-fund'],
        cwd=STATE_ROOT,
        env=env,
        check=False,
    )
    return result.returncode


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

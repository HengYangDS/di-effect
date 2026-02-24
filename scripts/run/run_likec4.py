"""Run LikeC4 CLI with repo-standard tooling layout."""

# ============================================================================
# Imports
# ============================================================================

import os
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.config.env import get_env_bool
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._tooling import require_executable

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
TOOLS_ROOT = SCRIPT_ROOT / 'tools' / 'likec4'
STATE_ROOT = SCRIPT_ROOT / 'var' / 'tools' / 'likec4'
CACHE_ROOT = SCRIPT_ROOT / 'var' / 'tools' / 'npm-cache'
OUTPUT_ROOT = SCRIPT_ROOT / 'var' / 'artifacts' / 'likec4'
_LIKEC4_CLEAN_ENV = 'DI_EFFECT_LIKEC4_CLEAN'
_MERMAID_COMMAND_MIN_LEN = 2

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
    ctx: typer.Context,
    cwd: Optional[Path] = _CWD_OPTION,
    install: bool = _INSTALL_OPTION,
    force_install: bool = _FORCE_INSTALL_OPTION,
    command: List[str] = _COMMAND_ARG,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        cwd=cwd,
        install=install,
        force_install=force_install,
        command=command,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    cwd_value = (args.cwd or SCRIPT_ROOT).resolve()
    if not cwd_value.exists():
        emit_line(f'Working directory does not exist: {cwd_value}')
        return 1

    install_rc = _ensure_installed(install=args.install, force=args.force_install)
    if install_rc is not None:
        return install_rc

    tool_bin = _likec4_bin_path(STATE_ROOT)
    if not tool_bin.exists():
        emit_line('LikeC4 binary not found after install.')
        return 1

    command_args = args.command or ['--help']
    command_args, use_default_outdir = _apply_default_outdir(command_args)
    if use_default_outdir:
        _prepare_output_root()
    return subprocess.run(
        [str(tool_bin), *command_args],
        cwd=cwd_value,
        check=False,
    ).returncode


# ============================================================================
# Helpers
# ============================================================================


def _likec4_bin_path(state_root: Path) -> Path:
    name = 'likec4.cmd' if os.name == 'nt' else 'likec4'
    return state_root / 'node_modules' / '.bin' / name


def _apply_default_outdir(command: List[str]) -> Tuple[List[str], bool]:
    if not _is_mermaid_codegen(command):
        return command, False
    if _command_has_outdir(command):
        return command, False
    return [*command, '--outdir', str(OUTPUT_ROOT)], True


def _is_mermaid_codegen(command: List[str]) -> bool:
    if len(command) < _MERMAID_COMMAND_MIN_LEN:
        return False
    return command[0] == 'gen' and command[1] == 'mermaid'


def _command_has_outdir(command: List[str]) -> bool:
    for arg in command:
        if arg in ('--outdir', '-o'):
            return True
        if arg.startswith(('--outdir=', '-o=')):
            return True
    return False


def _prepare_output_root() -> None:
    if get_env_bool(_LIKEC4_CLEAN_ENV, default=True):
        shutil.rmtree(OUTPUT_ROOT, ignore_errors=True)
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)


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
        emit_line('LikeC4 is not installed and --no-install was set.')
        return 1
    npm = require_executable('npm', install_hint='Install Node first.')
    if not npm:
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

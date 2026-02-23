"""Smoke test CLI scripts by running --help (and --version when available)."""

# ============================================================================
# Imports
# ============================================================================

import shlex
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._cli_inventory import build_cli_inventory
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._logging import emit_line
from scripts._shared._script_utils import apply_pythonpath
from scripts._shared._script_utils import repo_root
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Smoke test CLI scripts.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    verbose: bool = typer.Option(False, '--verbose', help='Print command output.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(verbose=verbose)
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


def _command_to_argv(command: str) -> Optional[List[str]]:
    """Return command to argv."""
    stripped = command.strip()
    tokens = shlex.split(stripped)
    if not tokens:
        return None
    if tokens[0] == 'di-effect':
        return [sys.executable, '-m', 'di_effect_cli.doctor', *tokens[1:]]
    if tokens[0] == 'python':
        tokens[0] = sys.executable
    return tokens


def _run_command(argv: List[str], env: dict, root: Path) -> Tuple[int, str]:
    """Run command."""
    result = subprocess.run(
        argv,
        check=False,
        cwd=str(root),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
    )
    output = (result.stdout or '') + (result.stderr or '')
    return result.returncode, output


def _check_entry(entry, env: dict, root: Path, verbose: bool) -> List[Tuple[str, str, str]]:
    """Build check entry."""
    argv = _command_to_argv(entry.command)
    if not argv:
        return [(entry.command, '--help', 'invalid command')]
    failures: List[Tuple[str, str, str]] = []
    help_args = [*argv, '--help']
    code, output = _run_command(help_args, env, root)
    if verbose and output:
        emit_line(output.strip())
    if code != 0:
        failures.append((entry.command, '--help', output.strip()))
        return failures
    if '--version' in output:
        code, version_output = _run_command([*argv, '--version'], env, root)
        if verbose and version_output:
            emit_line(version_output.strip())
        if code != 0:
            failures.append((entry.command, '--version', version_output.strip()))
    return failures


def _run(args) -> int:
    """Run."""
    root = repo_root()
    env = apply_pythonpath()
    entries = build_cli_inventory(root)
    failures = []

    for entry in entries:
        failures.extend(_check_entry(entry, env, root, args.verbose))

    if failures:
        emit_line('CLI smoke failures:')
        for command, flag, message in failures:
            emit_line(f'- {command} {flag} failed')
            if message:
                emit_line(f'  {message}')
        return 1
    emit_line('CLI smoke checks passed.')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

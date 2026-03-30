"""Run LikeC4 CLI with repo-standard tooling layout.

Responsibility: Wrap LikeC4 CLI execution with repo-standard paths.
Usage: Invoke via di_effect_tooling.tools.likec4 CLI.
Boundary: Executes local LikeC4 subprocesses only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import shutil
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.config.env import get_env_bool
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import require_executable
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.layout import TOOLS_DIRNAME
from di_effect_tooling.repo.paths.artifacts import resolve_artifacts_subdir
from di_effect_tooling.repo.paths.tools_state import resolve_tools_state_subdir
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'app',
    'main',
    'run',
]

# ============================================================================
# Types and Constants
# ============================================================================

_MERMAID_COMMAND_MIN_LEN = 2

# ============================================================================
# Config
# ============================================================================

_LIKEC4_CLEAN_ENV = 'DI_EFFECT_LIKEC4_CLEAN'

# ============================================================================
# CLI
# ============================================================================


def _emit_likec4_issue_report(
    title: str,
    *,
    rows: List[Tuple[str, object]],
    hint: Optional[str] = None,
) -> None:
    """Emit a compact LikeC4 issue report.

    Args:
        title: Report title.
        rows: Summary rows.
        hint: Optional remediation hint.
    """
    sections = [section_payload('Summary', rows=rows)]
    if hint:
        sections.append(section_payload('Hint', bullets=[hint]))
    emit_report(
        render_report_payload(title, sections),
        level='error',
        report_type='likec4_issue',
        report_title=title,
        report_sections=sections,
    )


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
    """Run LikeC4 with repo-standard paths and configuration.

    Args:
        ctx: Typer context.
        cwd: Working directory for LikeC4.
        install: Whether to install LikeC4 if missing.
        force_install: Whether to force reinstall LikeC4.
        command: CLI arguments forwarded to LikeC4.
        config_path: Optional configuration file path.
        config_section: Optional configuration section name.
        log_json: When True, emit log output as JSON.

    Returns:
        Process exit code, where 0 is success.
    """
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
    paths = _resolve_likec4_paths()
    cwd_value = (args.cwd or paths.root).resolve()
    if not cwd_value.exists():
        _emit_likec4_issue_report(
            'LikeC4 Run Failed',
            rows=[
                ('Reason', 'Working directory does not exist'),
                ('Working directory', str(cwd_value)),
            ],
        )
        return 1

    install_rc = _ensure_installed(
        state_root=paths.state_root,
        tools_root=paths.tools_root,
        cache_root=paths.cache_root,
        install=args.install,
        force=args.force_install,
    )
    if install_rc is not None:
        return install_rc

    tool_bin = _likec4_bin_path(paths.state_root)
    if not tool_bin.exists():
        _emit_likec4_issue_report(
            'LikeC4 Setup Failed',
            rows=[
                ('Reason', 'LikeC4 binary not found after install'),
                ('Expected binary', str(tool_bin)),
            ],
        )
        return 1

    command_args = args.command or ['--help']
    command_args, use_default_outdir = _apply_default_outdir(
        command_args,
        output_root=paths.output_root,
    )
    if use_default_outdir:
        _prepare_output_root(paths.output_root)
    return run_command(
        [str(tool_bin), *command_args],
        cwd=cwd_value,
    ).returncode


def _resolve_likec4_paths() -> SimpleNamespace:
    """Resolve LikeC4 repo paths."""
    root = repo_root()
    tools_root = root / TOOLS_DIRNAME / 'likec4'
    state_root = resolve_tools_state_subdir(root, 'likec4')
    cache_root = resolve_tools_state_subdir(root, 'npm-cache')
    output_root = resolve_artifacts_subdir(root, 'likec4')
    return SimpleNamespace(
        root=root,
        tools_root=tools_root,
        state_root=state_root,
        cache_root=cache_root,
        output_root=output_root,
    )


def _likec4_bin_path(state_root: Path) -> Path:
    """Return the LikeC4 binary path for the given state root."""
    name = 'likec4.cmd' if os.name == 'nt' else 'likec4'
    return state_root / 'node_modules' / '.bin' / name


def _apply_default_outdir(command: List[str], *, output_root: Path) -> Tuple[List[str], bool]:
    """Append the default output directory when generating Mermaid diagrams.

    Args:
        command: LikeC4 CLI arguments.
        output_root: Default output directory path.

    Returns:
        Tuple of updated arguments and a flag indicating default output usage.
    """
    if not _is_mermaid_codegen(command):
        return command, False
    if _command_has_outdir(command):
        return command, False
    return [*command, '--outdir', str(output_root)], True


def _is_mermaid_codegen(command: List[str]) -> bool:
    """Return True when the command runs Mermaid code generation."""
    if len(command) < _MERMAID_COMMAND_MIN_LEN:
        return False
    return command[0] == 'gen' and command[1] == 'mermaid'


def _command_has_outdir(command: List[str]) -> bool:
    """Return True when the command explicitly sets an output directory."""
    for arg in command:
        if arg in ('--outdir', '-o'):
            return True
        if arg.startswith(('--outdir=', '-o=')):
            return True
    return False


def _prepare_output_root(output_root: Path) -> None:
    """Prepare the default output directory for Mermaid generation.

    Args:
        output_root: Output directory path.
    """
    if get_env_bool(_LIKEC4_CLEAN_ENV, default=True):
        shutil.rmtree(output_root, ignore_errors=True)
    output_root.mkdir(parents=True, exist_ok=True)


def _sync_tool_config(state_root: Path, tools_root: Path) -> None:
    """Sync tool configuration files into the state directory.

    Args:
        state_root: LikeC4 state directory.
        tools_root: LikeC4 tool config source directory.

    Raises:
        FileNotFoundError: When required tool config files are missing.
    """
    state_root.mkdir(parents=True, exist_ok=True)
    for filename in ('package.json', 'package-lock.json'):
        source = tools_root / filename
        if not source.is_file():
            raise FileNotFoundError(f'Missing {source}')
        shutil.copy2(source, state_root / filename)


def _ensure_installed(
    *,
    state_root: Path,
    tools_root: Path,
    cache_root: Path,
    install: bool,
    force: bool,
) -> Optional[int]:
    """Ensure LikeC4 is installed and return an error code if not.

    Args:
        state_root: LikeC4 state directory.
        tools_root: LikeC4 tool config source directory.
        cache_root: LikeC4 npm cache directory.
        install: Whether installation is allowed.
        force: Whether to force reinstall.

    Returns:
        Error code when installation fails, otherwise None.
    """
    tool_bin = _likec4_bin_path(state_root)
    if tool_bin.exists() and not force:
        return None
    if not install:
        _emit_likec4_issue_report(
            'LikeC4 Setup Failed',
            rows=[
                ('Reason', 'LikeC4 is not installed'),
                ('Expected binary', str(tool_bin)),
            ],
            hint='Re-run without --no-install, or install LikeC4 manually.',
        )
        return 1
    npm = require_executable('npm', install_hint='Install Node first.')
    if not npm:
        return 1
    _sync_tool_config(state_root, tools_root)
    env = os.environ.copy()
    env['NPM_CONFIG_CACHE'] = str(cache_root)
    env['NPM_CONFIG_AUDIT'] = 'false'
    env['NPM_CONFIG_FUND'] = 'false'
    env['NPM_CONFIG_UPDATE_NOTIFIER'] = 'false'
    result = run_command(
        [npm, 'ci', '--no-audit', '--no-fund'],
        cwd=state_root,
        env=env,
    )
    return result.returncode


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

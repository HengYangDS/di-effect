"""Package-owned CLI surface for local gitleaks checks.

Responsibility: expose the canonical gitleaks CLI and execute local security scans.
Usage: invoke via `di-effect repo check quality gitleaks`.
Boundary: CLI binding plus subprocess execution only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path

from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime.command import run_local_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.entrypoint import typer_app_main
from di_effect_tooling.process.commands.discovery import find_executable
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.primitives.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

GITLEAKS_BINARY_ENV = 'DI_EFFECT_GITLEAKS_BIN'
DEFAULT_REPORT_PATH = Path('var/reports/gitleaks/report.json')
DEFAULT_CONFIG_PATH = Path('.gitleaks.toml')
_PRE_COMMIT_LABEL = 'Running pre-commit gitleaks'
_BINARY_LABEL = 'Running gitleaks binary scan'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run local gitleaks checks.', add_completion=False)


@app.command('run')
def run_command(
    ctx: typer.Context,
    *,
    skip_pre_commit: bool = false_option(
        '--skip-pre-commit',
        help='Skip pre-commit gitleaks hook execution.',
    ),
    skip_binary: bool = false_option(
        '--skip-binary',
        help='Skip the gitleaks binary JSON report.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run gitleaks checks."""
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run local gitleaks checks with repo defaults."""
    root = repo_root()
    env = apply_pythonpath()

    if not namespace_bool(args, 'skip_pre_commit'):
        exit_code = run_labeled_command(
            _PRE_COMMIT_LABEL,
            _build_pre_commit_command(),
            cwd=root,
            env=env,
        )
        if exit_code != 0:
            return exit_code

    if namespace_bool(args, 'skip_binary'):
        return 0

    binary = _resolve_local_binary(root)
    if binary is None:
        emit_line(
            'gitleaks binary not found via DI_EFFECT_GITLEAKS_BIN, repo-local .bin, or PATH; '
            'skipped binary JSON report.'
        )
        _emit_binary_install_hints()
        return 0

    report_path = root / DEFAULT_REPORT_PATH
    report_path.parent.mkdir(parents=True, exist_ok=True)
    exit_code = run_labeled_command(
        _BINARY_LABEL,
        _build_binary_command(binary, report_path=report_path),
        cwd=root,
        env=env,
    )
    if exit_code == 0:
        emit_line(f'Output: {format_path(report_path, root)}')
    return exit_code


# ============================================================================
# Private Helpers
# ============================================================================


def _build_pre_commit_command() -> list[str]:
    return build_required_command_plane_tool_command(
        'repo.pre-commit.run',
        '--pre-commit-config',
        '.pre-commit-config.yaml',
        '--hook',
        'gitleaks',
        '--all-files',
        '--hook-stage',
        'manual',
        '--color',
        python_executable=sys.executable,
    )


def _build_binary_command(binary: Path, *, report_path: Path) -> list[str]:
    return [
        str(binary),
        'detect',
        '--no-git',
        '--config',
        str(DEFAULT_CONFIG_PATH),
        '--report-format',
        'json',
        '--report-path',
        str(report_path),
        '--redact',
    ]


def _resolve_local_binary(root: Path) -> Path | None:
    env_override = os.getenv(GITLEAKS_BINARY_ENV, '').strip()
    if env_override:
        candidate = Path(env_override).expanduser()
        if candidate.exists() and candidate.is_file():
            return candidate.resolve()
        resolved_override = find_executable(env_override)
        if resolved_override:
            return Path(resolved_override).resolve()
    candidates = [
        root / '.bin' / 'gitleaks',
        root / '.bin' / 'gitleaks.exe',
    ]
    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return candidate.resolve()
    system_binary = find_executable('gitleaks')
    if system_binary:
        return Path(system_binary).resolve()
    return None


def _emit_binary_install_hints() -> None:
    emit_line('Install hints:')
    emit_line('  object platform:')
    emit_line('    Put `gitleaks` on PATH or set DI_EFFECT_GITLEAKS_BIN=/path/to/gitleaks')
    emit_line('  Linux/macOS (bash):')
    emit_line(
        '    GITLEAKS_VERSION=8.30.1 && mkdir -p .bin && '
        'curl -sL "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}/'
        'gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz" | tar -xz -C .bin gitleaks'
    )
    emit_line('  macOS (Homebrew):')
    emit_line('    brew install gitleaks')
    emit_line('  Windows (PowerShell):')
    emit_line(
        "    $v='8.30.1'; New-Item -ItemType Directory -Force .bin | Out-Null; "
        '$zip=".bin/gitleaks.zip"; '
        'Invoke-WebRequest -Uri "https://github.com/gitleaks/gitleaks/releases/download/v$v/gitleaks_${v}_windows_x64.zip" -OutFile $zip; '
        'Expand-Archive -Path $zip -DestinationPath .bin -Force'
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

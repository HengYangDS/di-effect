"""Package-owned CLI surface for local taplo format/lint checks.

Responsibility: expose the canonical taplo CLI and execute repo-aware format/lint commands.
Usage: invoke via `di-effect repo check quality taplo`.
Boundary: CLI binding plus subprocess execution only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.process.commands.discovery import find_executable
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_CONFIG = Path('.config/lint/toml/taplo.toml')
TAPLO_BIN_ENV = 'DI_EFFECT_TAPLO_BIN'
REPO_LOCAL_BINARY_CANDIDATES = (
    Path('var/tmp/ci/bin/taplo'),
    Path('var/tmp/bin/taplo'),
    Path('var/tools/bin/taplo'),
    Path('var/tools/bin/taplo.exe'),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run local taplo checks.', add_completion=False)

FILES_ARGUMENT = typer.Argument(..., metavar='FILES...')

TAPLO_CONFIG_OPTION = typer.Option(
    str(DEFAULT_CONFIG),
    '--taplo-config',
    help='Taplo config path.',
)

CHECK_OPTION = typer.Option(
    False,
    '--check/--write',
    help='Check formatting without rewriting files.',
)


@app.command('format')
def format_command(
    ctx: typer.Context,
    files: List[str] = FILES_ARGUMENT,
    taplo_config: str = TAPLO_CONFIG_OPTION,
    check: bool = CHECK_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run taplo format."""
    return run_local_prepared_command(
        locals(),
        runner=run,
        rename={'taplo_config': 'config'},
        overrides={'mode': 'format', 'check': check},
    )


@app.command('lint')
def lint_command(
    ctx: typer.Context,
    files: List[str] = FILES_ARGUMENT,
    taplo_config: str = TAPLO_CONFIG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run taplo lint."""
    return run_local_prepared_command(
        locals(),
        runner=run,
        rename={'taplo_config': 'config'},
        overrides={'mode': 'lint', 'check': False},
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run taplo with repo-standard binary resolution and command defaults."""
    root = repo_root()
    binary = _resolve_local_binary(root)
    if binary is None:
        emit_line(
            'taplo binary not found via DI_EFFECT_TAPLO_BIN, repo-local var/tmp|var/tools bin paths, or PATH.'
        )
        _emit_binary_install_hints()
        return 1

    files = _resolve_files(getattr(args, 'files', []))
    if not files:
        emit_line('No TOML files were provided to taplo; skipping.')
        return 0

    mode = _resolve_mode(getattr(args, 'mode', 'lint'))
    command = build_taplo_command(
        binary,
        mode=mode,
        config_path=_resolve_config_path(root, getattr(args, 'config', DEFAULT_CONFIG)),
        files=files,
        check=bool(getattr(args, 'check', False)),
    )
    return run_labeled_command(
        f'Running taplo {mode}',
        command,
        cwd=root,
        env=apply_pythonpath(),
    )


def build_taplo_command(
    binary: Path,
    *,
    mode: str,
    config_path: Path,
    files: Sequence[str],
    check: bool,
) -> List[str]:
    """Build the canonical taplo argv for one mode."""
    command = [
        str(binary),
        mode,
        '--config',
        str(config_path),
        '--colors',
        'always',
    ]
    if mode == 'format' and check:
        command.insert(2, '--check')
    command.extend(str(path) for path in files)
    return command


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_local_binary(root: Path) -> Optional[Path]:
    env_override = os.getenv(TAPLO_BIN_ENV, '').strip()
    if env_override:
        candidate = Path(env_override).expanduser()
        if candidate.exists() and candidate.is_file():
            return candidate.resolve()
        resolved_override = find_executable(env_override)
        if resolved_override:
            return Path(resolved_override).resolve()

    for candidate in REPO_LOCAL_BINARY_CANDIDATES:
        resolved_candidate = root / candidate
        if resolved_candidate.exists() and resolved_candidate.is_file():
            return resolved_candidate.resolve()

    system_binary = find_executable('taplo')
    if system_binary:
        return Path(system_binary).resolve()
    return None


def _emit_binary_install_hints() -> None:
    emit_line('Install hints:')
    emit_line('  object platform:')
    emit_line('    Put `taplo` on PATH or set DI_EFFECT_TAPLO_BIN=/path/to/taplo')
    emit_line('  Linux/macOS (bash):')
    emit_line(
        '    TAPLO_VERSION=0.10.0 && mkdir -p var/tmp/bin && '
        'curl -fsSL "https://github.com/tamasfe/taplo/releases/download/${TAPLO_VERSION}/'
        'taplo-linux-x86_64.gz" | gzip -dc > var/tmp/bin/taplo && chmod +x var/tmp/bin/taplo'
    )
    emit_line('  macOS (Homebrew):')
    emit_line('    brew install taplo')
    emit_line('  Windows (PowerShell):')
    emit_line(
        "    $v='0.10.0'; New-Item -ItemType Directory -Force var/tmp/bin | Out-Null; "
        '$src="https://github.com/tamasfe/taplo/releases/download/$v/taplo-windows-x86_64.zip"; '
        '$zip="var/tmp/bin/taplo.zip"; '
        'Invoke-WebRequest -Uri $src -OutFile $zip; '
        'Expand-Archive -Path $zip -DestinationPath var/tmp/bin -Force'
    )


def _resolve_config_path(root: Path, value: object) -> Path:
    path = Path(str(value or DEFAULT_CONFIG))
    if path.is_absolute():
        return path
    return root / path


def _resolve_files(values: Sequence[object]) -> List[str]:
    return [str(path) for path in values]


def _resolve_mode(value: object) -> str:
    text = str(value or 'lint').strip()
    return text or 'lint'


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

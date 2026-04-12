"""Run local taplo format/lint checks with repo-aware binary resolution."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
TAPLO_CONFIG_RELATIVE = Path('.config/lint/toml/taplo.toml')
TAPLO_BIN_ENV = 'DI_EFFECT_TAPLO_BIN'
REPO_LOCAL_BINARY_CANDIDATES = (
    SCRIPT_ROOT / 'var' / 'tmp' / 'ci' / 'bin' / 'taplo',
    SCRIPT_ROOT / 'var' / 'tmp' / 'bin' / 'taplo',
    SCRIPT_ROOT / 'var' / 'tools' / 'bin' / 'taplo',
    SCRIPT_ROOT / 'var' / 'tools' / 'bin' / 'taplo.exe',
)
FILES_ARGUMENT = typer.Argument(..., metavar='FILES...')
TAPLO_CONFIG_OPTION = typer.Option(
    str(TAPLO_CONFIG_RELATIVE), '--taplo-config', help='Taplo config path.'
)
CHECK_OPTION = typer.Option(
    False, '--check/--write', help='Check formatting without rewriting files.'
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run local taplo checks.', add_completion=False)


@app.command()
def format(
    ctx: typer.Context,
    files: List[str] = FILES_ARGUMENT,
    taplo_config: str = TAPLO_CONFIG_OPTION,
    check: bool = CHECK_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run taplo format."""
    args = SimpleNamespace(mode='format', files=list(files), config=taplo_config, check=check)
    prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        **vars(args),
    )
    return _run_taplo(args)


@app.command()
def lint(
    ctx: typer.Context,
    files: List[str] = FILES_ARGUMENT,
    taplo_config: str = TAPLO_CONFIG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run taplo lint."""
    args = SimpleNamespace(mode='lint', files=list(files), config=taplo_config, check=False)
    prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        **vars(args),
    )
    return _run_taplo(args)


# ============================================================================
# Helpers
# ============================================================================


def _run_taplo(args: SimpleNamespace) -> int:
    """Run taplo with the resolved binary."""
    binary = _resolve_local_binary()
    if binary is None:
        emit_line(
            'taplo binary not found via DI_EFFECT_TAPLO_BIN, repo-local var/tmp|var/tools bin paths, or PATH.'
        )
        _emit_binary_install_hints()
        return 1

    config_path = SCRIPT_ROOT / str(getattr(args, 'config', str(TAPLO_CONFIG_RELATIVE)))
    files = [str(path) for path in getattr(args, 'files', [])]
    if not files:
        emit_line('No TOML files were provided to taplo; skipping.')
        return 0

    command = [
        str(binary),
        str(getattr(args, 'mode', 'lint')),
        '--config',
        str(config_path),
        '--colors',
        'always',
        *files,
    ]
    if getattr(args, 'mode', 'lint') == 'format' and bool(getattr(args, 'check', False)):
        command.insert(2, '--check')

    env = apply_pythonpath()
    return run_labeled_command(
        f'Running taplo {getattr(args, "mode", "lint")}',
        command,
        cwd=SCRIPT_ROOT,
        env=env,
    )


def _resolve_local_binary() -> Optional[Path]:
    """Resolve local taplo binary path."""
    env_override = os.getenv(TAPLO_BIN_ENV, '').strip()
    if env_override:
        candidate = Path(env_override).expanduser()
        if candidate.exists() and candidate.is_file():
            return candidate.resolve()
        resolved_override = find_executable(env_override)
        if resolved_override:
            return Path(resolved_override).resolve()

    for candidate in REPO_LOCAL_BINARY_CANDIDATES:
        if candidate.exists() and candidate.is_file():
            return candidate.resolve()

    system_binary = find_executable('taplo')
    if system_binary:
        return Path(system_binary).resolve()
    return None


def _emit_binary_install_hints() -> None:
    """Emit cross-platform install hints for the taplo binary."""
    emit_line('Install hints:')
    emit_line('  Any platform:')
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


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

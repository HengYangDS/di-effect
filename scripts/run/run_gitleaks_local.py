"""Run local gitleaks checks with optional JSON report generation."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run local gitleaks checks.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    skip_pre_commit: bool = typer.Option(
        False,
        '--skip-pre-commit',
        help='Skip pre-commit gitleaks hook execution.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run gitleaks checks."""
    args = SimpleNamespace(skip_pre_commit=skip_pre_commit)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    env = apply_pythonpath()

    if not args.skip_pre_commit:
        exit_code = run_labeled_command(
            'Running pre-commit gitleaks',
            [
                sys.executable,
                '-m',
                'pre_commit',
                'run',
                'gitleaks',
                '--all-files',
                '--hook-stage',
                'manual',
                '--color',
                'always',
            ],
            cwd=SCRIPT_ROOT,
            env=env,
        )
        if exit_code != 0:
            return exit_code

    binary = _resolve_local_binary()
    if binary is None:
        emit_line('gitleaks binary not found at .bin/gitleaks; skipped binary JSON report.')
        _emit_binary_install_hints()
        return 0

    report_path = SCRIPT_ROOT / 'var' / 'reports' / 'gitleaks' / 'report.json'
    report_path.parent.mkdir(parents=True, exist_ok=True)
    exit_code = run_labeled_command(
        'Running gitleaks binary scan',
        [
            str(binary),
            'detect',
            '--no-git',
            '--report-format',
            'json',
            '--report-path',
            str(report_path),
            '--redact',
        ],
        cwd=SCRIPT_ROOT,
        env=env,
    )
    if exit_code == 0:
        emit_line(f'Output: {format_path(report_path, SCRIPT_ROOT)}')
    return exit_code


# ============================================================================
# Helpers
# ============================================================================


def _resolve_local_binary() -> Optional[Path]:
    """Resolve local gitleaks binary path."""
    candidates = [
        SCRIPT_ROOT / '.bin' / 'gitleaks',
        SCRIPT_ROOT / '.bin' / 'gitleaks.exe',
    ]
    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return candidate
    return None


def _emit_binary_install_hints() -> None:
    """Emit cross-platform install hints for local gitleaks binary."""
    emit_line('Install hints:')
    emit_line('  Linux/macOS (bash):')
    emit_line(
        '    GITLEAKS_VERSION=8.18.4 && mkdir -p .bin && '
        'curl -sL "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}/'
        'gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz" | tar -xz -C .bin gitleaks'
    )
    emit_line('  Windows (PowerShell):')
    emit_line(
        "    $v='8.18.4'; New-Item -ItemType Directory -Force .bin | Out-Null; "
        '$zip=".bin/gitleaks.zip"; '
        'Invoke-WebRequest -Uri "https://github.com/gitleaks/gitleaks/releases/download/v$v/gitleaks_${v}_windows_x64.zip" -OutFile $zip; '
        'Expand-Archive -Path $zip -DestinationPath .bin -Force'
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

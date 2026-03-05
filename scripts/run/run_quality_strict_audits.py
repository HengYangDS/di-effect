"""Run strict quality profile audits across lint/format/prose tools."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MARKDOWN_SCOPE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MARKDOWNLINT_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MDFORMAT_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_SCOPE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_VALE_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_VALE_SCOPE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_WARN_ONLY
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_DEFAULTS = SimpleNamespace(
    warn_only=QUALITY_STRICT_WARN_ONLY,
    ruff_config=QUALITY_STRICT_RUFF_CONFIG,
    markdownlint_config=QUALITY_STRICT_MARKDOWNLINT_CONFIG,
    mdformat_config=QUALITY_STRICT_MDFORMAT_CONFIG,
    vale_config=QUALITY_STRICT_VALE_CONFIG,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run strict quality profile audits.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    warn_only: bool = typer.Option(
        _DEFAULTS.warn_only,
        '--warn-only/--strict-fail',
        help='Report strict-profile findings without failing.',
    ),
    ruff_config: str = typer.Option(
        _DEFAULTS.ruff_config,
        '--ruff-config',
        help='Ruff strict profile config path.',
    ),
    markdownlint_config: str = typer.Option(
        _DEFAULTS.markdownlint_config,
        '--markdownlint-config',
        help='markdownlint strict profile config path.',
    ),
    mdformat_config: str = typer.Option(
        _DEFAULTS.mdformat_config,
        '--mdformat-config',
        help='mdformat strict profile config path.',
    ),
    vale_config: str = typer.Option(
        _DEFAULTS.vale_config,
        '--vale-config',
        help='Vale strict profile config path.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run strict-quality audits."""
    args = SimpleNamespace(
        warn_only=warn_only,
        ruff_config=ruff_config,
        markdownlint_config=markdownlint_config,
        mdformat_config=mdformat_config,
        vale_config=vale_config,
    )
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


def _audit_steps(args: SimpleNamespace) -> List[dict]:
    """Build strict audit steps."""
    ruff_command = [
        sys.executable,
        '-m',
        'ruff',
        'check',
        '--config',
        args.ruff_config,
        *list(QUALITY_STRICT_RUFF_SCOPE),
    ]
    if args.warn_only:
        ruff_command.append('--exit-zero')

    markdown_targets = list(QUALITY_STRICT_MARKDOWN_SCOPE)
    vale_targets = list(QUALITY_STRICT_VALE_SCOPE)
    mdformat_targets = list(QUALITY_STRICT_MARKDOWN_SCOPE)
    return [
        {
            'label': 'Strict profile: ruff',
            'command': ruff_command,
        },
        {
            'label': 'Strict profile: markdownlint',
            'command': [
                sys.executable,
                'scripts/checks/check_markdown_lint.py',
                '--lint-config',
                args.markdownlint_config,
                *markdown_targets,
            ],
        },
        {
            'label': 'Strict profile: mdformat',
            'command': [
                sys.executable,
                '-m',
                'scripts.run.run_markdown_format',
                '--check',
                '--include-ssot',
                '--mdformat-config',
                args.mdformat_config,
                *mdformat_targets,
            ],
        },
        {
            'label': 'Strict profile: vale',
            'command': [
                sys.executable,
                '-m',
                'scripts.run.run_vale',
                '--vale-config',
                args.vale_config,
                '--include-ssot',
                *vale_targets,
            ],
        },
    ]


def _run(args: SimpleNamespace) -> int:
    """Execute strict-quality audits."""
    root = repo_root()
    steps = _audit_steps(args)
    failures = []
    for step in steps:
        exit_code = run_labeled_command(step['label'], step['command'], cwd=root)
        if exit_code != 0:
            failures.append((step['label'], exit_code))
    if not failures:
        emit_line('Strict quality audits passed.')
        return 0
    emit_line('Strict quality audits reported findings:')
    for label, exit_code in failures:
        emit_line('- {0}: exit={1}'.format(label, exit_code))
    if args.warn_only:
        emit_line('warn-only enabled; not failing strict audits.')
        return 0
    return 1


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

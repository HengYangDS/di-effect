"""Documentation auto-block CLI."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Optional

import di_effect_tooling.docs.automation.auto_blocks.control as auto_blocks_control
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.config import prepare_cli_args
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_GOVERNANCE = Path('.config/tooling/docs/governance.toml')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Update auto-generated documentation blocks.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    governance_config: str = typer.Option(str(DEFAULT_GOVERNANCE), '--governance-config'),
    check: bool = check_option(help_text=None),
    block_id: Optional[str] = typer.Option(None, '--block'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command workflow."""
    args = prepare_cli_args(
        ctx,
        config=governance_config,
        check=check,
        block_id=block_id,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: DynamicValue) -> int:
    root = repo_root()
    try:
        config_path = auto_blocks_control.resolve_governance_path(root, args.config)
    except ValueError as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    policy = auto_blocks_control.load_governance_policy(config_path)
    blocks = auto_blocks_control.select_auto_blocks(policy, args.block_id)
    result = auto_blocks_control.process_auto_blocks(root, policy, blocks, check=args.check)
    for message in result['messages']:
        emit_line(message)
    return int(result['exit_code'])


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

"""Tool-stacks CLI entrypoint.

Responsibility: expose the canonical CLI for listing, inspecting, and invoking tracked tool stacks.
Usage: run `di-effect tools stacks <command>` or import for focused CLI tests.
Boundary: CLI wiring plus command resolution only; report assembly and command modeling live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.runtime_support.command import prepare_callback_args
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.tool_stack.catalog import TOOL_STACK_REGISTRY

from .reporting import build_stack_detail_report_sections
from .reporting import build_stack_list_report_sections
from .resolution import format_command
from .resolution import normalize_remainder
from .resolution import resolve_stack_command
from .resolution import resolve_stack_entry

# ============================================================================
# Types and Constants
# ============================================================================

_PASSTHROUGH_CONTEXT = {
    'allow_extra_args': True,
    'ignore_unknown_options': True,
}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Operate tracked tool stacks from the canonical registry.', add_completion=False
)


@app.callback()
def _callback(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> None:
    prepare_callback_args(locals())


@app.command('list')
def list_stacks(
    area: Optional[str] = typer.Option(None, '--area', help='Filter by registry area.'),
    tier: Optional[str] = typer.Option(None, '--tier', help='Filter by support tier.'),
    enabled_only: bool = typer.Option(
        False,
        '--enabled-only',
        help='Show only default-enabled stacks.',
    ),
) -> int:
    """List tracked tool stacks and their operational surfaces."""
    area_filter = str(area or '').strip().lower()
    tier_filter = str(tier or '').strip().lower()
    matched = []
    for entry in TOOL_STACK_REGISTRY:
        if area_filter and entry.area.lower() != area_filter:
            continue
        if tier_filter and entry.tier.lower() != tier_filter:
            continue
        if enabled_only and not entry.default_enabled:
            continue
        matched.append(entry)
    sections = build_stack_list_report_sections(
        matched,
        area_filter=area_filter,
        tier_filter=tier_filter,
        enabled_only=enabled_only,
    )
    emit_report(
        render_report_payload('Tool Stacks', sections),
        report_type='tool_stack_list',
        report_title='Tool Stacks',
        report_sections=sections,
    )
    return 0


@app.command()
def show(stack: str = typer.Argument(..., help='Tool stack name.')) -> int:
    """Show one tracked tool stack and its canonical runtime surface."""
    root = repo_root()
    entry = resolve_stack_entry(stack)
    title = f'Tool Stack: {entry.name}'
    sections = build_stack_detail_report_sections(entry, root)
    emit_report(
        render_report_payload(title, sections),
        report_type='tool_stack_detail',
        report_title=title,
        report_sections=sections,
    )
    return 0


@app.command(context_settings=_PASSTHROUGH_CONTEXT)
def command(
    ctx: typer.Context,
    stack: str = typer.Argument(..., help='Tool stack name.'),
    action: str = typer.Argument(..., help='Stack action or subcommand.'),
    variant: Optional[str] = typer.Option(
        None,
        '--variant',
        '-v',
        help='Compose/runtime variant for stacks that expose multiple variants.',
    ),
) -> int:
    """Print the resolved command for one stack action."""
    resolved = resolve_stack_command(
        stack,
        action,
        variant=variant,
        extra_args=normalize_remainder(list(ctx.args)),
    )
    emit_line(format_command(resolved.argv))
    return 0


@app.command(context_settings=_PASSTHROUGH_CONTEXT)
def run(
    ctx: typer.Context,
    stack: str = typer.Argument(..., help='Tool stack name.'),
    action: str = typer.Argument(..., help='Stack action or subcommand.'),
    variant: Optional[str] = typer.Option(
        None,
        '--variant',
        '-v',
        help='Compose/runtime variant for stacks that expose multiple variants.',
    ),
) -> int:
    """Execute one resolved stack action."""
    resolved = resolve_stack_command(
        stack,
        action,
        variant=variant,
        extra_args=normalize_remainder(list(ctx.args)),
    )
    return command_exit_code(run_command(resolved.argv, cwd=repo_root()))


@app.command(context_settings=_PASSTHROUGH_CONTEXT)
def up(
    ctx: typer.Context,
    stack: str = typer.Argument(..., help='Tool stack name.'),
    variant: Optional[str] = typer.Option(
        None,
        '--variant',
        '-v',
        help='Compose/runtime variant for stacks that expose multiple variants.',
    ),
) -> int:
    """Run the canonical start action for one stack."""
    return _execute_convenience_action(
        stack,
        'up',
        variant=variant,
        extra_args=normalize_remainder(list(ctx.args)),
    )


@app.command(context_settings=_PASSTHROUGH_CONTEXT)
def down(
    ctx: typer.Context,
    stack: str = typer.Argument(..., help='Tool stack name.'),
    variant: Optional[str] = typer.Option(
        None,
        '--variant',
        '-v',
        help='Compose/runtime variant for stacks that expose multiple variants.',
    ),
) -> int:
    """Run the canonical stop action for one stack."""
    return _execute_convenience_action(
        stack,
        'down',
        variant=variant,
        extra_args=normalize_remainder(list(ctx.args)),
    )


@app.command(context_settings=_PASSTHROUGH_CONTEXT)
def ps(
    ctx: typer.Context,
    stack: str = typer.Argument(..., help='Tool stack name.'),
    variant: Optional[str] = typer.Option(
        None,
        '--variant',
        '-v',
        help='Compose/runtime variant for stacks that expose multiple variants.',
    ),
) -> int:
    """Run the canonical status action for one stack."""
    return _execute_convenience_action(
        stack,
        'ps',
        variant=variant,
        extra_args=normalize_remainder(list(ctx.args)),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _execute_convenience_action(
    stack: str,
    action: str,
    *,
    variant: Optional[str],
    extra_args: Sequence[str],
) -> int:
    entry = resolve_stack_entry(stack)
    resolved_extra = list(extra_args)
    if action == 'up' and entry.compose and not resolved_extra:
        resolved_extra = ['-d']
    resolved = resolve_stack_command(
        entry.name,
        action,
        variant=variant,
        extra_args=resolved_extra,
    )
    return command_exit_code(run_command(resolved.argv, cwd=repo_root()))


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

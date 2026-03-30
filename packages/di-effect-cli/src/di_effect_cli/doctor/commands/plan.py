"""Doctor plan command registration.

Responsibility: Register the plan command with the doctor CLI.
Usage: Imported by the doctor app builder.
Boundary: Does not implement plan inspection logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

import di_effect_cli.doctor.formatters as formatters
import di_effect_cli.doctor.output_writers as output_writers
import di_effect_cli.doctor.plans as plans
import di_effect_cli.doctor.scripts as scripts
from di_effect_cli.console import rich_print
from di_effect_cli.doctor.serializers import emit_json
from di_effect_cli.doctor.serializers import json_line
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'register_plan_command',
]

# ============================================================================
# Public API
# ============================================================================


def register_plan_command(doctor: Any, typer: Any) -> None:  # noqa: C901
    """Register the plan command with the doctor CLI.

    Args:
        doctor (Any): Typer app for doctor commands.
        typer (Any): Typer module for CLI options.
    """
    factory_option = typer.Option(
        None,
        '--factory',
        help='Injector factory in module:attribute format',
    )
    import_path_option = typer.Option(
        None,
        '--import',
        help='Read plan cache snapshot JSON from a file (use "-" for stdin).',
    )
    json_output_option = typer.Option(
        False,
        '--json',
        help='Emit plan cache snapshot as JSON',
    )
    limit_option = typer.Option(
        None,
        '--limit',
        help='Limit the number of plans displayed.',
    )
    plan_filter_option = typer.Option(
        None,
        '--filter',
        help='Filter plans by status (all, ok, valid, invalid, incompatible).',
    )
    prune_option = typer.Option(
        False,
        '--prune',
        help='Prune invalid plans before reporting.',
    )
    prune_strict_option = typer.Option(
        False,
        '--prune-strict',
        help='Prune incompatible plans (registry/graph mismatch).',
    )
    export_path_option = typer.Option(
        None,
        '--export',
        help='Write plan cache snapshot JSON to a file (use "-" for stdout).',
    )
    strict_option = typer.Option(
        False,
        '--strict',
        '--check',
        help='Exit non-zero when any plan is incompatible.',
    )

    @doctor.command('plan')
    def plan(  # noqa: C901, PLR0912
        factory: Optional[str] = factory_option,
        import_path: Optional[str] = import_path_option,
        json_output: bool = json_output_option,
        limit: Optional[int] = limit_option,
        plan_filter: Optional[str] = plan_filter_option,
        prune: bool = prune_option,
        prune_strict: bool = prune_strict_option,
        export_path: Optional[str] = export_path_option,
        strict: bool = strict_option,
    ) -> None:
        if import_path:
            if factory or prune or prune_strict:
                raise typer.BadParameter('--import cannot be combined with --factory or --prune.')
            try:
                snapshot = plans.load_plan_snapshot(import_path)
            except ValueError as exc:
                raise typer.BadParameter(str(exc)) from exc
        else:
            injector = scripts.load_injector(factory)
            if prune_strict:
                prune = True
            pruned = None
            if prune:
                pruned = injector.plan_cache_prune(strict=prune_strict)
            snapshot = injector.plan_cache_snapshot()
            if pruned is not None:
                snapshot['pruned'] = pruned
        all_plans = list(snapshot.get('plans', []))
        try:
            plans_list = plans.filter_plans(all_plans, plan_filter)
        except ValueError as exc:
            raise typer.BadParameter(str(exc)) from exc
        if limit is not None:
            if limit < 0:
                raise typer.BadParameter('--limit must be non-negative')
            plans_list = plans_list[:limit]
        snapshot['plans'] = plans_list
        skip_output = False
        if export_path:
            payload = json_line(snapshot)
            output_writers.write_plain_output(export_path, payload)
            if export_path == '-':
                skip_output = True
        if json_output:
            if not skip_output:
                emit_json(snapshot)
            if strict and plans.has_incompatible_plans(all_plans):
                raise typer.Exit(code=1)
            return
        if not skip_output:
            rich_print(formatters.format_plan_snapshot(snapshot))
        if strict and plans.has_incompatible_plans(all_plans):
            incompatible_count = len(
                [plan_item for plan_item in all_plans if not plan_item.get('compatible', True)]
            )
            rich_print(
                render_report_payload(
                    'Plan Cache Check Failed',
                    [
                        section_payload(
                            'Summary',
                            rows=[
                                ('Incompatible plans', incompatible_count),
                                ('Evaluated plans', len(all_plans)),
                            ],
                        )
                    ],
                )
            )
            raise typer.Exit(code=1)

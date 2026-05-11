"""Doctor plan command registration.

Responsibility: Register the plan command with the doctor CLI.
Usage: Imported by the doctor app builder.
Boundary: Does not implement plan inspection logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

import di_effect_cli.doctor.output.formatters as formatters
import di_effect_cli.doctor.output.writers as output_writers
import di_effect_cli.doctor.runtime.command_support as command_support
import di_effect_cli.doctor.runtime.plans as plans
from di_effect_cli.console import rich_print
from di_effect_cli.doctor.output.serializers import emit_json
from di_effect_cli.doctor.output.serializers import json_line
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.cli.runtime_support.contracts.surface import json_option
from di_effect_tooling.cli.runtime_support.contracts.surface import strict_option
from di_effect_tooling.cli.runtime_support.typing.typer import TyperApp
from di_effect_tooling.cli.runtime_support.typing.typer import TyperModule

# ============================================================================
# Public API
# ============================================================================


def register_plan_command(doctor: TyperApp, typer: TyperModule) -> None:  # noqa: C901
    """Register the plan command with the doctor CLI."""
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
    json_output_option = json_option(
        typer_module=typer,
        help_text='Emit plan cache snapshot as JSON',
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
    strict_option_value = strict_option(
        typer_module=typer,
        flags=('--strict', '--check'),
        help_text='Exit non-zero when any plan is incompatible.',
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
        strict: bool = strict_option_value,
    ) -> None:
        if import_path:
            if factory or prune or prune_strict:
                raise typer.BadParameter('--import cannot be combined with --factory or --prune.')
            try:
                snapshot = plans.load_plan_snapshot(import_path)
            except ValueError as exc:
                raise typer.BadParameter(str(exc)) from exc
        else:
            injector = command_support.load_injector(factory)
            if prune_strict:
                prune = True
            pruned = None
            if prune:
                pruned = injector.plan_cache_prune(strict=prune_strict)
            snapshot = injector.plan_cache_snapshot()
            if pruned is not None:
                snapshot['pruned'] = pruned
        all_plans = list(snapshot.get('plans', []))
        incompatible_count = sum(
            1 for plan_item in all_plans if not plan_item.get('compatible', True)
        )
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
            if strict and incompatible_count:
                raise typer.Exit(code=1)
            return
        if not skip_output:
            rich_print(formatters.format_plan_snapshot(snapshot))
        if strict and incompatible_count:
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

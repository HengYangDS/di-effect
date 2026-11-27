"""Doctor plan command.

Responsibility: Declare the plan command of the doctor CLI.
Usage: Registered by the doctor app builder.
Boundary: Does not implement plan inspection logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Annotated

from cyclopts import App
from cyclopts import Parameter

import di_effect_cli.doctor.output.formatters as formatters
import di_effect_cli.doctor.output.writers as output_writers
import di_effect_cli.doctor.runtime.injectors as injectors
import di_effect_cli.doctor.runtime.plans as plans
from di_effect_cli.console import rich_print
from di_effect_cli.doctor.output.serializers import emit_json
from di_effect_cli.doctor.output.serializers import json_line
from di_effect_cli.errors import UsageError
from di_effect_cli.report import render_report_payload
from di_effect_cli.report import section_payload

# ============================================================================
# Public API
# ============================================================================


def register_plan_command(doctor: App) -> None:
    """Register the plan command with the doctor CLI."""
    doctor.command(plan, name="plan")


def plan(
    *,
    factory: Annotated[
        str | None,
        Parameter(name="--factory", help="Injector factory in module:attribute format"),
    ] = None,
    import_path: Annotated[
        str | None,
        Parameter(
            name="--import",
            allow_leading_hyphen=True,
            help='Read plan cache snapshot JSON from a file (use "-" for stdin).',
        ),
    ] = None,
    json_output: Annotated[
        bool, Parameter(name="--json", help="Emit plan cache snapshot as JSON")
    ] = False,
    limit: Annotated[
        int | None, Parameter(name="--limit", help="Limit the number of plans displayed.")
    ] = None,
    plan_filter: Annotated[
        str | None,
        Parameter(
            name="--filter",
            help="Filter plans by status (all, ok, valid, invalid, incompatible).",
        ),
    ] = None,
    prune: Annotated[
        bool, Parameter(name="--prune", help="Prune invalid plans before reporting.")
    ] = False,
    prune_strict: Annotated[
        bool,
        Parameter(
            name="--prune-strict",
            help="Prune incompatible plans (registry/graph mismatch).",
        ),
    ] = False,
    export_path: Annotated[
        str | None,
        Parameter(
            name="--export",
            allow_leading_hyphen=True,
            help='Write plan cache snapshot JSON to a file (use "-" for stdout).',
        ),
    ] = None,
    strict: Annotated[
        bool,
        Parameter(
            name=["--strict", "--check"],
            help="Exit non-zero when any plan is incompatible.",
        ),
    ] = False,
) -> int:
    """Inspect plan cache diagnostics."""
    if import_path:
        if factory or prune or prune_strict:
            raise UsageError("--import cannot be combined with --factory or --prune.")
        try:
            snapshot = plans.load_plan_snapshot(import_path)
        except ValueError as exc:
            raise UsageError(str(exc)) from exc
    else:
        injector = injectors.load_injector(factory)
        if prune_strict:
            prune = True
        pruned = None
        if prune:
            pruned = injector.plan_cache_prune(strict=prune_strict)
        snapshot = injector.plan_cache_snapshot()
        if pruned is not None:
            snapshot["pruned"] = pruned
    all_plans = list(snapshot.get("plans", []))
    incompatible_count = sum(1 for plan_item in all_plans if not plan_item.get("compatible", True))
    try:
        plans_list = plans.filter_plans(all_plans, plan_filter)
    except ValueError as exc:
        raise UsageError(str(exc)) from exc
    if limit is not None:
        if limit < 0:
            raise UsageError("--limit must be non-negative")
        plans_list = plans_list[:limit]
    snapshot["plans"] = plans_list
    skip_output = False
    if export_path:
        payload = json_line(snapshot)
        output_writers.write_plain_output(export_path, payload)
        if export_path == "-":
            skip_output = True
    failed = int(bool(strict and incompatible_count))
    if json_output:
        if not skip_output:
            emit_json(snapshot)
        return failed
    if not skip_output:
        rich_print(formatters.format_plan_snapshot(snapshot))
    if failed:
        rich_print(
            render_report_payload(
                "Plan Cache Check Failed",
                [
                    section_payload(
                        "Summary",
                        rows=[
                            ("Incompatible plans", incompatible_count),
                            ("Evaluated plans", len(all_plans)),
                        ],
                    )
                ],
            )
        )
    return failed

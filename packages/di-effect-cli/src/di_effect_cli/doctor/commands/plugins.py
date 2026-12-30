"""Doctor plugins command.

Responsibility: Declare the plugins command of the doctor CLI.
Usage: Registered by the doctor app builder.
Boundary: Does not implement plugin inspection logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Annotated

from cyclopts import App
from cyclopts import Parameter

import di_effect_cli.doctor.extensions.inspection as plugins
from di_effect_cli.console import rich_print
from di_effect_cli.doctor.output.serializers import emit_json
from di_effect_cli.doctor.runtime.constants import RESERVED_COMMANDS
from di_effect_cli.report import render_report_payload
from di_effect_cli.report import section_payload

# ============================================================================
# Public API
# ============================================================================


def register_plugins_command(doctor: App) -> None:
    """Register the plugins command with the doctor CLI."""
    doctor.command(plugins_command, name="plugins")


def plugins_command(
    *,
    json_output: Annotated[
        bool, Parameter(name="--json", help="Emit plugin load status as JSON")
    ] = False,
    verbose: Annotated[
        bool,
        Parameter(name="--verbose", help="Include entry point and distribution details."),
    ] = False,
    strict: Annotated[
        bool,
        Parameter(
            name=["--strict", "--check"],
            help="Exit non-zero when any plugin fails to load or is invalid.",
        ),
    ] = False,
) -> int:
    """Inspect CLI plugin registration status."""
    cache_ctx = plugins.resolve_plugins_cache_context()
    fingerprint = plugins.compute_plugins_fingerprint() if cache_ctx else None
    if strict and cache_ctx and fingerprint and plugins.plugins_cache_hit(cache_ctx, fingerprint):
        if json_output:
            emit_json({"plugins": [], "cache": "hit"})
        else:
            rich_print(
                render_report_payload(
                    "Plugin Inspection",
                    [section_payload("Result", body=["CLI plugins cache hit; skipping."])],
                )
            )
        return 0
    infos = plugins.inspect_plugins(reserved=RESERVED_COMMANDS)
    payload = [info.to_dict(verbose=verbose or strict) for info in infos]
    failures = [
        info
        for info in infos
        if info.status in ("error", "invalid", "reserved") or info.manifest_errors
    ]
    failed = int(bool(strict and failures))
    if strict:
        plugins.write_plugin_snapshot(payload)
    if cache_ctx and fingerprint:
        plugins.update_plugins_cache(cache_ctx, fingerprint, ok=not failures)
    if json_output:
        emit_json({"plugins": payload})
        return failed
    rich_print(_render_plugins_report(payload, verbose=verbose, failures=failures))
    if failed:
        rich_print(
            render_report_payload(
                "Plugin check failed.",
                [section_payload("Summary", rows=[("Failures", len(failures))])],
            )
        )
    return failed


# ============================================================================
# Private Helpers
# ============================================================================


def _render_plugins_report(payload: list, *, verbose: bool, failures: list) -> str:
    status_counts = {}
    for item in payload:
        status = str(item.get("status") or "unknown")
        status_counts[status] = status_counts.get(status, 0) + 1
    sections = [
        section_payload(
            "Summary",
            rows=[
                ("Plugins", len(payload)),
                ("Failures", len(failures)),
                (
                    "Statuses",
                    ", ".join([f"{name}={status_counts[name]}" for name in sorted(status_counts)])
                    if status_counts
                    else "-",
                ),
            ],
        )
    ]
    if not payload:
        sections.append(section_payload("Plugins", body=["No plugins discovered."]))
        return render_report_payload("Plugin Inspection", sections)
    sections.append(
        section_payload(
            "Plugins",
            bullets=[_format_plugin_summary(item) for item in payload],
        )
    )
    if verbose:
        for item in payload:
            rows = [
                ("Status", item.get("status") or "-"),
                ("Message", item.get("message") or "-"),
            ]
            if item.get("entrypoint"):
                rows.append(("Entrypoint", item.get("entrypoint")))
            dist = item.get("distribution")
            version = item.get("version")
            distribution = (
                "{} {}".format(dist or "unknown", version or "unknown").strip()
                if dist or version
                else "-"
            )
            if distribution != "-":
                rows.append(("Distribution", distribution))
            bullets = [
                "manifest.{}: {}".format(err.get("field"), err.get("message"))
                for err in item.get("manifest_errors") or []
            ]
            sections.append(
                section_payload("Plugin {}".format(item.get("name")), rows=rows, bullets=bullets)
            )
    return render_report_payload("Plugin Inspection", sections)


def _format_plugin_summary(item: dict) -> str:
    message = item.get("message")
    suffix = f" ({message})" if message else ""
    return f"{item.get('name')}: {item.get('status')}{suffix}"

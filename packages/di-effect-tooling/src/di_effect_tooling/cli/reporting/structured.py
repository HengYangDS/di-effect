"""Structured report emission helpers.

Responsibility: emit rendered reports while preserving structured payload fields.
Usage: import from CLI surfaces that expose both human-facing and JSON report output.
Boundary: report payload emission only; no CLI parsing, filesystem access, or process execution.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report_payload

# ============================================================================
# Public API
# ============================================================================


def emit_structured_report(
    title: str,
    sections: Sequence[dict[str, object]],
    *,
    report_type: str,
    level: str = 'info',
    stream: object | None = None,
    flush: bool = True,
) -> None:
    """Emit one rendered report while preserving its structured payload fields."""
    emit_report(
        render_report_payload(title, sections),
        stream=stream,
        level=level,
        flush=flush,
        report_type=report_type,
        report_title=title,
        report_sections=sections,
    )

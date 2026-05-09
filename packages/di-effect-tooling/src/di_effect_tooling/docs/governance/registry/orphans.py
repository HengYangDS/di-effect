"""Documentation registry-orphans governance runtime.

Responsibility: detect tracked Markdown files that are missing from the DocOS registry.
Usage: imported by ``di_effect_tooling.docs.checks.commands.governance`` and focused package tests.
Boundary: orphan detection plus report emission only; CLI parsing stays in the family command surface.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.repo.docs.governance.registry.orphans import DEFAULT_ZONES
from di_effect_tooling.repo.docs.governance.registry.orphans import find_orphans
from di_effect_tooling.repo.docs.governance.registry.orphans import load_registry_paths
from di_effect_tooling.repo.docs.governance.registry.orphans import orphan_report_sections
from di_effect_tooling.repo.docs.governance.registry.orphans import render_orphan_report

# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute the orphan-markdown workflow."""
    registry_path = Path(str(args.registry))
    if not registry_path.is_file():
        emit_check_skip('Doc orphan check', reason=f'registry not found at {registry_path}')
        return 0

    registered = load_registry_paths(registry_path)
    zones = tuple(args.zones) if args.zones else DEFAULT_ZONES
    orphans = find_orphans(zones, registered)

    if not orphans:
        emit_check_success(
            'Doc orphan check',
            detail=f'all markdown files are registered ({len(registered)} entries)',
        )
        return 0

    report_sections = orphan_report_sections(
        zones=zones,
        registered=registered,
        orphans=orphans,
    )
    emit_report(
        render_orphan_report(
            zones=zones,
            registered=registered,
            orphans=orphans,
        ),
        level='error',
        report_type='doc_orphan',
        report_title='Doc Orphan Check',
        report_sections=report_sections,
    )
    return 1

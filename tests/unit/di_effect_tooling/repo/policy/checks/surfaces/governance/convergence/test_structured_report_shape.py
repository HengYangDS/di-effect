"""Tests for structured-report convergence shape detection."""

# ============================================================================
# Imports
# ============================================================================

import ast

import di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape_categories as module

# ============================================================================
# Tests
# ============================================================================


def test_direct_structured_report_emission_is_shape_copy() -> None:
    source = (
        'from di_effect_tooling.cli.reporting.output import emit_report\n'
        'from di_effect_tooling.cli.reporting.presentation import render_report_payload\n'
        'def run():\n'
        '    emit_report(render_report_payload("Demo", []))\n'
    )

    categories = module.module_shape_categories(
        'packages/di-effect-tooling/src/di_effect_tooling/tools/direct_report.py',
        ast.parse(source),
        source,
    )

    assert 'direct_structured_report_emission_copies' in categories


def test_structured_report_owner_may_emit_rendered_payload() -> None:
    source = (
        'from di_effect_tooling.cli.reporting.output import emit_report\n'
        'from di_effect_tooling.cli.reporting.presentation import render_report_payload\n'
        'def emit_structured_report(title, sections):\n'
        '    emit_report(render_report_payload(title, sections))\n'
    )

    categories = module.module_shape_categories(
        'packages/di-effect-tooling/src/di_effect_tooling/cli/reporting/structured.py',
        ast.parse(source),
        source,
    )

    assert 'direct_structured_report_emission_copies' not in categories

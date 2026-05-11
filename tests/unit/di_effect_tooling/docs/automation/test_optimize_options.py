"""Tests for docs auto-optimization option normalization."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_tooling.docs.automation.optimize.options import resolve_auto_optimization_options
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_resolve_auto_optimization_options_rejects_missing_fields() -> None:
    with pytest.raises(TypeError, match='missing required field'):
        resolve_auto_optimization_options(
            TestNamespace(
                paths=[],
                base=None,
                head=None,
                apply=True,
            )
        )


def test_resolve_auto_optimization_options_rejects_non_boolean_flags() -> None:
    with pytest.raises(TypeError, match='compare_cache must be bool'):
        resolve_auto_optimization_options(
            TestNamespace(
                paths=[],
                base=None,
                head=None,
                apply=True,
                checks=True,
                lint_checks=True,
                optimize_markdown=True,
                optimize_mermaid=True,
                run_workflow=True,
                workflow_skip_likec4=True,
                compare_cache='yes',
                max_warnings=0,
                max_workflow_seconds=None,
                fallback_full_scope=False,
                fail_on_unfixed=False,
                report_path='var/reports/docs-optimize.json',
            )
        )

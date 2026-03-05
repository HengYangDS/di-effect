"""Tests for scripts.maintenance.generate_governance_scorecard."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import generate_governance_scorecard as module

# ============================================================================
# Tests
# ============================================================================


def test_section_score_penalizes_violations():
    score = module._section_score(  # noqa: SLF001
        {'summary': {'violations': 3, 'violating_files': 2, 'would_update_files': 1}}
    )
    assert score < 100
    assert score >= 0


def test_mapping_score_uses_coverage_and_check_ratio():
    score = module._mapping_score(  # noqa: SLF001
        {
            'summary': {
                'total_policies': 10,
                'mapping_coverage_pct': 90.0,
                'policies_with_checks': 8,
            }
        }
    )
    assert score == 87.0


def test_build_payload_marks_review_on_regression():
    payload = module._build_payload(  # noqa: SLF001
        section_atlas={
            'summary': {'violations': 0, 'violating_files': 0},
            'trend': {'has_regression': True},
        },
        doc_metrics={'quality_indicators': {'documentation_health': 100}},
        mapping_payload={
            'summary': {
                'total_policies': 1,
                'mapping_coverage_pct': 100,
                'policies_with_checks': 1,
            }
        },
        minimum_score=95,
        weights={'section': 40, 'doc': 30, 'mapping': 30},
    )
    assert payload['scores']['status'] == 'review'

"""Tests for module-layout section ordering."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.module_layout.normalization.sections.ordering import reorder_sections

# ============================================================================
# Tests
# ============================================================================


def test_reorder_sections_rejects_retired_proof_section_names() -> None:
    schema = {
        'contexts': {
            'test': {
                'order': ['Test Data', 'Tests', 'Private Helpers'],
                'allow_unknown': False,
            }
        }
    }

    sections, issues = reorder_sections(
        [
            ('Compatibility Surface', ['VALUE = object()']),
            ('Direct Delegations', ['def helper():', '    return VALUE']),
        ],
        'test',
        schema,
    )

    assert sections == [
        ('Compatibility Surface', ['VALUE = object()']),
        ('Direct Delegations', ['def helper():', '    return VALUE']),
    ]
    assert issues == [
        'Unknown section "Compatibility Surface" for context "test"',
        'Unknown section "Direct Delegations" for context "test"',
    ]

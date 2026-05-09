"""Tests for di_effect_tooling.repo.openspec_change.routing."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.openspec_change.metadata.capabilities import (
    MODIFIED_CAPABILITIES_SECTION,
)
from di_effect_tooling.repo.openspec_change.metadata.capabilities import NEW_CAPABILITIES_SECTION
from di_effect_tooling.repo.openspec_change.model.proposal_contract.parsing import (
    parse_proposal_capability_sections,
)

# ============================================================================
# Tests
# ============================================================================


def test_parse_proposal_capability_sections_returns_structured_entries() -> None:
    sections, seen_titles, errors = parse_proposal_capability_sections(
        '\n'.join(
            [
                '## Capabilities',
                '',
                f'### {NEW_CAPABILITIES_SECTION}',
                'None.',
                '',
                f'### {MODIFIED_CAPABILITIES_SECTION}',
                '- `openspec-validation`: change=demo proof; facet:surface=docs,schema; facet:lifecycle=validation',
                '',
            ]
        )
    )

    assert errors == ()
    assert seen_titles == (NEW_CAPABILITIES_SECTION, MODIFIED_CAPABILITIES_SECTION)
    entry = sections[MODIFIED_CAPABILITIES_SECTION][0]
    assert entry.capability == 'openspec-validation'
    assert entry.change == 'demo proof'
    assert entry.dynamic_facets == {
        'surface': ('docs', 'schema'),
        'lifecycle': ('validation',),
    }

"""Tests for di_effect_tooling.repo.openspec_change.model.proposal_contract."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import patch

import di_effect_tooling.repo.openspec_change.model.proposal_contract.parsing as parsing_module
import di_effect_tooling.repo.openspec_change.model.proposal_contract.reading as reading_module
import di_effect_tooling.repo.openspec_change.model.proposal_contract.validation as validation_module
from di_effect_tooling.repo.openspec_change.metadata.capabilities import (
    MODIFIED_CAPABILITIES_SECTION,
)
from di_effect_tooling.repo.openspec_change.metadata.capabilities import NEW_CAPABILITIES_SECTION
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _proposal_text(
    *,
    new_lines: object = None,
    modified_lines: object = None,
) -> str:
    new_lines = list(new_lines or ['None.'])
    modified_lines = list(modified_lines or ['None.'])
    return '\n'.join(
        [
            '# Proposal: Demo Change',
            '',
            '## Why',
            '',
            'Demo.',
            '',
            '## What Changes',
            '',
            'Demo.',
            '',
            '## Capabilities',
            '',
            f'### {NEW_CAPABILITIES_SECTION}',
            *new_lines,
            '',
            f'### {MODIFIED_CAPABILITIES_SECTION}',
            *modified_lines,
            '',
            '## Impact',
            '',
            'Demo.',
            '',
        ]
    )


# ============================================================================
# Tests
# ============================================================================


def test_read_proposal_capability_contract_returns_empty_contract_when_missing_file(
    tmp_path: Path,
) -> None:
    contract = reading_module.read_proposal_capability_contract(tmp_path / 'proposal.md')

    assert contract.exists is False
    assert contract.sections == {
        NEW_CAPABILITIES_SECTION: (),
        MODIFIED_CAPABILITIES_SECTION: (),
    }
    assert contract.section_capabilities == {
        NEW_CAPABILITIES_SECTION: (),
        MODIFIED_CAPABILITIES_SECTION: (),
    }
    assert contract.seen_titles == ()
    assert contract.issues == ()


def test_read_proposal_capability_contract_collects_metadata_and_facet_issues(
    tmp_path: Path,
) -> None:
    proposal_path = tmp_path / 'proposal.md'
    write_text_fixture(
        proposal_path,
        _proposal_text(
            modified_lines=[
                '- `quality`: subject=proof-runtime; reuse=extend; facet:unknown-axis=demo'
            ]
        ),
    )

    contract = reading_module.read_proposal_capability_contract(proposal_path)

    assert contract.exists is True
    assert contract.section_capabilities[MODIFIED_CAPABILITIES_SECTION] == ('quality',)
    assert 'modified capability `quality` missing `change=` metadata' in contract.issues
    assert any(
        issue.startswith('capability `quality` has invalid dynamic facet metadata:')
        for issue in contract.issues
    )


def test_read_proposal_capability_contract_reports_missing_sections_and_parse_errors(
    tmp_path: Path,
) -> None:
    proposal_path = tmp_path / 'proposal.md'
    write_text_fixture(
        proposal_path,
        '\n'.join(
            [
                '# Proposal: Demo Change',
                '',
                '## Capabilities',
                '',
                f'### {MODIFIED_CAPABILITIES_SECTION}',
                '- Not_Valid',
                '',
            ]
        ),
    )

    contract = reading_module.read_proposal_capability_contract(proposal_path)

    assert (
        f'proposal.md {MODIFIED_CAPABILITIES_SECTION}: invalid capability bullet: - Not_Valid'
        in contract.issues
    )
    assert f'proposal.md missing {NEW_CAPABILITIES_SECTION} section' in contract.issues


def test_read_proposal_capability_contract_reports_retired_via_without_escape_hatch(
    tmp_path: Path,
) -> None:
    proposal_path = tmp_path / 'proposal.md'
    write_text_fixture(
        proposal_path,
        _proposal_text(
            modified_lines=[
                '- `quality`: subject=proof-runtime; reuse=extend; via=proof-baseline; '
                'change=demo update'
            ]
        ),
    )

    contract = reading_module.read_proposal_capability_contract(proposal_path)

    assert any('uses retired `via=` metadata' in issue for issue in contract.issues)


def test_read_proposal_capability_contract_merges_wrapped_metadata_lines(
    tmp_path: Path,
) -> None:
    proposal_path = tmp_path / 'proposal.md'
    write_text_fixture(
        proposal_path,
        _proposal_text(
            modified_lines=[
                '- `runtime-readiness`: subject=retired-work-tracking-docstrings; reuse=reuse;',
                '  change=keep local compatibility-provider admin-recovery helper documentation aligned with',
                '  the live pydoclint contract',
            ]
        ),
    )

    contract = reading_module.read_proposal_capability_contract(proposal_path)

    assert contract.section_capabilities[MODIFIED_CAPABILITIES_SECTION] == ('runtime-readiness',)
    assert contract.issues == ()


def test_read_proposal_capability_contract_can_require_facet_coverage(
    tmp_path: Path,
) -> None:
    proposal_path = tmp_path / 'proposal.md'
    write_text_fixture(
        proposal_path,
        _proposal_text(
            modified_lines=[
                '- `quality`: subject=proof-runtime; reuse=extend; change=demo update; '
                'facet:lifecycle=validation'
            ]
        ),
    )

    contract = reading_module.read_proposal_capability_contract(
        proposal_path,
        require_facet_coverage=True,
    )

    assert (
        'capability `quality` must declare dynamic facet metadata for required coverage axis `surface`'
        in contract.issues
    )
    assert (
        'capability `quality` must declare dynamic facet metadata for one authority coverage axis '
        'from: authority, support_status, backend_boundary'
    ) in contract.issues


def test_read_proposal_capability_contract_accepts_complete_required_facet_coverage(
    tmp_path: Path,
) -> None:
    proposal_path = tmp_path / 'proposal.md'
    write_text_fixture(
        proposal_path,
        _proposal_text(
            modified_lines=[
                '- `quality`: subject=proof-runtime; reuse=extend; change=demo update; '
                'facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local'
            ]
        ),
    )

    contract = reading_module.read_proposal_capability_contract(
        proposal_path,
        require_facet_coverage=True,
    )

    assert contract.issues == ()


def test_read_proposal_capability_contract_keeps_parsed_sections_when_facet_policy_is_invalid(
    tmp_path: Path,
) -> None:
    proposal_path = tmp_path / 'proposal.md'
    write_text_fixture(
        proposal_path,
        _proposal_text(modified_lines=['- `quality`: subject=proof-runtime; reuse=extend']),
    )

    with patch.object(validation_module, 'load_dynamic_facet_axes', side_effect=ValueError('boom')):
        contract = reading_module.read_proposal_capability_contract(proposal_path)

    assert contract.section_capabilities[MODIFIED_CAPABILITIES_SECTION] == ('quality',)
    assert 'modified capability `quality` missing `change=` metadata' in contract.issues
    assert 'proposal.md dynamic facet policy invalid: boom' in contract.issues


def test_parse_dynamic_facet_metadata_keeps_unique_ordered_values() -> None:
    metadata = (
        'facet:surface=docs,mcp,docs; '
        'facet:execution=host,container,host; '
        'facet:authority=official,repo-local,official'
    )

    parsed = parsing_module.parse_dynamic_facet_metadata(metadata)

    assert parsed == {
        'surface': ('docs', 'mcp'),
        'execution': ('host', 'container'),
        'authority': ('official', 'repo-local'),
    }


def test_parse_dynamic_facet_metadata_docstring_does_not_call_active_facets_optional() -> None:
    docstring = parsing_module.parse_dynamic_facet_metadata.__doc__ or ''

    assert 'optional' not in docstring.lower()

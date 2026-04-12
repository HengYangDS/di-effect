"""Tests for di_effect_tooling.repo.openspec_proposal_contract."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import patch

import di_effect_tooling.repo.openspec_proposal_contract as module
from di_effect_tooling.repo.openspec_proposal_metadata import MODIFIED_CAPABILITIES_SECTION
from di_effect_tooling.repo.openspec_proposal_metadata import NEW_CAPABILITIES_SECTION

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _proposal_text(
    *,
    new_lines=None,
    modified_lines=None,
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
            '### {0}'.format(NEW_CAPABILITIES_SECTION),
            *new_lines,
            '',
            '### {0}'.format(MODIFIED_CAPABILITIES_SECTION),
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
    contract = module.read_proposal_capability_contract(tmp_path / 'proposal.md')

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
    _write(
        proposal_path,
        _proposal_text(
            modified_lines=[
                '- `quality`: subject=proof-runtime; reuse=extend; facet:unknown-axis=demo'
            ]
        ),
    )

    contract = module.read_proposal_capability_contract(proposal_path)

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
    _write(
        proposal_path,
        '\n'.join(
            [
                '# Proposal: Demo Change',
                '',
                '## Capabilities',
                '',
                '### {0}'.format(MODIFIED_CAPABILITIES_SECTION),
                '- Not_Valid',
                '',
            ]
        ),
    )

    contract = module.read_proposal_capability_contract(proposal_path)

    assert (
        'proposal.md {0}: invalid capability bullet: - Not_Valid'.format(
            MODIFIED_CAPABILITIES_SECTION
        )
        in contract.issues
    )
    assert 'proposal.md missing {0} section'.format(NEW_CAPABILITIES_SECTION) in contract.issues


def test_read_proposal_capability_contract_reports_legacy_via_without_escape_hatch(
    tmp_path: Path,
) -> None:
    proposal_path = tmp_path / 'proposal.md'
    _write(
        proposal_path,
        _proposal_text(
            modified_lines=[
                '- `quality`: subject=proof-runtime; reuse=extend; via=proof-baseline; '
                'change=demo update'
            ]
        ),
    )

    contract = module.read_proposal_capability_contract(proposal_path)

    assert any('uses legacy `via=` metadata' in issue for issue in contract.issues)


def test_read_proposal_capability_contract_merges_wrapped_metadata_lines(
    tmp_path: Path,
) -> None:
    proposal_path = tmp_path / 'proposal.md'
    _write(
        proposal_path,
        _proposal_text(
            modified_lines=[
                '- `runtime-readiness`: subject=youtrack-admin-recovery-docstrings; reuse=reuse;',
                '  change=keep local YouTrack admin-recovery helper documentation aligned with',
                '  the live pydoclint contract',
            ]
        ),
    )

    contract = module.read_proposal_capability_contract(proposal_path)

    assert contract.section_capabilities[MODIFIED_CAPABILITIES_SECTION] == ('runtime-readiness',)
    assert contract.issues == ()


def test_read_proposal_capability_contract_keeps_parsed_sections_when_facet_policy_is_invalid(
    tmp_path: Path,
) -> None:
    proposal_path = tmp_path / 'proposal.md'
    _write(
        proposal_path,
        _proposal_text(modified_lines=['- `quality`: subject=proof-runtime; reuse=extend']),
    )

    with patch.object(module, 'load_dynamic_facet_axes', side_effect=ValueError('boom')):
        contract = module.read_proposal_capability_contract(proposal_path)

    assert contract.section_capabilities[MODIFIED_CAPABILITIES_SECTION] == ('quality',)
    assert 'modified capability `quality` missing `change=` metadata' in contract.issues
    assert 'proposal.md dynamic facet policy invalid: boom' in contract.issues

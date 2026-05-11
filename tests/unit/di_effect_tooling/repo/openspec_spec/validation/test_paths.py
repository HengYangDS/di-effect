"""Tests for OpenSpec validation path owner."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.openspec_spec.validation.paths as module
from di_effect_tooling.repo.openspec_spec.validation.findings import OPENSPEC_SPEC_FINDING_LAYOUT

# ============================================================================
# Tests
# ============================================================================


def test_layout_issue_for_openspec_markdown_accepts_capability_design_doc() -> None:
    assert (
        module.layout_issue_for_openspec_markdown('openspec/specs/change-lifecycle/design.md') == ''
    )


def test_layout_issue_for_openspec_markdown_rejects_spec_archive_path() -> None:
    issue = module.layout_issue_for_openspec_markdown('openspec/specs/archive/old/spec.md')
    finding = module.layout_finding_for_openspec_markdown('openspec/specs/archive/old/spec.md')

    assert 'invalid spec location' in issue
    assert finding is not None
    assert finding.category == OPENSPEC_SPEC_FINDING_LAYOUT
    assert finding.code == 'invalid_spec_location'


def test_layout_issue_for_openspec_markdown_rejects_active_subdir() -> None:
    issue = module.layout_issue_for_openspec_markdown('openspec/changes/active/demo/proposal.md')

    assert 'invalid change location' in issue

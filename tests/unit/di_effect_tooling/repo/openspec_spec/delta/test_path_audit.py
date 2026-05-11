"""Tests for di_effect_tooling.repo.openspec_spec.delta.path_audit."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_spec.delta.path_audit as module
from di_effect_tooling.repo.openspec_spec.validation.findings import OPENSPEC_SPEC_FINDING_LAYOUT
from di_effect_tooling.repo.openspec_spec.validation.findings import OPENSPEC_SPEC_FINDING_LIVE_SPEC
from tests._factories import write_text_fixture

# ============================================================================
# Tests
# ============================================================================


def test_audit_openspec_markdown_path_reports_live_spec_findings(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'change-lifecycle' / 'spec.md',
        '# Spec\n\n## Requirements\n\n### Requirement: Demo\nThe system MUST do x.\n',
    )

    audit = module.audit_openspec_markdown_path(
        tmp_path,
        'openspec/specs/change-lifecycle/spec.md',
    )

    assert audit.relative_path == 'openspec/specs/change-lifecycle/spec.md'
    assert OPENSPEC_SPEC_FINDING_LIVE_SPEC in [finding.category for finding in audit.findings]
    assert any('missing required ## Purpose section.' in issue for issue in audit.issues)


def test_audit_openspec_markdown_path_reports_layout_findings(tmp_path: Path) -> None:
    audit = module.audit_openspec_markdown_path(
        tmp_path,
        'openspec/specs/archive/old/spec.md',
    )

    assert len(audit.findings) == 1
    assert audit.findings[0].category == OPENSPEC_SPEC_FINDING_LAYOUT
    assert audit.findings[0].code == 'invalid_spec_location'


def test_audit_openspec_markdown_paths_skips_archive_entries(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'change-lifecycle' / 'spec.md',
        '# Spec\n\n## Purpose\nok\n\n## Requirements\n\n'
        '### Requirement: Demo\nThe system MUST do x.\n\n'
        '#### Scenario: Demo\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )

    audits = module.audit_openspec_markdown_paths(
        tmp_path,
        (
            'packages/demo.py',
            'openspec/changes/archive/2026-03/old-change/proposal.md',
            'openspec/specs/change-lifecycle/spec.md',
        ),
    )

    assert [audit.relative_path for audit in audits] == ['openspec/specs/change-lifecycle/spec.md']

"""Tests for OpenSpec validation checks owner."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.openspec_spec.validation.checks as module
from di_effect_tooling.repo.openspec_spec.validation.findings import (
    OPENSPEC_SPEC_FINDING_DELTA_SPEC,
)
from di_effect_tooling.repo.openspec_spec.validation.findings import OPENSPEC_SPEC_FINDING_LIVE_SPEC
from di_effect_tooling.repo.openspec_spec.validation.findings import (
    OPENSPEC_SPEC_FINDING_REQUIREMENT,
)

# ============================================================================
# Tests
# ============================================================================


def test_validate_delta_spec_reports_missing_delta_sections() -> None:
    text = '# Delta for Test\n\n## Summary\nx\n'

    issues = module.validate_delta_spec('openspec/changes/demo/specs/test/spec.md', text)
    findings = module.validate_delta_spec_findings(
        'openspec/changes/demo/specs/test/spec.md',
        text,
    )

    assert any('ADDED/MODIFIED/REMOVED/RENAMED' in issue for issue in issues)
    assert findings[0].category == OPENSPEC_SPEC_FINDING_DELTA_SPEC
    assert findings[0].code == 'missing_delta_sections'


def test_validate_delta_spec_accepts_renamed_requirements() -> None:
    text = (
        '# Delta for Test\n\n## RENAMED Requirements\n\n'
        '### Requirement: Old Name\n- FROM: Old Name\n- TO: New Name\n'
    )

    assert module.validate_delta_spec('openspec/changes/demo/specs/test/spec.md', text) == ()


def test_validate_delta_spec_reports_missing_rename_markers() -> None:
    text = (
        '# Delta for Test\n\n## RENAMED Requirements\n\n'
        '### Requirement: Old Name\n- FROM: Old Name\n'
    )

    issues = module.validate_delta_spec('openspec/changes/demo/specs/test/spec.md', text)

    assert any('both - FROM: and - TO:' in issue for issue in issues)


def test_validate_delta_spec_reports_missing_modal_verb() -> None:
    text = (
        '# Delta for Test\n\n## MODIFIED Requirements\n\n'
        '### Requirement: Existing\nThe system changes behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n'
    )

    issues = module.validate_delta_spec('openspec/changes/demo/specs/test/spec.md', text)
    findings = module.validate_delta_spec_findings(
        'openspec/changes/demo/specs/test/spec.md',
        text,
    )

    assert any('must contain MUST or SHALL' in issue for issue in issues)
    assert findings[0].category == OPENSPEC_SPEC_FINDING_REQUIREMENT
    assert findings[0].code == 'missing_modal_verb'


def test_validate_delta_spec_reports_missing_scenario_for_modified_requirement() -> None:
    text = (
        '# Delta for Test\n\n## MODIFIED Requirements\n\n'
        '### Requirement: Existing\nThe system MUST change behavior.\n'
    )

    issues = module.validate_delta_spec('openspec/changes/demo/specs/test/spec.md', text)

    assert any('missing a #### Scenario:' in issue for issue in issues)


def test_validate_live_capability_spec_reports_missing_purpose() -> None:
    text = '# Spec\n\n## Requirements\n\n### Requirement: Foo\nThe system MUST do x.\n\n#### Scenario: Bar\n- GIVEN x\n'

    issues = module.validate_live_capability_spec('openspec/specs/test/spec.md', text)
    findings = module.validate_live_capability_spec_findings(
        'openspec/specs/test/spec.md',
        text,
    )

    assert any('missing required ## Purpose section.' in issue for issue in issues)
    assert findings[0].category == OPENSPEC_SPEC_FINDING_LIVE_SPEC
    assert findings[0].code == 'missing_purpose_section'


def test_validate_live_capability_spec_passes_valid_shape() -> None:
    text = (
        '# Spec\n\n## Purpose\n\nx\n\n## Requirements\n\n'
        '### Requirement: Foo\nThe system MUST do x.\n\n'
        '#### Scenario: Bar\n- GIVEN x\n- WHEN y\n- THEN z\n'
    )

    assert module.validate_live_capability_spec('openspec/specs/test/spec.md', text) == ()


def test_extract_purpose_section_text_normalizes_blank_lines_and_breaks() -> None:
    text = '# Spec\n\n## Purpose\n\n---\nAlpha line\n\nBeta line\n\n## Requirements\n\n'

    assert module.extract_purpose_section_text(text) == 'Alpha line Beta line'

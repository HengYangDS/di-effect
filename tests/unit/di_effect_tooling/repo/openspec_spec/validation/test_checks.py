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
from di_effect_tooling.repo.openspec_spec.validation.findings import OPENSPEC_SPEC_FINDING_TOPOLOGY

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


def test_validate_live_spec_topology_reports_duplicate_and_blank_headings() -> None:
    text = (
        '# Spec\n\n## Purpose\n\nx\n\n## Requirements\n\n'
        '### Requirement: Foo\nThe system MUST do x.\n\n'
        '#### Scenario:\n- GIVEN x\n'
        '#### Scenario: Repeat\n- GIVEN x\n'
        '#### Scenario: Repeat\n- GIVEN x\n'
        '### Requirement: Foo\nThe system MUST do y.\n\n'
        '#### Scenario: Other\n- GIVEN y\n'
    )

    findings = module.validate_live_spec_topology_findings((('openspec/specs/demo/spec.md', text),))
    issues = module.validate_live_spec_topology((('openspec/specs/demo/spec.md', text),))

    assert {finding.code for finding in findings} == {
        'blank_scenario_heading',
        'duplicate_requirement_heading',
        'duplicate_scenario_heading',
    }
    assert all(finding.category == OPENSPEC_SPEC_FINDING_TOPOLOGY for finding in findings)
    assert any('blank scenario heading' in issue for issue in issues)
    assert any('duplicate requirement heading `Foo`' in issue for issue in issues)
    assert any('duplicate scenario heading `Repeat`' in issue for issue in issues)


def test_validate_live_spec_topology_reports_cross_capability_duplicate_scenarios() -> None:
    alpha = (
        '# Spec\n\n## Purpose\n\nx\n\n## Requirements\n\n'
        '### Requirement: Alpha\nThe system MUST do x.\n\n'
        '#### Scenario: Shared\n- GIVEN x\n'
    )
    beta = (
        '# Spec\n\n## Purpose\n\ny\n\n## Requirements\n\n'
        '### Requirement: Beta\nThe system MUST do y.\n\n'
        '#### Scenario: Shared\n- GIVEN y\n'
    )

    findings = module.validate_live_spec_topology_findings(
        (
            ('openspec/specs/alpha/spec.md', alpha),
            ('openspec/specs/beta/spec.md', beta),
        )
    )

    assert [finding.code for finding in findings] == [
        'cross_capability_duplicate_scenario_heading',
        'cross_capability_duplicate_scenario_heading',
    ]
    assert {finding.relative_path for finding in findings} == {
        'openspec/specs/alpha/spec.md',
        'openspec/specs/beta/spec.md',
    }


def test_validate_live_spec_topology_reports_requirement_anchor_collisions() -> None:
    text = (
        '# Spec\n\n## Purpose\n\nx\n\n## Requirements\n\n'
        '### Requirement: Foo Bar\nThe system MUST do x.\n\n'
        '#### Scenario: Alpha\n- GIVEN x\n'
        '### Requirement: foo-bar\nThe system MUST do y.\n\n'
        '#### Scenario: Beta\n- GIVEN y\n'
    )

    findings = module.validate_live_spec_topology_findings((('openspec/specs/demo/spec.md', text),))

    assert [finding.code for finding in findings] == ['requirement_anchor_collision']
    assert 'same anchor `foo-bar`' in findings[0].message
    assert '`Foo Bar`' in findings[0].message
    assert '`foo-bar`' in findings[0].message


def test_validate_live_spec_topology_reports_scenario_anchor_collisions() -> None:
    alpha = (
        '# Spec\n\n## Purpose\n\nx\n\n## Requirements\n\n'
        '### Requirement: Alpha\nThe system MUST do x.\n\n'
        '#### Scenario: Shared Path\n- GIVEN x\n'
    )
    beta = (
        '# Spec\n\n## Purpose\n\ny\n\n## Requirements\n\n'
        '### Requirement: Beta\nThe system MUST do y.\n\n'
        '#### Scenario: shared-path\n- GIVEN y\n'
    )

    findings = module.validate_live_spec_topology_findings(
        (
            ('openspec/specs/alpha/spec.md', alpha),
            ('openspec/specs/beta/spec.md', beta),
        )
    )

    assert [finding.code for finding in findings] == [
        'scenario_anchor_collision',
        'scenario_anchor_collision',
    ]
    assert all('same anchor `shared-path`' in finding.message for finding in findings)

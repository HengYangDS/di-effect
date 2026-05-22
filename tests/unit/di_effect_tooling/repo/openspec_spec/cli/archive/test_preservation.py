"""Tests for OpenSpec archive scenario preservation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_spec.cli.archive.preservation as preservation

# ============================================================================
# Tests
# ============================================================================


def test_preserve_modified_requirement_scenarios_restores_unrelated_scenarios() -> None:
    before = (
        '# Spec\n\n'
        '## Requirements\n\n'
        '### Requirement: Demo\n\n'
        'The system MUST preserve scenarios.\n\n'
        '#### Scenario: existing one\n\n'
        '- GIVEN old one\n'
        '- WHEN archive runs\n'
        '- THEN it remains\n\n'
        '#### Scenario: existing two\n\n'
        '- GIVEN old two\n'
        '- WHEN archive runs\n'
        '- THEN it also remains\n'
    )
    after = (
        '# Spec\n\n'
        '## Requirements\n\n'
        '### Requirement: Demo\n\n'
        'The system MUST preserve scenarios.\n\n'
        '#### Scenario: added three\n\n'
        '- GIVEN new three\n'
        '- WHEN archive runs\n'
        '- THEN it appears\n'
    )
    delta = (
        '## MODIFIED Requirements\n\n'
        '### Requirement: Demo\n\n'
        '#### Scenario: added three\n\n'
        '- GIVEN new three\n'
    )

    updated = preservation.preserve_modified_requirement_scenarios_text(
        before_text=before,
        after_text=after,
        delta_texts=(delta,),
    )

    assert '#### Scenario: existing one' in updated
    assert '#### Scenario: existing two' in updated
    assert updated.index('#### Scenario: existing two') < updated.index(
        '#### Scenario: added three'
    )


def test_preserve_modified_requirement_scenarios_keeps_post_archive_scenario_updates() -> None:
    before = '### Requirement: Demo\n\n#### Scenario: existing one\n\n- THEN old wording\n'
    after = '### Requirement: Demo\n\n#### Scenario: existing one\n\n- THEN new wording\n'
    delta = (
        '## MODIFIED Requirements\n\n'
        '### Requirement: Demo\n\n'
        '#### Scenario: existing one\n\n'
        '- THEN new wording\n'
    )

    updated = preservation.preserve_modified_requirement_scenarios_text(
        before_text=before,
        after_text=after,
        delta_texts=(delta,),
    )

    assert '- THEN new wording' in updated
    assert '- THEN old wording' not in updated


def test_preserve_modified_requirement_scenarios_skips_explicit_removal() -> None:
    before = '### Requirement: Demo\n\n#### Scenario: existing one\n\n- THEN old wording\n'
    after = '### Requirement: Demo\n'
    delta = (
        '## MODIFIED Requirements\n\n'
        '### Requirement: Demo\n\n'
        '## REMOVED Requirements\n\n'
        '### Requirement: Demo\n'
    )

    updated = preservation.preserve_modified_requirement_scenarios_text(
        before_text=before,
        after_text=after,
        delta_texts=(delta,),
    )

    assert updated == after


def test_preserve_archived_modified_requirement_scenarios_updates_live_file(
    tmp_path: Path,
) -> None:
    spec = tmp_path / 'openspec/specs/demo/spec.md'
    spec.parent.mkdir(parents=True)
    before = '### Requirement: Demo\n\n#### Scenario: existing one\n\n- THEN it remains\n'
    spec.write_text('### Requirement: Demo\n', encoding='utf-8')

    changed = preservation.preserve_archived_modified_requirement_scenarios(
        root=tmp_path,
        before_texts={'openspec/specs/demo/spec.md': before},
        delta_texts=('## MODIFIED Requirements\n\n### Requirement: Demo\n',),
    )

    assert changed == ('openspec/specs/demo/spec.md',)
    assert '#### Scenario: existing one' in spec.read_text(encoding='utf-8')

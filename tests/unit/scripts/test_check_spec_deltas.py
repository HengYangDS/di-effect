"""Tests for scripts.checks.check_spec_deltas."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from scripts.checks import check_spec_deltas as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _patch_common(monkeypatch, tmp_path, captured, changed_files):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'git_changed_files', lambda *_a, **_kw: changed_files)
    monkeypatch.setattr(module, 'SPEC_PREFIXES', ('openspec/specs/', 'openspec/changes/'))
    monkeypatch.setattr(module, 'CODE_PREFIXES', ('packages/', 'scripts/'))
    monkeypatch.setattr(module, 'IGNORED_PREFIXES', ())
    monkeypatch.setattr(module, 'emit_line', captured.append)


# ============================================================================
# Tests
# ============================================================================


def test_validate_capability_spec_reports_missing_purpose():
    text = '# Spec\n\n## Requirements\n\n### Requirement: Foo\nThe system MUST do x.\n\n#### Scenario: Bar\n- GIVEN x\n'
    issues = module._validate_capability_spec('openspec/specs/test/spec.md', text)  # noqa: SLF001
    assert any('missing required ## Purpose' in i for i in issues)


def test_validate_capability_spec_passes_valid():
    text = (
        '# Spec\n\n## Purpose\n\nx\n\n## Requirements\n\n'
        '### Requirement: Foo\nThe system MUST do x.\n\n'
        '#### Scenario: Bar\n- GIVEN x\n- WHEN y\n- THEN z\n'
    )
    issues = module._validate_capability_spec('openspec/specs/test/spec.md', text)  # noqa: SLF001
    assert issues == []


def test_validate_capability_spec_reports_missing_scenario():
    text = '# Spec\n\n## Purpose\n\nx\n\n## Requirements\n\n### Requirement: Foo\nThe system MUST do x.\n'
    issues = module._validate_capability_spec('openspec/specs/test/spec.md', text)  # noqa: SLF001
    assert any('no #### Scenario:' in i or 'missing a #### Scenario:' in i for i in issues)


def test_validate_delta_spec_reports_missing_sections():
    text = '# Delta for Test\n\n## Summary\nx\n'
    issues = module._validate_delta_spec('openspec/changes/demo/specs/test/spec.md', text)  # noqa: SLF001
    assert any('ADDED/MODIFIED/REMOVED/RENAMED' in i for i in issues)


def test_validate_delta_spec_passes_with_added():
    text = (
        '# Delta for Test\n\n## ADDED Requirements\n\n'
        '### Requirement: New\nThe system SHALL add x.\n\n'
        '#### Scenario: Successful add\n- GIVEN x\n- WHEN y\n- THEN z\n'
    )
    issues = module._validate_delta_spec('openspec/changes/demo/specs/test/spec.md', text)  # noqa: SLF001
    assert issues == []


def test_validate_delta_spec_passes_with_renamed():
    text = '# Delta for Test\n\n## RENAMED Requirements\n\n### Requirement: Old Name\n- FROM: Old Name\n- TO: New Name\n'
    issues = module._validate_delta_spec('openspec/changes/demo/specs/test/spec.md', text)  # noqa: SLF001
    assert issues == []


def test_validate_delta_spec_reports_missing_rename_markers():
    text = '# Delta for Test\n\n## RENAMED Requirements\n\n### Requirement: Old Name\n- FROM: Old Name\n'
    issues = module._validate_delta_spec('openspec/changes/demo/specs/test/spec.md', text)  # noqa: SLF001
    assert any('both - FROM: and - TO:' in i for i in issues)


def test_validate_delta_spec_reports_requirement_without_must_or_shall():
    text = (
        '# Delta for Test\n\n## MODIFIED Requirements\n\n'
        '### Requirement: Existing\nThe system changes behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n'
    )
    issues = module._validate_delta_spec('openspec/changes/demo/specs/test/spec.md', text)  # noqa: SLF001
    assert any('must contain MUST or SHALL' in i for i in issues)


def test_validate_change_folder_reports_missing_proposal_and_delta(tmp_path):
    folder = tmp_path / 'openspec' / 'changes' / 'demo'
    folder.mkdir(parents=True)
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    (folder / 'tasks.md').write_text('# Tasks\n', encoding='utf-8')
    issues = module._validate_change_folder(folder)  # noqa: SLF001
    assert any('missing required proposal.md' in i for i in issues)
    assert any('missing required spec delta' in i for i in issues)


def test_validate_change_folder_reports_missing_all_required(tmp_path):
    folder = tmp_path / 'openspec' / 'changes' / 'demo'
    folder.mkdir(parents=True)
    issues = module._validate_change_folder(folder)  # noqa: SLF001
    assert len(issues) == 4


def test_validate_change_folder_rejects_noncanonical_root_spec_file(tmp_path):
    folder = tmp_path / 'openspec' / 'changes' / 'demo'
    folder.mkdir(parents=True)
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    (folder / 'proposal.md').write_text('# Proposal\n', encoding='utf-8')
    (folder / 'tasks.md').write_text('# Tasks\n', encoding='utf-8')
    (folder / 'specs' / 'spec.md').parent.mkdir(parents=True, exist_ok=True)
    (folder / 'specs' / 'spec.md').write_text('# Delta\n', encoding='utf-8')

    issues = module._validate_change_folder(folder)  # noqa: SLF001

    assert len(issues) == 1
    assert issues[0].endswith(
        'openspec/changes/demo: missing required spec delta under specs/<capability>/spec.md.'
    )


def test_layout_issue_accepts_capability_design_doc():
    issue = module._layout_issue('openspec/specs/change-lifecycle/design.md')  # noqa: SLF001
    assert issue is None


def test_layout_issue_rejects_spec_archive():
    issue = module._layout_issue('openspec/specs/archive/old/spec.md')  # noqa: SLF001
    assert issue is not None
    assert 'invalid spec location' in issue


def test_layout_issue_rejects_changes_active_subdir():
    issue = module._layout_issue('openspec/changes/active/demo/proposal.md')  # noqa: SLF001
    assert issue is not None
    assert 'invalid change location' in issue


def test_main_passes_with_valid_capability_spec(monkeypatch, tmp_path):
    _write(
        tmp_path / 'openspec/specs/change-lifecycle/spec.md',
        '# Change Lifecycle Specification\n\n## Purpose\n\nx\n\n## Requirements\n\n'
        '### Requirement: Foo\nThe system MUST do x.\n\n'
        '#### Scenario: Bar\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )
    captured: List[str] = []
    _patch_common(
        monkeypatch,
        tmp_path,
        captured,
        ['packages/demo.py', 'openspec/specs/change-lifecycle/spec.md'],
    )
    assert module.main() == 0
    assert any('Spec delta detected.' in line for line in captured)


def test_main_passes_with_valid_change_folder(monkeypatch, tmp_path):
    change_dir = tmp_path / 'openspec' / 'changes' / 'add-feature'
    change_dir.mkdir(parents=True)
    _write(change_dir / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write(change_dir / 'proposal.md', '# Proposal: Add Feature\n')
    _write(change_dir / 'tasks.md', '# Tasks\n\n- [ ] Implement feature\n')
    _write(
        change_dir / 'specs' / 'openspec-validation' / 'spec.md',
        '# Delta for OpenSpec Validation\n\n## ADDED Requirements\n\n'
        '### Requirement: New\nThe system MUST add x.\n\n'
        '#### Scenario: New\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )
    captured: List[str] = []
    _patch_common(
        monkeypatch,
        tmp_path,
        captured,
        ['packages/demo.py', 'openspec/changes/add-feature/proposal.md'],
    )
    assert module.main() == 0
    assert any('Spec delta detected.' in line for line in captured)


def test_main_fails_when_change_folder_missing_delta(monkeypatch, tmp_path):
    change_dir = tmp_path / 'openspec' / 'changes' / 'add-feature'
    change_dir.mkdir(parents=True)
    _write(change_dir / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write(change_dir / 'proposal.md', '# Proposal\n')
    _write(change_dir / 'tasks.md', '# Tasks\n')
    captured: List[str] = []
    _patch_common(
        monkeypatch,
        tmp_path,
        captured,
        ['packages/demo.py', 'openspec/changes/add-feature/proposal.md'],
    )
    assert module.main() == 1
    assert any('missing required spec delta' in line for line in captured)


def test_main_discovers_change_folder_from_nested_delta_spec_path(monkeypatch, tmp_path):
    change_dir = tmp_path / 'openspec' / 'changes' / 'add-feature'
    change_dir.mkdir(parents=True)
    _write(change_dir / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write(change_dir / 'tasks.md', '# Tasks\n')
    _write(
        change_dir / 'specs' / 'openspec-validation' / 'spec.md',
        '# Delta for OpenSpec Validation\n\n## ADDED Requirements\n\n'
        '### Requirement: New\nThe system MUST add x.\n\n'
        '#### Scenario: New\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )
    captured: List[str] = []
    _patch_common(
        monkeypatch,
        tmp_path,
        captured,
        ['packages/demo.py', 'openspec/changes/add-feature/specs/openspec-validation/spec.md'],
    )
    assert module.main() == 1
    assert any('missing required proposal.md' in line for line in captured)


def test_main_requires_spec_delta_for_code_changes(monkeypatch, tmp_path):
    captured: List[str] = []
    _patch_common(monkeypatch, tmp_path, captured, ['packages/demo.py'])
    assert module.main() == 1
    assert any('Spec delta required' in line for line in captured)


def test_main_skips_archive_paths(monkeypatch, tmp_path):
    _write(tmp_path / 'openspec/changes/archive/2026-03/old-change/proposal.md', '# Old Proposal\n')
    _write(
        tmp_path / 'openspec/specs/change-lifecycle/spec.md',
        '# Change Lifecycle Specification\n\n## Purpose\n\nx\n\n## Requirements\n\n'
        '### Requirement: Foo\nThe system MUST do x.\n\n'
        '#### Scenario: Bar\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )
    captured: List[str] = []
    _patch_common(
        monkeypatch,
        tmp_path,
        captured,
        [
            'packages/demo.py',
            'openspec/changes/archive/2026-03/old-change/proposal.md',
            'openspec/specs/change-lifecycle/spec.md',
        ],
    )
    assert module.main() == 0

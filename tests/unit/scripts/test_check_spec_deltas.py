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
    """Apply standard monkeypatches for main() tests."""
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'git_changed_files', lambda *_a, **_kw: changed_files)
    monkeypatch.setattr(module, 'SPEC_PREFIXES', ('openspec/specs/', 'openspec/changes/'))
    monkeypatch.setattr(module, 'CODE_PREFIXES', ('packages/', 'scripts/'))
    monkeypatch.setattr(module, 'IGNORED_PREFIXES', ())
    monkeypatch.setattr(module, 'emit_line', captured.append)


# ============================================================================
# Tests — domain spec validation
# ============================================================================


def test_validate_domain_spec_reports_missing_purpose():
    text = '# Spec\n\n## Requirements\n\n### Requirement: Foo\nx\n\n#### Scenario: Bar\n- GIVEN x\n'
    issues = module._validate_domain_spec('openspec/specs/test/spec.md', text)  # noqa: SLF001
    assert any('missing required ## Purpose' in i for i in issues)


def test_validate_domain_spec_reports_missing_requirement():
    text = '# Spec\n\n## Purpose\nx\n\n## Requirements\n\nNo requirements yet.\n'
    issues = module._validate_domain_spec('openspec/specs/test/spec.md', text)  # noqa: SLF001
    assert any('no ### Requirement:' in i for i in issues)


def test_validate_domain_spec_reports_missing_must_or_shall():
    text = (
        '# Spec\n\n## Purpose\nx\n\n## Requirements\n\n'
        '### Requirement: Foo\nThe system SHOULD remain fast.\n\n'
        '#### Scenario: Bar\n- GIVEN x\n'
    )
    issues = module._validate_domain_spec('openspec/specs/test/spec.md', text)  # noqa: SLF001
    assert any('must contain MUST or SHALL' in i for i in issues)


def test_validate_domain_spec_passes_valid():
    text = (
        '# Spec\n\n## Purpose\nx\n\n## Requirements\n\n'
        '### Requirement: Foo\nThe system MUST do x.\n\n#### Scenario: Bar\n- GIVEN x\n'
    )
    issues = module._validate_domain_spec('openspec/specs/test/spec.md', text)  # noqa: SLF001
    assert issues == []


# ============================================================================
# Tests — delta spec validation
# ============================================================================


def test_validate_delta_spec_reports_missing_sections():
    text = '# Delta for Test\n\n## Summary\nx\n'
    issues = module._validate_delta_spec('openspec/changes/demo/specs/test/spec.md', text)  # noqa: SLF001
    assert any('ADDED/MODIFIED/REMOVED' in i for i in issues)


def test_validate_delta_spec_passes_with_added():
    text = (
        '# Delta for Test\n\n## ADDED Requirements\n\n'
        '### Requirement: New\nThe system SHALL add x.\n'
    )
    issues = module._validate_delta_spec('openspec/changes/demo/specs/test/spec.md', text)  # noqa: SLF001
    assert issues == []


def test_validate_delta_spec_reports_missing_must_or_shall():
    text = (
        '# Delta for Test\n\n## ADDED Requirements\n\n'
        '### Requirement: New\nThe system SHOULD add x.\n'
    )
    issues = module._validate_delta_spec('openspec/changes/demo/specs/test/spec.md', text)  # noqa: SLF001
    assert any('must contain MUST or SHALL' in i for i in issues)


# ============================================================================
# Tests — change folder validation
# ============================================================================


def test_validate_change_folder_reports_missing_proposal(tmp_path):
    folder = tmp_path / 'openspec' / 'changes' / 'demo'
    folder.mkdir(parents=True)
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    (folder / 'tasks.md').write_text('# Tasks\n', encoding='utf-8')
    issues = module._validate_change_folder(folder)  # noqa: SLF001
    assert any('missing required proposal.md' in i for i in issues)


def test_validate_change_folder_reports_missing_all_required(tmp_path):
    folder = tmp_path / 'openspec' / 'changes' / 'demo'
    folder.mkdir(parents=True)
    issues = module._validate_change_folder(folder)  # noqa: SLF001
    assert len(issues) == 3
    assert any('.openspec.yaml' in i for i in issues)
    assert any('proposal.md' in i for i in issues)
    assert any('tasks.md' in i for i in issues)


def test_validate_change_folder_passes_with_all_required(tmp_path):
    folder = tmp_path / 'openspec' / 'changes' / 'demo'
    folder.mkdir(parents=True)
    (folder / '.openspec.yaml').write_text('schema: spec-driven\ncreated: 2026-03-21\n')
    (folder / 'proposal.md').write_text('# Proposal\n', encoding='utf-8')
    (folder / 'tasks.md').write_text('# Tasks\n', encoding='utf-8')
    issues = module._validate_change_folder(folder)  # noqa: SLF001
    assert issues == []


# ============================================================================
# Tests — layout validation
# ============================================================================


def test_layout_issue_rejects_spec_outside_domain():
    issue = module._layout_issue('openspec/specs/random.md')  # noqa: SLF001
    assert issue is not None
    assert 'invalid spec location' in issue


def test_layout_issue_accepts_domain_spec():
    issue = module._layout_issue('openspec/specs/governance/spec.md')  # noqa: SLF001
    assert issue is None


def test_layout_issue_rejects_spec_archive():
    issue = module._layout_issue('openspec/specs/archive/old/spec.md')  # noqa: SLF001
    assert issue is not None
    assert 'invalid spec location' in issue


def test_layout_issue_accepts_control_names():
    issue = module._layout_issue('openspec/specs/README.md')  # noqa: SLF001
    assert issue is None


def test_layout_issue_rejects_changes_active_subdir():
    issue = module._layout_issue('openspec/changes/active/demo/proposal.md')  # noqa: SLF001
    assert issue is not None
    assert 'invalid change location' in issue


# ============================================================================
# Tests — main integration
# ============================================================================


def test_main_passes_with_valid_domain_spec(monkeypatch, tmp_path):
    _write(
        tmp_path / 'openspec/specs/governance/spec.md',
        '# Governance Specification\n\n## Purpose\nx\n\n## Requirements\n\n'
        '### Requirement: Foo\nThe system MUST do x.\n\n#### Scenario: Bar\n- GIVEN x\n',
    )
    captured: List[str] = []
    _patch_common(
        monkeypatch,
        tmp_path,
        captured,
        ['packages/demo.py', 'openspec/specs/governance/spec.md'],
    )
    assert module.main() == 0
    assert any('Spec delta detected.' in line for line in captured)


def test_main_fails_with_invalid_domain_spec(monkeypatch, tmp_path):
    _write(
        tmp_path / 'openspec/specs/governance/spec.md',
        '# Governance Specification\n\nNo structure here.\n',
    )
    captured: List[str] = []
    _patch_common(
        monkeypatch,
        tmp_path,
        captured,
        ['packages/demo.py', 'openspec/specs/governance/spec.md'],
    )
    assert module.main() == 1
    assert any('OpenSpec validation failed.' in line for line in captured)


def test_main_passes_with_valid_change_folder(monkeypatch, tmp_path):
    change_dir = tmp_path / 'openspec' / 'changes' / 'add-feature'
    change_dir.mkdir(parents=True)
    _write(change_dir / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write(change_dir / 'proposal.md', '# Proposal: Add Feature\n\n## Intent\nDemo.\n')
    _write(change_dir / 'tasks.md', '# Tasks\n\n- [ ] Implement feature\n')
    captured: List[str] = []
    _patch_common(
        monkeypatch,
        tmp_path,
        captured,
        ['packages/demo.py', 'openspec/changes/add-feature/proposal.md'],
    )
    assert module.main() == 0
    assert any('Spec delta detected.' in line for line in captured)


def test_main_fails_when_change_folder_missing_proposal(monkeypatch, tmp_path):
    change_dir = tmp_path / 'openspec' / 'changes' / 'add-feature'
    change_dir.mkdir(parents=True)
    _write(change_dir / 'design.md', '# Design\n')
    captured: List[str] = []
    _patch_common(
        monkeypatch,
        tmp_path,
        captured,
        ['packages/demo.py', 'openspec/changes/add-feature/design.md'],
    )
    assert module.main() == 1
    assert any('missing required proposal.md' in line for line in captured)


def test_main_requires_spec_delta_for_code_changes(monkeypatch, tmp_path):
    captured: List[str] = []
    _patch_common(
        monkeypatch,
        tmp_path,
        captured,
        ['packages/demo.py'],
    )
    assert module.main() == 1
    assert any('Spec delta required' in line for line in captured)


def test_main_skips_archive_paths(monkeypatch, tmp_path):
    _write(
        tmp_path / 'openspec/changes/archive/2026-03/old-change/proposal.md',
        '# Old Proposal\n',
    )
    _write(
        tmp_path / 'openspec/specs/governance/spec.md',
        '# Governance Specification\n\n## Purpose\nx\n\n## Requirements\n\n'
        '### Requirement: Foo\nThe system MUST do x.\n\n#### Scenario: Bar\n- GIVEN x\n',
    )
    captured: List[str] = []
    _patch_common(
        monkeypatch,
        tmp_path,
        captured,
        [
            'packages/demo.py',
            'openspec/changes/archive/2026-03/old-change/proposal.md',
            'openspec/specs/governance/spec.md',
        ],
    )
    assert module.main() == 0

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


def _write_live_capability(
    tmp_path: Path,
    *,
    capability: str,
    subcapability: str,
    alias_cell: str = '-',
) -> None:
    _write(
        tmp_path / 'openspec' / 'specs' / capability / 'spec.md',
        '# Spec\n\n## Purpose\nx\n\n## Requirements\n\n'
        '### Requirement: Foo\nThe system MUST do x.\n\n#### Scenario: Bar\n- GIVEN x\n',
    )
    _write(
        tmp_path / 'openspec' / 'specs' / capability / 'design.md',
        '# Boundary\n\n## Role\nx\n\n## Primary Invariant\nx\n\n## Routing Question\nx\n\n'
        '## Sub-capability Registry\n\n'
        '| Sub-capability | Owns when... | Hand off when... | Historical Aliases |\n'
        '| --- | --- | --- | --- |\n'
        '| `{0}` | x | y | {1} |\n\n'
        '## Excludes\nx\n\n## Promotion Guidance\nx\n\n## Merge Guidance\nx\n'.format(
            subcapability,
            alias_cell,
        ),
    )


# ============================================================================
# Tests — capability spec validation
# ============================================================================


def test_validate_capability_spec_reports_missing_purpose():
    text = '# Spec\n\n## Requirements\n\n### Requirement: Foo\nx\n\n#### Scenario: Bar\n- GIVEN x\n'
    issues = module._validate_capability_spec('openspec/specs/test/spec.md', text)  # noqa: SLF001
    assert any('missing required ## Purpose' in i for i in issues)


def test_validate_capability_spec_passes_valid():
    text = (
        '# Spec\n\n## Purpose\nx\n\n## Requirements\n\n'
        '### Requirement: Foo\nThe system MUST do x.\n\n#### Scenario: Bar\n- GIVEN x\n'
    )
    issues = module._validate_capability_spec('openspec/specs/test/spec.md', text)  # noqa: SLF001
    assert issues == []


def test_validate_boundary_doc_reports_missing_sections():
    text = '# Boundary\n\n## Role\nx\n'
    issues = module._validate_boundary_doc('openspec/specs/test/design.md', text)  # noqa: SLF001
    assert any('missing required ## Primary Invariant' in issue for issue in issues)


def test_validate_boundary_doc_passes_valid_registry():
    text = (
        '# Boundary\n\n## Role\nx\n\n## Primary Invariant\nx\n\n## Routing Question\nx\n\n'
        '## Sub-capability Registry\n\n'
        '| Sub-capability | Owns when... | Hand off when... |\n'
        '| --- | --- | --- |\n'
        '| `proof-baseline` | x | y |\n\n'
        '## Excludes\nx\n\n## Promotion Guidance\nx\n\n## Merge Guidance\nx\n'
    )
    issues = module._validate_boundary_doc('openspec/specs/test/design.md', text)  # noqa: SLF001
    assert issues == []


# ============================================================================
# Tests — delta spec validation
# ============================================================================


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
    text = (
        '# Delta for Test\n\n## RENAMED Requirements\n\n'
        '### Requirement: Old Name\n- FROM: Old Name\n- TO: New Name\n'
    )
    issues = module._validate_delta_spec('openspec/changes/demo/specs/test/spec.md', text)  # noqa: SLF001
    assert issues == []


def test_validate_delta_spec_reports_missing_rename_markers():
    text = (
        '# Delta for Test\n\n## RENAMED Requirements\n\n'
        '### Requirement: Old Name\n- FROM: Old Name\n'
    )
    issues = module._validate_delta_spec('openspec/changes/demo/specs/test/spec.md', text)  # noqa: SLF001
    assert any('both - FROM: and - TO:' in i for i in issues)


# ============================================================================
# Tests — change folder validation
# ============================================================================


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


# ============================================================================
# Tests — layout validation
# ============================================================================


def test_layout_issue_accepts_capability_design_doc():
    issue = module._layout_issue('openspec/specs/governance/design.md')  # noqa: SLF001
    assert issue is None


def test_layout_issue_rejects_spec_archive():
    issue = module._layout_issue('openspec/specs/archive/old/spec.md')  # noqa: SLF001
    assert issue is not None
    assert 'invalid spec location' in issue


def test_layout_issue_rejects_changes_active_subdir():
    issue = module._layout_issue('openspec/changes/active/demo/proposal.md')  # noqa: SLF001
    assert issue is not None
    assert 'invalid change location' in issue


def test_live_boundary_doc_issues_rejects_historical_alias_collision_with_live_canonical(
    tmp_path,
):
    _write_live_capability(
        tmp_path,
        capability='governance',
        subcapability='taxonomy-governance',
    )
    _write_live_capability(
        tmp_path,
        capability='quality',
        subcapability='openspec-validation',
        alias_cell='`taxonomy-governance`',
    )

    issues = module._live_boundary_doc_issues(tmp_path)  # noqa: SLF001

    assert any(
        'historical alias `taxonomy-governance` collides with live canonical sub-capability '
        'owned by `governance`' in issue
        for issue in issues
    )


def test_live_boundary_doc_issues_rejects_historical_alias_declared_by_multiple_routes(
    tmp_path,
):
    _write_live_capability(
        tmp_path,
        capability='governance',
        subcapability='taxonomy-governance',
        alias_cell='`legacy-route`',
    )
    _write_live_capability(
        tmp_path,
        capability='quality',
        subcapability='openspec-validation',
        alias_cell='`legacy-route`',
    )

    issues = module._live_boundary_doc_issues(tmp_path)  # noqa: SLF001

    assert any(
        'historical alias `legacy-route` is declared by multiple canonical routes' in issue
        for issue in issues
    )


# ============================================================================
# Tests — main integration
# ============================================================================


def test_main_passes_with_valid_capability_spec(monkeypatch, tmp_path):
    _write(
        tmp_path / 'openspec/specs/governance/spec.md',
        '# Governance Specification\n\n## Purpose\nx\n\n## Requirements\n\n'
        '### Requirement: Foo\nThe system MUST do x.\n\n#### Scenario: Bar\n- GIVEN x\n',
    )
    _write(
        tmp_path / 'openspec/specs/governance/design.md',
        '# Governance Boundary\n\n## Role\nx\n\n## Primary Invariant\nx\n\n## Routing Question\nx\n\n'
        '## Sub-capability Registry\n\n'
        '| Sub-capability | Owns when... | Hand off when... |\n'
        '| --- | --- | --- |\n'
        '| `taxonomy-governance` | x | y |\n\n'
        '## Excludes\nx\n\n## Promotion Guidance\nx\n\n## Merge Guidance\nx\n',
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


def test_main_passes_with_valid_change_folder(monkeypatch, tmp_path):
    change_dir = tmp_path / 'openspec' / 'changes' / 'add-feature'
    change_dir.mkdir(parents=True)
    _write(change_dir / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-21\n')
    _write(change_dir / 'proposal.md', '# Proposal: Add Feature\n')
    _write(change_dir / 'tasks.md', '# Tasks\n\n- [ ] Implement feature\n')
    _write(
        change_dir / 'specs/quality/spec.md',
        '# Delta for Quality\n\n## ADDED Requirements\n\n'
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
    _write(
        tmp_path / 'openspec/specs/governance/design.md',
        '# Governance Boundary\n\n## Role\nx\n\n## Primary Invariant\nx\n\n## Routing Question\nx\n\n'
        '## Sub-capability Registry\n\n'
        '| Sub-capability | Owns when... | Hand off when... |\n'
        '| --- | --- | --- |\n'
        '| `taxonomy-governance` | x | y |\n\n'
        '## Excludes\nx\n\n## Promotion Guidance\nx\n\n## Merge Guidance\nx\n',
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


def test_main_fails_when_live_subcapability_is_duplicated(monkeypatch, tmp_path):
    _write(
        tmp_path / 'openspec/specs/governance/spec.md',
        '# Governance Specification\n\n## Purpose\nx\n\n## Requirements\n\n'
        '### Requirement: Foo\nThe system MUST do x.\n\n#### Scenario: Bar\n- GIVEN x\n',
    )
    _write(
        tmp_path / 'openspec/specs/governance/design.md',
        '# Governance Boundary\n\n## Role\nx\n\n## Primary Invariant\nx\n\n## Routing Question\nx\n\n'
        '## Sub-capability Registry\n\n'
        '| Sub-capability | Owns when... | Hand off when... |\n'
        '| --- | --- | --- |\n'
        '| `shared-route` | x | y |\n\n'
        '## Excludes\nx\n\n## Promotion Guidance\nx\n\n## Merge Guidance\nx\n',
    )
    _write(
        tmp_path / 'openspec/specs/quality/spec.md',
        '# Quality Specification\n\n## Purpose\nx\n\n## Requirements\n\n'
        '### Requirement: Foo\nThe system MUST do x.\n\n#### Scenario: Bar\n- GIVEN x\n',
    )
    _write(
        tmp_path / 'openspec/specs/quality/design.md',
        '# Quality Boundary\n\n## Role\nx\n\n## Primary Invariant\nx\n\n## Routing Question\nx\n\n'
        '## Sub-capability Registry\n\n'
        '| Sub-capability | Owns when... | Hand off when... |\n'
        '| --- | --- | --- |\n'
        '| `shared-route` | x | y |\n\n'
        '## Excludes\nx\n\n## Promotion Guidance\nx\n\n## Merge Guidance\nx\n',
    )
    captured: List[str] = []
    _patch_common(
        monkeypatch,
        tmp_path,
        captured,
        ['packages/demo.py', 'openspec/specs/governance/spec.md'],
    )
    assert module.main() == 1
    assert any('shared-route' in line for line in captured)

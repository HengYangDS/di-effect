"""Tests for registry relation-integrity governance runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.governance.registry.relation_integrity as module
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from tests._namespace import TestNamespace
from tests._tooling_output_capture import capture_issue_check_calls

# ============================================================================
# Private Helpers
# ============================================================================


def _write_doc(root: Path, rel_path: str) -> None:
    path = root / 'docs' / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('# Doc\n', encoding='utf-8')


def _write_registry(root: Path, rows: list[dict[str, object]]) -> None:
    registry = root / 'docs' / '_meta' / 'registry.toml'
    registry.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(registry, {'documents': rows})


# ============================================================================
# Tests
# ============================================================================


def test_check_relation_integrity_accepts_valid_docos_relations(tmp_path: Path) -> None:
    _write_doc(tmp_path, 'blueprint.md')
    _write_doc(tmp_path, 'guide.md')
    _write_registry(
        tmp_path,
        [
            {
                'path': 'blueprint.md',
                'status': 'active',
                'authority': 'canonical',
                'canonical_for': ['docos-design'],
            },
            {
                'path': 'guide.md',
                'status': 'active',
                'authority': 'canonical',
                'derived_from': ['blueprint.md'],
            },
        ],
    )

    assert module.check_relation_integrity(tmp_path) == []


def test_check_relation_integrity_detects_duplicate_and_broken_relations(
    tmp_path: Path,
) -> None:
    _write_doc(tmp_path, 'a.md')
    _write_doc(tmp_path, 'b.md')
    _write_registry(
        tmp_path,
        [
            {
                'path': 'a.md',
                'status': 'active',
                'authority': 'canonical',
                'canonical_for': ['docos'],
                'derived_from': ['missing.md'],
                'supersedes': ['b.md'],
            },
            {
                'path': 'b.md',
                'status': 'active',
                'authority': 'canonical',
                'canonical_for': ['docos'],
            },
        ],
    )

    violations = module.check_relation_integrity(tmp_path)

    assert 'subject docos has multiple canonical owners: a.md, b.md' in violations
    assert 'a.md: relation derived_from target missing.md is not registered' in violations
    assert 'a.md: supersedes b.md without matching superseded_by on target' in violations


def test_check_relation_integrity_rejects_retired_canonical_owner(tmp_path: Path) -> None:
    _write_doc(tmp_path, 'archive.md')
    _write_registry(
        tmp_path,
        [
            {
                'path': 'archive.md',
                'status': 'archived',
                'authority': 'historical',
                'canonical_for': ['docos'],
            }
        ],
    )

    violations = module.check_relation_integrity(tmp_path)

    assert 'archive.md: canonical_for is not allowed when status is archived' in violations
    assert 'archive.md: canonical_for is not allowed when authority is historical' in violations


def test_run_emits_relation_integrity_report(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: Path('/repo'))
    monkeypatch.setattr(module, 'check_relation_integrity', lambda *_args, **_kwargs: ['bad'])
    calls = capture_issue_check_calls(monkeypatch, module)

    exit_code = module.run(TestNamespace(registry='docs/_meta/registry.toml'))

    assert exit_code == 1
    title, subject, kwargs = calls[0]
    assert title == 'DocOS relation integrity'
    assert subject.as_posix() == 'docs/_meta/registry.toml'
    assert kwargs['rows'] == (('Registry', 'docs/_meta/registry.toml'),)
    assert tuple(kwargs['collect_issues'](subject)) == ('bad',)

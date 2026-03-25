"""Test registry completeness checker.

Responsibility: Verify check_doc_registry_completeness detects missing fields.
Usage: Run under pytest as part of DocOS unit validation.
Boundary: Uses temporary files only; no network, subprocess, or repo writes.
"""

from pathlib import Path

from scripts.checks.check_doc_registry_completeness import _check_registry_completeness


def test_complete_passes(tmp_path: Path):
    reg = tmp_path / 'registry.toml'
    reg.write_text(
        '[[documents]]\npath = "a.md"\n'
        'knowledge_class = "reference"\nauthority = "canonical"\n'
        'render = "sphinx"\nportal = true\n',
        encoding='utf-8',
    )
    assert _check_registry_completeness(reg) == []


def test_missing_fields_detected(tmp_path: Path):
    reg = tmp_path / 'registry.toml'
    reg.write_text(
        '[[documents]]\npath = "a.md"\nknowledge_class = "reference"\n',
        encoding='utf-8',
    )
    violations = _check_registry_completeness(reg)
    assert len(violations) == 1
    assert 'authority' in violations[0]
    assert 'render' in violations[0]
    assert 'portal' in violations[0]


def test_legacy_entries_key(tmp_path: Path):
    """Backward compat: [[entries]] key is also checked."""
    reg = tmp_path / 'registry.toml'
    reg.write_text(
        '[[entries]]\npath = "b.md"\n',
        encoding='utf-8',
    )
    violations = _check_registry_completeness(reg)
    assert len(violations) == 1
    assert 'knowledge_class' in violations[0]

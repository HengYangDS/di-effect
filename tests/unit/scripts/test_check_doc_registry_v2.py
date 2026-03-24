"""Test registry v2 completeness checker.

Responsibility: Verify check_doc_registry_v2 detects missing v2 fields.
Usage: Run under pytest as part of DocOS unit validation.
Boundary: Uses temporary files only; no network, subprocess, or repo writes.
"""

from pathlib import Path

from scripts.checks.check_doc_registry_v2 import _check_v2_completeness


def test_v2_complete_passes(tmp_path: Path):
    reg = tmp_path / 'registry.toml'
    reg.write_text(
        '[[documents]]\npath = "a.md"\n'
        'knowledge_class = "reference"\nauthority = "canonical"\n'
        'render = "sphinx"\nportal = true\n',
        encoding='utf-8',
    )
    assert _check_v2_completeness(reg) == []


def test_v2_missing_fields_detected(tmp_path: Path):
    reg = tmp_path / 'registry.toml'
    reg.write_text(
        '[[documents]]\npath = "a.md"\nknowledge_class = "reference"\n',
        encoding='utf-8',
    )
    violations = _check_v2_completeness(reg)
    assert len(violations) == 1
    assert 'authority' in violations[0]
    assert 'render' in violations[0]
    assert 'portal' in violations[0]


def test_v2_legacy_entries_key(tmp_path: Path):
    """Backward compat: [[entries]] key is also checked."""
    reg = tmp_path / 'registry.toml'
    reg.write_text(
        '[[entries]]\npath = "b.md"\n',
        encoding='utf-8',
    )
    violations = _check_v2_completeness(reg)
    assert len(violations) == 1
    assert 'knowledge_class' in violations[0]

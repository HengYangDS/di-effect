"""Test stable path integrity checker.

Responsibility: Verify check_stable_path_integrity detects missing paths.
Usage: Run under pytest as part of DocOS unit validation.
Boundary: Uses temporary files only; no network, subprocess, or repo writes.
"""

from pathlib import Path

from scripts.checks.check_stable_path_integrity import _check_stable_path_integrity


def test_all_paths_exist_passes(tmp_path: Path):
    root = tmp_path
    (root / 'rules' / 'agents').mkdir(parents=True)
    (root / 'rules' / 'agents' / 'agents.md').write_text('# Agents\n', encoding='utf-8')
    sp = root / 'docs' / '_meta' / 'stable_paths.toml'
    sp.parent.mkdir(parents=True)
    sp.write_text(
        '[metadata]\nversion = 1\n\n'
        '[[stable_path]]\npath = "rules/agents/agents.md"\n'
        'freeze_level = "hard"\n',
        encoding='utf-8',
    )
    assert _check_stable_path_integrity(root) == []


def test_missing_file_detected(tmp_path: Path):
    root = tmp_path
    sp = root / 'docs' / '_meta' / 'stable_paths.toml'
    sp.parent.mkdir(parents=True)
    sp.write_text(
        '[metadata]\nversion = 1\n\n'
        '[[stable_path]]\npath = "nonexistent.md"\n'
        'freeze_level = "hard"\n',
        encoding='utf-8',
    )
    violations = _check_stable_path_integrity(root)
    assert len(violations) == 1
    assert 'nonexistent.md' in violations[0]
    assert 'freeze_level=hard' in violations[0]


def test_directory_path_passes(tmp_path: Path):
    root = tmp_path
    (root / 'openspec' / 'specs').mkdir(parents=True)
    sp = root / 'docs' / '_meta' / 'stable_paths.toml'
    sp.parent.mkdir(parents=True)
    sp.write_text(
        '[metadata]\nversion = 1\n\n'
        '[[stable_path]]\npath = "openspec/specs"\n'
        'freeze_level = "hard"\n',
        encoding='utf-8',
    )
    assert _check_stable_path_integrity(root) == []


def test_missing_stable_paths_file(tmp_path: Path):
    violations = _check_stable_path_integrity(tmp_path)
    assert len(violations) == 1
    assert 'not found' in violations[0]

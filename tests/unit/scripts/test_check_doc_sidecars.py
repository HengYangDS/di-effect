"""Test doc sidecar checker.

Responsibility: Verify check_doc_sidecars detects missing/invalid sidecars.
Usage: Run under pytest as part of DocOS unit validation.
Boundary: Uses temporary files only; no network, subprocess, or repo writes.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List

from scripts.checks.check_doc_sidecars import _check_doc_sidecars

# ============================================================================
# Helpers
# ============================================================================


def _registry(tmp_path: Path, entries: List[Dict[str, str]]) -> Path:
    """Write a minimal registry.toml and return root."""
    root = tmp_path
    meta = root / 'docs' / '_meta'
    meta.mkdir(parents=True)
    lines = []
    for e in entries:
        lines.append('[[documents]]')
        for k, v in e.items():
            lines.append(f'{k} = "{v}"')
        lines.append('')
    (meta / 'registry.toml').write_text('\n'.join(lines), encoding='utf-8')
    return root


# ============================================================================
# Tests
# ============================================================================


def test_valid_sidecar_passes(tmp_path: Path):
    skill_dir = tmp_path / 'skills' / 'test' / 'agents'
    skill_dir.mkdir(parents=True)
    (skill_dir / 'interface.yaml').write_text(
        'interface:\n  display_name: test\n',
        encoding='utf-8',
    )
    (skill_dir / 'interface.yaml.meta.toml').write_text(
        'owner = "team-a"\ndescription = "Test skill."\ndoc_type = "machine-config"\n',
        encoding='utf-8',
    )
    root = _registry(
        tmp_path,
        [
            {'path': 'skills/test/agents/interface.yaml', 'type': 'machine-config'},
        ],
    )
    violations = _check_doc_sidecars(root=root)
    assert violations == []


def test_missing_sidecar_reports_violation(tmp_path: Path):
    cfg_dir = tmp_path / '.config' / 'tooling' / 'repo'
    cfg_dir.mkdir(parents=True)
    (cfg_dir / 'bom.toml').write_text(
        '[meta]\nversion = 1\nowner = "x"\n',
        encoding='utf-8',
    )
    root = _registry(
        tmp_path,
        [
            {'path': '.config/tooling/repo/bom.toml', 'type': 'machine-policy'},
        ],
    )
    violations = _check_doc_sidecars(root=root)
    assert len(violations) == 1
    assert 'missing sidecar' in violations[0]


def test_sidecar_missing_field_reports_violation(tmp_path: Path):
    cfg_dir = tmp_path / '.config' / 'tooling' / 'repo'
    cfg_dir.mkdir(parents=True)
    (cfg_dir / 'bom.toml').write_text(
        '[meta]\nversion = 1\nowner = "x"\n',
        encoding='utf-8',
    )
    # Sidecar missing description and doc_type
    (cfg_dir / 'bom.toml.meta.toml').write_text(
        'owner = "team-a"\n',
        encoding='utf-8',
    )
    root = _registry(
        tmp_path,
        [
            {'path': '.config/tooling/repo/bom.toml', 'type': 'machine-policy'},
        ],
    )
    violations = _check_doc_sidecars(root=root)
    assert len(violations) == 2
    assert any('description' in v for v in violations)
    assert any('doc_type' in v for v in violations)


def test_non_machine_entries_skipped(tmp_path: Path):
    root = _registry(
        tmp_path,
        [
            {'path': 'docs/README.md', 'type': 'guide'},
        ],
    )
    violations = _check_doc_sidecars(root=root)
    assert violations == []

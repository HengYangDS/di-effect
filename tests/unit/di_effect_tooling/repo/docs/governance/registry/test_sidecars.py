"""Tests for registry sidecar governance helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List

from di_effect_tooling.repo.docs.governance.registry.sidecars import check_registry_sidecars
from di_effect_tooling.repo.docs.governance.registry.sidecars import visible_registry_sidecar_issues
from tests._toml import write_toml_mapping_file

# ============================================================================
# Private Helpers
# ============================================================================


def _registry(tmp_path: Path, entries: List[Dict[str, str]]) -> Path:
    meta = tmp_path / 'docs' / '_meta'
    meta.mkdir(parents=True)
    write_toml_mapping_file(meta / 'registry.toml', {'documents': entries})
    return tmp_path


# ============================================================================
# Tests
# ============================================================================


def test_check_registry_sidecars_passes_for_valid_sidecar(tmp_path: Path) -> None:
    skill_dir = tmp_path / 'skills' / 'test' / 'agents'
    skill_dir.mkdir(parents=True)
    (skill_dir / 'interface.yaml').write_text(
        'interface:\n  display_name: test\n',
        encoding='utf-8',
    )
    write_toml_mapping_file(
        skill_dir / 'interface.yaml.meta.toml',
        {
            'owner': 'team-a',
            'description': 'Test skill.',
            'doc_type': 'machine-config',
        },
    )
    root = _registry(
        tmp_path,
        [{'path': 'skills/test/agents/interface.yaml', 'type': 'machine-config'}],
    )

    assert check_registry_sidecars(root=root) == []


def test_check_registry_sidecars_reports_missing_sidecar(tmp_path: Path) -> None:
    cfg_dir = tmp_path / '.config' / 'tooling' / 'repo'
    cfg_dir.mkdir(parents=True)
    write_toml_mapping_file(cfg_dir / 'bom.toml', {'meta': {'version': 1, 'owner': 'x'}})
    root = _registry(
        tmp_path,
        [{'path': '.config/tooling/repo/bom.toml', 'type': 'machine-policy'}],
    )

    violations = check_registry_sidecars(root=root)

    assert len(violations) == 1
    assert 'missing sidecar' in violations[0]


def test_check_registry_sidecars_reports_missing_required_fields(tmp_path: Path) -> None:
    cfg_dir = tmp_path / '.config' / 'tooling' / 'repo'
    cfg_dir.mkdir(parents=True)
    write_toml_mapping_file(cfg_dir / 'bom.toml', {'meta': {'version': 1, 'owner': 'x'}})
    write_toml_mapping_file(cfg_dir / 'bom.toml.meta.toml', {'owner': 'team-a'})
    root = _registry(
        tmp_path,
        [{'path': '.config/tooling/repo/bom.toml', 'type': 'machine-policy'}],
    )

    violations = check_registry_sidecars(root=root)

    assert len(violations) == 2
    assert any('description' in violation for violation in violations)
    assert any('doc_type' in violation for violation in violations)


def test_check_registry_sidecars_skips_non_machine_entries(tmp_path: Path) -> None:
    root = _registry(
        tmp_path,
        [{'path': 'docs/README.md', 'type': 'guide'}],
    )

    assert check_registry_sidecars(root=root) == []


def test_visible_registry_sidecar_issues_truncates_long_lists() -> None:
    issues = [f'issue-{index}' for index in range(25)]

    visible = visible_registry_sidecar_issues(issues, limit=3)

    assert visible == ['issue-0', 'issue-1', 'issue-2', '... and 22 more']

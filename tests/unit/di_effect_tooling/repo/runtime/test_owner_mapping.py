"""Tests for di_effect_tooling.repo.runtime.ownership.mapping."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.runtime.ownership.mapping as module
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_resolve_owner_entries_prefers_registry(tmp_path: Path) -> None:
    registry = tmp_path / module.OWNER_MAPPING_POLICY_PATH
    registry.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        registry,
        '\n'.join(
            [
                '[[rules]]',
                'pattern = "packages/**"',
                'owners = ["core-team"]',
            ]
        )
        + '\n',
    )

    entries, source, issues = module.resolve_owner_entries(tmp_path)

    assert issues == []
    assert source == '.config/tooling/repo/owners.toml'
    assert entries == [('packages/**', ['core-team'])]


def test_resolve_owner_entries_falls_back_to_codeowners(tmp_path: Path) -> None:
    codeowners = tmp_path / '.github' / 'CODEOWNERS'
    codeowners.parent.mkdir(parents=True, exist_ok=True)
    codeowners.write_text('packages/** @core-team\n', encoding='utf-8')

    entries, source, issues = module.resolve_owner_entries(tmp_path)

    assert issues == []
    assert source == '.github/CODEOWNERS'
    assert entries == [('packages/**', ['@core-team'])]


def test_load_owner_mapping_registry_reports_invalid_rules(tmp_path: Path) -> None:
    registry = tmp_path / module.OWNER_MAPPING_POLICY_PATH
    registry.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        registry,
        '\n'.join(
            [
                '[[rules]]',
                'pattern = ""',
                'owners = ["core-team"]',
            ]
        )
        + '\n',
    )

    entries, issues = module.load_owner_mapping_registry(registry)

    assert entries == []
    assert issues == ['Owner registry rule #1 has empty pattern.']


def test_resolve_owners_uses_last_matching_rule() -> None:
    entries = [
        ('packages/**', ['core-team']),
        ('packages/di-effect-tooling/**', ['tooling-team']),
    ]

    assert module.resolve_owners('packages/di-effect-tooling/src/app.py', entries) == [
        'tooling-team'
    ]

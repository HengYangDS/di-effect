"""Tests for declarative TOML policy contract payload loading."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy.contracts.payloads.toml import TomlPayloadSpec
from di_effect_tooling.repo.policy.contracts.payloads.toml import load_toml_payload
from di_effect_tooling.repo.policy.contracts.payloads.toml import load_toml_payloads
from di_effect_tooling.repo.policy.contracts.payloads.toml import loaded_payload_mapping
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_load_toml_payload_reports_missing_source(tmp_path: Path) -> None:
    loaded, issues = load_toml_payload(
        tmp_path,
        TomlPayloadSpec(
            key='demo',
            rel_path=Path('config/demo.toml'),
            missing_label='demo policy',
            parse_label='demo policy',
        ),
    )

    assert loaded.key == 'demo'
    assert loaded.payload is None
    assert issues == [f'missing demo policy: {(tmp_path / "config/demo.toml").as_posix()}']


def test_load_toml_payloads_returns_loaded_payload_mapping(tmp_path: Path) -> None:
    path = tmp_path / 'config' / 'demo.toml'
    write_toml_text_file(path, 'mode = "blocking"\n', ensure_parent=True)

    loaded, issues = load_toml_payloads(
        tmp_path,
        (
            TomlPayloadSpec(
                key='demo',
                rel_path=Path('config/demo.toml'),
                missing_label='demo policy',
                parse_label='demo policy',
            ),
        ),
    )

    assert issues == []
    assert loaded_payload_mapping(loaded) == {'demo': {'mode': 'blocking'}}

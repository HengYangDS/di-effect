"""Tests for packaged resource catalog generation helpers."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

import di_effect_cli.resources.catalog.artifacts as module
from di_effect_cli.resources.catalog.generation.packs import PackSpec
from tests._json import write_json_text_file

# ============================================================================
# Tests
# ============================================================================


def test_load_generated_at_returns_none_for_missing_file(tmp_path: Path) -> None:
    assert module.load_generated_at(tmp_path / "missing.json") is None


def test_load_generated_at_returns_none_for_invalid_json(tmp_path: Path) -> None:
    target = tmp_path / "registry.json"
    write_json_text_file(target, "{invalid json}\n")

    assert module.load_generated_at(target) is None


def test_load_generated_at_returns_timestamp_for_valid_mapping(tmp_path: Path) -> None:
    target = tmp_path / "registry.json"
    target.write_text(
        '{\n  "generated_at": "2026-04-09T00:00:00Z",\n  "resources": []\n}\n',
        encoding="utf-8",
    )

    assert module.load_generated_at(target) == "2026-04-09T00:00:00Z"


def test_catalog_artifacts_preserve_sorted_identity_and_declared_source_metadata(
    tmp_path: Path,
) -> None:
    entries = [{"uri": "z", "cid": "last"}, {"uri": "a", "cid": "first"}]
    registry = module.build_resource_registry_payload(
        entries, generated_at="bound", schema_version=1
    )
    assert registry == {
        "schema_version": 1,
        "generated_at": "bound",
        "resources": list(reversed(entries)),
    }
    lock = module.build_resource_lock_payload(
        entries, {"z": "2", "a": "1"}, release="1", generated_at="bound", schema_version=1
    )
    assert list(lock["packs"]) == ["a", "z"]
    assert list(lock["resources"]) == ["a", "z"]
    assert json.loads(module.render_catalog_payload(lock)) == lock
    packs = [
        PackSpec(
            name=name,
            org="test",
            version="1",
            root_path=tmp_path / name,
            types=[],
            owners=owners,
            tags=tags,
            registry=None,
            manifest_path=tmp_path / name / "manifest.json",
        )
        for name, owners, tags in [("z", [], []), ("a", ["owner"], ["tag"])]
    ]
    sources = module.build_pack_sources_payload(tmp_path, packs, tmp_path)
    records = sources["packs"]
    assert isinstance(records, list)
    assert len(records) == 2
    first, second = records
    assert isinstance(first, dict)
    assert isinstance(second, dict)
    assert [first["pack"], second["pack"]] == ["a", "z"]
    assert first["owners"] == ["owner"]
    assert first["tags"] == ["tag"]
    assert "owners" not in second
    assert "tags" not in second

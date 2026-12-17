"""Tests for stdlib resource URIs, records, registries and path building."""

from pathlib import Path

import pytest

from di_effect_stdlib.resources.index import ResourceRegistry
from di_effect_stdlib.resources.model.record import ResourceRecord
from di_effect_stdlib.resources.model.uri import ResourceUri
from di_effect_stdlib.resources.paths import DDB_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import DEFAULT_SQL_DIALECT
from di_effect_stdlib.resources.paths import SQL_EXTENSION
from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import build_ddb_relpath
from di_effect_stdlib.resources.paths import build_generic_relpath
from di_effect_stdlib.resources.paths import build_resource_relpath_from_uri
from di_effect_stdlib.resources.paths import build_sql_relpath
from di_effect_stdlib.resources.resolver import is_cid
from di_effect_stdlib.resources.resolver import is_resource_uri
from di_effect_stdlib.resources.resolver import parse_resource_uri
from tests._json import write_json_document_file

# ============================================================================
# Private Helpers
# ============================================================================


def _sample_record_payload() -> dict[str, str]:
    """Return the shared complete record fields for the native sample identity."""
    return {
        "uri": "res://test/pack/sql/common/examples/sample@v1",
        "cid": "sha256:abc",
        "type": "sql",
        "pack": "examples",
    }


# ============================================================================
# Tests
# ============================================================================


def test_parse_resource_uri_sql() -> None:
    uri = parse_resource_uri(
        "res://di-effect/examples/sql/common/examples/quant-scenarios/a-share-daily@v1"
    )
    assert uri.org == "di-effect"
    assert uri.pack == "examples"
    assert uri.type == "sql"
    assert uri.dialect == "common"
    assert uri.scope == "examples"
    assert uri.domain == ("quant-scenarios",)
    assert uri.name == "a-share-daily"
    assert uri.version == "v1"


def test_is_resource_uri_and_cid() -> None:
    assert is_resource_uri("res://test/pack/sql/common/demo/sample@v1") is True
    retired_uri = "resource:" + "//" + "test/pack/sql/common/demo/sample@v1"
    assert is_resource_uri(retired_uri) is False
    assert is_resource_uri("http://org/pack/sql/common/demo/sample") is False
    assert is_resource_uri(None) is False
    assert is_cid("sha256:abc") is True
    assert is_cid("cid:abc") is False
    assert is_cid("abc") is False
    assert is_cid(None) is False


def test_parse_resource_uri_validation_errors() -> None:
    with pytest.raises(ValueError):
        parse_resource_uri("http://org/pack/sql/common/demo/sample")
    with pytest.raises(ValueError):
        parse_resource_uri("res://test/pack/sql?")
    with pytest.raises(ValueError):
        parse_resource_uri("res://test/pack/sql/common/sample?")
    with pytest.raises(ValueError):
        parse_resource_uri("res://test/pack/config/sample?")


def test_parse_resource_uri_rejects_dos_type() -> None:
    uri = "res:" + "//" + "test/pack/dos/examples/sample@v1"
    with pytest.raises(ValueError):
        parse_resource_uri(uri)


def test_resource_record_from_dict_cid_and_tags() -> None:
    payload = _sample_record_payload() | {"tags": ["alpha", "beta"]}
    record = ResourceRecord.from_dict(payload)
    assert record.cid == "sha256:abc"
    assert record.tags == ("alpha", "beta")


def test_resource_record_from_dict_string_tag() -> None:
    payload = _sample_record_payload() | {"tags": "alpha"}
    record = ResourceRecord.from_dict(payload)
    assert record.tags == ("alpha",)


def test_resource_record_from_dict_empty_path() -> None:
    payload = _sample_record_payload() | {"path": ""}
    record = ResourceRecord.from_dict(payload)
    assert record.path is None


def test_resource_registry_entries_sorted() -> None:
    record_b = ResourceRecord(
        uri="res://test/pack/sql/common/examples/beta@v1",
        cid="sha256:bbb",
        type="sql",
        pack="examples",
    )
    record_a = ResourceRecord(
        uri="res://test/pack/sql/common/examples/alpha@v1",
        cid="sha256:aaa",
        type="sql",
        pack="examples",
    )
    registry = ResourceRegistry(entries=[record_b, record_a])
    assert registry.entries() == (record_a, record_b)
    assert registry.get(record_a.uri) is record_a
    assert registry.find_by_cid(record_b.cid) is record_b


def test_resource_registry_from_dict_errors() -> None:
    with pytest.raises(TypeError):
        ResourceRegistry.from_dict(["not-a-dict"])
    with pytest.raises(TypeError):
        ResourceRegistry.from_dict({"resources": 123})


def test_resource_registry_from_json_and_load(tmp_path: Path) -> None:
    payload = {
        "resources": [_sample_record_payload()],
    }
    path = tmp_path / "registry.json"
    write_json_document_file(path, payload, indent=None)
    registry = ResourceRegistry.from_json(path.read_text(encoding="utf-8"))
    assert registry.get("res://test/pack/sql/common/examples/sample@v1") is not None
    registry = ResourceRegistry.load_json(str(path))
    assert registry.get("res://test/pack/sql/common/examples/sample@v1") is not None


def test_resource_registry_from_dict_entries_key() -> None:
    payload = {
        "entries": [_sample_record_payload()],
    }
    with pytest.raises(TypeError):
        ResourceRegistry.from_dict(payload)


def test_resource_registry_load_json_empty_path() -> None:
    with pytest.raises(ValueError):
        ResourceRegistry.load_json("")


def test_build_paths_generic_and_uri() -> None:
    relpath = build_generic_relpath(
        resource_type="config",
        name="settings",
        scope="app",
        domain=("core",),
    )
    assert relpath == "config/app/core/settings"
    uri = ResourceUri(
        raw="res://test/pack/config/app/core/settings@v1",
        org="org",
        pack="pack",
        type="config",
        scope="app",
        name="settings",
        domain=("core",),
    )
    assert build_resource_relpath_from_uri(uri) == relpath


def test_build_paths_sql_and_ddb_defaults() -> None:
    sql_path = build_sql_relpath(name="sample", scope="app", domain=())
    sql_expected = "/".join(
        (SQL_RESOURCE_TYPE, DEFAULT_SQL_DIALECT, "app", f"sample{SQL_EXTENSION}")
    )
    assert sql_path == sql_expected
    ddb_path = build_ddb_relpath(name="sample", scope="app")
    ddb_expected = f"{DDB_RESOURCE_TYPE}/app/sample.dos"
    assert ddb_path == ddb_expected

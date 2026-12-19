"""Tests for resource pack mutation helpers."""

# ============================================================================
# Imports
# ============================================================================

import json
import tomllib
from pathlib import Path

import pytest
from attrs import evolve

import di_effect_cli.resources.packs.mutation as mutation_module
import di_effect_cli.resources.packs.payloads as payloads_module
import di_effect_cli.resources.packs.sources as sources_module
from di_effect_cli.resources.catalog.generation.control import RegistryRequest

# ============================================================================
# Test Data
# ============================================================================

_CATALOG = RegistryRequest(
    packs_root="packs",
    registry="resources/registry/resources.json",
    lock="resources/locks/release.lock.json",
    release="local",
    check=False,
)
_ADD = mutation_module.ResourceAddRequest(
    name="demo",
    resource_type="sql",
    pack="examples",
    scope=None,
    domain=(),
    dialect=None,
    version="v1",
    filename=None,
    content=None,
    overwrite=False,
    no_lock=False,
    catalog=_CATALOG,
)
_INIT = mutation_module.PackInitRequest(
    name="sample",
    org="test",
    version="1.0.0",
    description="Fixture pack.",
    types=(),
    owners=(),
    tags=(),
    registry="registry.json",
    packs_root="packs",
    with_metadata=True,
    overwrite=False,
)
_METADATA = mutation_module.MetadataRequest(
    uri="test.resource",
    pack="sample",
    path=None,
    owner=None,
    tags=None,
    add_tags=None,
    deprecated=None,
    packs_root="packs",
)

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def emitted(monkeypatch: pytest.MonkeyPatch) -> list[object]:
    """Collect the lines the mutation and source workflows emit."""
    lines: list[object] = []
    monkeypatch.setattr(mutation_module, "emit_line", lines.append)
    monkeypatch.setattr(sources_module, "emit_line", lines.append)
    return lines


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(
    ("resource_type", "name", "version", "filename", "content", "segments", "expected"),
    [
        (
            "sql",
            "query",
            "v2",
            None,
            "SELECT 1;\n",
            ("sql", "common", "query_v2.sql"),
            "SELECT 1;\n",
        ),
        ("ddb", "query", "v1", None, None, ("ddb", "query.dos"), "/* DDB Resource Stub */\n"),
        (
            "data",
            "unused",
            "v2",
            "sample_v2.csv",
            None,
            ("data", "sample_v2.csv"),
            "# Resource Stub\n",
        ),
    ],
)
@pytest.mark.usefixtures("emitted")
def test_resource_pack_lifecycle_preserves_content_and_metadata(
    tmp_path: Path,
    resource_type: str,
    name: str,
    version: str,
    filename: str | None,
    content: str | None,
    segments: tuple[str, ...],
    expected: str,
) -> None:
    assert mutation_module.run_resource_init_pack(tmp_path, _INIT) == 0
    pack = tmp_path / "packs" / "sample"
    manifest = json.loads((pack / "manifest.json").read_text())
    assert tomllib.loads((pack / "manifest.toml").read_text()) == manifest
    assert manifest["types"] == ["sql", "ddb", "data", "schema", "template"]
    assert mutation_module.run_resource_init_pack(tmp_path, _INIT) == 1

    add_args = evolve(
        _ADD,
        pack="sample",
        resource_type=resource_type,
        name=name,
        version=version,
        filename=filename,
        content=content,
        no_lock=True,
    )
    assert mutation_module.run_resource_add(tmp_path, add_args) == 0
    target = pack.joinpath(*segments)
    assert target.read_text() == expected
    assert mutation_module.run_resource_add(tmp_path, add_args) == 1
    assert target.read_text() == expected
    add_args = evolve(add_args, overwrite=True, content="replacement\n")
    assert mutation_module.run_resource_add(tmp_path, add_args) == 0
    assert target.read_text() == "replacement\n"

    metadata_args = evolve(
        _METADATA,
        owner="team",
        tags=["fixture"],
        add_tags=["fixture", "verified"],
        deprecated=True,
    )
    assert mutation_module.run_resource_metadata(tmp_path, metadata_args) == 0
    metadata = {
        "schema_version": 1,
        "pack": "sample",
        "resources": {
            "test.resource": {"owner": "team", "tags": ["fixture", "verified"], "deprecated": True},
        },
    }
    assert tomllib.loads((pack / "metadata.toml").read_text()) == metadata
    assert json.loads((pack / "metadata.json").read_text()) == metadata
    metadata_args = evolve(metadata_args, owner=None, tags=None, deprecated=None)
    assert mutation_module.run_resource_metadata(tmp_path, metadata_args) == 0
    assert json.loads((pack / "metadata.json").read_text()) == metadata


@pytest.mark.parametrize(("suffix", "mirror"), [("json", False), ("toml", False), ("toml", True)])
@pytest.mark.usefixtures("emitted")
def test_resource_metadata_honors_explicit_target_and_existing_mirror(
    tmp_path: Path,
    suffix: str,
    mirror: bool,
) -> None:
    pack = tmp_path / "packs" / "sample"
    pack.mkdir(parents=True)
    target = tmp_path / "overrides" / f"metadata.{suffix}"
    json_target = target.with_suffix(".json")
    if mirror:
        json_target.parent.mkdir()
        json_target.write_text("{}\n")
    args = evolve(_METADATA, path=str(target), add_tags=[], deprecated=False)
    assert mutation_module.run_resource_metadata(tmp_path, args) == 0
    expected = {"schema_version": 1, "resources": {"test.resource": {"deprecated": False}}}
    payload = (
        json.loads(target.read_text()) if suffix == "json" else tomllib.loads(target.read_text())
    )
    assert payload == expected
    assert json_target.exists() is (suffix == "json" or mirror)
    if mirror:
        assert json.loads(json_target.read_text()) == expected
    assert list(pack.iterdir()) == []


@pytest.mark.parametrize("operation", ["add", "metadata"])
def test_resource_mutation_rejects_missing_pack_without_creating_files(
    emitted: list[object],
    tmp_path: Path,
    operation: str,
) -> None:
    if operation == "add":
        code = mutation_module.run_resource_add(tmp_path, evolve(_ADD, pack="missing"))
    else:
        code = mutation_module.run_resource_metadata(tmp_path, evolve(_METADATA, pack="missing"))

    assert code == 1
    assert emitted == [f"Pack not found: {tmp_path / 'packs' / 'missing'}"]
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("invalid", ["retired-manifest", "retired-root", "missing-filename"])
def test_resource_add_refuses_invalid_pack_or_filename_without_mutation(
    emitted: list[object],
    tmp_path: Path,
    invalid: str,
) -> None:
    pack = tmp_path / "packs" / "sample"
    pack.mkdir(parents=True)
    if invalid == "retired-manifest":
        (pack / "manifest.json").write_text(json.dumps({"scripts_root": "scripts"}))
    if invalid == "retired-root":
        (pack / "scripts").mkdir()
    before = {
        str(path.relative_to(pack)): path.read_bytes() if path.is_file() else None
        for path in pack.rglob("*")
    }
    args = evolve(_ADD, pack="sample", resource_type="data")

    assert mutation_module.run_resource_add(tmp_path, args) == 1
    assert str(emitted[0]).startswith("ERROR: ")
    assert {
        str(path.relative_to(pack)): path.read_bytes() if path.is_file() else None
        for path in pack.rglob("*")
    } == before


@pytest.mark.usefixtures("emitted")
def test_run_resource_add_refreshes_registry(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pack_dir = tmp_path / "packs" / "examples"
    pack_dir.mkdir(parents=True, exist_ok=True)
    captured = {}

    def _fake_run_registry(root: Path, request: RegistryRequest) -> int:
        captured["root"] = root
        captured["request"] = request
        return 0

    monkeypatch.setattr(mutation_module, "run_registry", _fake_run_registry)

    code = mutation_module.run_resource_add(tmp_path, _ADD)

    assert code == 0
    assert (pack_dir / "sql" / "common" / "demo.sql").read_text(
        encoding="utf-8"
    ) == "-- SQL Resource Stub\n"
    assert captured["root"] == tmp_path
    args = captured["request"]
    assert args.packs_root == "packs"
    assert args.registry == "resources/registry/resources.json"
    assert args.lock == "resources/locks/release.lock.json"
    assert args.release == "local"
    assert args.check is False


def test_run_resource_add_rejects_retired_scripts_root(
    emitted: list[object], tmp_path: Path
) -> None:
    pack_dir = tmp_path / "packs" / "examples"
    (pack_dir / "scripts").mkdir(parents=True, exist_ok=True)

    code = mutation_module.run_resource_add(tmp_path, evolve(_ADD, scope="examples"))

    assert code == 1
    assert emitted == [f"ERROR: retired scripts root present: {pack_dir / 'scripts'}"]


@pytest.mark.usefixtures("emitted")
def test_run_resource_init_pack_creates_type_roots_and_manifest(tmp_path: Path) -> None:
    exit_code = mutation_module.run_resource_init_pack(
        tmp_path,
        mutation_module.PackInitRequest(
            name="demo-pack",
            org="di-effect",
            version="1.0.0",
            description="Demo pack.",
            types=["sql", "ddb", "config"],
            owners=["team-a"],
            tags=["demo"],
            registry="resources/registry/resources.json",
            packs_root="resources/packs",
            with_metadata=False,
            overwrite=False,
        ),
    )

    pack_dir = tmp_path / "resources" / "packs" / "demo-pack"
    assert exit_code == 0
    assert (pack_dir / "sql").is_dir()
    assert (pack_dir / "ddb").is_dir()
    assert (pack_dir / "config").is_dir()
    manifest_toml = (pack_dir / "manifest.toml").read_text(encoding="utf-8")
    manifest_json = (pack_dir / "manifest.json").read_text(encoding="utf-8")
    manifest_keys = [
        "description",
        "name",
        "org",
        "owners",
        "registry",
        "root",
        "schema_version",
        "tags",
        "types",
        "version",
    ]
    assert sorted(tomllib.loads(manifest_toml)) == manifest_keys
    assert sorted(json.loads(manifest_json)) == manifest_keys


def test_resource_pack_sources_add_list_and_duplicate_preserve_native_payloads(
    tmp_path: Path, emitted: list[object]
) -> None:
    messages = emitted
    path = tmp_path / "sources.toml"
    args = sources_module.SourceAddRequest(
        path=path.name,
        source_root="/declared/source",
        name=None,
        mode="local",
        trust="verified",
        readonly=True,
        notes="Fixture source.",
    )
    assert sources_module.run_resource_sources_list(tmp_path, path=path.name) == 1
    assert not path.exists()
    payloads_module.write_resource_payload(path, {"schema_version": 1, "sources": []})
    assert sources_module.run_resource_sources_list(tmp_path, path=path.name) == 0
    assert messages[-1] == "No pack sources defined."
    assert sources_module.run_resource_sources_add(tmp_path, args) == 0
    before = path.read_bytes()
    assert sources_module.run_resource_sources_list(tmp_path, path=path.name) == 0
    assert messages[-2:] == [
        "Pack sources (1):",
        "  - source: /declared/source [mode=local, trust=verified] (readonly)",
    ]
    assert sources_module.run_resource_sources_add(tmp_path, args) == 1
    args = evolve(args, name="another-name")
    assert sources_module.run_resource_sources_add(tmp_path, args) == 1
    args = evolve(args, name="source", source_root="/different/source")
    assert sources_module.run_resource_sources_add(tmp_path, args) == 1
    assert path.read_bytes() == before
    args = evolve(args, name="different", mode=None, trust=None, notes=None, readonly=None)
    assert sources_module.run_resource_sources_add(tmp_path, args) == 0
    assert sources_module.run_resource_sources_list(tmp_path, path=path.name) == 0
    assert messages[-2:] == [
        "  - source: /declared/source [mode=local, trust=verified] (readonly)",
        "  - different: /different/source [mode=local, trust=unknown]",
    ]
    absent = tmp_path / "absent-metadata.toml"
    assert payloads_module.load_metadata_payload(absent, schema_default=True) == {
        "schema_version": 1,
        "resources": {},
    }
    assert payloads_module.load_metadata_payload(absent) == {}
    assert payloads_module.load_pack_metadata_payload(tmp_path) == {}
    assert not absent.exists()


def test_resource_add_rejects_path_traversal_in_name(emitted: list[object], tmp_path: Path) -> None:
    (tmp_path / "packs" / "examples").mkdir(parents=True)

    code = mutation_module.run_resource_add(tmp_path, evolve(_ADD, name="../../evil"))

    assert code == 1
    assert str(emitted[0]).startswith("ERROR: ")
    assert sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*")) == [
        "packs",
        "packs/examples",
    ]


def test_resource_add_rejects_pack_name_outside_packs_root(
    emitted: list[object], tmp_path: Path
) -> None:
    (tmp_path / "packs").mkdir()
    (tmp_path / "outside").mkdir()

    code = mutation_module.run_resource_add(tmp_path, evolve(_ADD, pack="../outside"))

    assert code == 1
    assert str(emitted[0]).startswith("ERROR: ")
    assert list((tmp_path / "outside").iterdir()) == []


def test_run_resource_init_pack_rejects_path_traversal_name(
    emitted: list[object], tmp_path: Path
) -> None:
    code = mutation_module.run_resource_init_pack(tmp_path, evolve(_INIT, name="../evil"))

    assert code == 1
    assert str(emitted[0]).startswith("ERROR: ")
    assert sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*")) == []

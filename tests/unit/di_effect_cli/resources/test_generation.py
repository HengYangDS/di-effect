"""Tests for packaged resource catalog generation runtime."""

# ============================================================================
# Imports
# ============================================================================

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest
from attrs import evolve

import di_effect_cli.resources.catalog.generation.control as control
import di_effect_cli.resources.catalog.generation.entries as entries
import di_effect_cli.resources.catalog.generation.packs as packs
from di_effect_cli.resources.catalog.sync import REFRESH_HINT
from di_effect_core.runtime.clock.frozen import FrozenClock
from di_effect_stdlib.resources.paths import build_sql_relpath
from tests._toml import write_toml_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_run_registry_writes_registry_and_lock_via_shared_text_helper(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    registry_kwargs = {}
    lock_kwargs = {}
    monkeypatch.setattr(control, "load_pack_specs", lambda _packs_root: ([{"id": "pack-a"}], []))
    monkeypatch.setattr(
        control,
        "_collect_registry_data",
        lambda _packs, _registry_path: ([{"uri": "ddb://demo/thing"}], {"pack-a": "1.0.0"}, []),
    )

    def _fake_registry_payload(*args: object, **kwargs: object) -> dict[str, str]:
        del args
        registry_kwargs.update(kwargs)
        return {"kind": "registry"}

    def _fake_lock_payload(*args: object, **kwargs: object) -> dict[str, str]:
        del args
        lock_kwargs.update(kwargs)
        return {"kind": "lock"}

    monkeypatch.setattr(
        control,
        "build_resource_registry_payload",
        _fake_registry_payload,
    )
    monkeypatch.setattr(
        control,
        "build_resource_lock_payload",
        _fake_lock_payload,
    )
    monkeypatch.setattr(
        control, "build_pack_sources_payload", lambda *_args, **_kwargs: {"pack-a": []}
    )
    monkeypatch.setattr(control, "render_catalog_payload", lambda payload: payload["kind"] + "\n")

    exit_code = control.run_registry(
        tmp_path,
        control.RegistryRequest(
            packs_root="resources/packs",
            registry="resources/registry/resources.json",
            lock="resources/locks/release.lock.json",
            release="local",
            check=False,
        ),
        clock=FrozenClock(wall_time=1_700_000_000.5, monotonic_time=7.0),
    )

    assert exit_code == 0
    assert registry_kwargs["generated_at"] == "2023-11-14T22:13:20Z"
    assert lock_kwargs["generated_at"] == "2023-11-14T22:13:20Z"
    assert (tmp_path / "resources" / "registry" / "resources.json").read_text(
        encoding="utf-8"
    ) == "registry\n"
    assert (tmp_path / "resources" / "locks" / "release.lock.json").read_text(
        encoding="utf-8"
    ) == "lock\n"
    assert capsys.readouterr().out.splitlines() == [
        f"Wrote registry: {tmp_path / 'resources' / 'registry' / 'resources.json'}",
        f"Wrote lock: {tmp_path / 'resources' / 'locks' / 'release.lock.json'}",
    ]


def test_run_registry_check_emits_canonical_refresh_command(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    registry_path = tmp_path / "resources" / "registry" / "resources.json"
    lock_path = tmp_path / "resources" / "locks" / "release.lock.json"

    monkeypatch.setattr(control, "load_pack_specs", lambda _packs_root: ([{"id": "pack-a"}], []))
    monkeypatch.setattr(
        control,
        "_collect_registry_data",
        lambda _packs, _registry_path: ([{"uri": "ddb://demo/thing"}], {"pack-a": "1.0.0"}, []),
    )
    monkeypatch.setattr(
        control, "build_resource_registry_payload", lambda *args, **kwargs: {"kind": "registry"}
    )
    monkeypatch.setattr(
        control, "build_resource_lock_payload", lambda *args, **kwargs: {"kind": "lock"}
    )
    monkeypatch.setattr(
        control, "build_pack_sources_payload", lambda *_args, **_kwargs: {"pack-a": []}
    )
    monkeypatch.setattr(control, "render_catalog_payload", lambda payload: payload["kind"] + "\n")
    monkeypatch.setattr(control, "load_generated_at", lambda _path: "2026-04-19T00:00:00Z")
    registry_path.parent.mkdir(parents=True)
    lock_path.parent.mkdir(parents=True)
    registry_path.write_text("stale\n", encoding="utf-8")
    lock_path.write_text("stale\n", encoding="utf-8")

    exit_code = control.run_registry(
        tmp_path,
        control.RegistryRequest(
            packs_root="resources/packs",
            registry=registry_path.as_posix(),
            lock=lock_path.as_posix(),
            release="local",
            check=True,
        ),
    )

    assert exit_code == 1
    assert REFRESH_HINT == "Run di-effect resources lock to refresh registry and lock."
    assert capsys.readouterr().out.splitlines() == [
        f"Resource registry out of date: {registry_path}",
        f"Resource lock out of date: {lock_path}",
        REFRESH_HINT,
    ]


def test_parse_manifest_rejects_retired_scripts_root(tmp_path: Path) -> None:
    pack_dir = tmp_path / "examples"
    pack_dir.mkdir()

    with pytest.raises(
        ValueError,
        match="manifest.scripts_root is retired; place resources directly under type roots",
    ):
        packs.parse_manifest(
            pack_dir,
            {
                "name": "examples",
                "org": "di-effect",
                "version": "1.0.0",
                "root": ".",
                "scripts_root": "scripts",
                "types": ["sql"],
            },
            pack_dir / "manifest.toml",
        )


def test_collect_pack_entries_rejects_retired_scripts_root(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pack_root = tmp_path / "examples"
    (pack_root / "scripts").mkdir(parents=True)

    monkeypatch.setattr(entries, "load_pack_metadata_payload", lambda _root: {})
    monkeypatch.setattr(entries, "extract_catalog_metadata_overrides", lambda _metadata: ({}, []))

    collected, errors = entries.collect_pack_entries(
        packs.PackSpec(
            name="examples",
            root_path=pack_root,
            types=["sql"],
            owners=[],
            tags=[],
            org="di-effect",
            version="1.0.0",
            registry=None,
            manifest_path=pack_root / "manifest.toml",
        )
    )

    assert collected == []
    assert errors == [f"examples: retired scripts root present: {pack_root / 'scripts'}"]


@pytest.mark.parametrize(
    ("segments", "resource_type", "dialect", "tags"),
    [
        (("sql", "common", "public", "query.sql"), "sql", "common", ["shared", "sql"]),
        (
            ("sql", "postgres", "public", "finance", "query.sql"),
            "sql",
            "postgres",
            ["shared", "sql", "finance", "postgres"],
        ),
        (("ddb", "public", "finance", "query.dos"), "ddb", None, ["shared", "ddb", "finance"]),
        (("text", "public", "finance", "query.json"), "text", None, ["shared", "text", "finance"]),
        (("text", "public", "query"), "text", None, ["shared", "text"]),
    ],
)
def test_collect_pack_entries_binds_real_content_and_canonical_identity(
    tmp_path: Path,
    segments: tuple[str, ...],
    resource_type: str,
    dialect: str | None,
    tags: list[str],
) -> None:
    relative = Path(*segments).as_posix()
    pack = packs.PackSpec(
        name="examples",
        org="test",
        version="1.0.0",
        root_path=tmp_path,
        types=[resource_type],
        owners=["owner", "secondary"],
        tags=["shared", "shared"],
        registry=None,
        manifest_path=tmp_path / "manifest.toml",
    )
    path = tmp_path / relative
    path.parent.mkdir(parents=True)
    path.write_bytes(b"resource payload\n")
    name = path.stem if resource_type in {"sql", "ddb"} else path.name
    resource_path = "/".join([*relative.split("/")[:-1], name])
    uri = f"res://test/examples/{resource_path}@v1"
    expected = {
        "uri": uri,
        "cid": "sha256:" + sha256(path.read_bytes()).hexdigest(),
        "path": relative,
        "type": resource_type,
        "pack": "examples",
        "version": "v1",
        "owner": "owner",
        "tags": tags,
    }
    if dialect:
        expected["dialect"] = dialect

    assert entries.collect_pack_entries(pack) == ([expected], [])


@pytest.mark.parametrize(
    ("segments", "message"),
    [
        (("sql", "query.sql"), "sql resource path missing dialect/scope/name: {relative}"),
        (
            ("sql", "common", "public", "query.txt"),
            "sql resource must end with .sql: {relative}",
        ),
        (("ddb", "query.dos"), "ddb resource path missing scope/name: {relative}"),
        (("ddb", "public", "query.sql"), "ddb resource must end with .dos: {relative}"),
        (("text", "query.json"), "resource path missing scope/name: {relative}"),
        (("sql", "common", "public", "@v2.sql"), 'invalid version suffix in "@v2"'),
        (("ddb", "public", "query@.dos"), 'invalid version suffix in "query@"'),
        (("text", "public", "query@.json"), 'invalid version suffix in "query@"'),
        (
            ("sql", "common", "public", "query.SQL"),
            (
                "uri path mismatch: res://test/examples/sql/common/public/query@v1 -> "
                "{canonical} (actual {relative})"
            ),
        ),
        (
            ("text", "public", "query@v2.json"),
            (
                "uri path mismatch: res://test/examples/text/public/query.json@v2 -> "
                "text/public/query.json (actual {relative})"
            ),
        ),
        (
            ("SQL", "common", "public", "query.sql"),
            'unknown resource type "sql" for {relative}',
        ),
    ],
)
def test_collect_pack_entries_retains_valid_siblings_and_exact_diagnostics(
    tmp_path: Path, segments: tuple[str, ...], message: str
) -> None:
    relative = Path(*segments).as_posix()
    pack = packs.PackSpec(
        name="examples",
        org="test",
        version="1.0.0",
        root_path=tmp_path,
        types=[segments[0], "text"],
        owners=[],
        tags=[],
        registry=None,
        manifest_path=tmp_path / "manifest.toml",
    )
    for filename in (relative, "text/valid/sibling.json"):
        path = tmp_path / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("payload", encoding="utf-8")
    collected, errors = entries.collect_pack_entries(pack)

    assert {entry["path"] for entry in collected} == {"text/valid/sibling.json"}
    assert errors == [
        message.format(relative=relative, canonical=Path(*segments).with_suffix(".sql").as_posix())
    ] * pack.types.count(segments[0])
    assert all("owner" not in entry for entry in collected)


@pytest.mark.parametrize(
    "override", [{}, {"owner": "replacement", "add_tags": ["extra"]}, {"owner": ""}]
)
def test_collect_pack_entries_preserves_override_application_and_unknown_identity_order(
    tmp_path: Path, override: dict
) -> None:
    path = tmp_path / "text/public/query.json"
    path.parent.mkdir(parents=True)
    path.write_text("payload", encoding="utf-8")
    uri = "res://test/examples/text/public/query.json@v1"
    unknown = "res://test/examples/text/public/unknown.json@v1"
    (tmp_path / "metadata.json").write_text(
        json.dumps({"resources": {uri: override, unknown: {"owner": "other"}}}), encoding="utf-8"
    )
    pack = packs.PackSpec(
        name="examples",
        org="test",
        version="1.0.0",
        root_path=tmp_path,
        types=["text", "missing"],
        owners=["original"],
        tags=[],
        registry=None,
        manifest_path=tmp_path / "manifest.toml",
    )
    collected, errors = entries.collect_pack_entries(pack)

    assert len(collected) == 1
    if override.get("owner"):
        assert collected[0]["owner"] == "replacement"
        assert collected[0]["tags"] == ["text", "extra"]
        assert errors == [f"override references unknown uri: {unknown}"]
    else:
        assert collected[0]["owner"] == "original"
        assert collected[0]["tags"] == ["text"]
        expected = [
            f"override references unknown uri: {uri}",
            f"override references unknown uri: {unknown}",
        ]
        if override:
            expected.insert(0, f"override owner must be a non-empty string for {uri}")
        assert errors == expected


def test_collect_pack_entries_refuses_invalid_type_roots_without_partial_output(
    tmp_path: Path,
) -> None:
    (tmp_path / "text/public").mkdir(parents=True)
    (tmp_path / "text/public/query.json").write_text("payload", encoding="utf-8")
    (tmp_path / "sql").write_text("not a directory", encoding="utf-8")
    pack = packs.PackSpec(
        name="examples",
        org="test",
        version="1.0.0",
        root_path=tmp_path,
        types=["text", "sql"],
        owners=[],
        tags=[],
        registry=None,
        manifest_path=tmp_path / "manifest.toml",
    )

    assert entries.collect_pack_entries(pack) == (
        [],
        [f"examples: resource type root is not a directory: {tmp_path / 'sql'}"],
    )


def test_collect_pack_entries_skips_hidden_files_and_retains_content_read_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "text/public/nested").mkdir(parents=True)
    for filename in (".hidden", "a.json", "b.json"):
        (tmp_path / "text/public" / filename).write_text("payload", encoding="utf-8")
    original = entries.file_content_digest
    monkeypatch.setattr(
        entries,
        "file_content_digest",
        lambda path: None if path.name == "a.json" else original(path),
    )
    pack = packs.PackSpec(
        name="examples",
        org="test",
        version="1.0.0",
        root_path=tmp_path,
        types=["text"],
        owners=[],
        tags=[],
        registry=None,
        manifest_path=tmp_path / "manifest.toml",
    )
    collected, errors = entries.collect_pack_entries(pack)

    assert [entry["path"] for entry in collected] == ["text/public/b.json"]
    assert errors == [f"failed to read resource content: {tmp_path / 'text/public/a.json'}"]


@pytest.mark.parametrize(
    ("override", "error"),
    [
        ({"name": 1}, TypeError),
        ({"org": " "}, TypeError),
        ({"root": "outside"}, ValueError),
        ({"name": "other"}, ValueError),
        ({"types": "sql"}, TypeError),
        ({"types": [1]}, TypeError),
        ({"registry": False}, TypeError),
    ],
)
def test_pack_manifest_identity_refuses_invalid_declarations_without_mutation(
    tmp_path: Path, override: dict, error: type[Exception]
) -> None:
    manifest = {"name": tmp_path.name, "org": "test", "version": "1.0.0", "types": [" sql ", ""]}
    manifest.update(override)
    before = deepcopy(manifest)
    with pytest.raises(error):
        packs.parse_manifest(tmp_path, manifest, tmp_path / "manifest.json")
    assert manifest == before


@pytest.mark.parametrize("form", ["json", "toml"])
def test_registry_native_generation_and_check_bind_real_pack_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, form: str
) -> None:
    root = tmp_path / "packs"
    pack = root / "demo"
    payload = pack / build_sql_relpath(name="query", scope="public")
    payload.parent.mkdir(parents=True)
    payload.write_text("SELECT 1;\n")
    manifest = {
        "name": "demo",
        "org": "test",
        "version": "1.0.0",
        "types": ["sql"],
        "owners": ["owner"],
        "tags": ["tag"],
        "registry": "../../registry.json",
    }
    path = pack / f"manifest.{form}"
    if form == "json":
        path.write_text(json.dumps(manifest))
    else:
        write_toml_mapping_file(path, manifest)
    args = control.RegistryRequest(
        packs_root="packs", registry="registry.json", lock="lock.json", release="1.0.0", check=False
    )
    clock = FrozenClock(wall_time=1_700_000_000, monotonic_time=7)
    assert control.run_registry(tmp_path, args, clock=clock) == 0
    registry, lock = (tmp_path / name for name in ("registry.json", "lock.json"))
    before = {p: p.read_bytes() for p in [path, payload, registry, lock]}
    entry = json.loads(registry.read_text())["resources"][0]
    assert entry["cid"] == "sha256:" + sha256(payload.read_bytes()).hexdigest()
    assert json.loads(lock.read_text())["resources"] == {entry["uri"]: entry["cid"]}
    args = evolve(args, check=True)
    later = FrozenClock(wall_time=1_800_000_000, monotonic_time=8)
    assert control.run_registry(tmp_path, args, clock=later) == 0
    assert {p: p.read_bytes() for p in before} == before
    payload.write_text("SELECT 2;\n")
    assert control.run_registry(tmp_path, args, clock=clock) == 1
    assert registry.read_bytes() == before[registry]
    assert lock.read_bytes() == before[lock]
    loaded, errors = packs.load_pack_specs(root)
    assert errors == []
    altered = packs.PackSpec(
        name="demo",
        org="test",
        version="2.0.0",
        root_path=pack,
        types=["sql"],
        owners=[],
        tags=[],
        registry="wrong",
        manifest_path=path,
    )
    rows, versions, errors = control._collect_registry_data(
        [loaded[0], loaded[0], altered], registry
    )
    assert len(rows) == 1
    assert versions == {"demo": "1.0.0"}
    assert len(errors) == 4
    assert any("pack version mismatch" in error for error in errors)
    assert any("does not match output registry" in error for error in errors)
    monkeypatch.setattr(control, "load_pack_specs", lambda _: ([altered], []))
    assert control.run_registry(tmp_path, args, clock=clock) == 1
    monkeypatch.setattr(control, "load_pack_specs", lambda _: ([], ["manifest refused"]))
    assert control.run_registry(tmp_path, args, clock=clock) == 1
    assert registry.read_bytes() == before[registry]
    assert lock.read_bytes() == before[lock]


def test_pack_loading_retains_all_errors_and_valid_siblings(tmp_path: Path) -> None:
    assert packs.load_pack_specs(tmp_path / "absent")[1]
    (tmp_path / "missing").mkdir()
    (tmp_path / "invalid").mkdir()
    (tmp_path / "invalid/manifest.json").write_text("{")
    valid = tmp_path / "valid"
    valid.mkdir()
    (valid / "manifest.json").write_text(
        json.dumps({"name": "valid", "org": "test", "version": "1.0.0", "types": []})
    )
    result, errors = packs.load_pack_specs(tmp_path)
    assert [pack.name for pack in result] == ["valid"]
    assert len(errors) == 2
    assert result[0].owners == []
    assert result[0].tags == []
    assert result[0].registry is None

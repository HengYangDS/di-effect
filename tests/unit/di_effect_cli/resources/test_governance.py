"""Tests for resource governance helpers."""

# ============================================================================
# Imports
# ============================================================================

import json
import shutil
from collections.abc import Callable
from copy import deepcopy
from pathlib import Path

import pytest
from attrs import evolve

import di_effect_cli.resources.cli.locations as locations
import di_effect_cli.resources.cli.plugin_manifest_schema as plugin_schema
import di_effect_cli.resources.governance as resource_governance
import di_effect_cli.resources.reporting as reporting
import di_effect_core.hooks.plugins as plugins
from di_effect_cli.resources.cli.app import resources_app
from di_effect_cli.resources.schema.check import collect_schema_errors
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.resources.paths import build_sql_relpath
from di_effect_stdlib.resources.resolver import parse_resource_uri
from tests._toml import write_toml_mapping_file
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Test Data
# ============================================================================

_EXTERNAL_RULES = (
    '[locations]\nsuffixes = [".psql"]\npacks_root = "./assets/packs"\n'
    'registry_path = "./assets/registry.json"\nallowed_non_pack_prefixes = ["tools/sql/"]\n'
    'min_pack_parts = 3\n\n[uris]\nscan_suffixes = [".cfg", ".ini"]\n'
    'allowed_test_orgs = ["sandbox"]\nregistry_path = "./assets/registry-uris.json"\n'
)

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded(monkeypatch: pytest.MonkeyPatch, pytestconfig: pytest.Config) -> None:
    monkeypatch.delenv(resource_governance.RESOURCE_RULES_ENV, raising=False)
    rules = resource_governance.load_resource_rules(pytestconfig.rootpath)
    assert ".sql" in rules.locations.suffixes
    assert Path("resources/packs") == rules.locations.packs_root
    assert rules.locations.allowed_non_pack_prefixes == ()
    assert ".py" in rules.uris.scan_suffixes


@pytest.mark.parametrize("source", ["override", "root"])
def test_policy_can_load_external_toml(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, source: str
) -> None:
    monkeypatch.delenv(resource_governance.RESOURCE_RULES_ENV, raising=False)
    if source == "override":
        policy_path = tmp_path / "resource_rules.toml"
        monkeypatch.setenv("DI_EFFECT_RESOURCE_RULES_POLICY_PATH", str(policy_path))
    else:
        policy_path = tmp_path / resource_governance.RESOURCE_RULES_PATH
        policy_path.parent.mkdir(parents=True)
    write_toml_mapping_text_file(policy_path, _EXTERNAL_RULES)

    rules = resource_governance.load_resource_rules(tmp_path)

    assert rules.locations.suffixes == (".psql",)
    assert Path("assets/packs") == rules.locations.packs_root
    assert Path("assets/registry.json") == rules.locations.registry_path
    assert rules.locations.allowed_non_pack_prefixes == ("tools/sql/",)
    assert rules.locations.min_pack_parts == 3
    assert rules.uris.scan_suffixes == (".cfg", ".ini")
    assert rules.uris.allowed_test_orgs == ("sandbox",)
    assert Path("assets/registry-uris.json") == rules.uris.registry_path


@pytest.mark.parametrize(
    ("replacement", "diagnostic"),
    [
        (None, "rules.toml"),
        (("[locations]", "[locations"), "rules.toml"),
        (("[uris]", "[other]"), "[uris] must be a table"),
        (
            ('suffixes = [".psql"]', "suffixes = [1]"),
            "locations.suffixes must be a list of strings",
        ),
        (('packs_root = "./assets/packs"', 'packs_root = " "'), "locations.packs_root must be"),
        (("min_pack_parts = 3", "min_pack_parts = true"), "locations.min_pack_parts must be"),
        (("min_pack_parts = 3", "min_pack_parts = 0"), "locations.min_pack_parts must be"),
        (('allowed_test_orgs = ["sandbox"]', ""), "uris.allowed_test_orgs must be a list"),
    ],
)
def test_policy_refuses_unusable_rules_without_writes(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    replacement: tuple[str, str] | None,
    diagnostic: str,
) -> None:
    monkeypatch.delenv(resource_governance.RESOURCE_RULES_ENV, raising=False)
    if replacement is not None:
        policy_path = tmp_path / resource_governance.RESOURCE_RULES_PATH
        policy_path.parent.mkdir(parents=True)
        policy_path.write_text(_EXTERNAL_RULES.replace(*replacement), encoding="utf-8")
    before = sorted(tmp_path.rglob("*"))

    with pytest.raises(ValueError, match="resource rules .*") as refusal:
        resource_governance.load_resource_rules(tmp_path)

    assert diagnostic in str(refusal.value)
    assert sorted(tmp_path.rglob("*")) == before


@pytest.mark.parametrize(("version", "valid"), [(True, False), (1, True), (1.0, True)])
def test_declared_resource_schema_uses_json_integer_semantics(
    pytestconfig: pytest.Config, version: object, valid: bool
) -> None:
    schema = load_json_mapping(
        pytestconfig.rootpath / "resources/schema/resource-metadata.schema.json"
    )
    errors = collect_schema_errors({"schema_version": version}, schema, "metadata")
    assert bool(errors) is not valid


@pytest.fixture
def resource_schema_checkout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pytestconfig: pytest.Config
) -> Path:
    """Materialize the published resource contracts in one isolated root."""
    source = pytestconfig.rootpath
    (tmp_path / "resources/schema").mkdir(parents=True)
    for schema in source.joinpath("resources/schema").glob("resource-*.schema.json"):
        shutil.copyfile(schema, tmp_path / "resources/schema" / schema.name)
    pack = tmp_path / "resources/packs/example"
    pack.mkdir(parents=True)
    manifest = {
        "schema_version": 1,
        "name": "example",
        "org": "test",
        "version": "1.0.0",
        "root": ".",
        "types": ["sql"],
    }
    metadata = {
        "schema_version": 1,
        "resources": {"res://test/example/sql/common/global/query@1.0.0": {"owner": "data"}},
    }
    for name, payload in (("manifest", manifest), ("metadata", metadata)):
        write_toml_mapping_file(pack / f"{name}.toml", payload)
        (pack / f"{name}.json").write_text(json.dumps(payload), encoding="utf-8")
    for relative, payload in (
        ("registry/resources.json", {"schema_version": 1, "resources": []}),
        ("locks/release.lock.json", {"schema_version": 1, "release": "1.0.0", "resources": {}}),
    ):
        path = tmp_path / "resources" / relative
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(payload), encoding="utf-8")
    write_toml_mapping_file(
        tmp_path / "resources/pack-sources.toml", {"schema_version": 1, "roots": ["packs"]}
    )
    monkeypatch.delenv("DI_EFFECT_PACK_SOURCES_FILE", raising=False)
    monkeypatch.delenv("DI_EFFECT_LOG_JSON", raising=False)
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def run_schema_command(
    capsys: pytest.CaptureFixture[str],
) -> Callable[..., tuple[int, str]]:
    """Run the schema command on one root and require that the root stays unchanged."""

    def run(root: Path, *options: str) -> tuple[int, str]:
        def snapshot() -> dict[str, tuple[int, bytes | None]]:
            return {
                path.relative_to(root).as_posix(): (
                    path.stat().st_mode,
                    path.read_bytes() if path.is_file() else None,
                )
                for path in root.rglob("*")
            }

        before = snapshot()
        with pytest.raises(SystemExit) as finished:
            resources_app(["schema", *options])
        assert snapshot() == before
        captured = capsys.readouterr()
        return int(finished.value.code or 0), " ".join((captured.out + captured.err).split())

    return run


@pytest.mark.parametrize("form", ["toml", "json", "both"])
@pytest.mark.parametrize("optional", [True, False])
def test_resource_schema_cli_accepts_declared_forms_without_writes(
    resource_schema_checkout: Path,
    run_schema_command: Callable[..., tuple[int, str]],
    form: str,
    optional: bool,
) -> None:
    root = resource_schema_checkout
    pack = root / "resources/packs/example"
    for name in ("manifest", "metadata"):
        for suffix in ("toml", "json"):
            if form not in (suffix, "both") or (name == "metadata" and not optional):
                (pack / f"{name}.{suffix}").unlink()
    if not optional:
        (root / "resources/pack-sources.toml").unlink()
    code, output = run_schema_command(root)
    assert code == 0, output


@pytest.mark.parametrize(
    ("relative", "replacement", "diagnostic"),
    [
        ("packs/example/manifest.toml", "schema_version = [", "Failed to load manifest"),
        ("packs/example/metadata.json", "[]", "Failed to load metadata"),
        ("packs/example/manifest.json", '{"schema_version": 1}', "missing required key"),
        ("packs/example/manifest.json", None, "Manifest missing for pack"),
        ("packs/example/metadata.json", '{"schema_version": 2}', "Metadata mismatch"),
        (
            "packs/example/manifest.json",
            (
                '{"schema_version": 1, "name": "other", "org": "test", "version": "1.0.0", '
                '"root": ".", "types": ["sql"]}'
            ),
            "Manifest mismatch",
        ),
        ("pack-sources.toml", "schema_version = true", "expected integer"),
        ("registry/resources.json", "{", "Failed to load registry"),
        ("locks/release.lock.json", "[]", "Failed to load lock"),
        ("registry/resources.json", None, "Registry not found"),
        ("locks/release.lock.json", None, "Lock not found"),
    ],
)
def test_resource_schema_cli_refuses_invalid_inputs_without_repair(
    resource_schema_checkout: Path,
    run_schema_command: Callable[..., tuple[int, str]],
    relative: str,
    replacement: str | None,
    diagnostic: str,
) -> None:
    root = resource_schema_checkout
    path = root / "resources" / relative
    if replacement is None:
        path.unlink()
        if relative.startswith("packs/"):
            path.with_suffix(".toml").unlink()
    else:
        path.write_text(replacement, encoding="utf-8")
    code, output = run_schema_command(root)
    assert code == 1, output
    assert diagnostic in output


@pytest.mark.parametrize("name", ["pack", "registry", "lock", "metadata", "pack-sources"])
@pytest.mark.parametrize(
    ("replacement", "diagnostic"),
    [
        (None, "Schema not found"),
        ("{", "Schema JSON invalid"),
        ("[]", "Schema must be a mapping"),
        ('{"type": "invalid"}', "Schema definition invalid"),
    ],
)
def test_resource_schema_cli_refuses_unavailable_contracts(
    resource_schema_checkout: Path,
    run_schema_command: Callable[..., tuple[int, str]],
    name: str,
    replacement: str | None,
    diagnostic: str,
) -> None:
    path = resource_schema_checkout / f"resources/schema/resource-{name}.schema.json"
    if replacement is None:
        path.unlink()
    else:
        path.write_text(replacement, encoding="utf-8")
    code, output = run_schema_command(resource_schema_checkout)
    assert code == 1, output
    assert diagnostic in output


def test_resource_schema_cli_checks_explicit_source_without_default_fallback(
    resource_schema_checkout: Path,
    run_schema_command: Callable[..., tuple[int, str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = resource_schema_checkout
    override = root / "external-sources.json"
    monkeypatch.setenv("DI_EFFECT_PACK_SOURCES_FILE", str(override))
    code, output = run_schema_command(root)
    assert code == 1
    assert "Pack sources file not found" in output
    override.write_text('{"schema_version": 1}', encoding="utf-8")
    code, output = run_schema_command(root)
    assert code == 0, output


def test_resource_schema_cli_refuses_missing_pack_root(
    resource_schema_checkout: Path, run_schema_command: Callable[..., tuple[int, str]]
) -> None:
    shutil.rmtree(resource_schema_checkout / "resources/packs")
    code, output = run_schema_command(resource_schema_checkout)
    assert code == 1
    assert "Packs root not found" in output


def test_resource_schema_cli_checks_the_explicit_project_root(
    resource_schema_checkout: Path,
    run_schema_command: Callable[..., tuple[int, str]],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    elsewhere = tmp_path_factory.mktemp("elsewhere")
    monkeypatch.chdir(elsewhere)
    code, output = run_schema_command(elsewhere)
    assert code == 1
    assert "Schema not found" in output
    code, output = run_schema_command(
        resource_schema_checkout, "--project-root", str(resource_schema_checkout)
    )
    assert code == 0, output
    assert list(elsewhere.iterdir()) == []


def test_resource_schema_fixture_declares_parseable_sql_resources(
    resource_schema_checkout: Path,
) -> None:
    metadata = load_json_mapping(resource_schema_checkout / "resources/packs/example/metadata.json")
    resources = metadata["resources"]
    assert isinstance(resources, dict)
    assert len(resources) == 1
    for uri in resources:
        parsed = parse_resource_uri(uri)
        assert (parsed.type, parsed.dialect, parsed.scope, parsed.name, parsed.version) == (
            "sql",
            "common",
            "global",
            "query",
            "1.0.0",
        )


@pytest.mark.parametrize("registered", [False, True])
def test_resource_locations_preserves_registry_and_reports_only_owned_payloads(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    published_rules: resource_governance.ResourceRules,
    registered: bool,
) -> None:
    registry = tmp_path / published_rules.locations.registry_path
    registry.parent.mkdir(parents=True)
    relative_payload = build_sql_relpath(name="query", scope="global")
    records = [
        {
            "uri": "resource-one",
            "cid": "sha256:fixture",
            "type": "sql",
            "pack": "example",
            "path": relative_payload if registered else None,
        },
    ]
    registry.write_text(json.dumps({"resources": records}))
    targets = [
        f"resources/packs/example/{relative_payload}",
        "exempt/allowed.sql",
        "outside.sql",
        "resources/packs/loose.sql",
    ]
    for relative in targets:
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("SELECT 1;\n")
    before = {
        str(p.relative_to(tmp_path)): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()
    }
    captured = {}
    exempting = evolve(
        published_rules,
        locations=evolve(published_rules.locations, allowed_non_pack_prefixes=("exempt/",)),
    )

    def report(title: str, *, issues: list[str], **kwargs: object) -> int:
        captured["issues"] = issues
        return int(bool(issues))

    monkeypatch.setattr(locations, "load_resource_rules", lambda _root: exempting)
    monkeypatch.setattr(locations, "emit_issue_check_outcome", report)
    assert locations.run_resource_locations_check(tmp_path) == 1
    expected = ["outside.sql outside resources/packs (move into a resource pack)"]
    if not registered:
        expected.append(
            f"resources/packs/example/{relative_payload} not registered in "
            "resources/registry/resources.json"
        )
    expected.append("resources/packs/loose.sql missing pack-relative path")
    assert captured["issues"] == expected
    assert {
        str(p.relative_to(tmp_path)): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()
    } == before
    assert locations._split_pack_rel("resources/packs", published_rules.locations) == ("", "")


def test_resource_locations_requires_registry_and_skips_outside_selected_root(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    published_rules: resource_governance.ResourceRules,
) -> None:
    monkeypatch.chdir(tmp_path)
    assert locations.main() == 1
    assert "resource registry not found" in capsys.readouterr().err
    registry = tmp_path / published_rules.locations.registry_path
    registry.parent.mkdir(parents=True)
    registry.write_text('{"resources": []}\n')
    monkeypatch.setattr(
        locations, "_iter_resource_files", lambda *_: [tmp_path.parent / "outside.sql"]
    )
    monkeypatch.setattr(locations, "emit_issue_check_outcome", lambda *_, issues, **__: len(issues))
    assert locations.main(project_root=tmp_path) == 0
    assert registry.read_text() == '{"resources": []}\n'


def test_resource_locations_refuses_a_root_without_rules(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv(resource_governance.RESOURCE_RULES_ENV, raising=False)
    assert locations.run_resource_locations_check(tmp_path) == 1
    assert "Resource locations error: resource rules " in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    ("changed", "diagnostic"),
    [
        ("mapping", "Schema must be a dict."),
        ("required", 'Schema must require "name".'),
        ("anyOf", "Schema must define anyOf for plugin_type/adapter_type."),
        ("properties", "Schema properties must be a dict."),
        ("version", "Schema schema_version must include current EVENT_SCHEMA_VERSION."),
        ("json", "Schema JSON must be valid."),
        ("none", None),
    ],
)
def test_plugin_manifest_schema_keeps_native_contract_refusals(
    monkeypatch: pytest.MonkeyPatch, changed: str, diagnostic: str | None
) -> None:
    schema = deepcopy(plugins.manifest_schema())
    if changed == "mapping":
        schema = []
    elif changed in {"required", "anyOf", "properties"}:
        schema[changed] = []
    elif changed == "version":
        schema["properties"]["schema_version"] = {"enum": []}
    monkeypatch.setattr(plugins, "manifest_schema", lambda: schema)
    if changed == "json":
        monkeypatch.setattr(plugins, "manifest_schema_json", lambda: "{")
    errors = []
    plugin_schema._check_schema(errors)
    plugin_schema._check_validation(errors)
    assert errors == ([] if diagnostic is None else [diagnostic])


def test_plugin_manifest_validation_detects_both_inverted_outcomes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        plugins, "validate_manifest_payload", lambda payload: ["wrong"] if payload["name"] else []
    )
    errors = []
    plugin_schema._check_validation(errors)
    assert errors == [
        "Valid manifest payload should not produce errors.",
        "Invalid manifest payload should produce errors.",
    ]


def test_plugin_manifest_check_runs_without_mutation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lines: list[object] = []
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(reporting, "emit_line", lines.append)
    assert plugin_schema.main() == 0
    assert lines == ["Plugin manifest schema passed."]
    assert list(tmp_path.iterdir()) == []

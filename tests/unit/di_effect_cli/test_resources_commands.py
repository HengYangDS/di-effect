"""Tests for resource command helpers."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import NoReturn

import pytest
from cyclopts import App

import di_effect_cli.doctor.runtime.app as doctor_app
import di_effect_cli.resources as resources_module
import di_effect_cli.resources.commands as resources_commands
from di_effect_stdlib.resources.resolved import ResolvedResource
from tests._cli_app import invoke
from tests._json import parse_json_mapping_text

# ============================================================================
# Private Helpers
# ============================================================================


def _report(rows: dict[str, str]) -> str:
    """Render the resolved-resource report the command prints for the given summary rows."""
    width = max(len(label) for label in rows)
    lines = ["Resolved Resource", "=================", "", "Summary"]
    lines.extend(f"  {label.ljust(width)} : {value}" for label, value in rows.items())
    return "\n".join(lines) + "\n"


# ============================================================================
# Tests
# ============================================================================


def test_resolve_path_handles_none() -> None:
    assert resources_commands._resolve_path(None) is None
    assert resources_commands._resolve_path("") is None


def test_resolve_path_handles_oserror(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def _raise(self: Path, *args: object, **kwargs: object) -> NoReturn:
        raise OSError("boom")

    monkeypatch.setattr(Path, "resolve", _raise, raising=True)
    value = str(tmp_path / "alpha")
    path = resources_commands._resolve_path(value)
    assert path == Path(value).expanduser()


def test_resolve_paths_filters_empty(tmp_path: Path) -> None:
    values = [str(tmp_path / "one"), "", str(tmp_path / "two")]
    paths = resources_commands._resolve_paths(values)
    assert [path.name for path in paths] == ["one", "two"]


def test_resources_command_resolve_path(tmp_path: Path) -> None:
    app = App()
    app.command(resources_commands.resources)
    target = tmp_path / "data.txt"
    target.write_text("ok", encoding="utf-8")

    result = invoke(app, ["resources", "resolve", str(target)])

    assert result.exit_code == 0
    assert result.stderr == ""
    assert result.stdout == _report(
        {"Input": str(target), "Path": str(target), "Source": "absolute"}
    )


def test_resources_command_resolve_json(tmp_path: Path) -> None:
    app = App()
    app.command(resources_commands.resources)
    target = tmp_path / "data.txt"
    target.write_text("ok", encoding="utf-8")

    result = invoke(app, ["resources", "resolve", str(target), "--json"])

    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.stdout)
    assert payload["value"] == str(target)
    assert payload["path"] == str(target)
    assert payload["source"] == "absolute"


def test_resources_command_builds_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    class StubResolver:
        def __init__(self, config: object) -> None:
            captured["config"] = config

        def resolve(self, value: str, resource_type: str | None = None) -> ResolvedResource:
            captured["value"] = value
            captured["type"] = resource_type
            return ResolvedResource(
                value=value,
                path=tmp_path / "resolved.txt",
                source="absolute",
            )

    monkeypatch.setattr(resources_commands, "ResourceResolver", StubResolver)

    app = App()
    app.command(resources_commands.resources)
    registry = tmp_path / "registry.json"
    packs_root = tmp_path / "packs"
    root_one = tmp_path / "root1"
    root_two = tmp_path / "root2"

    result = invoke(
        app,
        [
            "resources",
            "resolve",
            "alpha",
            "--type",
            "sql",
            "--registry",
            str(registry),
            "--packs-root",
            str(packs_root),
            "--root",
            str(root_one),
            "--root",
            str(root_two),
            "--strict",
            "--no-verify",
        ],
    )
    assert result.exit_code == 0
    config = captured["config"]
    assert config.packs_root == packs_root.resolve()
    assert config.registry_path == registry.resolve()
    assert config.roots == (root_one.resolve(), root_two.resolve())
    assert config.strict is True
    assert config.verify is False
    assert captured["value"] == "alpha"
    assert captured["type"] == "sql"
    assert result.stdout == _report(
        {
            "Input": "alpha",
            "Path": str((tmp_path / "resolved.txt").resolve()),
            "Source": "absolute",
        }
    )


def test_product_app_resolves_the_resources_group() -> None:
    product = doctor_app.build_product_app()

    assert product["resources"] is resources_commands.resources


@pytest.mark.parametrize("shell", ["zsh", "bash"])
def test_generated_completion_script_names_the_product_commands(shell: str) -> None:
    script = doctor_app.build_product_app().generate_completion(shell=shell)

    assert "di-effect" in script
    for command in ("doctor", "init", "resources", "graph", "plan", "plugins", "resolve"):
        assert command in script


def test_resources_package_boundary_has_no_registration_helper() -> None:
    assert hasattr(resources_module, "register_resources_command") is False


@pytest.mark.parametrize(
    ("content", "verify", "registered", "error"),
    [
        (b"select 1;\n", True, True, None),
        (b"select 2;\n", True, True, ValueError),
        (b"select 2;\n", False, True, None),
        (b"select 1;\n", True, False, FileNotFoundError),
    ],
    ids=["registered", "tampered", "explicit-no-verify", "strict-unregistered"],
)
def test_resources_resolve_registered_pack_contract(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    content: bytes,
    *,
    verify: bool,
    registered: bool,
    error: type[Exception] | None,
) -> None:
    monkeypatch.delenv("DI_EFFECT_RESOURCE_AUDIT_PATH", raising=False)
    uri = "res://test/examples/sql/common/examples/sample@v1"
    cid = "sha256:4a45092ccf992ea92250053a80b931b787924ba61648f420555511b84f10ab6c"
    packs = tmp_path / "packs"
    relative = Path("sql") / "common" / "examples" / "sample.sql"
    target = packs / "examples" / relative
    target.parent.mkdir(parents=True)
    target.write_bytes(content)
    registry = tmp_path / "registry.json"
    record = {
        "uri": uri,
        "cid": cid,
        "type": "sql",
        "pack": "examples",
        "path": relative.as_posix(),
        "version": "v1",
        "dialect": "common",
        "owner": "test",
        "tags": [],
    }
    registry.write_text(
        json.dumps({"schema_version": 1, "resources": [record] if registered else []}),
        encoding="utf-8",
    )
    foreign = tmp_path / "unmanaged.txt"
    foreign.write_bytes(b"preserve unrelated content\n")
    before = {path: path.read_bytes() for path in (target, registry, foreign)}
    app = App()
    app.command(resources_commands.resources)
    args = [
        "resources",
        "resolve",
        uri,
        "--registry",
        str(registry),
        "--packs-root",
        str(packs),
        "--strict",
        "--json",
        "--verify" if verify else "--no-verify",
    ]
    if error is None:
        result = invoke(app, args)
        assert result.exit_code == 0, result.output
        assert parse_json_mapping_text(result.stdout) == {
            "value": uri,
            "path": str(target),
            "source": "registry",
            "uri": uri,
            "cid": cid,
            "pack": "examples",
            "type": "sql",
            "version": "v1",
            "dialect": "common",
        }
    else:
        with pytest.raises(error):
            app(args, exit_on_error=False, result_action="return_value")
        assert capsys.readouterr().out == ""
    assert {path: path.read_bytes() for path in before} == before

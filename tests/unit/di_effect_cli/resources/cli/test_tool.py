"""Tests for the resources command group."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_cli.resources.catalog.generation.defaults as defaults
import di_effect_cli.resources.cli.app as resource_app
import di_effect_cli.resources.cli.tool.commands as commands
import di_effect_cli.resources.cli.uris.control as uris_control
from di_effect_cli.resources.roots import resolve_root

# ============================================================================
# Test Data
# ============================================================================

APP = resource_app.resources_app

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def dispatched(monkeypatch: pytest.MonkeyPatch) -> dict[str, tuple[object, ...]]:
    """Replace every workflow behind the tool commands and record what each receives."""
    calls: dict[str, tuple[object, ...]] = {}

    def record(name: str) -> object:
        def workflow(*args: object, **options: object) -> int:
            calls[name] = (*args, options) if options else args
            return 0

        return workflow

    for name in (
        "run_registry",
        "run_resource_add",
        "run_resource_init_pack",
        "run_resource_metadata",
        "run_resource_sources_list",
        "run_resource_sources_add",
        "run_resource_audit",
        "run_resource_health",
    ):
        monkeypatch.setattr(commands, name, record(name))
    return calls


# ============================================================================
# Private Helpers
# ============================================================================


def _run(*tokens: str) -> int:
    """Run the resources group on tokens and return its exit code."""
    with pytest.raises(SystemExit) as finished:
        APP(list(tokens))
    return int(finished.value.code or 0)


# ============================================================================
# Tests
# ============================================================================


def test_group_declares_the_resource_commands() -> None:
    assert set(APP) >= {
        "add",
        "audit",
        "check",
        "health",
        "init-pack",
        "locations",
        "lock",
        "metadata",
        "plugin-manifest-schema",
        "schema",
        "sources-add",
        "sources-list",
        "uris",
    }


def test_lock_command_uses_public_registry_entrypoint(
    dispatched: dict[str, tuple[object, ...]],
) -> None:
    assert _run("lock") == 0

    root, args = dispatched["run_registry"]
    assert root == resolve_root()
    assert args.check is False
    assert args.packs_root == str(defaults.DEFAULT_PACKS_ROOT)
    assert args.registry == str(defaults.DEFAULT_REGISTRY_PATH)
    assert args.lock == str(defaults.DEFAULT_LOCK_PATH)
    assert args.release == defaults.DEFAULT_RELEASE


def test_check_command_uses_public_registry_entrypoint(
    dispatched: dict[str, tuple[object, ...]], tmp_path: Path
) -> None:
    assert _run("check", "--lock", "other.json", "--project-root", str(tmp_path)) == 0

    root, args = dispatched["run_registry"]
    assert root == tmp_path
    assert args.check is True
    assert args.lock == "other.json"


def test_add_command_uses_resource_runtime_entrypoint(
    dispatched: dict[str, tuple[object, ...]],
) -> None:
    assert _run("add", "--name", "demo") == 0

    _root, args = dispatched["run_resource_add"]
    assert args.name == "demo"
    assert args.resource_type == "sql"
    assert args.pack == "examples"
    assert args.scope == "examples"
    assert args.domain == []
    assert args.version == "v1"
    assert (args.overwrite, args.no_lock) == (False, False)
    assert args.catalog.registry == str(defaults.DEFAULT_REGISTRY_PATH)
    assert args.catalog.check is False


def test_add_command_binds_every_declared_option(
    dispatched: dict[str, tuple[object, ...]],
) -> None:
    code = _run(
        *("add", "--name", "demo", "--type", "data", "--pack", "p", "--scope", "s"),
        *("--domain", "a", "--domain", "b", "--dialect", "duckdb", "--version", "v2"),
        *("--filename", "f.csv", "--content", "x", "--overwrite", "--no-lock"),
        *("--packs-root", "packs", "--registry", "r.json", "--lock", "l.json", "--release", "9"),
    )

    _root, args = dispatched["run_resource_add"]
    assert code == 0
    assert (args.resource_type, args.pack, args.scope, args.domain) == (
        "data",
        "p",
        "s",
        ["a", "b"],
    )
    assert (args.dialect, args.version, args.filename, args.content) == (
        "duckdb",
        "v2",
        "f.csv",
        "x",
    )
    assert (args.overwrite, args.no_lock) == (True, True)
    assert (args.catalog.packs_root, args.catalog.registry) == ("packs", "r.json")
    assert (args.catalog.lock, args.catalog.release) == ("l.json", "9")


def test_init_pack_and_metadata_keep_their_declared_negative_flags(
    dispatched: dict[str, tuple[object, ...]],
) -> None:
    assert _run("init-pack", "--name", "p", "--type", "sql", "--type", "ddb", "--no-metadata") == 0
    _root, init = dispatched["run_resource_init_pack"]
    assert (init.types, init.owners, init.tags) == (["sql", "ddb"], [], [])
    assert (init.org, init.version, init.description) == (
        "di-effect",
        "1.0.0",
        "New resource pack.",
    )
    assert (init.with_metadata, init.overwrite) == (False, False)

    assert _run("metadata", "--uri", "u", "--no-deprecated", "--tag", "a", "--add-tag", "b") == 0
    _root, metadata = dispatched["run_resource_metadata"]
    assert (metadata.pack, metadata.path, metadata.owner) == ("examples", None, None)
    assert (metadata.tags, metadata.add_tags, metadata.deprecated) == (["a"], ["b"], False)
    assert _run("metadata", "--uri", "u") == 0
    assert dispatched["run_resource_metadata"][1].deprecated is None


def test_sources_and_audit_commands_bind_their_options(
    dispatched: dict[str, tuple[object, ...]], tmp_path: Path
) -> None:
    assert (
        _run("sources-add", "--root", "/pack", "--writable", "--project-root", str(tmp_path)) == 0
    )
    root, source = dispatched["run_resource_sources_add"]
    assert root == tmp_path
    assert (source.source_root, source.readonly, source.name) == ("/pack", False, None)

    assert _run("sources-list", "--path", "s.toml") == 0
    assert dispatched["run_resource_sources_list"][1] == {"path": "s.toml"}
    assert _run("audit") == 0
    assert dispatched["run_resource_audit"][1] == {"path": None, "group_by": "uri", "top": 20}


def test_health_command_uses_public_health_entrypoint(
    dispatched: dict[str, tuple[object, ...]],
) -> None:
    assert _run("health") == 0

    assert dispatched["run_resource_health"] == (
        resolve_root(),
        {"packs_root": str(defaults.DEFAULT_PACKS_ROOT)},
    )


@pytest.mark.parametrize(
    "tokens",
    [
        ("add", "--name", "x", "--no-overwrite"),
        ("add", "--name", "x", "--no-no-lock"),
        ("add", "--name", "x", "--empty-domain"),
        ("add", "--name", "x", "--domain", "a", "b"),
        ("add", "--name", "x", "--config", "c.toml"),
        ("init-pack", "--name", "x", "--empty-type"),
        ("metadata", "--uri", "u", "--empty-tag"),
        ("add",),
        ("health", "extra"),
        ("unknown",),
    ],
)
def test_group_refuses_undeclared_input_with_usage_exit_code(
    dispatched: dict[str, tuple[object, ...]], tokens: tuple[str, ...]
) -> None:
    assert _run(*tokens) == 2
    assert dispatched == {}


def test_command_exit_code_is_the_workflow_result(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(commands, "run_resource_health", lambda *_, **__: 3)

    assert _run("health") == 3
    assert resource_app.main(["health"]) == 3
    assert resource_app.main(["unknown"]) == 2


def test_uris_command_scopes_paths_by_targets_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}

    def _fake_check(root: Path, paths: list[Path]) -> int:
        captured["call"] = (root, paths)
        return 0

    (tmp_path / "a.md").write_text("x", encoding="utf-8")
    (tmp_path / "targets.txt").write_text("a.md\nmissing.md\n", encoding="utf-8")
    monkeypatch.setattr(uris_control, "run_resource_uri_check", _fake_check)

    assert (
        _run("uris", "b.md", "--targets-file", "targets.txt", "--project-root", str(tmp_path)) == 0
    )
    assert captured["call"] == (tmp_path, [Path("b.md"), Path("a.md")])
    assert uris_control.main(["--project-root", str(tmp_path)]) == 0
    assert captured["call"] == (tmp_path, [])

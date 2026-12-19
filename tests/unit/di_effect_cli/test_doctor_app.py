"""Tests for the di-effect app wiring."""

# ============================================================================
# Imports
# ============================================================================

import pytest
from cyclopts import App

import di_effect_cli.doctor.extensions.inspection as plugins
import di_effect_cli.doctor.runtime.app as doctor_app
from di_effect_cli.output import LOG_JSON_ENV
from di_effect_cli.output import is_log_json
from tests._cli_app import invoke
from tests._cli_output import plain_output
from tests._doctor_plugin_doubles import DummyEntryPoint

# ============================================================================
# Tests
# ============================================================================


def test_product_app_registers_only_the_product_commands() -> None:
    product = doctor_app.build_product_app()

    assert sorted(name for name in product if name not in ("--help", "-h")) == [
        "--install-completion",
        "doctor",
        "init",
        "resources",
    ]
    assert sorted(name for name in product["doctor"] if not name.startswith("-")) == [
        "graph",
        "plan",
        "plugins",
    ]


def test_root_help_lists_the_commands_and_the_single_global_option() -> None:
    result = invoke(doctor_app.build_app(), ["--help"])

    output = plain_output(result.stdout)
    assert result.exit_code == 0
    for name in ("doctor", "init", "resources", "--install-completion", "--log-json"):
        assert name in output


def test_root_declares_only_its_global_option_and_tokens_argument() -> None:
    names = sorted(
        name
        for argument in doctor_app.build_app().assemble_argument_collection()
        for name in argument.names
    )

    assert names == ["--log-json", "--no-log-json", "TOKENS"]


@pytest.mark.parametrize(
    ("command_path", "options"),
    [
        (
            ["doctor", "plan"],
            [
                "--check",
                "--export",
                "--factory",
                "--filter",
                "--import",
                "--json",
                "--limit",
                "--no-check",
                "--no-json",
                "--no-prune",
                "--no-prune-strict",
                "--no-strict",
                "--prune",
                "--prune-strict",
                "--strict",
            ],
        ),
        (
            ["doctor", "graph"],
            [
                "--edges-summary",
                "--factory",
                "--graph-json",
                "--graph-mermaid",
                "--include-lazy",
                "--json",
                "--mermaid",
                "--no-edges-summary",
                "--no-json",
                "--strong-only",
            ],
        ),
        (
            ["doctor", "plugins"],
            [
                "--check",
                "--json",
                "--no-check",
                "--no-json",
                "--no-strict",
                "--no-verbose",
                "--strict",
                "--verbose",
            ],
        ),
        (
            ["init"],
            [
                "--dry-run",
                "--force",
                "--no-dry-run",
                "--no-force",
                "--plugin-dir",
                "--plugin-name",
            ],
        ),
    ],
)
def test_leaf_commands_declare_only_their_listed_options(
    command_path: list[str], options: list[str]
) -> None:
    command = doctor_app.build_product_app()
    for name in command_path:
        command = command[name]

    declared = sorted(
        name for argument in command.assemble_argument_collection() for name in argument.names
    )

    assert declared == options


@pytest.mark.parametrize(
    "args",
    [
        ["doctor", "plan", "--unknown-option", "x"],
        ["doctor", "unknown-command"],
        ["init", "--plugin-name", "demo", "--unknown-option", "x"],
    ],
)
def test_unknown_command_or_option_is_a_usage_error(args: list[str]) -> None:
    result = invoke(doctor_app.build_app(), args)

    assert result.exit_code == 2
    assert result.stdout == ""


def test_log_json_option_selects_the_json_mode_for_every_command(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv(LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(plugins, "_iter_entry_points", lambda _group: [])

    assert invoke(doctor_app.build_app(), ["--log-json", "doctor", "plugins"]).exit_code == 0
    assert is_log_json() is True

    assert invoke(doctor_app.build_app(), ["doctor", "plugins"]).exit_code == 0
    assert is_log_json() is False


def test_discovered_plugin_app_becomes_a_command(monkeypatch: pytest.MonkeyPatch) -> None:
    plugin = App(help="Demo plugin.")

    @plugin.command
    def hello(*, name: str = "world") -> int:
        """Return the length of the name as the exit code."""
        return len(name)

    entries = [DummyEntryPoint("demo", plugin)]
    monkeypatch.setattr(plugins, "_iter_entry_points", lambda _group: entries)

    result = invoke(doctor_app.build_app(), ["demo", "hello", "--name", "abc"])

    assert result.exit_code == 3
    assert result.output == ""

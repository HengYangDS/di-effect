"""Tests for di_effect_orchestration.runtime.task_invocation."""

# ============================================================================
# Imports
# ============================================================================

import ast
import json
import subprocess
import sys
from pathlib import Path

import pytest

import di_effect_cli.doctor.extensions.inspection as cli_plugins
import di_effect_cli.doctor.runtime.app as cli_app
import di_effect_orchestration.runtime.task_invocation as module
from tests._cli_app import invoke
from tests._doctor_plugin_doubles import DummyEntryPoint
from tests._namespace import module_double
from tests._toml import load_toml_mapping_file

# ============================================================================
# Test Data
# ============================================================================

_PLUGIN_GROUP = "di_effect_cli.plugins"
_BLOCK_CLI_AND_RUN = """
import sys


class _NoCli:
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split(".")[0] == "di_effect_cli":
            raise ModuleNotFoundError(fullname)
        return None


sys.meta_path.insert(0, _NoCli())
import di_effect_orchestration
import di_effect_orchestration.runtime.task_invocation as module

code = module.main(["--task", "upper", "--callable", "builtins.str", "--inputs-json", '["ok"]'])
assert not any(name.split(".")[0] == "di_effect_cli" for name in sys.modules)
raise SystemExit(code)
"""

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture(autouse=True)
def _clear_log_format(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LOG_FORMAT", raising=False)


# ============================================================================
# Tests
# ============================================================================


def test_run_task_callable_resolves_importable_reference(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_module = module_double("tests_fake_tasks")

    def add_one(value: int) -> int:
        return value + 1

    vars(fake_module)["add_one"] = add_one
    monkeypatch.setitem(sys.modules, "tests_fake_tasks", fake_module)

    payload = module.run_task_callable(
        task_name="add",
        callable_ref="tests_fake_tasks.add_one",
        inputs=(1,),
        io_kind="compute",
    )

    assert payload == {
        "task_id": "add",
        "callable": "tests_fake_tasks.add_one",
        "io_kind": "compute",
        "result": 2,
    }


def test_main_writes_payload(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    fake_module = module_double("tests_fake_tasks_cli")

    def render(value: str) -> str:
        return value.upper()

    vars(fake_module)["render"] = render
    monkeypatch.setitem(sys.modules, "tests_fake_tasks_cli", fake_module)
    output = tmp_path / "task.json"

    exit_code = module.main(
        [
            "--task",
            "render",
            "--callable",
            "tests_fake_tasks_cli.render",
            "--inputs-json",
            '["ok"]',
            "--output-json",
            str(output),
        ]
    )

    assert exit_code == 0
    document = json.loads(output.read_text(encoding="utf-8"))
    assert list(document) == ["schema_version", "ok", "task_id", "callable", "io_kind", "result"]
    assert (document["schema_version"], document["ok"], document["result"]) == (1, True, "OK")


@pytest.mark.parametrize(
    ("body", "error_type", "message"),
    [
        ("import missing_task_dependency\n", ModuleNotFoundError, "missing_task_dependency"),
        ("from .missing import dependency\n", ModuleNotFoundError, "task_import_custody.missing"),
        (
            "raise ImportError('task initialization failed')\n",
            ImportError,
            "task initialization failed",
        ),
    ],
)
def test_task_import_failures_never_execute_a_parent_fallback(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    body: str,
    error_type: type[ImportError],
    message: str,
) -> None:
    package = tmp_path / "task_import_custody"
    package.mkdir()
    (package / "__init__.py").write_text(
        "class broken:\n    @staticmethod\n    def run():\n        return 'incorrect fallback'\n",
        encoding="utf-8",
    )
    (package / "broken.py").write_text(body, encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    output = tmp_path / "failure.json"
    try:
        with pytest.raises(error_type, match=message):
            module.run_task_callable(
                task_name="broken", callable_ref="task_import_custody.broken.run"
            )
        assert (
            module.main(
                [
                    "--task",
                    "broken",
                    "--callable",
                    "task_import_custody.broken.run",
                    "--output-json",
                    str(output),
                ]
            )
            == 1
        )
        captured = capsys.readouterr()
        record = json.loads(captured.err)
        assert record["level"] == "error"
        assert message in record["message"]
        assert (record["task"], record["callable"]) == ("broken", "task_import_custody.broken.run")
        refusal = json.loads(captured.out)
        assert list(refusal) == ["schema_version", "ok", "problem"]
        assert (refusal["schema_version"], refusal["ok"]) == (1, False)
        assert list(refusal["problem"]) == ["title", "evidence", "impact", "fix"]
        assert message in refusal["problem"]["evidence"]
        assert not output.exists()
    finally:
        sys.modules.pop("task_import_custody.broken", None)
        sys.modules.pop("task_import_custody", None)


def test_callable_reference_resolves_nested_attributes(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_module = module_double("task_nested_attributes")

    class Tasks:
        @staticmethod
        def run() -> str:
            return "nested"

    vars(fake_module)["Tasks"] = Tasks
    monkeypatch.setitem(sys.modules, "task_nested_attributes", fake_module)
    assert module.resolve_callable_ref("task_nested_attributes.Tasks.run") is Tasks.run


@pytest.mark.parametrize(
    ("reference", "error_type", "message"),
    [
        ("", ValueError, "module-qualified"),
        ("str", ValueError, "module-qualified"),
        ("absent_task_package.member.run", ImportError, "could not import callable reference"),
        ("builtins.str.<locals>.run", ValueError, "local callables are not importable"),
        ("builtins.Ellipsis", TypeError, "resolved task target is not callable"),
        ("builtins.absent_task_attribute", AttributeError, "absent_task_attribute"),
    ],
)
def test_callable_reference_refuses_invalid_targets(
    reference: str, error_type: type[Exception], message: str
) -> None:
    with pytest.raises(error_type, match=message):
        module.resolve_callable_ref(reference)


@pytest.mark.parametrize("raw", ["{}", "null", "true", "1", '"not a list"'])
def test_cli_refuses_non_list_inputs_without_task_execution(
    raw: str, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    output = tmp_path / "invalid.json"
    assert (
        module.main(
            [
                "--task",
                "invalid",
                "--callable",
                "builtins.str",
                "--inputs-json",
                raw,
                "--output-json",
                str(output),
            ]
        )
        == 1
    )
    captured = capsys.readouterr()
    record = json.loads(captured.err)
    assert record["level"] == "error"
    assert record["message"] == "task invoke failed: --inputs-json must decode to a JSON list"
    refusal = json.loads(captured.out)
    assert (refusal["schema_version"], refusal["ok"]) == (1, False)
    assert refusal["problem"]["evidence"] == "--inputs-json must decode to a JSON list"
    assert not output.exists()


def test_output_json_write_failure_emits_a_refusal(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    output = tmp_path / "output_dir"
    output.mkdir()

    exit_code = module.main(
        [
            "--task",
            "upper",
            "--callable",
            "builtins.str",
            "--inputs-json",
            '["ok"]',
            "--output-json",
            str(output),
        ]
    )

    assert exit_code == 1
    captured = capsys.readouterr()
    refusal = json.loads(captured.out)
    assert list(refusal) == ["schema_version", "ok", "problem"]
    assert (refusal["schema_version"], refusal["ok"]) == (1, False)
    assert str(output) in refusal["problem"]["evidence"]
    record = json.loads(captured.err)
    assert (record["level"], record["task"], record["callable"]) == (
        "error",
        "upper",
        "builtins.str",
    )
    assert record["message"].startswith("task invoke failed: ")


def test_cli_writes_json_safe_result_to_stdout(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        module.main(["--task", "opaque", "--callable", "builtins.set", "--inputs-json", '["ab"]'])
        == 0
    )
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert list(payload) == ["schema_version", "ok", "task_id", "callable", "io_kind", "result"]
    assert (payload["schema_version"], payload["ok"]) == (1, True)
    assert payload["task_id"] == "opaque"
    assert ast.literal_eval(payload["result"]) == {"a", "b"}
    assert captured.out.startswith('{\n  "schema_version": 1,\n  "ok": true,\n')
    assert captured.err == ""


def test_cli_usage_errors_exit_with_the_usage_code(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as missing:
        module.main(["--task", "incomplete"])
    with pytest.raises(SystemExit) as unknown:
        module.main(["--task", "x", "--callable", "builtins.str", "--unknown"])

    assert (missing.value.code, unknown.value.code) == (2, 2)
    assert capsys.readouterr().out == ""


def test_app_declares_the_emitted_command_line_with_its_defaults() -> None:
    command = module.app["task"]["invoke"]
    options = {
        argument.parameter.name[0]: argument.field_info.default
        for argument in command.assemble_argument_collection()
    }

    assert module.app.name == ("orchestration",)
    assert options["--io-kind"] == "compute"
    assert options["--inputs-json"] == "[]"
    assert options["--output-json"] == ""
    assert set(options) == {"--task", "--callable", "--io-kind", "--inputs-json", "--output-json"}


def test_distribution_registers_the_app_as_a_cli_plugin() -> None:
    manifest = load_toml_mapping_file(
        Path(__file__).resolve().parents[3] / "packages/di-effect-orchestration/pyproject.toml"
    )

    assert manifest["project"]["entry-points"][_PLUGIN_GROUP] == {
        "orchestration": "di_effect_orchestration.runtime.task_invocation:app"
    }


def test_cli_runs_the_emitted_command_line_through_the_plugin(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    entries = [DummyEntryPoint("orchestration", module.app)]
    monkeypatch.setattr(cli_plugins, "_iter_entry_points", lambda _group: entries)
    command = ["orchestration", "task", "invoke", "--task", "upper", "--io-kind", "compute"]

    done = invoke(
        cli_app.build_app(), [*command, "--callable", "builtins.str", "--inputs-json", '["ok"]']
    )
    failed = invoke(
        cli_app.build_app(), [*command, "--callable", "builtins.str", "--inputs-json", "{}"]
    )
    listed = invoke(cli_app.build_app(), ["doctor", "plugins", "--json"])

    assert done.exit_code == 0
    assert json.loads(done.stdout) == {
        "schema_version": 1,
        "ok": True,
        "task_id": "upper",
        "callable": "builtins.str",
        "io_kind": "compute",
        "result": "ok",
    }
    assert done.stderr == ""
    assert failed.exit_code == 1
    refusal = json.loads(failed.stdout)
    assert (refusal["schema_version"], refusal["ok"]) == (1, False)
    assert refusal["problem"]["evidence"] == "--inputs-json must decode to a JSON list"
    record = json.loads(failed.stderr)
    assert (record["level"], record["message"]) == (
        "error",
        "task invoke failed: --inputs-json must decode to a JSON list",
    )
    assert json.loads(listed.stdout)["plugins"][0]["status"] == "loaded"


def test_module_runs_without_the_cli_distribution() -> None:
    result = subprocess.run(
        [sys.executable, "-B", "-c", _BLOCK_CLI_AND_RUN],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["result"] == "ok"

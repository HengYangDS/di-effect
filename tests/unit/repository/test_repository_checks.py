"""Tests that the repository's own checks and the proof's gates state the same rules."""

# ============================================================================
# Imports
# ============================================================================

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from tests._factories import repository_root
from tests.unit.repository.test_proof_gates import _proof

# ============================================================================
# Test Data
# ============================================================================

ROOT = repository_root()
RUFF = ROOT / ".config" / "checks" / "ruff" / "ruff.toml"
NOXFILE = ROOT / "noxfile.py"
PIPELINES = (ROOT / ".github" / "workflows" / "ci.yml", ROOT / ".gitlab-ci.yml")
# The rule families the proof's static gate selects. ETHOS passes them to Ruff on its command line
# and declares them nowhere this repository can read, so the test states them once.
GATE_RULES = ("E", "F", "B", "I", "UP")
GATE_LINE_LENGTH = 100
TIMEOUT = 60

# ============================================================================
# Private Helpers
# ============================================================================


def _gates() -> dict[str, dict[str, object]]:
    """Return the proof's gates by id."""
    return {str(gate["id"]): gate for gate in _proof()["gates"]}


def _ruff() -> dict[str, object]:
    """Return the repository's Ruff configuration."""
    return tomllib.loads(RUFF.read_text(encoding="utf-8"))


def _gate_enforced(code: str) -> bool:
    """Tell whether a Ruff rule code belongs to a family the static gate selects."""
    match = re.match(r"[A-Z]+", code)
    return match is not None and match.group(0) in GATE_RULES


def _preview_only(code: str) -> bool:
    """Tell whether a rule runs only in preview, which the static gate does not enable."""
    result = _run([sys.executable, "-m", "ruff", "rule", code, "--output-format", "json"], ROOT)
    assert result.returncode == 0, result.stderr
    return bool(_json(result.stdout).get("preview"))


def _json(text: str) -> dict[str, object]:
    """Return one JSON object from a tool's output."""
    value = json.loads(text)
    assert isinstance(value, dict)
    return value


def _run(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run one command and return its result without raising on a non-zero exit."""
    return subprocess.run(
        command, check=False, cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT
    )


def _mise() -> str:
    """Return the mise the toolchain runs on, or fail naming it."""
    found = shutil.which("mise")
    assert found is not None, "mise is not on PATH; it installs the toolchain"
    return found


def _session(name: str) -> ast.FunctionDef:
    """Return the noxfile's session function of that name."""
    for node in ast.parse(NOXFILE.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    raise AssertionError(f"the noxfile declares no {name} session")


def _calls(function: ast.FunctionDef, attribute: str) -> list[ast.Call]:
    """Return the calls to ``session.<attribute>`` inside one session, in source order."""
    return [
        node
        for node in ast.walk(function)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == attribute
    ]


# ============================================================================
# Tests
# ============================================================================


def test_the_repository_lint_reports_an_overlong_line(tmp_path: Path) -> None:
    lint = _session("lint")
    checks = [
        [ast.literal_eval(arg) for arg in call.args if isinstance(arg, ast.Constant)]
        for call in _calls(lint, "run")
    ]
    fixture = ROOT / "tests" / "unit" / "repository" / "overlong_fixture.py"
    source = f'"""A fixture."""\n\nVALUE = "{"x" * (GATE_LINE_LENGTH - 9)}"\n'

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "--no-cache",
            "--config",
            str(RUFF),
            "--stdin-filename",
            str(fixture),
            "-",
        ],
        check=False,
        cwd=ROOT,
        input=source,
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
    )

    assert ["ruff", "check", "--no-cache", "--config"] in [check[:4] for check in checks]
    assert len(source.splitlines()[2]) == GATE_LINE_LENGTH + 1
    assert result.returncode != 0, result.stdout
    assert "line-too-long" in result.stdout or "E501" in result.stdout


def test_the_lint_rules_the_gate_enforces_are_not_ignored() -> None:
    lint = _ruff()["lint"]
    assert isinstance(lint, dict)
    ignored = [code for code in lint.get("ignore", ()) if _gate_enforced(code)]
    per_file = {
        glob: [code for code in codes if _gate_enforced(code)]
        for glob, codes in lint.get("per-file-ignores", {}).items()
    }

    assert _ruff()["line-length"] == GATE_LINE_LENGTH
    assert [code for code in ignored if not _preview_only(code)] == []
    assert {glob: codes for glob, codes in per_file.items() if codes} == {}


def test_the_declared_setup_is_the_task_the_pipelines_run() -> None:
    command = [str(part) for part in _gates()["toolchain-setup"]["command"]]
    task = command[-1]
    pipelines = {path.name: path.read_text(encoding="utf-8") for path in PIPELINES}

    result = _run([_mise(), *command[1:]], ROOT)

    assert command[:3] == ["mise", "run", "--dry-run"]
    assert {name: f"mise run {task}" in text for name, text in pipelines.items()} == {
        path.name: True for path in PIPELINES
    }
    assert result.returncode == 0, result.stderr


def test_a_setup_that_cannot_render_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    command = [str(part) for part in _gates()["toolchain-setup"]["command"]]
    task = command[-1]
    # Since mise 2026.12.9 a dry run refuses an untrusted config before it renders.
    monkeypatch.setenv("MISE_TRUSTED_CONFIG_PATHS", str(tmp_path), prepend=os.pathsep)
    (tmp_path / "mise.toml").write_text(
        f'[tasks.{task}]\nrun = "{{{{ tools.absent.path }}}}"\n', encoding="utf-8"
    )

    result = _run([_mise(), *command[1:]], tmp_path)

    assert result.returncode != 0, result.stdout
    assert "render" in (result.stdout + result.stderr).lower()


def test_the_acceptance_creates_the_catalog_it_runs_against() -> None:
    command = [str(part) for part in _gates()["ducklake-acceptance"]["command"]]
    session = _session(command[-1])
    created = _calls(session, "mkdir")
    runs = [
        call
        for call in _calls(session, "run")
        if any(
            isinstance(keyword.value, ast.Dict) for keyword in call.keywords if keyword.arg == "env"
        )
    ]

    assert command[-3:-1] == ["nox", "-s"]
    assert len(runs) == 1, "the session names the catalog to exactly one run"
    env = next(keyword.value for keyword in runs[0].keywords if keyword.arg == "env")
    assert isinstance(env, ast.Dict)
    named = {
        ast.literal_eval(key): ast.unparse(value)
        for key, value in zip(env.keys, env.values, strict=True)
        if key is not None
    }
    assert sorted(named) == ["DI_EFFECT_DUCKLAKE_CATALOG", "DI_EFFECT_DUCKLAKE_DATA"]
    assert created, "the session creates no directory"
    assert created[0].lineno < runs[0].lineno, "the directory exists before the run"
    directory = ast.unparse(created[0].func.value)
    assert named["DI_EFFECT_DUCKLAKE_DATA"] == f"str({directory})"
    root = directory.split(" / ")[0].strip("(")
    assert root in named["DI_EFFECT_DUCKLAKE_CATALOG"], "the catalog lives under the same root"

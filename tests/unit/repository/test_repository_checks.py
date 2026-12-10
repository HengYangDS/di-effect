"""Tests that the repository's own checks and the proof's gates state the same rules."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import subprocess
import tomllib
from pathlib import Path

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

ROOT = repository_root()
PROFILE = ROOT / ".ethos" / "profile.toml"
RUFF = ROOT / ".config" / "checks" / "ruff" / "ruff.toml"
NOXFILE = ROOT / "noxfile.py"
TIMEOUT = 300

# ============================================================================
# Private Helpers
# ============================================================================


def _gates() -> dict[str, dict[str, object]]:
    """Return the proof's gates by id."""
    data = tomllib.loads(PROFILE.read_text(encoding="utf-8"))
    return {str(gate["id"]): gate for gate in data["proof"]["gates"]}


def _ruff() -> dict[str, object]:
    """Return the repository's Ruff configuration."""
    return tomllib.loads(RUFF.read_text(encoding="utf-8"))


def _tool(name: str) -> str:
    """Return the path of a tool the toolchain installs, or fail naming it."""
    found = shutil.which(name)
    assert found is not None, f"{name} is not on PATH; the toolchain installs it"
    return found


def _run(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run one command and return its result without raising on a non-zero exit."""
    return subprocess.run(
        command, check=False, cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT
    )


# ============================================================================
# Tests
# ============================================================================


def test_the_repository_lint_reports_an_overlong_line(tmp_path: Path) -> None:
    long_value = "x" * 120
    module = tmp_path / "overlong.py"
    module.write_text(f'VALUE = "{long_value}"\n', encoding="utf-8")

    result = _run(
        [_tool("ruff"), "check", "--no-cache", "--config", str(RUFF), str(module)], tmp_path
    )

    reported = result.stdout + result.stderr

    assert result.returncode != 0, reported
    assert "line-too-long" in reported or "E501" in reported


def test_the_line_length_rule_the_gate_enforces_is_not_silenced() -> None:
    config = _ruff()
    ignored = {str(code) for code in config.get("lint", {}).get("ignore", ())}

    assert config["line-length"] == 100
    assert "E501" not in ignored


def test_the_declared_setup_is_the_task_the_pipelines_run() -> None:
    gate = _gates()["toolchain-setup"]
    command = [str(part) for part in gate["command"]]

    assert command == ["mise", "run", "--dry-run", "bootstrap"]
    result = _run([_tool("mise"), *command[1:]], ROOT)
    assert result.returncode == 0, result.stderr


def test_a_setup_that_cannot_render_fails(tmp_path: Path) -> None:
    (tmp_path / ".mise.toml").write_text('[tasks.setup]\nrun = "exit 3"\n', encoding="utf-8")

    result = _run([_tool("mise"), "run", "--dry-run", "absent"], tmp_path)

    assert result.returncode != 0


def test_the_acceptance_creates_the_catalog_it_runs_against() -> None:
    gate = _gates()["ducklake-acceptance"]
    command = [str(part) for part in gate["command"]]
    source = NOXFILE.read_text(encoding="utf-8")

    assert command == ["uv", "run", "--frozen", "python", "-m", "nox", "-s", "ducklake"]
    assert '"DI_EFFECT_DUCKLAKE_CATALOG":' in source
    assert '"DI_EFFECT_DUCKLAKE_DATA":' in source
    assert "catalog.sqlite" in source
    assert "mkdir(parents=True)" in source

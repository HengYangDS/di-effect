"""Tests that the proof and the environment setup use the interpreters the toolchain declares."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import os
import re
import shutil
import subprocess
import sys
import textwrap
import tomllib
from pathlib import Path
from typing import Any

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

noxfile = importlib.import_module("noxfile")

TOOLCHAIN = repository_root() / ".config" / "mise" / "config.toml"
PROFILE = repository_root() / ".ethos" / "profile.toml"
PROVIDER = "ethos.adapters.gates.python_quality:behavior_report"
MATRIX_GATE = "python-matrix"
SESSION_PREFIX = "tests-"
SESSION_REPORTS = {"junit-xml": "junit.xml", "cobertura-xml": "coverage.xml"}
# The ETHOS release under which the interpreter of the gate `behavior` was last read: the first
# declared one, named by that gate's native command in a whole run. No requirement of ETHOS
# fixes which locked interpreter the gate takes, so another release is read before it is bound.
BEHAVIOR_INTERPRETER_READ_UNDER = "0.2.0-beta.18"
# A template expression naming the path of the first Python, in either of mise's two forms.
PYTHON_PATH_TEMPLATE = re.compile(r"\{\{\s*(tools\.python(?:\[0\])?\.path)\s*\}\}")

# ============================================================================
# Private Helpers
# ============================================================================


def _toolchain_file() -> dict[str, Any]:
    """Return the toolchain file: its tools and its tasks."""
    return tomllib.loads(TOOLCHAIN.read_text(encoding="utf-8"))


def _toolchain() -> dict[str, Any]:
    """Return the tools the toolchain declares."""
    return _toolchain_file()["tools"]


def _ethos_release() -> str:
    """Return the release of the one `github:` ETHOS entry that the toolchain declares."""
    releases = [
        version
        for tool, version in _toolchain().items()
        if tool.startswith("github:") and tool.endswith("/ethos")
    ]
    assert len(releases) == 1, (
        f"the toolchain declares {len(releases)} ETHOS entries in the `github:` form, not one"
    )
    return releases[0]


def _bootstrap_command() -> str:
    """Return the command of the toolchain's `bootstrap` task, which creates the environment."""
    return _toolchain_file()["tasks"]["bootstrap"]["run"]


def _proof() -> dict[str, Any]:
    """Return the proof table of the repository profile."""
    return tomllib.loads(PROFILE.read_text(encoding="utf-8"))["proof"]


def _gate(name: str) -> dict[str, Any]:
    """Return one proof gate of the profile by its identifier."""
    return next(gate for gate in _proof()["gates"] if gate["id"] == name)


def _matrix_gate() -> dict[str, Any] | None:
    """Return the matrix gate; the profile declares it only while there is a second interpreter."""
    return next((gate for gate in _proof()["gates"] if gate["id"] == MATRIX_GATE), None)


def _matrix_sessions() -> list[str]:
    """Return the sessions the matrix gate selects: the arguments between `-s` and an option."""
    gate = _matrix_gate()
    if gate is None:
        return []
    command: list[str] = gate["command"]
    selected = command[command.index("-s") + 1 :]
    options = [index for index, argument in enumerate(selected) if argument.startswith("--")]
    return selected[: options[0]] if options else selected


# ============================================================================
# Tests
# ============================================================================


def test_behavior_obligation_maps_to_the_gate_that_ethos_runs_itself() -> None:
    gate = _gate("behavior")

    # ETHOS runs this gate on the locked interpreter, the first one the toolchain declares.
    assert _proof()["code_correctness_map"]["behavior"] == "behavior"
    assert gate.get("providers") == [PROVIDER]
    assert "command" not in gate


def test_behavior_interpreter_was_read_under_the_bound_release() -> None:
    bound = _ethos_release()

    assert bound == BEHAVIOR_INTERPRETER_READ_UNDER, (
        "read which interpreter the gate `behavior` runs under the bound ETHOS release (its "
        "native command in a whole run); if it is still the first declared interpreter, record "
        "that release in this module; if not, change the matrix with it"
    )


def test_proof_runs_each_declared_interpreter_once() -> None:
    declared = list(noxfile.PYTHONS)
    matrix = [session.removeprefix(SESSION_PREFIX) for session in _matrix_sessions()]
    gates = set(_proof()["code_correctness_gates"])

    # The gate `behavior` runs the first declared interpreter; the matrix gate runs the others, and
    # exists only while there are others.
    assert "behavior" in gates
    assert (MATRIX_GATE in gates) == (_matrix_gate() is not None) == (len(declared) > 1)
    assert [declared[0], *matrix] == declared


def test_bootstrap_names_the_first_interpreter_in_the_form_mise_gives_it() -> None:
    declared = list(noxfile.PYTHONS)

    # mise's template variable `tools.python` is one tool while one version is installed and active,
    # and a list while several are; `mise install --locked` installs every declared one first. So
    # the first interpreter's path is `tools.python.path` or `tools.python[0].path`, and the other
    # form does not render and the task stops.
    expected = "tools.python.path" if len(declared) == 1 else "tools.python[0].path"
    assert set(PYTHON_PATH_TEMPLATE.findall(_bootstrap_command())) == {expected}


def test_matrix_declares_every_report_of_the_sessions_it_runs() -> None:
    sessions = _matrix_sessions()
    declared = {
        (output["format"], session, output["path"])
        for output in (_matrix_gate() or {}).get("native_outputs", ())
        for session in output["sessions"]
    }

    expected = {("nox-json", session, "nox.json") for session in sessions}
    expected |= {
        (kind, session, f"{session}/{name}")
        for session in sessions
        for kind, name in SESSION_REPORTS.items()
    }
    assert declared == expected


def test_a_missing_interpreter_fails_the_run(tmp_path: Path) -> None:
    (tmp_path / "noxfile.py").write_text(
        textwrap.dedent(
            """
            import nox

            nox.options.error_on_missing_interpreters = True


            @nox.session(python=["3.99"])
            def tests(session: nox.Session) -> None:
                session.run("python", "-c", "pass")
            """
        ),
        encoding="utf-8",
    )

    result = subprocess.run(
        [sys.executable, "-m", "nox", "-s", "tests"],
        check=False,
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=60,
    )
    output = result.stdout + result.stderr

    assert noxfile.nox.options.error_on_missing_interpreters
    assert result.returncode != 0, output
    assert "3.99" in output
    assert "not found" in output.lower()


def test_the_declared_setup_creates_the_environment_on_the_declared_interpreter(
    tmp_path: Path,
) -> None:
    mise = shutil.which("mise")
    assert mise is not None, "mise is not on PATH; it runs the declared setup"
    environment_name = "UV_PROJECT_ENVIRONMENT"
    target = tmp_path / "environment"
    environment = {**os.environ, environment_name: str(target)}
    environment.pop("VIRTUAL_ENV", None)

    result = subprocess.run(
        [mise, "run", "bootstrap"],
        check=False,
        cwd=repository_root(),
        capture_output=True,
        text=True,
        timeout=600,
        env=environment,
    )
    python = target / "bin" / "python"

    assert result.returncode == 0, result.stdout + result.stderr
    assert python.is_file(), f"the setup created no environment at {environment_name}"
    probe = subprocess.run(
        [str(python), "-c", "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')"],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert probe.returncode == 0, probe.stderr
    assert probe.stdout.strip() == noxfile.PYTHONS[0]

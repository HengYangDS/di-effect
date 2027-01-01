"""Tests that the proof runs every gate the repository declares."""

# ============================================================================
# Imports
# ============================================================================

import tomllib
from typing import Any

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

PROFILE = repository_root() / ".ethos" / "profile.toml"

# ============================================================================
# Private Helpers
# ============================================================================


def _proof() -> dict[str, Any]:
    """Return the proof table of the repository profile."""
    return tomllib.loads(PROFILE.read_text(encoding="utf-8"))["proof"]


# ============================================================================
# Tests
# ============================================================================


def test_the_proof_runs_exactly_the_gates_it_declares() -> None:
    declared = {gate["id"] for gate in _proof()["gates"]}
    full = set(_proof()["code_correctness_gates"])

    # ETHOS runs the full proof over exactly the gates its policy names, so a gate declared in the
    # profile but missing from that list is never run; this repository's policy names them all.
    assert declared == full


def test_the_proof_runs_the_service_tests() -> None:
    gates = {gate["id"]: gate for gate in _proof()["gates"]}
    gate = gates["services-acceptance"]
    assert gate["command"] == ["uv", "run", "--frozen", "python", "-m", "nox", "-s", "services"]
    assert gate["network_policy"] == "online"
    assert gate["timeout_seconds"] == 1800
    assert "services-acceptance" in _proof()["code_correctness_gates"]

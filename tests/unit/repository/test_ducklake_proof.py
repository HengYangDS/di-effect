"""Tests that the proof's DuckLake session runs every module the catalog switch turns on."""

# ============================================================================
# Imports
# ============================================================================

import ast

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

ROOT = repository_root()
NOXFILE = ROOT / "noxfile.py"
SWITCH = "DI_EFFECT_DUCKLAKE_CATALOG"

# ============================================================================
# Private Helpers
# ============================================================================


def _session_modules() -> set[str]:
    """Return the modules the noxfile's ``DUCKLAKE_TESTS`` tuple names."""
    for node in ast.parse(NOXFILE.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "DUCKLAKE_TESTS"
            for target in node.targets
        ):
            return set(ast.literal_eval(node.value))
    raise AssertionError("the noxfile declares no DUCKLAKE_TESTS tuple")


def _skips_on_the_switch(tree: ast.Module) -> bool:
    """Return whether a ``skipif`` of the module names the catalog switch in its condition.

    A module that only mentions the switch, as one passing it to a job of its own does, runs
    without it and is not gated.
    """
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        if node.func.attr != "skipif":
            continue
        named = {
            constant.value
            for argument in node.args
            for constant in ast.walk(argument)
            if isinstance(constant, ast.Constant)
        }
        if SWITCH in named:
            return True
    return False


def _gated_modules() -> set[str]:
    """Return the test modules that skip unless the catalog switch is set."""
    return {
        path.relative_to(ROOT).as_posix()
        for path in (ROOT / "tests").rglob("test_*.py")
        if _skips_on_the_switch(ast.parse(path.read_text(encoding="utf-8")))
    }


# ============================================================================
# Tests
# ============================================================================


def test_the_session_runs_every_module_the_switch_turns_on() -> None:
    # The proof's acceptance scope is stated once, by the session's tuple; a module that skips
    # without the switch and is missing from that tuple would run in no proof at all.
    assert _session_modules() == _gated_modules()

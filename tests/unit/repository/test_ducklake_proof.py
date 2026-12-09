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
# The ways this repository makes a module run only under a condition: a skip marker, a module-level
# skip, a skipped import, and the `requires_env` marker that deselects the test instead.
GATES = frozenset({"skip", "skipif", "importorskip", "requires_env"})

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


def _switch_names(source: str, tree: ast.Module) -> set[str]:
    """Return the switch and every module-level name bound to a value that names it.

    A module often binds the variable to a constant and then gates on the constant, as
    ``CATALOG = os.environ.get(...)`` with ``skipif(CATALOG is None)`` does.
    """
    names = {SWITCH}
    for node in tree.body:
        if not isinstance(node, ast.Assign | ast.AnnAssign) or node.value is None:
            continue
        segment = ast.get_source_segment(source, node.value) or ""
        if any(name in segment for name in names):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            names |= {target.id for target in targets if isinstance(target, ast.Name)}
    return names


def _gates_on_the_switch(source: str) -> bool:
    """Return whether a skip, skipif, importorskip or requires_env call names the switch."""
    tree = ast.parse(source)
    names = _switch_names(source, tree)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        called = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", "")
        if called not in GATES:
            continue
        segment = ast.get_source_segment(source, node) or ""
        if any(name in segment for name in names):
            return True
    return False


def _gated_modules() -> set[str]:
    """Return the test modules that run only when the catalog switch is set."""
    return {
        path.relative_to(ROOT).as_posix()
        for path in (ROOT / "tests").rglob("test_*.py")
        if _gates_on_the_switch(path.read_text(encoding="utf-8"))
    }


# ============================================================================
# Tests
# ============================================================================


def test_the_session_runs_every_module_the_switch_turns_on() -> None:
    # The proof's acceptance scope is stated once, by the session's tuple; a module that gates on
    # the switch and is missing from that tuple would run in no proof at all.
    assert _session_modules() == _gated_modules()

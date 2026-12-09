"""Tests that each scenario of a bound capability names existing tests that falsify it."""

# ============================================================================
# Imports
# ============================================================================

import ast
import re

import pytest

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

ROOT = repository_root()
OPENSPEC = ROOT / "openspec"
# The capabilities whose every scenario names its acceptance; each joins in the Change binding it.
BOUND = ("core-runtime",)
REQUIREMENT = "### Requirement: "
SCENARIO = "#### Scenario: "
ACCEPTANCE = "- Acceptance: "

# ============================================================================
# Private Helpers
# ============================================================================


def _blocks(text: str, heading: str) -> dict[str, str]:
    """Return the blocks of ``text`` that open with ``heading``, by their title."""
    blocks = re.split(rf"^{re.escape(heading)}", text, flags=re.MULTILINE)[1:]
    return {block.partition("\n")[0].strip(): block for block in blocks}


def _requirements(capability: str) -> dict[str, str]:
    """Return a capability's requirements as they stand once every active Change is archived.

    An active Change's delta drops what it removes and replaces or adds what it modifies or adds,
    so a Change that touches a bound requirement is held to the binding before it is archived.
    """
    spec = (OPENSPEC / "specs" / capability / "spec.md").read_text(encoding="utf-8")
    requirements = _blocks(spec, REQUIREMENT)
    for delta in sorted((OPENSPEC / "changes").glob(f"*/specs/{capability}/spec.md")):
        text = delta.read_text(encoding="utf-8")
        parts = re.split(r"^## (\w+) Requirements$", text, flags=re.MULTILINE)
        sections = dict(zip(parts[1::2], parts[2::2], strict=True))
        for title in _blocks(sections.get("REMOVED", ""), REQUIREMENT):
            requirements.pop(title, None)
        for operation in ("MODIFIED", "ADDED"):
            requirements |= _blocks(sections.get(operation, ""), REQUIREMENT)
    return requirements


def _scenarios(capability: str) -> dict[str, list[str]]:
    """Return each scenario with the tests its acceptance line names, none when it has no line."""
    scenarios: dict[str, list[str]] = {}
    for requirement, block in _requirements(capability).items():
        for title, body in _blocks(block, SCENARIO).items():
            lines = [line for line in body.splitlines() if line.startswith(ACCEPTANCE)]
            names = [name for line in lines for name in line.removeprefix(ACCEPTANCE).split(",")]
            scenarios[f"{requirement}: {title}"] = [name.strip() for name in names]
    return scenarios


def _defined(name: str) -> bool:
    """Tell whether ``module::function`` names a top-level test function under ``tests``."""
    module, _, function = name.partition("::")
    path = ROOT / module
    if not (module.startswith("tests/") and function.startswith("test_") and path.is_file()):
        return False
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return any(
        isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.name == function
        for node in tree.body
    )


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize("capability", BOUND)
def test_every_scenario_of_a_bound_capability_names_its_tests(capability: str) -> None:
    scenarios = _scenarios(capability)

    assert scenarios, f"{capability} states no scenario"
    assert [scenario for scenario, names in scenarios.items() if not names] == []


@pytest.mark.parametrize("capability", BOUND)
def test_every_named_test_is_defined_in_the_tree(capability: str) -> None:
    names = {name for names in _scenarios(capability).values() for name in names}

    assert sorted(name for name in names if not _defined(name)) == []

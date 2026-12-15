"""Tests that each scenario of a bound capability names existing tests that falsify it."""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from pathlib import Path

import pytest

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

ROOT = repository_root()
OPENSPEC = ROOT / "openspec"
# The capabilities whose every scenario names its acceptance; each joins in the Change binding it.
BOUND = (
    "archive-lake",
    "catalog-lineage",
    "core-runtime",
    "data-platform",
    "declared-supply",
    "ir-governance",
    "layer-direction",
    "package-isolation",
    "pipeline-ir",
    "repository-checks",
    "research-factors",
    "research-lake",
    "telemetry",
)
REQUIREMENT = "### Requirement: "
SCENARIO = "#### Scenario: "
ACCEPTANCE = "- Acceptance:"
# The delta operations the reader applies, in OpenSpec's order. A RENAMED section is refused, not
# skipped: a Change that renames a bound requirement teaches the reader to follow it.
OPERATIONS = ("REMOVED", "MODIFIED", "ADDED")
# Any spelling OpenSpec reads as a section, requirement or scenario heading ...
HEADING = re.compile(r"^\s*#+\s*(\w+\s+requirements|requirement:|scenario:)", re.IGNORECASE)
# ... and the spellings this reader reads; any other is refused rather than read past.
CANONICAL = re.compile(
    r"^(## (ADDED |MODIFIED |REMOVED )?Requirements|### Requirement: \S.*|#### Scenario: \S.*)$"
)
# A scenario body, and the tests its acceptance item must name, however the item is wrapped.
ACCEPTANCE_CASES = (
    ("", []),
    ("- Acceptance:", []),
    ("- Acceptance: tests/a.py::test_a", ["tests/a.py::test_a"]),
    ("- Acceptance: tests/a.py::test_a,", ["tests/a.py::test_a"]),
    (
        "- Acceptance: tests/a.py::test_a, tests/b.py::test_b",
        ["tests/a.py::test_a", "tests/b.py::test_b"],
    ),
    (
        "- Acceptance: tests/a.py::test_a,\n  tests/b.py::test_b",
        ["tests/a.py::test_a", "tests/b.py::test_b"],
    ),
    (
        "- Acceptance: tests/a.py::test_a,\n tests/b.py::test_b",
        ["tests/a.py::test_a", "tests/b.py::test_b"],
    ),
    (
        "- Acceptance: tests/a.py::test_a,\n\ttests/b.py::test_b",
        ["tests/a.py::test_a", "tests/b.py::test_b"],
    ),
    ("- Acceptance: tests/a.py::test_a\n\n  tests/b.py::test_b", ["tests/a.py::test_a"]),
    ("- Acceptance: tests/a.py::test_a\n  - tests/b.py::test_b", ["tests/a.py::test_a"]),
    ("- Acceptance: tests/a.py::test_a\n- AND note: more", ["tests/a.py::test_a"]),
    ("- Acceptance: tests/a.py::test_a\nA closing note.", ["tests/a.py::test_a"]),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _blocks(text: str, heading: str) -> dict[str, str]:
    """Return the blocks of ``text`` that open with ``heading``, by their title."""
    blocks = re.split(rf"^{re.escape(heading)}", text, flags=re.MULTILINE)[1:]
    return {block.partition("\n")[0].strip(): block for block in blocks}


def _read(path: Path) -> str:
    """Return a spec's text, refusing a heading OpenSpec would read and this reader would not."""
    text = path.read_text(encoding="utf-8-sig")
    unread = [
        line for line in text.splitlines() if HEADING.match(line) and not CANONICAL.match(line)
    ]
    assert unread == [], f"{path.relative_to(OPENSPEC)}: headings this check cannot read: {unread}"
    return text


def _requirements(capability: str) -> dict[str, str]:
    """Return a capability's requirements as they stand once every active Change is archived.

    An active Change's delta drops what it removes and replaces or adds what it modifies or adds,
    so a Change that touches a bound requirement is held to the binding before it is archived.
    """
    requirements = _blocks(_read(OPENSPEC / "specs" / capability / "spec.md"), REQUIREMENT)
    for delta in sorted((OPENSPEC / "changes").glob(f"*/specs/{capability}/spec.md")):
        parts = re.split(r"^## (\w+) Requirements$", _read(delta), flags=re.MULTILINE)
        sections = sorted(
            zip(parts[1::2], parts[2::2], strict=True),
            key=lambda section: OPERATIONS.index(section[0]),
        )
        for operation, body in sections:
            found = _blocks(body, REQUIREMENT)
            if operation == "REMOVED":
                for title in found:
                    requirements.pop(title, None)
            else:
                requirements |= found
    return requirements


def _acceptance_names(body: str) -> list[str]:
    """Return the tests an acceptance item names; a wrapped item's continuation lines join it."""
    items: list[str] = []
    open_item = False
    for line in body.splitlines():
        if line.startswith(ACCEPTANCE):
            items.append(line.removeprefix(ACCEPTANCE))
            open_item = True
        elif open_item and line[:1] in (" ", "\t") and not line.lstrip().startswith(("- ", "* ")):
            items[-1] += " " + line.strip()
        else:
            open_item = False
    return [name.strip() for item in items for name in item.split(",") if name.strip()]


def _scenarios(capability: str) -> dict[str, list[str]]:
    """Return each scenario with the tests its acceptance line names, none when it has no line."""
    scenarios: dict[str, list[str]] = {}
    for requirement, block in _requirements(capability).items():
        for title, body in _blocks(block, SCENARIO).items():
            scenarios[f"{requirement}: {title}"] = _acceptance_names(body)
    return scenarios


def _defined(name: str) -> bool:
    """Tell whether ``module::function`` names a top-level test function of a test module."""
    module, _, function = name.partition("::")
    path = ROOT / module
    collected = module.startswith("tests/") and path.name.startswith("test_")
    if not (collected and function.startswith("test_") and path.is_file()):
        return False
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return any(
        isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.name == function
        for node in tree.body
    )


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(("body", "expected"), ACCEPTANCE_CASES)
def test_an_acceptance_item_names_its_tests_however_it_wraps(
    body: str, expected: list[str]
) -> None:
    assert _acceptance_names(body) == expected


@pytest.mark.parametrize("capability", BOUND)
def test_every_scenario_of_a_bound_capability_names_its_tests(capability: str) -> None:
    scenarios = _scenarios(capability)

    assert scenarios, f"{capability} states no scenario"
    assert [scenario for scenario, names in scenarios.items() if not names] == []


@pytest.mark.parametrize("capability", BOUND)
def test_every_named_test_is_defined_in_the_tree(capability: str) -> None:
    names = {name for names in _scenarios(capability).values() for name in names}

    assert sorted(name for name in names if not _defined(name)) == []

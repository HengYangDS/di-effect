"""Tests for the data-platform guides' support status and gap claims."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.platform.target_architecture import quant_platform_target_architecture
from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

ROOT = repository_root()
BLUEPRINT = ROOT / "docs/guides/data-platform/quant-platform-blueprint.md"
ECOSYSTEM = ROOT / "docs/guides/data-platform/ecosystem-integration-mechanisms.md"

# ============================================================================
# Private Helpers
# ============================================================================


def _prose(text: str) -> str:
    """Return the text with every run of whitespace folded to one space."""
    return " ".join(text.split())


def _table(text: str, heading: str) -> list[list[str]]:
    """Return the Markdown table under ``heading`` as rows of stripped cells."""
    lines = text.splitlines()
    start = lines.index(heading) + 1
    rows: list[list[str]] = []
    for line in lines[start:]:
        if line.startswith("|"):
            rows.append([cell.strip() for cell in line.strip().strip("|").split("|")])
            continue
        if rows:
            break
    return [row for row in rows if not all(set(cell) <= {"-", ":", " "} for cell in row)]


# ============================================================================
# Tests
# ============================================================================


def test_the_blueprint_states_target_design_and_not_current_support() -> None:
    prose = _prose(BLUEPRINT.read_text(encoding="utf-8"))

    assert "This page is a target design" in prose
    assert "does not describe support the product has" in prose
    sentence = next(
        part for part in prose.split(". ") if "quant_platform_target_architecture()" in part
    )
    target = quant_platform_target_architecture().to_dict()
    lowered = sentence.lower()
    roles = (
        target["primary_warehouse"],
        target["open_lakehouse"],
        target["lakehouse_fallback"].split("-")[0],
        target["stream_ingress"]["runtime"],
    )
    assert [role for role in roles if role not in lowered] == []


def test_the_blueprint_pairs_each_target_with_current_code_and_the_missing_surface() -> None:
    rows = _table(BLUEPRINT.read_text(encoding="utf-8"), "## What Exists Today")

    assert rows[0] == ["Target element", "In the repository today", "Not in the repository"]
    body = rows[1:]
    assert len(body) == 11
    for cells in body:
        assert len(cells) == 3
        assert all(cell for cell in cells), cells
        assert not [cell for cell in cells if cell in {"TBD", "-", "?"}], cells


def test_quality_engines_are_described_as_optional() -> None:
    text = ECOSYSTEM.read_text(encoding="utf-8")
    rows = _table(text, "## Mechanism Catalog")

    assert "Both are optional integrations" in _prose(text)
    (engines,) = [cells for cells in rows if cells[0] == "Quality engines"]
    assert "dbt" in engines[1]
    assert "Great Expectations" in engines[1]
    assert "di_effect_data.quality.integrations" in engines[3]

"""Tests for ``di_effect_cli.report``."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_cli.report import render_report_payload
from di_effect_cli.report import render_section
from di_effect_cli.report import section_payload

# ============================================================================
# Tests
# ============================================================================


def test_section_payload_keeps_only_the_parts_that_have_content() -> None:
    assert section_payload("Empty") == {"title": "Empty"}
    assert section_payload("Full", rows=[("A", 1)], bullets=["b"], body=["c"]) == {
        "title": "Full",
        "rows": [{"label": "A", "value": 1}],
        "body": ["c"],
        "bullets": ["b"],
    }


def test_render_section_aligns_rows_and_continuation_lines() -> None:
    text = render_section(
        "Summary",
        rows=[("Mode", "preview"), ("Enabled", True), ("Missing", None), ("Note", "one\ntwo")],
        body=["first\nsecond", "  "],
        bullets=["alpha\nbeta", ""],
    )

    assert text == (
        "Summary\n"
        "  Mode    : preview\n"
        "  Enabled : yes\n"
        "  Missing : -\n"
        "  Note    : one\n"
        "            two\n"
        "  first\n"
        "  second\n"
        "  - alpha\n"
        "    beta"
    )


def test_render_section_renders_structured_values_as_sorted_json() -> None:
    assert render_section("Values", rows=[("Map", {"b": 1, "a": [2]}), ("Zero", 0)]) == (
        'Values\n  Map  : {"a": [2], "b": 1}\n  Zero : 0'
    )


def test_render_report_payload_underlines_the_title_and_separates_sections() -> None:
    sections = [
        section_payload("Summary", rows=[("Files", 2)]),
        {"title": ""},
        {"title": "Loose", "rows": [("A", "b"), "skipped"], "bullets": "single"},
    ]

    assert render_report_payload("Init Preview", sections, summary=" ok \n") == (
        "Init Preview\n============\n\nok\n\nSummary\n  Files : 2\n\nLoose\n  A : b\n  - single"
    )

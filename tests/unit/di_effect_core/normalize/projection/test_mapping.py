"""Tests for core mapping payload coercion helpers."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path

from di_effect_core.normalize.projection.mapping import mapping_list
from di_effect_core.normalize.projection.mapping import mapping_payload
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_mapping_payload_copies_mappings_and_rejects_other_input() -> None:
    source = {"name": " demo ", 7: "seven"}

    payload = mapping_payload(source)

    assert payload == {"name": " demo ", "7": "seven"}
    assert payload is not source
    assert mapping_payload(["not", "mapping"]) == {}
    assert mapping_payload(None) == {}


def test_mapping_list_keeps_mapping_rows_of_lists_and_tuples() -> None:
    assert mapping_list([{"name": " a "}, {}, ("ignored",)]) == [{"name": " a "}, {}]
    assert mapping_list(({"name": "b"}, "ignored")) == [{"name": "b"}]
    assert mapping_list({"name": "not a row list"}) == []


def test_projection_namespace_stays_semantic_package_without_root_facade() -> None:
    root = repository_root()
    old_aggregate_module = root.joinpath(
        "packages",
        "di-effect-core",
        "src",
        "di_effect_core",
        "normalize",
        "projection.py",
    )
    boundary = root.joinpath(
        "packages",
        "di-effect-core",
        "src",
        "di_effect_core",
        "normalize",
        "projection",
        "__init__.py",
    )

    assert not old_aggregate_module.exists()
    body = ast.parse(boundary.read_text(encoding="utf-8"), filename=boundary.as_posix()).body
    if body:
        assert len(body) == 1
        assert isinstance(body[0], ast.Expr)
        assert isinstance(body[0].value, ast.Constant)
        assert isinstance(body[0].value.value, str)

    forbidden_import = "from di_effect_core.normalize.projection" + " import"
    offenders = []
    this_file = Path(__file__).resolve()
    for base in ("packages", "tests"):
        for path in root.joinpath(base).rglob("*.py"):
            if path.resolve() == this_file:
                continue
            if forbidden_import in path.read_text(encoding="utf-8"):
                offenders.append(path.relative_to(root).as_posix())

    assert offenders == []

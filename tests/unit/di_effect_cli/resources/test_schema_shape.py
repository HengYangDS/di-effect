"""Tests for resource JSON-schema shape errors."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_cli.resources.schema.shape import append_json_schema_shape_errors

# ============================================================================
# Test Data
# ============================================================================

_SCHEMA = {
    "type": "object",
    "required": ["name", "n"],
    "additionalProperties": False,
    "properties": {
        "name": {"type": "string", "minLength": 2},
        "n": {"type": "integer", "minimum": 1},
        "flag": {"type": "boolean"},
        "kind": {"const": "pack"},
        "items": {"type": "array", "minItems": 1, "items": {"type": "string"}},
        "extra": {"type": "object", "additionalProperties": {"type": "integer"}},
    },
}

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        (
            {"name": "ab", "n": 1, "flag": True, "kind": "pack", "items": ["a"], "extra": {"k": 2}},
            [],
        ),
        ([], ["doc: expected object"]),
        ({}, ['doc: missing required key "name"', 'doc: missing required key "n"']),
        (
            {"name": 1, "n": True, "flag": 0, "kind": "x", "items": "a", "extra": []},
            [
                "doc.name: expected string",
                "doc.n: expected integer",
                "doc.flag: expected boolean",
                "doc.kind: expected constant 'pack'",
                "doc.items: expected array",
                "doc.extra: expected object",
            ],
        ),
        (
            {"name": "a", "n": 0, "items": [], "extra": {"k": "v"}, "zzz": 1},
            [
                "doc.name: string too short",
                "doc.n: integer below minimum",
                "doc.items: array length below minimum",
                "doc.extra.k: expected integer",
                'doc: unexpected key "zzz"',
            ],
        ),
        ({"name": "ab", "n": 1.0, "items": ["a", 2]}, ["doc.items[1]: expected string"]),
        ({"name": "ab", "n": 1.5}, ["doc.n: expected integer"]),
    ],
)
def test_shape_errors_name_the_path_and_the_expected_shape(
    payload: object, expected: list[str]
) -> None:
    errors: list[str] = []
    append_json_schema_shape_errors(payload, _SCHEMA, "doc", errors)

    assert errors == expected


def test_shape_errors_refuse_a_schema_that_is_not_a_mapping() -> None:
    errors: list[str] = []
    append_json_schema_shape_errors({}, [], "doc", errors)

    assert errors == ["doc: schema must be a mapping"]

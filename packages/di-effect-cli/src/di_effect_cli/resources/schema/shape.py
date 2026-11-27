"""Resource JSON-schema shape errors.

Responsibility: report where a resource payload departs from the shape its schema declares.
Usage: call from resource schema checks before reporting issues.
Boundary: the primitive shapes the resource schemas use; jsonschema owns numeric typing.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from jsonschema import Draft202012Validator

# ============================================================================
# Public API
# ============================================================================


def append_json_schema_shape_errors(
    payload: object,
    schema: object,
    path: str,
    errors: list[str],
) -> None:
    """Append one message per place where the payload departs from the schema shape."""
    if not isinstance(schema, Mapping):
        errors.append(f"{path}: schema must be a mapping")
        return
    if "const" in schema and not Draft202012Validator({"const": schema["const"]}).is_valid(payload):
        errors.append(f"{path}: expected constant {schema['const']!r}")
        return
    schema_type = schema.get("type")
    if schema_type == "object":
        _append_object_errors(payload, schema, path, errors)
    elif schema_type == "array":
        _append_array_errors(payload, schema, path, errors)
    elif schema_type == "string":
        _append_string_errors(payload, schema, path, errors)
    elif schema_type == "integer":
        _append_integer_errors(payload, schema, path, errors)
    elif schema_type == "boolean" and not isinstance(payload, bool):
        errors.append(f"{path}: expected boolean")


# ============================================================================
# Private Helpers
# ============================================================================


def _append_object_errors(
    payload: object,
    schema: Mapping[str, object],
    path: str,
    errors: list[str],
) -> None:
    """Append the shape errors of one object payload."""
    if not isinstance(payload, dict):
        errors.append(f"{path}: expected object")
        return
    required = schema.get("required")
    errors.extend(
        f'{path}: missing required key "{key}"'
        for key in (required if isinstance(required, list) else ())
        if key not in payload
    )
    declared = schema.get("properties")
    properties = declared if isinstance(declared, Mapping) else {}
    for key, subschema in properties.items():
        if key in payload:
            append_json_schema_shape_errors(payload[key], subschema, f"{path}.{key}", errors)
    additional = schema.get("additionalProperties")
    if additional is False:
        errors.extend(f'{path}: unexpected key "{key}"' for key in payload if key not in properties)
    elif isinstance(additional, Mapping):
        for key, value in payload.items():
            if key not in properties:
                append_json_schema_shape_errors(value, additional, f"{path}.{key}", errors)


def _append_array_errors(
    payload: object,
    schema: Mapping[str, object],
    path: str,
    errors: list[str],
) -> None:
    """Append the shape errors of one array payload."""
    if not isinstance(payload, list):
        errors.append(f"{path}: expected array")
        return
    min_items = schema.get("minItems")
    if isinstance(min_items, int) and len(payload) < min_items:
        errors.append(f"{path}: array length below minimum")
    items_schema = schema.get("items")
    if isinstance(items_schema, Mapping):
        for index, item in enumerate(payload):
            append_json_schema_shape_errors(item, items_schema, f"{path}[{index}]", errors)


def _append_string_errors(
    payload: object,
    schema: Mapping[str, object],
    path: str,
    errors: list[str],
) -> None:
    """Append the shape errors of one string payload."""
    if not isinstance(payload, str):
        errors.append(f"{path}: expected string")
        return
    min_length = schema.get("minLength")
    if isinstance(min_length, int) and len(payload) < min_length:
        errors.append(f"{path}: string too short")


def _append_integer_errors(
    payload: object,
    schema: Mapping[str, object],
    path: str,
    errors: list[str],
) -> None:
    """Append the shape errors of one integer payload."""
    if not isinstance(payload, (int, float)) or not Draft202012Validator.TYPE_CHECKER.is_type(
        payload, "integer"
    ):
        errors.append(f"{path}: expected integer")
        return
    minimum = schema.get("minimum")
    if isinstance(minimum, int) and payload < minimum:
        errors.append(f"{path}: integer below minimum")

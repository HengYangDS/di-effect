"""Runtime schema-shape validation helpers.

Responsibility: Validate primitive JSON Schema shapes used by repository governance payloads.
Usage: import at schema-backed dynamic payload boundaries before emitting check issues.
Boundary: Minimal shape validation only; full JSON Schema validation stays with optional libraries.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from typing import List
from typing import Mapping

from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Public API
# ============================================================================


def append_json_schema_shape_errors(
    payload: object,
    schema: object,
    path: str,
    errors: List[str],
    *,
    required_property_messages: bool = False,
) -> None:
    """Append minimal JSON Schema shape errors for primitive repository schemas."""
    if not isinstance(schema, MappingABC):
        errors.append(f'{path}: schema must be a mapping')
        return
    schema_map = mapping_or_empty(schema)
    if 'const' in schema_map and payload != schema_map.get('const'):
        errors.append(f'{path}: expected constant {schema_map.get("const")!r}')
        return
    schema_type = schema_map.get('type')
    if schema_type == 'object':
        _validate_schema_object(
            payload,
            schema_map,
            path,
            errors,
            required_property_messages=required_property_messages,
        )
        return
    if schema_type == 'array':
        _validate_schema_array(
            payload,
            schema_map,
            path,
            errors,
            required_property_messages=required_property_messages,
        )
        return
    if schema_type == 'string':
        _validate_schema_string(payload, schema_map, path, errors)
        return
    if schema_type == 'integer':
        _validate_schema_integer(payload, schema_map, path, errors)
        return
    if schema_type == 'boolean' and not isinstance(payload, bool):
        errors.append(f'{path}: expected boolean')


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_schema_object(
    payload: object,
    schema: Mapping[str, object],
    path: str,
    errors: List[str],
    *,
    required_property_messages: bool,
) -> None:
    if not isinstance(payload, dict):
        errors.append(f'{path}: expected object')
        return
    payload_mapping = mapping_or_empty(payload)
    for key in string_sequence(schema.get('required')):
        if key not in payload_mapping:
            errors.append(_missing_required_key_message(path, key, required_property_messages))
    properties = mapping_or_empty(schema.get('properties'))
    for key, subschema in properties.items():
        if key in payload_mapping:
            append_json_schema_shape_errors(
                payload_mapping[key],
                subschema,
                f'{path}.{key}',
                errors,
                required_property_messages=required_property_messages,
            )
    additional = schema.get('additionalProperties')
    _validate_schema_additional_properties(
        payload_mapping,
        properties,
        additional,
        path,
        errors,
        required_property_messages=required_property_messages,
    )


def _validate_schema_additional_properties(
    payload_mapping: Mapping[str, object],
    properties: Mapping[str, object],
    additional: object,
    path: str,
    errors: List[str],
    *,
    required_property_messages: bool,
) -> None:
    if additional is False:
        for key in payload_mapping:
            if key not in properties:
                errors.append(f'{path}: unexpected key "{key}"')
        return
    if not isinstance(additional, MappingABC):
        return
    for key, value in payload_mapping.items():
        if key in properties:
            continue
        append_json_schema_shape_errors(
            value,
            additional,
            f'{path}.{key}',
            errors,
            required_property_messages=required_property_messages,
        )


def _missing_required_key_message(path: str, key: str, property_style: bool) -> str:
    if property_style:
        return f"'{key}' is a required property"
    return f'{path}: missing required key "{key}"'


def _validate_schema_array(
    payload: object,
    schema: Mapping[str, object],
    path: str,
    errors: List[str],
    *,
    required_property_messages: bool,
) -> None:
    if not isinstance(payload, list):
        errors.append(f'{path}: expected array')
        return
    min_items = schema.get('minItems')
    if isinstance(min_items, int) and len(payload) < min_items:
        errors.append(f'{path}: array length below minimum')
    items_schema = schema.get('items')
    if not isinstance(items_schema, MappingABC):
        return
    for index, item in enumerate(payload):
        append_json_schema_shape_errors(
            item,
            items_schema,
            f'{path}[{index}]',
            errors,
            required_property_messages=required_property_messages,
        )


def _validate_schema_string(
    payload: object,
    schema: Mapping[str, object],
    path: str,
    errors: List[str],
) -> None:
    if not isinstance(payload, str):
        errors.append(f'{path}: expected string')
        return
    min_len = schema.get('minLength')
    if isinstance(min_len, int) and len(payload) < min_len:
        errors.append(f'{path}: string too short')


def _validate_schema_integer(
    payload: object,
    schema: Mapping[str, object],
    path: str,
    errors: List[str],
) -> None:
    if not isinstance(payload, int) or isinstance(payload, bool):
        errors.append(f'{path}: expected integer')
        return
    minimum = schema.get('minimum')
    if isinstance(minimum, int) and payload < minimum:
        errors.append(f'{path}: integer below minimum')

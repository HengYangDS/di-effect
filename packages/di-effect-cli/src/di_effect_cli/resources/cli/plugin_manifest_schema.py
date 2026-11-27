"""Plugin manifest schema check.

Responsibility: check that the plugin manifest schema and its validator agree.
Usage: register ``main`` as the ``plugin-manifest-schema`` command.
Boundary: read-only check of ``di_effect_core.hooks.plugins``; no filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

import json

from di_effect_cli.resources.reporting import emit_issue_check_outcome

# ============================================================================
# Private Helpers
# ============================================================================


def _append_error(errors: list[str], message: str) -> None:
    errors.append(message)


def _check_schema(errors: list[str]) -> None:
    from di_effect_core.events.constants import EVENT_SCHEMA_VERSION
    from di_effect_core.hooks.plugins import manifest_schema
    from di_effect_core.hooks.plugins import manifest_schema_json

    schema = manifest_schema()
    if not isinstance(schema, dict):
        _append_error(errors, "Schema must be a dict.")
        return
    required = set(schema.get("required", []))
    if "name" not in required:
        _append_error(errors, 'Schema must require "name".')
    any_of = schema.get("anyOf", [])
    if not any_of:
        _append_error(errors, "Schema must define anyOf for plugin_type/adapter_type.")
    properties = schema.get("properties", {})
    if not isinstance(properties, dict):
        _append_error(errors, "Schema properties must be a dict.")
        return
    schema_version = properties.get("schema_version", {})
    enum_values = schema_version.get("enum") if isinstance(schema_version, dict) else None
    if enum_values is None or EVENT_SCHEMA_VERSION not in enum_values:
        _append_error(errors, "Schema schema_version must include current EVENT_SCHEMA_VERSION.")
    try:
        json.loads(manifest_schema_json())
    except json.JSONDecodeError:
        _append_error(errors, "Schema JSON must be valid.")


def _check_validation(errors: list[str]) -> None:
    from di_effect_core.hooks.plugins import Manifest
    from di_effect_core.hooks.plugins import validate_manifest_payload

    sample = Manifest(
        name="demo",
        plugin_type="cli",
        capabilities=("doctor.plan",),
        events=("di.*",),
        version="0.1.0",
    )
    if validate_manifest_payload(sample.to_dict()):
        _append_error(errors, "Valid manifest payload should not produce errors.")
    invalid_errors = validate_manifest_payload(
        {"name": "", "plugin_type": "", "schema_version": "bad", "events": [""]}
    )
    if not invalid_errors:
        _append_error(errors, "Invalid manifest payload should produce errors.")


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Check plugin manifest schema consistency."""
    errors: list[str] = []
    _check_schema(errors)
    _check_validation(errors)
    return emit_issue_check_outcome(
        "Plugin manifest schema",
        issues=errors,
        hint=(
            "Keep plugin manifest schema and validation helpers aligned in "
            "di_effect_core.hooks.plugins."
        ),
    )

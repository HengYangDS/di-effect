"""Resource schema validation check.

Responsibility: validate resource manifests, metadata, registry, lock, and pack-source payloads.
Usage: call from resource CLI surfaces and focused tests.
Boundary: resource schema check only; package payload mutation and registry generation live
elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

from di_effect_cli.resources.reporting import emit_issue_check_outcome
from di_effect_cli.resources.schema.shape import append_json_schema_shape_errors
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping

# ============================================================================
# Types and Constants
# ============================================================================

MANIFEST_TOML = "manifest.toml"
MANIFEST_JSON = "manifest.json"
METADATA_TOML = "metadata.toml"
METADATA_JSON = "metadata.json"
SCHEMA_PACK = Path("resources/schema/resource-pack.schema.json")
SCHEMA_REGISTRY = Path("resources/schema/resource-registry.schema.json")
SCHEMA_LOCK = Path("resources/schema/resource-lock.schema.json")
SCHEMA_METADATA = Path("resources/schema/resource-metadata.schema.json")
SCHEMA_PACK_SOURCES = Path("resources/schema/resource-pack-sources.schema.json")
DEFAULT_PACK_SOURCES = Path("resources/pack-sources.toml")

# ============================================================================
# Public API
# ============================================================================


def collect_schema_errors(payload: object, schema: dict, path: str) -> list[str]:
    """Return validation errors for one payload/schema pair."""
    errors: list[str] = []
    append_json_schema_shape_errors(payload, schema, path, errors)
    return errors


def run_resource_schema_check(root: Path) -> int:
    """Validate the resource payloads under one root against the published schemas."""
    errors: list[str] = []
    schemas = {
        "pack": _load_schema(root / SCHEMA_PACK, errors),
        "registry": _load_schema(root / SCHEMA_REGISTRY, errors),
        "lock": _load_schema(root / SCHEMA_LOCK, errors),
        "metadata": _load_schema(root / SCHEMA_METADATA, errors),
        "pack_sources": _load_schema(root / SCHEMA_PACK_SOURCES, errors),
    }
    packs_root = root / "resources" / "packs"
    _validate_pack_payloads(
        packs_root,
        schemas["pack"],
        errors,
        label="Manifest",
        toml_name=MANIFEST_TOML,
        json_name=MANIFEST_JSON,
        required=True,
    )
    _validate_pack_payloads(
        packs_root,
        schemas["metadata"],
        errors,
        label="Metadata",
        toml_name=METADATA_TOML,
        json_name=METADATA_JSON,
        required=False,
    )
    _validate_pack_sources(root, schemas["pack_sources"], errors)
    _validate_json_payload(
        root, schemas["registry"], errors, "Registry", "resources/registry/resources.json"
    )
    _validate_json_payload(
        root, schemas["lock"], errors, "Lock", "resources/locks/release.lock.json"
    )

    return emit_issue_check_outcome(
        "Resource Schema",
        rows=[("Packs root", packs_root.as_posix())],
        issues=errors,
        hint=(
            "Keep resource schemas, pack manifests, metadata, registry, and lock payloads "
            "aligned across TOML and JSON forms."
        ),
        success_title="Resource schema",
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _load_schema(path: Path, errors: list[str]) -> dict | None:
    try:
        schema = load_json_mapping(path, encoding="utf-8")
        Draft202012Validator.check_schema(schema)
        return schema
    except SchemaError as exc:
        errors.append(f"Schema definition invalid: {path.as_posix()} ({exc.message})")
        return None
    except OSError:
        errors.append(f"Schema not found: {path.as_posix()}")
        return None
    except ValueError as exc:
        errors.append(f"Schema JSON invalid: {path.as_posix()} ({exc})")
        return None
    except TypeError:
        errors.append(f"Schema must be a mapping: {path.as_posix()}")
        return None


def _load_payload(path: Path, errors: list[str], label: str) -> dict | None:
    loader = load_toml_mapping if path.suffix == ".toml" else load_json_mapping
    try:
        payload = loader(str(path))
    except (OSError, TypeError, ValueError) as exc:
        errors.append(f"Failed to load {label} {path.as_posix()}: {exc}")
        return None
    return payload


def _validate_loaded_payload(
    payload: dict | None,
    schema: dict,
    path: Path,
    errors: list[str],
) -> None:
    if payload is not None:
        errors.extend(collect_schema_errors(payload, schema, path.as_posix()))


def _validate_pack_payloads(
    packs_root: Path,
    schema: dict | None,
    errors: list[str],
    *,
    label: str,
    toml_name: str,
    json_name: str,
    required: bool,
) -> None:
    if schema is None:
        return
    if not packs_root.exists() or not packs_root.is_dir():
        errors.append(f"Packs root not found: {packs_root.as_posix()}")
        return
    for pack_dir in sorted(entry for entry in packs_root.iterdir() if entry.is_dir()):
        toml_path = pack_dir / toml_name
        json_path = pack_dir / json_name
        if not toml_path.exists() and not json_path.exists():
            if required:
                errors.append(f"{label} missing for pack: {pack_dir.as_posix()}")
            continue
        toml_payload = (
            _load_payload(toml_path, errors, label.lower()) if toml_path.exists() else None
        )
        _validate_loaded_payload(toml_payload, schema, toml_path, errors)
        json_payload = (
            _load_payload(json_path, errors, label.lower()) if json_path.exists() else None
        )
        _validate_loaded_payload(json_payload, schema, json_path, errors)
        if toml_payload is not None and json_payload is not None and toml_payload != json_payload:
            errors.append(f"{label} mismatch between TOML and JSON: {pack_dir.as_posix()}")


def _resolve_pack_sources_paths(root: Path) -> list[Path]:
    raw = os.getenv("DI_EFFECT_PACK_SOURCES_FILE")
    if raw:
        return [Path(raw).expanduser().resolve()]
    default_path = (root / DEFAULT_PACK_SOURCES).resolve()
    return [default_path] if default_path.exists() else []


def _validate_pack_sources(root: Path, schema: dict | None, errors: list[str]) -> None:
    if schema is None:
        return
    for path in _resolve_pack_sources_paths(root):
        if not path.exists():
            errors.append(f"Pack sources file not found: {path.as_posix()}")
            continue
        _validate_loaded_payload(_load_payload(path, errors, "pack sources"), schema, path, errors)


def _validate_json_payload(
    root: Path,
    schema: dict | None,
    errors: list[str],
    label: str,
    relative_path: str,
) -> None:
    if schema is None:
        return
    path = root / relative_path
    if not path.exists():
        errors.append(f"{label} not found: {path.as_posix()}")
        return
    try:
        payload = load_json_mapping(path)
    except (OSError, TypeError, ValueError) as exc:
        errors.append(f"Failed to load {label.lower()}: {path.as_posix()} ({exc})")
        return
    errors.extend(collect_schema_errors(payload, schema, path.as_posix()))

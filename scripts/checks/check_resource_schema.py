"""Validate resource manifests, metadata, registry, lock, and pack sources schemas."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional

from di_effect_cli.output import emit_line
from di_effect_stdlib.config.loaders.files import load_json_file
from di_effect_stdlib.config.loaders.files import load_toml_file
from di_effect_stdlib.io.text import read_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
MANIFEST_TOML = 'manifest.toml'
MANIFEST_JSON = 'manifest.json'
METADATA_TOML = 'metadata.toml'
METADATA_JSON = 'metadata.json'
SCHEMA_PACK = Path('resources/schema/resource-pack.schema.json')
SCHEMA_REGISTRY = Path('resources/schema/resource-registry.schema.json')
SCHEMA_LOCK = Path('resources/schema/resource-lock.schema.json')
SCHEMA_METADATA = Path('resources/schema/resource-metadata.schema.json')
SCHEMA_PACK_SOURCES = Path('resources/schema/resource-pack-sources.schema.json')
DEFAULT_PACK_SOURCES = Path('resources/pack-sources.toml')

# ============================================================================
# Helpers
# ============================================================================


def _is_int(value: object) -> bool:
    """Return whether the value is a non-bool integer.

    Args:
        value (object): Value to inspect.

    Returns:
        bool: True when the value is an int but not bool.
    """
    return isinstance(value, int) and not isinstance(value, bool)


def _load_schema(path: Path, errors: List[str]) -> Optional[dict]:
    """Load a JSON schema file.

    Args:
        path (Path): Schema file path.
        errors (List[str]): Error list to append to.

    Returns:
        Optional[dict]: Schema payload or None on error.
    """
    try:
        raw = read_text(path, encoding='utf-8')
    except OSError:
        errors.append('Schema not found: {0}'.format(path.as_posix()))
        return None
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        errors.append('Schema JSON invalid: {0} ({1})'.format(path.as_posix(), exc))
        return None
    if not isinstance(payload, dict):
        errors.append('Schema must be a mapping: {0}'.format(path.as_posix()))
        return None
    return payload


def _validate_required_keys(payload: dict, required: object, path: str, errors: List[str]) -> None:
    """Validate required keys in an object payload.

    Args:
        payload (dict): Payload mapping.
        required (object): Required keys list from schema.
        path (str): Path label for errors.
        errors (List[str]): Error list to append to.
    """
    if not isinstance(required, list):
        return
    for key in required:
        if key not in payload:
            errors.append('{0}: missing required key "{1}"'.format(path, key))


def _validate_object(payload: object, schema: dict, path: str, errors: List[str]) -> None:
    """Validate an object payload against a schema.

    Args:
        payload (object): Payload value.
        schema (dict): Schema mapping.
        path (str): Path label for errors.
        errors (List[str]): Error list to append to.
    """
    if not isinstance(payload, dict):
        errors.append('{0}: expected object'.format(path))
        return
    _validate_required_keys(payload, schema.get('required'), path, errors)
    properties = schema.get('properties')
    if not isinstance(properties, dict):
        properties = None
    if properties:
        for key, subschema in properties.items():
            if key in payload:
                _validate_schema(payload[key], subschema, '{0}.{1}'.format(path, key), errors)
    additional = schema.get('additionalProperties')
    if not isinstance(additional, dict):
        additional = None
    if additional:
        for key, value in payload.items():
            if properties and key in properties:
                continue
            _validate_schema(value, additional, '{0}.{1}'.format(path, key), errors)


def _validate_array(payload: object, schema: dict, path: str, errors: List[str]) -> None:
    """Validate an array payload against a schema.

    Args:
        payload (object): Payload value.
        schema (dict): Schema mapping.
        path (str): Path label for errors.
        errors (List[str]): Error list to append to.
    """
    if not isinstance(payload, list):
        errors.append('{0}: expected array'.format(path))
        return
    items_schema = schema.get('items')
    if isinstance(items_schema, dict):
        for idx, item in enumerate(payload):
            _validate_schema(item, items_schema, '{0}[{1}]'.format(path, idx), errors)


def _validate_string(payload: object, schema: dict, path: str, errors: List[str]) -> None:
    """Validate a string payload against a schema.

    Args:
        payload (object): Payload value.
        schema (dict): Schema mapping.
        path (str): Path label for errors.
        errors (List[str]): Error list to append to.
    """
    if not isinstance(payload, str):
        errors.append('{0}: expected string'.format(path))
        return
    min_len = schema.get('minLength')
    if isinstance(min_len, int) and len(payload) < min_len:
        errors.append('{0}: string too short'.format(path))


def _validate_integer(payload: object, schema: dict, path: str, errors: List[str]) -> None:
    """Validate an integer payload against a schema.

    Args:
        payload (object): Payload value.
        schema (dict): Schema mapping.
        path (str): Path label for errors.
        errors (List[str]): Error list to append to.
    """
    if not _is_int(payload):
        errors.append('{0}: expected integer'.format(path))
        return
    minimum = schema.get('minimum')
    if isinstance(minimum, int) and payload < minimum:
        errors.append('{0}: integer below minimum'.format(path))


def _validate_boolean(payload: object, _schema: dict, path: str, errors: List[str]) -> None:
    """Validate a boolean payload against a schema.

    Args:
        payload (object): Payload value.
        _schema (dict): Schema mapping (unused).
        path (str): Path label for errors.
        errors (List[str]): Error list to append to.
    """
    if not isinstance(payload, bool):
        errors.append('{0}: expected boolean'.format(path))


_SCHEMA_VALIDATORS = {
    'object': _validate_object,
    'array': _validate_array,
    'string': _validate_string,
    'integer': _validate_integer,
    'boolean': _validate_boolean,
}


def _validate_schema(payload: object, schema: dict, path: str, errors: List[str]) -> None:
    """Validate a payload against a schema.

    Args:
        payload (object): Payload value.
        schema (dict): Schema mapping.
        path (str): Path label for errors.
        errors (List[str]): Error list to append to.
    """
    if not isinstance(schema, dict):
        errors.append('{0}: schema must be a mapping'.format(path))
        return
    schema_type = schema.get('type')
    if not schema_type:
        return
    validator = _SCHEMA_VALIDATORS.get(schema_type)
    if validator is None:
        return
    validator(payload, schema, path, errors)


def _load_payload(path: Path, errors: List[str], label: str) -> Optional[dict]:
    """Load a TOML or JSON payload for validation.

    Args:
        path (Path): Payload file path.
        errors (List[str]): Error list to append to.
        label (str): Payload label for errors.

    Returns:
        Optional[dict]: Payload mapping or None on error.
    """
    loader = load_toml_file if path.suffix == '.toml' else load_json_file
    try:
        payload = loader(str(path))
    except (OSError, TypeError, ValueError) as exc:
        errors.append('Failed to load {0} {1}: {2}'.format(label, path.as_posix(), exc))
        return None
    if not isinstance(payload, dict):
        errors.append('{0} must be a mapping: {1}'.format(label.capitalize(), path.as_posix()))
        return None
    return payload


def _load_manifest_payload(path: Path, errors: List[str]) -> Optional[dict]:
    """Load a manifest payload for validation.

    Args:
        path (Path): Manifest path.
        errors (List[str]): Error list to append to.

    Returns:
        Optional[dict]: Manifest payload or None on error.
    """
    return _load_payload(path, errors, 'manifest')


def _load_metadata_payload(path: Path, errors: List[str]) -> Optional[dict]:
    """Load a metadata payload for validation.

    Args:
        path (Path): Metadata path.
        errors (List[str]): Error list to append to.

    Returns:
        Optional[dict]: Metadata payload or None on error.
    """
    return _load_payload(path, errors, 'metadata')


def _load_pack_sources_payload(path: Path, errors: List[str]) -> Optional[dict]:
    """Load a pack sources payload for validation.

    Args:
        path (Path): Pack sources path.
        errors (List[str]): Error list to append to.

    Returns:
        Optional[dict]: Pack sources payload or None on error.
    """
    return _load_payload(path, errors, 'pack sources')


def _validate_loaded_payload(
    payload: Optional[dict], schema: dict, path: Path, errors: List[str]
) -> None:
    """Validate a payload that has already been loaded.

    Args:
        payload (Optional[dict]): Payload mapping or None.
        schema (dict): Schema mapping.
        path (Path): Payload path.
        errors (List[str]): Error list to append to.
    """
    if payload is None:
        return
    _validate_schema(payload, schema, path.as_posix(), errors)


def _validate_pack_payloads(
    packs_root: Path,
    schema: Optional[dict],
    errors: List[str],
    *,
    label: str,
    toml_name: str,
    json_name: str,
    required: bool,
    loader: Callable[[Path, List[str]], Optional[dict]],
) -> None:
    """Validate per-pack payload files against a schema.

    Args:
        packs_root (Path): Packs root directory.
        schema (Optional[dict]): Schema mapping.
        errors (List[str]): Error list to append to.
        label (str): Payload label for errors.
        toml_name (str): TOML filename.
        json_name (str): JSON filename.
        required (bool): Whether payload files are required.
        loader (Callable[[Path, List[str]], Optional[dict]]): Loader function for the payload.
    """
    if schema is None:
        return
    if not packs_root.exists() or not packs_root.is_dir():
        errors.append('Packs root not found: {0}'.format(packs_root.as_posix()))
        return
    for pack_dir in sorted(entry for entry in packs_root.iterdir() if entry.is_dir()):
        toml_path = pack_dir / toml_name
        json_path = pack_dir / json_name
        if not toml_path.exists() and not json_path.exists():
            if required:
                errors.append('{0} missing for pack: {1}'.format(label, pack_dir.as_posix()))
            continue
        toml_payload = loader(toml_path, errors) if toml_path.exists() else None
        _validate_loaded_payload(toml_payload, schema, toml_path, errors)
        json_payload = loader(json_path, errors) if json_path.exists() else None
        _validate_loaded_payload(json_payload, schema, json_path, errors)
        if toml_payload is not None and json_payload is not None and toml_payload != json_payload:
            errors.append(
                '{0} mismatch between TOML and JSON: {1}'.format(label, pack_dir.as_posix())
            )


def _validate_pack_manifests(packs_root: Path, schema: Optional[dict], errors: List[str]) -> None:
    """Validate all pack manifests.

    Args:
        packs_root (Path): Packs root directory.
        schema (Optional[dict]): Manifest schema.
        errors (List[str]): Error list to append to.
    """
    _validate_pack_payloads(
        packs_root,
        schema,
        errors,
        label='Manifest',
        toml_name=MANIFEST_TOML,
        json_name=MANIFEST_JSON,
        required=True,
        loader=_load_manifest_payload,
    )


def _validate_metadata_files(packs_root: Path, schema: Optional[dict], errors: List[str]) -> None:
    """Validate all pack metadata files.

    Args:
        packs_root (Path): Packs root directory.
        schema (Optional[dict]): Metadata schema.
        errors (List[str]): Error list to append to.
    """
    _validate_pack_payloads(
        packs_root,
        schema,
        errors,
        label='Metadata',
        toml_name=METADATA_TOML,
        json_name=METADATA_JSON,
        required=False,
        loader=_load_metadata_payload,
    )


def _resolve_pack_sources_paths(root: Path) -> List[Path]:
    """Resolve pack sources file paths.

    Args:
        root (Path): Repo root.

    Returns:
        List[Path]: Pack sources paths.
    """
    raw = os.getenv('DI_EFFECT_PACK_SOURCES_FILE')
    if raw:
        return [Path(raw).expanduser().resolve()]
    default_path = (root / DEFAULT_PACK_SOURCES).resolve()
    if default_path.exists():
        return [default_path]
    return []


def _validate_pack_sources(root: Path, schema: Optional[dict], errors: List[str]) -> None:
    """Validate pack sources files.

    Args:
        root (Path): Repo root.
        schema (Optional[dict]): Pack sources schema.
        errors (List[str]): Error list to append to.
    """
    if schema is None:
        return
    for path in _resolve_pack_sources_paths(root):
        if not path.exists():
            errors.append('Pack sources file not found: {0}'.format(path.as_posix()))
            continue
        payload = _load_pack_sources_payload(path, errors)
        if payload is not None:
            _validate_schema(payload, schema, path.as_posix(), errors)


def _validate_registry(root: Path, schema: Optional[dict], errors: List[str]) -> None:
    """Validate the resource registry file.

    Args:
        root (Path): Repo root.
        schema (Optional[dict]): Registry schema.
        errors (List[str]): Error list to append to.
    """
    if schema is None:
        return
    path = root / 'resources' / 'registry' / 'resources.json'
    if not path.exists():
        errors.append('Registry not found: {0}'.format(path.as_posix()))
        return
    try:
        payload = load_json_file(str(path))
    except (OSError, TypeError, ValueError) as exc:
        errors.append('Failed to load registry: {0} ({1})'.format(path.as_posix(), exc))
        return
    _validate_schema(payload, schema, path.as_posix(), errors)


def _validate_lock(root: Path, schema: Optional[dict], errors: List[str]) -> None:
    """Validate the resource lock file.

    Args:
        root (Path): Repo root.
        schema (Optional[dict]): Lock schema.
        errors (List[str]): Error list to append to.
    """
    if schema is None:
        return
    path = root / 'resources' / 'locks' / 'release.lock.json'
    if not path.exists():
        errors.append('Lock not found: {0}'.format(path.as_posix()))
        return
    try:
        payload = load_json_file(str(path))
    except (OSError, TypeError, ValueError) as exc:
        errors.append('Failed to load lock: {0} ({1})'.format(path.as_posix(), exc))
        return
    _validate_schema(payload, schema, path.as_posix(), errors)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the resource schema validation.

    Returns:
        int: Exit code.
    """
    root = repo_root()
    errors: List[str] = []
    schema_pack = _load_schema(root / SCHEMA_PACK, errors)
    schema_registry = _load_schema(root / SCHEMA_REGISTRY, errors)
    schema_lock = _load_schema(root / SCHEMA_LOCK, errors)
    schema_metadata = _load_schema(root / SCHEMA_METADATA, errors)
    schema_pack_sources = _load_schema(root / SCHEMA_PACK_SOURCES, errors)

    packs_root = root / 'resources' / 'packs'
    _validate_pack_manifests(packs_root, schema_pack, errors)
    _validate_metadata_files(packs_root, schema_metadata, errors)
    _validate_pack_sources(root, schema_pack_sources, errors)
    _validate_registry(root, schema_registry, errors)
    _validate_lock(root, schema_lock, errors)

    if errors:
        emit_line('Resource schema check failed:')
        for message in errors:
            emit_line('- {0}'.format(message))
        return 1
    emit_line('Resource schema check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

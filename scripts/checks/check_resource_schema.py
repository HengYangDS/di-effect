"""Validate resource manifests, metadata, registry, lock, and pack sources schemas."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from pathlib import Path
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

bootstrap_script(Path(__file__))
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
    return isinstance(value, int) and not isinstance(value, bool)


def _load_schema(path: Path, errors: List[str]) -> Optional[dict]:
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


def _validate_schema(payload: object, schema: dict, path: str, errors: List[str]) -> None:
    if not isinstance(schema, dict):
        errors.append('{0}: schema must be a mapping'.format(path))
        return
    schema_type = schema.get('type')
    if schema_type == 'object':
        if not isinstance(payload, dict):
            errors.append('{0}: expected object'.format(path))
            return
        required = schema.get('required', [])
        if isinstance(required, list):
            for key in required:
                if key not in payload:
                    errors.append('{0}: missing required key "{1}"'.format(path, key))
        properties = schema.get('properties', {})
        if isinstance(properties, dict):
            for key, subschema in properties.items():
                if key in payload:
                    _validate_schema(payload[key], subschema, '{0}.{1}'.format(path, key), errors)
        additional = schema.get('additionalProperties')
        if isinstance(additional, dict):
            for key, value in payload.items():
                if isinstance(properties, dict) and key in properties:
                    continue
                _validate_schema(value, additional, '{0}.{1}'.format(path, key), errors)
        return
    if schema_type == 'array':
        if not isinstance(payload, list):
            errors.append('{0}: expected array'.format(path))
            return
        items_schema = schema.get('items')
        if isinstance(items_schema, dict):
            for idx, item in enumerate(payload):
                _validate_schema(item, items_schema, '{0}[{1}]'.format(path, idx), errors)
        return
    if schema_type == 'string':
        if not isinstance(payload, str):
            errors.append('{0}: expected string'.format(path))
            return
        min_len = schema.get('minLength')
        if isinstance(min_len, int) and len(payload) < min_len:
            errors.append('{0}: string too short'.format(path))
        return
    if schema_type == 'integer':
        if not _is_int(payload):
            errors.append('{0}: expected integer'.format(path))
            return
        minimum = schema.get('minimum')
        if isinstance(minimum, int) and payload < minimum:
            errors.append('{0}: integer below minimum'.format(path))
        return
    if schema_type == 'boolean':
        if not isinstance(payload, bool):
            errors.append('{0}: expected boolean'.format(path))
        return


def _load_manifest_payload(path: Path, errors: List[str]) -> Optional[dict]:
    try:
        if path.suffix == '.toml':
            payload = load_toml_file(str(path))
        else:
            payload = load_json_file(str(path))
    except (OSError, TypeError, ValueError) as exc:
        errors.append('Failed to load manifest {0}: {1}'.format(path.as_posix(), exc))
        return None
    if not isinstance(payload, dict):
        errors.append('Manifest must be a mapping: {0}'.format(path.as_posix()))
        return None
    return payload


def _load_metadata_payload(path: Path, errors: List[str]) -> Optional[dict]:
    try:
        if path.suffix == '.toml':
            payload = load_toml_file(str(path))
        else:
            payload = load_json_file(str(path))
    except (OSError, TypeError, ValueError) as exc:
        errors.append('Failed to load metadata {0}: {1}'.format(path.as_posix(), exc))
        return None
    if not isinstance(payload, dict):
        errors.append('Metadata must be a mapping: {0}'.format(path.as_posix()))
        return None
    return payload


def _load_pack_sources_payload(path: Path, errors: List[str]) -> Optional[dict]:
    try:
        if path.suffix == '.toml':
            payload = load_toml_file(str(path))
        else:
            payload = load_json_file(str(path))
    except (OSError, TypeError, ValueError) as exc:
        errors.append('Failed to load pack sources {0}: {1}'.format(path.as_posix(), exc))
        return None
    if not isinstance(payload, dict):
        errors.append('Pack sources must be a mapping: {0}'.format(path.as_posix()))
        return None
    return payload


def _validate_pack_manifests(packs_root: Path, schema: Optional[dict], errors: List[str]) -> None:
    if schema is None:
        return
    if not packs_root.exists() or not packs_root.is_dir():
        errors.append('Packs root not found: {0}'.format(packs_root.as_posix()))
        return
    for pack_dir in sorted(entry for entry in packs_root.iterdir() if entry.is_dir()):
        toml_path = pack_dir / MANIFEST_TOML
        json_path = pack_dir / MANIFEST_JSON
        if not toml_path.exists() and not json_path.exists():
            errors.append('Manifest missing for pack: {0}'.format(pack_dir.as_posix()))
            continue
        toml_payload = None
        json_payload = None
        if toml_path.exists():
            toml_payload = _load_manifest_payload(toml_path, errors)
            if toml_payload is not None:
                _validate_schema(toml_payload, schema, toml_path.as_posix(), errors)
        if json_path.exists():
            json_payload = _load_manifest_payload(json_path, errors)
            if json_payload is not None:
                _validate_schema(json_payload, schema, json_path.as_posix(), errors)
        if toml_payload is not None and json_payload is not None:
            if toml_payload != json_payload:
                errors.append('Manifest mismatch between TOML and JSON: {0}'.format(pack_dir.as_posix()))


def _validate_metadata_files(packs_root: Path, schema: Optional[dict], errors: List[str]) -> None:
    if schema is None:
        return
    if not packs_root.exists() or not packs_root.is_dir():
        errors.append('Packs root not found: {0}'.format(packs_root.as_posix()))
        return
    for pack_dir in sorted(entry for entry in packs_root.iterdir() if entry.is_dir()):
        toml_path = pack_dir / METADATA_TOML
        json_path = pack_dir / METADATA_JSON
        if not toml_path.exists() and not json_path.exists():
            continue
        toml_payload = None
        json_payload = None
        if toml_path.exists():
            toml_payload = _load_metadata_payload(toml_path, errors)
            if toml_payload is not None:
                _validate_schema(toml_payload, schema, toml_path.as_posix(), errors)
        if json_path.exists():
            json_payload = _load_metadata_payload(json_path, errors)
            if json_payload is not None:
                _validate_schema(json_payload, schema, json_path.as_posix(), errors)
        if toml_payload is not None and json_payload is not None:
            if toml_payload != json_payload:
                errors.append('Metadata mismatch between TOML and JSON: {0}'.format(pack_dir.as_posix()))


def _resolve_pack_sources_paths(root: Path) -> List[Path]:
    raw = os.getenv('DI_EFFECT_PACK_SOURCES_FILE')
    if raw:
        return [Path(raw).expanduser().resolve()]
    default_path = (root / DEFAULT_PACK_SOURCES).resolve()
    if default_path.exists():
        return [default_path]
    return []


def _validate_pack_sources(root: Path, schema: Optional[dict], errors: List[str]) -> None:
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

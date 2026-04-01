"""Validate machine documents against their JSON Schemas.

Matches registry machine-doc entries to schemas by type and path pattern,
then validates the parsed content.

Usage::

    python -m scripts.checks.check_machine_doc_schema
    python -m scripts.checks.check_machine_doc_schema --registry docs/_meta/registry.toml
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_compat.toml import tomllib
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

try:
    import yaml  # type: ignore[import-untyped]
except ImportError:  # pragma: no cover - exercised in dependency-minimal test envs
    yaml = None

try:
    import jsonschema
except ImportError:  # pragma: no cover - exercised in dependency-minimal test envs
    jsonschema = None

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_REGISTRY = Path('docs/_meta/registry.toml')
_SCHEMA_DIR = Path('resources/schema/docos')

# Mapping: (type-prefix, path-glob-hint) -> schema filename
_SCHEMA_MAP: List[Tuple[str, str, str]] = [
    ('machine-config', 'skills/', 'skill-interface.schema.json'),
    ('machine-policy', '.config/tooling/', 'policy-toml.schema.json'),
]

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Validate machine documents against their JSON Schemas.', add_completion=False
)

REGISTRY_OPTION = typer.Option(
    _DEFAULT_REGISTRY.as_posix(),
    '--registry',
    help='Path to registry.toml',
)

SCHEMA_DIR_OPTION = typer.Option(
    _SCHEMA_DIR.as_posix(),
    '--schema-dir',
    help='Path to schema directory',
)


@app.command()
def run(
    ctx: typer.Context,
    registry: str = REGISTRY_OPTION,
    schema_dir: str = SCHEMA_DIR_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the machine document schema validation."""
    args = SimpleNamespace(registry=registry, schema_dir=schema_dir)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Public API
# ============================================================================


def _check_machine_doc_schemas(
    root: Path = Path('.'),
    registry_path: Path = _DEFAULT_REGISTRY,
    schema_dir: Path = _SCHEMA_DIR,
) -> List[str]:
    """Return list of validation violation messages (empty == pass)."""
    reg_file = root / registry_path
    text = reg_file.read_text('utf-8')
    data = tomllib.loads(text)
    docs = data.get('documents')
    if not isinstance(docs, list):
        docs = data.get('entries', [])

    violations: List[str] = []
    for entry in docs:
        if not isinstance(entry, dict):
            continue
        etype = entry.get('type', '')
        if not etype.startswith('machine'):
            continue
        epath = entry.get('path', '')
        schema = _find_schema(etype, epath, root / schema_dir)
        if schema is None:
            continue
        full = root / epath
        if not full.is_file():
            violations.append(f'{epath}: file not found')
            continue
        try:
            doc_data = _load_doc(full)
        except Exception as exc:
            violations.append(f'{epath}: parse error: {exc}')
            continue
        if doc_data is None:
            continue
        try:
            _validate_machine_doc_schema(doc_data, schema)
        except _MachineDocSchemaValidationError as ve:
            violations.append(f'{epath}: {ve.message}')
    return violations


# ============================================================================
# Helpers
# ============================================================================


def _load_doc(path: Path) -> Optional[Dict[str, Any]]:
    """Load a YAML or TOML file into a dict."""
    suffix = path.suffix
    text = path.read_text('utf-8')
    if suffix in ('.yaml', '.yml'):
        if yaml is None:
            raise RuntimeError('PyYAML is required to parse YAML machine documents')
        return yaml.safe_load(text)
    if suffix == '.toml':
        return tomllib.loads(text)
    if suffix == '.json':
        return json.loads(text)
    return None


def _find_schema(
    entry_type: str,
    entry_path: str,
    schema_dir: Path,
) -> Optional[Dict[str, Any]]:
    """Return the parsed JSON Schema for a given machine-doc entry, or None."""
    for type_prefix, path_hint, schema_file in _SCHEMA_MAP:
        if entry_type.startswith(type_prefix) and path_hint in entry_path:
            sf = schema_dir / schema_file
            if sf.is_file():
                return json.loads(sf.read_text('utf-8'))
    return None


class _MachineDocSchemaValidationError(ValueError):
    """Raised when a machine document fails schema validation."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = str(message)


def _validate_machine_doc_schema(payload: object, schema: Dict[str, Any]) -> None:
    """Validate one payload against a JSON Schema or the local minimal fallback."""
    if jsonschema is not None:
        try:
            jsonschema.validate(payload, schema)
            return
        except jsonschema.ValidationError as exc:
            raise _MachineDocSchemaValidationError(str(exc.message)) from exc
    errors: List[str] = []
    _validate_schema_minimal(payload, schema, '$', errors)
    if errors:
        raise _MachineDocSchemaValidationError(errors[0])


def _validate_schema_minimal(
    payload: object,
    schema: object,
    path: str,
    errors: List[str],
) -> None:
    """Validate one payload against the minimal JSON Schema subset this check needs."""
    if not isinstance(schema, dict):
        errors.append(f'{path}: schema must be an object')
        return
    schema_type = schema.get('type')
    if schema_type == 'object':
        _validate_object_minimal(payload, schema, path, errors)
        return
    if schema_type == 'array':
        _validate_array_minimal(payload, schema, path, errors)
        return
    if schema_type == 'string':
        _validate_string_minimal(payload, schema, path, errors)
        return
    if schema_type == 'integer':
        _validate_integer_minimal(payload, schema, path, errors)
        return
    if schema_type == 'boolean' and not isinstance(payload, bool):
        errors.append(f'{path}: expected boolean')


def _validate_object_minimal(
    payload: object,
    schema: Dict[str, Any],
    path: str,
    errors: List[str],
) -> None:
    """Validate an object payload."""
    if not isinstance(payload, dict):
        errors.append(f'{path}: expected object')
        return
    required = schema.get('required')
    if isinstance(required, list):
        for key in required:
            if key not in payload:
                errors.append("'{0}' is a required property".format(key))
    properties = schema.get('properties')
    if isinstance(properties, dict):
        for key, subschema in properties.items():
            if key in payload:
                _validate_schema_minimal(payload[key], subschema, f'{path}.{key}', errors)


def _validate_array_minimal(
    payload: object,
    schema: Dict[str, Any],
    path: str,
    errors: List[str],
) -> None:
    """Validate an array payload."""
    if not isinstance(payload, list):
        errors.append(f'{path}: expected array')
        return
    items_schema = schema.get('items')
    if isinstance(items_schema, dict):
        for index, item in enumerate(payload):
            _validate_schema_minimal(item, items_schema, f'{path}[{index}]', errors)


def _validate_string_minimal(
    payload: object,
    schema: Dict[str, Any],
    path: str,
    errors: List[str],
) -> None:
    """Validate a string payload."""
    if not isinstance(payload, str):
        errors.append(f'{path}: expected string')
        return
    min_len = schema.get('minLength')
    if isinstance(min_len, int) and len(payload) < min_len:
        errors.append(f'{path}: string too short')


def _validate_integer_minimal(
    payload: object,
    schema: Dict[str, Any],
    path: str,
    errors: List[str],
) -> None:
    """Validate an integer payload."""
    if not isinstance(payload, int) or isinstance(payload, bool):
        errors.append(f'{path}: expected integer')
        return
    minimum = schema.get('minimum')
    if isinstance(minimum, int) and payload < minimum:
        errors.append(f'{path}: integer below minimum')


def _run(args: SimpleNamespace) -> int:
    """Execute the machine document schema validation."""
    root = repo_root()
    try:
        violations = _check_machine_doc_schemas(
            root=root,
            registry_path=Path(args.registry),
            schema_dir=Path(args.schema_dir),
        )
    except Exception as exc:  # pragma: no cover - defensive runtime path
        emit_check_error('Machine doc schema', reason=str(exc))
        return 2
    if violations:
        issues = list(violations[:20])
        if len(violations) > 20:
            issues.append('... and {0} more'.format(len(violations) - 20))
        emit_check_failure_report(
            'Machine doc schema',
            issues=issues,
            hint='fix machine document payloads or align them with the referenced JSON Schemas',
        )
        return 1
    emit_check_success('Machine doc schema')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

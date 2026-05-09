"""Documentation machine-doc-schema governance runtime.

Responsibility: validate registered machine documents against their tracked JSON Schemas.
Usage: imported by ``di_effect_tooling.docs.checks.commands.governance`` and focused package tests.
Boundary: machine-doc schema validation plus report emission only; CLI parsing stays elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple

import yaml

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.diagnostics.checks import visible_issue_messages
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check
from di_effect_tooling.docs.docos.control_plane import iter_registry_documents
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.schema import append_json_schema_shape_errors

# ============================================================================
# Types and Constants
# ============================================================================

_jsonschema: Optional[DynamicValue]
try:
    import jsonschema as _jsonschema_import
except ImportError:  # pragma: no cover - dependency-minimal environments
    _jsonschema = None
else:
    _jsonschema = _jsonschema_import
MACHINE_DOC_SCHEMA_DEFAULT_REGISTRY = Path('docs/_meta/registry.toml')
MACHINE_DOC_SCHEMA_DEFAULT_SCHEMA_DIR = Path('resources/schema/docos')
_MACHINE_SCHEMA_MAP: List[Tuple[str, str, str]] = [
    ('machine-config', 'skills/', 'skill-interface.schema.json'),
    ('machine-policy', '.config/tooling/', 'policy-toml.schema.json'),
]
_MAX_VISIBLE_ISSUES = 20
_MACHINE_DOC_SCHEMA_RUNTIME_ERRORS = (OSError, RuntimeError, TypeError, ValueError, yaml.YAMLError)

# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute the machine-doc schema workflow."""
    root = repo_root()
    try:
        violations = _check_machine_doc_schemas(
            root=root,
            registry_path=Path(args.registry),
            schema_dir=Path(args.schema_dir),
        )
    except _MACHINE_DOC_SCHEMA_RUNTIME_ERRORS as exc:  # pragma: no cover - defensive runtime path
        emit_check_error('Machine doc schema', reason=str(exc))
        return 2
    return emit_issue_check(
        'Machine doc schema',
        root,
        collect_issues=lambda _root: visible_issue_messages(
            violations,
            limit=_MAX_VISIBLE_ISSUES,
        ),
        hint='fix machine document payloads or align them with the referenced JSON Schemas',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _check_machine_doc_schemas(
    root: Path = Path(),
    registry_path: Path = MACHINE_DOC_SCHEMA_DEFAULT_REGISTRY,
    schema_dir: Path = MACHINE_DOC_SCHEMA_DEFAULT_SCHEMA_DIR,
) -> List[str]:
    registry_file = root / registry_path
    docs = iter_registry_documents(load_toml_mapping(registry_file))

    violations: List[str] = []
    for entry in docs:
        if not isinstance(entry, dict):
            continue
        entry_type = entry.get('type', '')
        if not str(entry_type).startswith('machine'):
            continue
        entry_path = str(entry.get('path', ''))
        schema = _find_schema(str(entry_type), entry_path, root / schema_dir)
        if schema is None:
            continue
        full_path = root / entry_path
        if not full_path.is_file():
            violations.append(f'{entry_path}: file not found')
            continue
        try:
            doc_data = _load_doc(full_path)
        except _MACHINE_DOC_SCHEMA_RUNTIME_ERRORS as exc:
            violations.append(f'{entry_path}: parse error: {exc}')
            continue
        if doc_data is None:
            continue
        try:
            _validate_machine_doc_schema(doc_data, schema)
        except _MachineDocSchemaValidationError as exc:
            violations.append(f'{entry_path}: {exc.message}')
    return violations


def _load_doc(path: Path) -> Optional[object]:
    suffix = path.suffix
    if suffix in ('.yaml', '.yml'):
        return yaml.safe_load(read_text(path, encoding='utf-8'))
    if suffix == '.toml':
        return load_toml_mapping(path)
    if suffix == '.json':
        return load_json_mapping(path, encoding='utf-8')
    return None


def _find_schema(
    entry_type: str,
    entry_path: str,
    schema_dir: Path,
) -> Optional[Dict[str, object]]:
    for type_prefix, path_hint, schema_file in _MACHINE_SCHEMA_MAP:
        if entry_type.startswith(type_prefix) and path_hint in entry_path:
            schema_path = schema_dir / schema_file
            if schema_path.is_file():
                return load_json_mapping(schema_path, encoding='utf-8')
    return None


class _MachineDocSchemaValidationError(ValueError):
    """Raised when a machine document fails schema validation."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = str(message)


def _validate_machine_doc_schema(payload: object, schema: Mapping[str, object]) -> None:
    if _jsonschema is not None:
        try:
            _jsonschema.validate(payload, schema)
            return
        except _jsonschema.ValidationError as exc:
            raise _MachineDocSchemaValidationError(str(exc.message)) from exc
    errors: List[str] = []
    append_json_schema_shape_errors(
        payload,
        schema,
        '$',
        errors,
        required_property_messages=True,
    )
    if errors:
        raise _MachineDocSchemaValidationError(errors[0])

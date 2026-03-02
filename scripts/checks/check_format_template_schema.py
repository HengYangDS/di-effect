#!/usr/bin/env python
"""Validate format template TOML files against the template schema."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.files import load_toml_file
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_OUTPUT = SCRIPT_ROOT / 'var' / 'reports' / 'compliance' / 'format-template-schema.json'
SCHEMA_PATH = SCRIPT_ROOT / 'resources' / 'schema' / 'format-config.schema.json'
DEFAULT_TEMPLATES = [
    'docs/research/format_templates/config.example.toml',
]
TEMPLATE_GLOB = 'var/templates/format/*.toml'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Validate format templates against schema.', add_completion=False)

_OUTPUT_OPTION = typer.Option(DEFAULT_OUTPUT, '--output', help='Output JSON report path.')
_CHECK_OPTION = typer.Option(False, '--check', help='Check without writing output.')


@app.command()
def run(
    ctx: typer.Context,
    output: Path = _OUTPUT_OPTION,
    check: bool = _CHECK_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the format template schema validation."""
    args = SimpleNamespace(output=output, check=check)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    return _run(args, root=root)


# ============================================================================
# Helpers
# ============================================================================


def _is_int(value: object) -> bool:
    """Return True when value is an int but not a bool."""
    return isinstance(value, int) and not isinstance(value, bool)


def _format_rel(path: Path, root: Path) -> str:
    """Return a path relative to root when possible."""
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _load_schema(path: Path, errors: List[str]) -> Optional[dict]:
    """Load and validate the JSON schema payload."""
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
    """Validate required keys declared in the schema."""
    if not isinstance(required, list):
        return
    for key in required:
        if key not in payload:
            errors.append('{0}: missing required key "{1}"'.format(path, key))


def _validate_object(payload: object, schema: dict, path: str, errors: List[str]) -> None:
    """Validate a JSON object schema."""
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
    """Validate a JSON array schema."""
    if not isinstance(payload, list):
        errors.append('{0}: expected array'.format(path))
        return
    items_schema = schema.get('items')
    if isinstance(items_schema, dict):
        for idx, item in enumerate(payload):
            _validate_schema(item, items_schema, '{0}[{1}]'.format(path, idx), errors)


def _validate_string(payload: object, schema: dict, path: str, errors: List[str]) -> None:
    """Validate a JSON string schema."""
    if not isinstance(payload, str):
        errors.append('{0}: expected string'.format(path))
        return
    min_len = schema.get('minLength')
    if isinstance(min_len, int) and len(payload) < min_len:
        errors.append('{0}: string too short'.format(path))


def _validate_integer(payload: object, schema: dict, path: str, errors: List[str]) -> None:
    """Validate a JSON integer schema."""
    if not _is_int(payload):
        errors.append('{0}: expected integer'.format(path))
        return
    minimum = schema.get('minimum')
    if isinstance(minimum, int) and payload < minimum:
        errors.append('{0}: integer below minimum'.format(path))


def _validate_boolean(payload: object, _schema: dict, path: str, errors: List[str]) -> None:
    """Validate a JSON boolean schema."""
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
    """Dispatch schema validation based on the schema type."""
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


def _load_template(path: Path, errors: List[str]) -> Optional[dict]:
    """Load a template TOML file into a mapping."""
    try:
        payload = load_toml_file(path.as_posix())
    except Exception as exc:
        errors.append('Template TOML invalid: {0} ({1})'.format(path.as_posix(), exc))
        return None
    if not isinstance(payload, dict):
        errors.append('Template must be a mapping: {0}'.format(path.as_posix()))
        return None
    return payload


def _collect_templates(root: Path) -> List[Path]:
    """Collect template paths from defaults and globbed locations."""
    templates: List[Path] = [root / rel for rel in DEFAULT_TEMPLATES]
    for path in sorted(root.glob(TEMPLATE_GLOB)):
        if path not in templates:
            templates.append(path)
    return templates


def _build_report(root: Path) -> Dict[str, object]:
    """Build the template schema validation report."""
    schema_errors: List[str] = []
    schema_path = (root / SCHEMA_PATH).resolve()
    schema = _load_schema(schema_path, schema_errors)
    templates = _collect_templates(root)
    entries: List[Dict[str, object]] = []
    error_count = len(schema_errors)
    invalid_count = 0
    missing_count = 0

    for path in templates:
        entry_errors: List[str] = []
        status = 'ok'
        if not path.exists():
            entry_errors.append('Template missing: {0}'.format(path.as_posix()))
            status = 'missing'
            missing_count += 1
        else:
            payload = _load_template(path, entry_errors)
            if payload is not None:
                if schema is None:
                    entry_errors.append('Schema unavailable: {0}'.format(schema_path.as_posix()))
                else:
                    _validate_schema(payload, schema, path.as_posix(), entry_errors)
        if entry_errors and status == 'ok':
            status = 'invalid'
            invalid_count += 1
        elif status == 'missing':
            invalid_count += 1
        error_count += len(entry_errors)
        entries.append(
            {
                'path': _format_rel(path, root),
                'status': status,
                'errors': entry_errors,
            }
        )

    return {
        'generated_at': utc_now(),
        'schema_path': _format_rel(schema_path, root),
        'schema_errors': schema_errors,
        'templates': entries,
        'total_templates': len(entries),
        'invalid_templates': invalid_count,
        'missing_templates': missing_count,
        'error_count': error_count,
    }


def _write_report(report: Dict[str, object], output: Path, *, check: bool, root: Path) -> int:
    """Write or check the report output."""
    output = ensure_output_file(output)
    content = json.dumps(report, indent=2, sort_keys=True) + '\n'
    if check:
        if not output.exists():
            emit_line(f'Missing template schema report at {format_path(output, root)}.')
            return 1
        current = read_text(output, encoding='utf-8')
        report_payload = dict(report)
        try:
            current_payload = json.loads(current)
        except (OSError, json.JSONDecodeError):
            current_payload = None
        if isinstance(current_payload, dict) and 'generated_at' in current_payload:
            report_payload['generated_at'] = current_payload.get('generated_at')
        content = json.dumps(report_payload, indent=2, sort_keys=True) + '\n'
        if current != content:
            emit_line('Format template schema report is out of date.')
            return 1
        emit_line('Format template schema report is up to date.')
        return 0
    write_text(output, content, encoding='utf-8', newline='\n')
    emit_line(f'Format template schema report: {format_path(output, root)}')
    return 0


def _run(args, *, root: Path) -> int:
    """Run the schema report flow."""
    report = _build_report(root)
    exit_code = 1 if report.get('error_count', 0) else 0
    write_code = _write_report(report, args.output, check=args.check, root=root)
    if exit_code == 0:
        return write_code
    return exit_code if write_code == 0 else write_code


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env python
"""Validate format template TOML files against the template schema."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.config.loaders.files import dump_json_document
from di_effect_stdlib.config.loaders.files import load_json_mapping
from di_effect_stdlib.config.loaders.files import load_toml_mapping
from di_effect_stdlib.config.loaders.files import parse_json_mapping
from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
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
    'docs/studies/format_templates/config.example.toml',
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
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        output=output,
        check=check,
    )
    root = repo_root()
    return _run(args, root=root)


# ============================================================================
# Helpers
# ============================================================================


def _is_int(value: object) -> bool:
    """Return True when value is an int but not a bool."""
    return isinstance(value, int) and not isinstance(value, bool)


def _load_schema(path: Path, *, label: str, errors: List[str]) -> Optional[dict]:
    """Load and validate the JSON schema payload."""
    try:
        return load_json_mapping(path, encoding='utf-8')
    except OSError:
        errors.append('Schema not found: {0}'.format(label))
        return None
    except ValueError as exc:
        errors.append('Schema JSON invalid: {0} ({1})'.format(label, exc))
        return None
    except TypeError:
        errors.append('Schema must be a mapping: {0}'.format(label))
        return None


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


def _load_template(path: Path, *, label: str, errors: List[str]) -> Optional[dict]:
    """Load a template TOML file into a mapping."""
    try:
        return load_toml_mapping(path, encoding='utf-8')
    except (OSError, TypeError, ValueError) as exc:
        errors.append('Template TOML invalid: {0} ({1})'.format(label, exc))
        return None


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
    schema_label = format_path(schema_path, root)
    schema = _load_schema(schema_path, label=schema_label, errors=schema_errors)
    templates = _collect_templates(root)
    entries: List[Dict[str, object]] = []
    error_count = len(schema_errors)
    invalid_count = 0
    missing_count = 0

    for path in templates:
        entry_errors: List[str] = []
        status = 'ok'
        path_label = format_path(path, root)
        if not path.exists():
            entry_errors.append('Template missing: {0}'.format(path_label))
            status = 'missing'
            missing_count += 1
        else:
            payload = _load_template(path, label=path_label, errors=entry_errors)
            if payload is not None:
                if schema is None:
                    entry_errors.append('Schema unavailable: {0}'.format(schema_label))
                else:
                    _validate_schema(payload, schema, path_label, entry_errors)
        if entry_errors and status == 'ok':
            status = 'invalid'
            invalid_count += 1
        elif status == 'missing':
            invalid_count += 1
        error_count += len(entry_errors)
        entries.append(
            {
                'path': path_label,
                'status': status,
                'errors': entry_errors,
            }
        )

    return {
        'generated_at': utc_now(),
        'schema_path': schema_label,
        'schema_errors': schema_errors,
        'templates': entries,
        'total_templates': len(entries),
        'invalid_templates': invalid_count,
        'missing_templates': missing_count,
        'error_count': error_count,
    }


def _write_report(report: Dict[str, object], output: Path, *, check: bool) -> str:
    """Write or check the report output and return the report file status."""
    content = dump_json_document(report, indent=2, sort_keys=True) + '\n'
    if check:
        if not output.exists():
            return 'missing'
        current = read_text(output, encoding='utf-8')
        report_payload = dict(report)
        try:
            current_payload = parse_json_mapping(current)
        except (TypeError, ValueError):
            current_payload = None
        if isinstance(current_payload, dict) and 'generated_at' in current_payload:
            report_payload['generated_at'] = current_payload.get('generated_at')
        content = dump_json_document(report_payload, indent=2, sort_keys=True) + '\n'
        if current != content:
            return 'out_of_date'
        return 'current'
    write_json_document(output, report, indent=2, sort_keys=True, encoding='utf-8', newline='\n')
    return 'written'


def _collect_report_issues(report: Dict[str, object]) -> List[str]:
    """Collect one flattened human-facing issue list from the report payload."""
    issues: List[str] = []
    issues.extend(str(item) for item in report.get('schema_errors', []))
    for entry in report.get('templates', []):
        if not isinstance(entry, dict):
            continue
        issues.extend(str(item) for item in entry.get('errors', []))
    return issues


def _render_report_status(status: str) -> str:
    """Render one human-facing report file status label."""
    labels = {
        'current': 'current',
        'missing': 'missing',
        'out_of_date': 'out of date',
        'written': 'written',
    }
    return labels.get(status, status.replace('_', ' '))


def _render_report_issue(status: str, output_label: str) -> Optional[str]:
    """Render one report-output issue when the file state is invalid."""
    if status == 'missing':
        return 'Report missing: {0}'.format(output_label)
    if status == 'out_of_date':
        return 'Report out of date: {0}'.format(output_label)
    return None


def _render_success_detail(status: str, output_label: str) -> Optional[str]:
    """Render one success detail for the report output state."""
    details = {
        'current': 'report current at {0}'.format(output_label),
        'written': 'report written to {0}'.format(output_label),
    }
    return details.get(status)


def _render_summary_rows(
    report: Dict[str, object],
    *,
    output_label: str,
    output_status: str,
) -> Sequence[tuple]:
    """Build summary rows for the failure report."""
    return [
        ('Schema', report.get('schema_path')),
        ('Templates', report.get('total_templates')),
        ('Invalid templates', report.get('invalid_templates')),
        ('Missing templates', report.get('missing_templates')),
        ('Report', output_label),
        ('Report status', _render_report_status(output_status)),
    ]


def _run(args, *, root: Path) -> int:
    """Run the schema report flow."""
    try:
        output = ensure_output_file(args.output)
        report = _build_report(root)
        output_status = _write_report(report, output, check=args.check)
    except Exception as exc:  # pragma: no cover - defensive runtime path
        emit_check_error('Format template schema', reason=str(exc))
        return 2

    output_label = format_path(output, root)
    issues = _collect_report_issues(report)
    output_issue = _render_report_issue(output_status, output_label)
    if output_issue is not None:
        issues.insert(0, output_issue)
    if issues:
        emit_check_failure_report(
            'Format template schema',
            rows=_render_summary_rows(
                report,
                output_label=output_label,
                output_status=output_status,
            ),
            issues=issues,
            hint='fix template/schema violations and regenerate the report',
        )
        return 1

    emit_check_success(
        'Format template schema',
        detail=_render_success_detail(output_status, output_label),
    )
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

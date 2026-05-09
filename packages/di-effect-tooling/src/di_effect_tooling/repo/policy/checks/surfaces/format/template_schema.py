"""Format template schema report helpers.

Responsibility: build and persist the governed format-template schema report.
Usage: import from package-owned CLI surfaces or higher-level compliance reporting.
Boundary: report construction and file state only; CLI emission stays in callers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_mapping
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_path
from di_effect_tooling.runtime.schema import append_json_schema_shape_errors
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.runtime.shape import string_sequence
from di_effect_tooling.workflow.opportunity.reporting import build_report_payload

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_OUTPUT_REL = Path('var/reports/compliance/format-template-schema.json')
SCHEMA_REL_PATH = Path('resources/schema/format-config.schema.json')
DEFAULT_TEMPLATES = ('docs/studies/format_templates/config.example.toml',)
TEMPLATE_GLOB = 'var/templates/format/*.toml'
_SCHEMA_STATUS_LABELS = {
    'current': 'current',
    'missing': 'missing',
    'out_of_date': 'out of date',
    'written': 'written',
}

# ============================================================================
# Public API
# ============================================================================


def build_format_template_schema_report(root: Path) -> Dict[str, object]:
    """Build the template-schema validation report for one repository root."""
    schema_errors: List[str] = []
    schema_path = (root / SCHEMA_REL_PATH).resolve()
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
            entry_errors.append(f'Template missing: {path_label}')
            status = 'missing'
            missing_count += 1
        else:
            payload = _load_template(path, label=path_label, errors=entry_errors)
            if payload is not None:
                if schema is None:
                    entry_errors.append(f'Schema unavailable: {schema_label}')
                else:
                    append_json_schema_shape_errors(
                        payload,
                        schema,
                        path_label,
                        entry_errors,
                    )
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

    return build_report_payload(
        {
            'schema_path': schema_label,
            'schema_errors': schema_errors,
            'templates': entries,
            'total_templates': len(entries),
            'invalid_templates': invalid_count,
            'missing_templates': missing_count,
            'error_count': error_count,
        },
        str_fields=('schema_path',),
        list_fields=('schema_errors', 'templates'),
        int_fields=(
            'total_templates',
            'invalid_templates',
            'missing_templates',
            'error_count',
        ),
    )


def write_format_template_schema_report(
    report: Dict[str, object],
    output: Path,
    *,
    check: bool,
) -> str:
    """Write or check the report output and return the report file status."""
    output_path = ensure_output_file(output)
    content = dump_json_document(report, indent=2, sort_keys=True) + '\n'
    if check:
        if not output_path.exists():
            return 'missing'
        current = read_text(output_path, encoding='utf-8')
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
    write_json_mapping_path(output_path, report, encoding='utf-8', newline='\n')
    return 'written'


def collect_format_template_schema_issues(report: Dict[str, object]) -> List[str]:
    """Collect one flattened human-facing issue list from the report payload."""
    issues: List[str] = []
    issues.extend(string_sequence(report.get('schema_errors')))
    for entry in mapping_sequence(report.get('templates')):
        issues.extend(string_sequence(entry.get('errors')))
    return issues


def render_format_template_schema_output_issue(
    status: str,
    output_label: str,
) -> Optional[str]:
    """Render one report-output issue when the file state is invalid."""
    if status == 'missing':
        return f'Report missing: {output_label}'
    if status == 'out_of_date':
        return f'Report out of date: {output_label}'
    return None


def render_format_template_schema_success_detail(
    status: str,
    output_label: str,
) -> Optional[str]:
    """Render one success detail for the report output state."""
    details = {
        'current': f'report current at {output_label}',
        'written': f'report written to {output_label}',
    }
    return details.get(status)


def render_format_template_schema_summary_rows(
    report: Dict[str, object],
    *,
    output_label: str,
    output_status: str,
) -> Sequence[tuple]:
    """Build summary rows for the CLI failure report."""
    return [
        ('Schema', report.get('schema_path')),
        ('Templates', report.get('total_templates')),
        ('Invalid templates', report.get('invalid_templates')),
        ('Missing templates', report.get('missing_templates')),
        ('Report', output_label),
        (
            'Report status',
            _SCHEMA_STATUS_LABELS.get(output_status, output_status.replace('_', ' ')),
        ),
    ]


# ============================================================================
# Private Helpers
# ============================================================================


def _load_schema(path: Path, *, label: str, errors: List[str]) -> Optional[dict]:
    try:
        return load_json_mapping(path, encoding='utf-8')
    except OSError:
        errors.append(f'Schema not found: {label}')
        return None
    except ValueError as exc:
        errors.append(f'Schema JSON invalid: {label} ({exc})')
        return None
    except TypeError:
        errors.append(f'Schema must be a mapping: {label}')
        return None


def _load_template(path: Path, *, label: str, errors: List[str]) -> Optional[dict]:
    try:
        return load_toml_mapping(path, encoding='utf-8')
    except (OSError, TypeError, ValueError) as exc:
        errors.append(f'Template TOML invalid: {label} ({exc})')
        return None


def _collect_templates(root: Path) -> List[Path]:
    templates: List[Path] = [root / rel for rel in DEFAULT_TEMPLATES]
    for path in sorted(root.glob(TEMPLATE_GLOB)):
        if path not in templates:
            templates.append(path)
    return templates

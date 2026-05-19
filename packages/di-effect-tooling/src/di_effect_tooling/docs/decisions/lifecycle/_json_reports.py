"""JSON report writing helpers for decision-record read models.

Responsibility: write optional schema-versioned JSON reports for decision commands.
Usage: imported by decision lifecycle report runtimes when ``--report-json`` is supplied.
Boundary: repo-local JSON report output only; report payload construction lives with each command.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_output
from di_effect_tooling.runtime.schema import append_json_schema_shape_errors

# ============================================================================
# Types and Constants
# ============================================================================

_DECISION_REPORT_SCHEMA_BY_TYPE = {
    'decision_staleness_report': Path(
        'resources/schema/docos/decision-staleness-report.schema.json'
    ),
    'decision_drift_report': Path('resources/schema/docos/decision-drift-report.schema.json'),
    'decision_spot_check_report': Path(
        'resources/schema/docos/decision-spot-check-report.schema.json'
    ),
}
_SCHEMA_VALIDATION_ERRORS = (OSError, RuntimeError, TypeError, ValueError)

# ============================================================================
# Public API
# ============================================================================


def write_optional_json_report(
    root: Path,
    output: object,
    payload: Mapping[str, object],
) -> str:
    """Write an optional repo-local JSON report and return its rendered path."""
    value = str(output or '').strip()
    if not value:
        return ''
    _validate_decision_report_payload(root, payload)
    path = write_json_mapping_output(
        root,
        value,
        payload,
        indent=2,
        sort_keys=True,
        encoding='utf-8',
    )
    return _format_path(root, path)


# ============================================================================
# Private Helpers
# ============================================================================


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _validate_decision_report_payload(root: Path, payload: Mapping[str, object]) -> None:
    report_type = str(payload.get('report_type') or '').strip()
    schema_path = _DECISION_REPORT_SCHEMA_BY_TYPE.get(report_type)
    if schema_path is None:
        return
    full_schema_path = root / schema_path
    if not full_schema_path.is_file():
        raise RuntimeError(f'{schema_path.as_posix()}: missing decision report schema')
    try:
        schema = load_json_mapping(full_schema_path, encoding='utf-8')
    except _SCHEMA_VALIDATION_ERRORS as exc:
        raise RuntimeError(
            f'{schema_path.as_posix()}: cannot parse decision report schema: {exc}'
        ) from exc
    errors = []
    append_json_schema_shape_errors(
        payload,
        schema,
        '$',
        errors,
        required_property_messages=True,
    )
    if errors:
        raise RuntimeError(f'{report_type}: schema violation: {errors[0]}')

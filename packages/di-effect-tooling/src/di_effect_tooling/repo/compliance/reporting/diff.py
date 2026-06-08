"""Compliance-diff report runtime and CLI.

Responsibility: expose the canonical compliance-diff surface and build diff artifacts for
compliance-report snapshots.
Usage: invoke via ``di-effect repo governance report compliance-diff`` or import the
runtime helpers for focused tests and package workflows.
Boundary: compliance report comparison plus CLI binding only; evidence lifecycle stays elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from collections.abc import Callable
from collections.abc import Sequence
from pathlib import Path

from di_effect_core.runtime.clock.protocol import Clock
from di_effect_core.runtime.clock.system import system_clock
from di_effect_core.typing.dynamic import DynamicValue
from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_mapping
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.runtime.time import format_utc_timestamp
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime.command import run_local_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.contracts.surface import check_option
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.entrypoint import typer_app_main
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_path
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_CURRENT_REL = Path('var/reports/compliance/format-compliance.json')
DEFAULT_OUTPUT_REL = Path('var/reports/compliance/format-compliance-diff.json')
DEFAULT_CURRENT = DEFAULT_CURRENT_REL
DEFAULT_OUTPUT = DEFAULT_OUTPUT_REL
_COMPLIANCE_DIFF_COMMAND = build_command_plane_tool_text('repo.governance.report.compliance-diff')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Diff compliance reports.', add_completion=False)

REFERENCE_OPTION = typer.Option(..., '--reference', help='Reference report JSON.')

CURRENT_OPTION = typer.Option(DEFAULT_CURRENT, '--current', help='Current report JSON.')

OUTPUT_OPTION = typer.Option(DEFAULT_OUTPUT, '--output', help='Write diff JSON to path.')

CHECK_OPTION = check_option(help_text='Check without writing output.')

FAIL_ON_NEW_OPTION = false_option(
    '--fail-on-new',
    help='Exit non-zero if new violations exist.',
)


@app.command('run')
def command(
    ctx: typer.Context,
    reference: Path = REFERENCE_OPTION,
    current: Path = CURRENT_OPTION,
    output: Path = OUTPUT_OPTION,
    *,
    check: bool = CHECK_OPTION,
    fail_on_new: bool = FAIL_ON_NEW_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate or verify one compliance-diff report."""
    return run_local_prepared_command(locals(), runner=run)


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue, *, root: Path | None = None, clock: Clock | None = None) -> int:
    """Execute the package-owned compliance-diff workflow for one prepared argument object."""
    base_root = root or repo_root()
    active_clock = system_clock() if clock is None else clock
    try:
        report = build_compliance_diff_report(
            current=Path(args.current),
            reference=Path(args.reference),
            generated_at=format_utc_timestamp(active_clock.utc_now()),
        )
    except (FileNotFoundError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 1
    exit_code = write_compliance_diff_report(
        report,
        Path(args.output),
        check=bool(args.check),
        root=base_root,
        emit=emit_line,
    )
    if bool(args.fail_on_new) and not bool(report.get('ok', False)):
        return 1 if exit_code == 0 else exit_code
    return exit_code


def build_compliance_diff_report(
    current: Path,
    reference: Path,
    *,
    generated_at: str,
) -> dict[str, object]:
    """Build one compliance-diff report payload."""
    current_payload = _load_report(current)
    reference_payload = _load_report(reference)

    current_fs = _extract_format_section(current_payload)
    reference_fs = _extract_format_section(reference_payload)

    current_allowlist = _extract_allowlist(current_fs)
    reference_allowlist = _extract_allowlist(reference_fs)
    current_extensions = _extract_extension_violations(current_fs)
    reference_extensions = _extract_extension_violations(reference_fs)

    added_allowlist = _diff_sets(current_allowlist, reference_allowlist)
    added_extensions = _diff_sets(current_extensions, reference_extensions)
    added_extension_entries = [
        {'path': path, 'extension': extension} for path, extension in sorted(added_extensions)
    ]
    return {
        'generated_at': generated_at,
        'reference': str(reference),
        'current': str(current),
        'added_json_allowlist_violations': added_allowlist,
        'added_extension_violations': added_extension_entries,
        'added_counts': {
            'json_allowlist_violations': len(added_allowlist),
            'extension_violations': len(added_extension_entries),
        },
        'ok': not added_allowlist and not added_extension_entries,
    }


def write_compliance_diff_report(
    report: dict[str, object],
    output: Path,
    *,
    check: bool,
    root: Path,
    emit: Callable[..., None],
) -> int:
    """Write or check one compliance-diff artifact."""
    output = ensure_output_file(output)
    report_payload = dict(report)
    if check:
        if not output.exists():
            emit(
                f'Missing compliance diff report at {format_path(output, root)}.',
                file=sys.stderr,
            )
            return 1
        current = read_text(output, encoding='utf-8')
        try:
            current_payload = parse_json_mapping(current)
        except (TypeError, ValueError):
            current_payload = None
        if isinstance(current_payload, dict) and 'generated_at' in current_payload:
            report_payload['generated_at'] = current_payload.get('generated_at')
        content = dump_json_document(report_payload, indent=2, sort_keys=True) + '\n'
        if current != content:
            emit(
                f'Compliance diff report is out of date. Run {_COMPLIANCE_DIFF_COMMAND}.',
                file=sys.stderr,
            )
            return 1
        emit('Compliance diff report is up to date.')
        return 0

    output = write_json_mapping_path(output, report, encoding='utf-8', newline='\n')
    emit(f'Compliance diff report: {format_path(output, root)}')
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _load_report(path: Path) -> dict[str, object]:
    if not path.exists():
        raise FileNotFoundError(f'Missing report at {path}')
    try:
        return mapping_or_empty(load_json_mapping(path))
    except (OSError, TypeError, UnicodeDecodeError, ValueError) as exc:
        raise ValueError(f'Failed to read report {path}: {exc}') from exc


def _as_list(value: object) -> list:
    if isinstance(value, list):
        return value
    return []


def _extract_format_section(report: dict[str, object]) -> dict[str, object]:
    return mapping_or_empty(report.get('format_selection'))


def _extract_allowlist(section: dict[str, object]) -> list[str]:
    allowlist = _as_list(section.get('json_allowlist_violations'))
    return sorted({item for item in allowlist if isinstance(item, str)})


def _extract_extension_violations(section: dict[str, object]) -> list[tuple[str, str]]:
    violations = _as_list(section.get('extension_violations'))
    pairs: list[tuple[str, str]] = []
    for item in violations:
        if not isinstance(item, dict):
            continue
        path = item.get('path')
        extension = item.get('extension')
        if isinstance(path, str) and isinstance(extension, str):
            pairs.append((path, extension))
    return sorted(set(pairs))


def _diff_sets(current: Sequence, baseline: Sequence) -> list:
    return sorted(set(current) - set(baseline))


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

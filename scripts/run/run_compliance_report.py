"""Generate a compliance report for format selection and resource policies."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.files import dump_json_document
from di_effect_stdlib.config.loaders.files import load_json_mapping
from di_effect_stdlib.config.loaders.files import parse_json_mapping
from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.format.checks import collect_extension_violations
from di_effect_tooling.format.checks import collect_json_allowlist_violations
from di_effect_tooling.format.checks import collect_json_violations
from di_effect_tooling.format.exceptions import build_format_exception_report
from di_effect_tooling.git.commands import git_ls_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.root import repo_root
from scripts.checks import check_format_template_schema
from scripts.checks import check_script_literals

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_OUTPUT = SCRIPT_ROOT / 'var' / 'reports' / 'compliance' / 'format-compliance.json'

_DEFAULTS = SimpleNamespace(
    output=DEFAULT_OUTPUT,
    check=False,
    evidence_dir=None,
    evidence_tag=None,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Generate a compliance report for SSOT format policies.', add_completion=False
)

_OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT,
    '--output',
    help='Output JSON report path.',
)
_CHECK_OPTION = typer.Option(
    False,
    '--check',
    help='Check without writing output.',
)


@app.command()
def run(
    ctx: typer.Context,
    output: Path = _OUTPUT_OPTION,
    check: bool = _CHECK_OPTION,
    evidence_dir: Optional[str] = typer.Option(
        _DEFAULTS.evidence_dir,
        '--evidence-dir',
        help='Evidence directory override.',
    ),
    evidence_tag: Optional[str] = typer.Option(
        _DEFAULTS.evidence_tag,
        '--evidence-tag',
        help='Evidence tag override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the compliance report generator."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        output=output,
        check=check,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    root = repo_root()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='compliance-report.log',
        metadata={
            'tool': 'run_compliance_report',
            'output': str(args.output),
            'check': args.check,
        },
    )
    exit_code = 0
    try:
        result = _run(args, root=root, evidence=evidence)
        exit_code = result
        return result
    finally:
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'compliance_report',
            extra={
                'status': status,
                'exit_code': exit_code,
                'output': format_path(args.output, root),
            },
        )
        evidence.close(status=status, exit_code=exit_code)


# ============================================================================
# Helpers
# ============================================================================


def _collect_format_selection(root: Path) -> Dict[str, object]:
    """Collect format-selection compliance data."""
    json_paths = (
        git_ls_files(
            root,
            ['*.json'],
            include_untracked=True,
            suffixes=('.json',),
        )
        or []
    )
    allowlist_violations = set(collect_json_allowlist_violations(root))
    disallowed_pairs = collect_json_violations(root)
    disallowed_map = dict(disallowed_pairs)
    disallowed: List[Dict[str, str]] = [
        {'path': rel, 'reason': reason} for rel, reason in sorted(disallowed_map.items())
    ]
    allowed = 0
    for path in json_paths:
        rel = format_path(path, root)
        if rel in disallowed_map:
            continue
        if rel in allowlist_violations:
            continue
        allowed += 1

    extension_violations = [
        {'path': rel, 'extension': ext} for rel, ext in collect_extension_violations(root)
    ]
    exception_report = build_format_exception_report(root)
    return {
        'json_total': len(json_paths),
        'json_allowed': allowed,
        'json_disallowed': disallowed,
        'json_allowlist_violations': sorted(allowlist_violations),
        'extension_violations': extension_violations,
        'exception_registry': {
            'path': exception_report.get('path'),
            'entry_count': len(exception_report.get('entries', [])),
            'expired': exception_report.get('expired', []),
            'issues': exception_report.get('issues', []),
        },
    }


def _collect_script_literals(root: Path) -> Dict[str, object]:
    """Collect script literal policy violations."""
    scan_paths = list(check_script_literals._iter_scan_paths(root))
    offenders: List[str] = []
    for path in scan_paths:
        if check_script_literals._is_allowed(path, root):
            continue
        offenders.extend(check_script_literals._collect_path_issues(path, root))
    return {
        'scan_total': len(scan_paths),
        'violations': offenders,
    }


def _collect_resource_registry(root: Path) -> Dict[str, object]:
    """Collect resource registry status information."""
    registry_path = root / 'resources' / 'registry' / 'resources.json'
    if not registry_path.exists():
        return {'path': format_path(registry_path, root), 'missing': True}
    try:
        payload = load_json_mapping(registry_path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError) as exc:
        return {
            'path': format_path(registry_path, root),
            'error': f'failed to read: {exc}',
        }
    resources = payload.get('resources')
    count = len(resources) if isinstance(resources, list) else 0
    return {
        'path': format_path(registry_path, root),
        'generated_at': payload.get('generated_at'),
        'resource_count': count,
    }


def _collect_ir_status(root: Path) -> Dict[str, object]:
    """Collect IR runtime/query status details."""
    runtime_path = (
        root / 'packages' / 'di-effect-data' / 'src' / 'di_effect_data' / 'ir' / 'runtime.py'
    )
    query_path = root / 'packages' / 'di-effect-data' / 'src' / 'di_effect_data' / 'ir' / 'query.py'
    runtime_exists = runtime_path.exists()
    query_exists = query_path.exists()
    query_emission = False
    if runtime_exists:
        try:
            content = read_text(runtime_path, encoding='utf-8')
        except OSError:
            content = ''
        query_emission = 'build_query_logical_ir' in content and 'query_logical' in content
    return {
        'runtime_path': format_path(runtime_path, root),
        'query_path': format_path(query_path, root),
        'runtime_exists': runtime_exists,
        'query_module_exists': query_exists,
        'query_logical_emission': query_emission,
    }


def _build_report(root: Path) -> Dict[str, object]:
    """Build the full compliance report payload."""
    return {
        'generated_at': utc_now(),
        'format_selection': _collect_format_selection(root),
        'format_template_schema': check_format_template_schema._build_report(root),
        'script_literals': _collect_script_literals(root),
        'resource_registry': _collect_resource_registry(root),
        'ir_runtime': _collect_ir_status(root),
    }


def _sync_nested_generated_at(
    report_payload: Dict[str, object],
    current_payload: Dict[str, object],
    key: str,
) -> None:
    """Preserve nested generated_at fields when checking."""
    nested = report_payload.get(key)
    current_nested = current_payload.get(key)
    if not isinstance(nested, dict) or not isinstance(current_nested, dict):
        return
    if 'generated_at' in nested and 'generated_at' in current_nested:
        nested['generated_at'] = current_nested.get('generated_at')


def _write_report(
    report: Dict[str, object],
    output_path: Path,
    *,
    check: bool,
    evidence: Optional[EvidenceSession],
) -> int:
    """Write or check the compliance report output."""

    def _emit(message: str) -> None:
        if evidence:
            evidence.emit(message)
        else:
            emit_line(message)

    output_path = ensure_output_file(output_path)
    if check:
        if not output_path.exists():
            _emit(f'Missing compliance report at {format_path(output_path, SCRIPT_ROOT)}.')
            return 1
        current = read_text(output_path, encoding='utf-8')
        report_payload = dict(report)
        try:
            current_payload = parse_json_mapping(current)
        except (TypeError, ValueError):
            current_payload = None
        if isinstance(current_payload, dict) and 'generated_at' in current_payload:
            report_payload['generated_at'] = current_payload.get('generated_at')
            _sync_nested_generated_at(
                report_payload,
                current_payload,
                'format_template_schema',
            )
        content = dump_json_document(report_payload, indent=2, sort_keys=True) + '\n'
        if current != content:
            _emit('Compliance report is out of date. Run run_compliance_report.')
            return 1
        _emit('Compliance report is up to date.')
        return 0
    write_json_document(output_path, report, indent=2, sort_keys=True, encoding='utf-8')
    _emit(f'Compliance report: {format_path(output_path, SCRIPT_ROOT)}')
    return 0


def _run(args: SimpleNamespace, *, root: Path, evidence: EvidenceSession) -> int:
    """Execute the compliance report workflow."""
    report = _build_report(root)
    return _write_report(report, args.output, check=args.check, evidence=evidence)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

"""Generate a compliance report for format selection and resource policies."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.logging.formatting import utc_now
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._git_utils import git_ls_files
from scripts._shared._script_utils import ensure_output_file
from scripts._shared._script_utils import format_path
from scripts._shared._script_utils import repo_root
from scripts.checks import check_format_selection
from scripts.checks import check_script_literals

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_OUTPUT = SCRIPT_ROOT / 'var' / 'reports' / 'compliance' / 'format-compliance.json'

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
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(output=output, check=check)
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
# Helpers
# ============================================================================


def _format_rel(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _collect_format_selection(root: Path) -> Dict[str, object]:
    json_paths = (
        git_ls_files(
            root,
            ['*.json'],
            include_untracked=True,
            suffixes=('.json',),
        )
        or []
    )
    allowed = 0
    allowlist_violations: List[str] = []
    disallowed: List[Dict[str, str]] = []
    for path in json_paths:
        rel = _format_rel(path, root)
        if rel in check_format_selection.DISALLOWED_JSON:
            disallowed.append({'path': rel, 'reason': check_format_selection.DISALLOWED_JSON[rel]})
            continue
        if check_format_selection._is_json_allowed(rel):
            allowed += 1
        else:
            allowlist_violations.append(rel)

    extension_violations = [
        {'path': rel, 'extension': ext}
        for rel, ext in check_format_selection._collect_extension_violations(root)
    ]
    return {
        'json_total': len(json_paths),
        'json_allowed': allowed,
        'json_disallowed': disallowed,
        'json_allowlist_violations': sorted(allowlist_violations),
        'extension_violations': extension_violations,
    }


def _collect_script_literals(root: Path) -> Dict[str, object]:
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
    registry_path = root / 'resources' / 'registry' / 'resources.json'
    if not registry_path.exists():
        return {'path': _format_rel(registry_path, root), 'missing': True}
    try:
        payload = json.loads(read_text(registry_path, encoding='utf-8'))
    except (OSError, json.JSONDecodeError) as exc:
        return {
            'path': _format_rel(registry_path, root),
            'error': f'failed to read: {exc}',
        }
    resources = payload.get('resources')
    count = len(resources) if isinstance(resources, list) else 0
    return {
        'path': _format_rel(registry_path, root),
        'generated_at': payload.get('generated_at'),
        'resource_count': count,
    }


def _collect_ir_status(root: Path) -> Dict[str, object]:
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
        'runtime_path': _format_rel(runtime_path, root),
        'query_path': _format_rel(query_path, root),
        'runtime_exists': runtime_exists,
        'query_module_exists': query_exists,
        'query_logical_emission': query_emission,
    }


def _build_report(root: Path) -> Dict[str, object]:
    return {
        'generated_at': utc_now(),
        'format_selection': _collect_format_selection(root),
        'script_literals': _collect_script_literals(root),
        'resource_registry': _collect_resource_registry(root),
        'ir_runtime': _collect_ir_status(root),
    }


def _write_report(report: Dict[str, object], output_path: Path, *, check: bool) -> int:
    output_path = ensure_output_file(output_path)
    content = json.dumps(report, indent=2, sort_keys=True) + '\n'
    if check:
        if not output_path.exists():
            emit_line(f'Missing compliance report at {format_path(output_path, SCRIPT_ROOT)}.')
            return 1
        current = read_text(output_path, encoding='utf-8')
        if current != content:
            emit_line('Compliance report is out of date. Run run_compliance_report.')
            return 1
        emit_line('Compliance report is up to date.')
        return 0
    output_path.write_text(content, encoding='utf-8')
    emit_line(f'Compliance report: {format_path(output_path, SCRIPT_ROOT)}')
    return 0


def _run(args: SimpleNamespace) -> int:
    root = repo_root()
    report = _build_report(root)
    return _write_report(report, args.output, check=args.check)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

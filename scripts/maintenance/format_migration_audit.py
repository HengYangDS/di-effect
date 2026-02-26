#!/usr/bin/env python
"""Generate a migration backlog for format selection violations."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.format_selection import _is_lock_path
from di_effect_cli.format_selection import _is_schema_path
from di_effect_cli.format_selection import _is_test_path
from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.logging.formatting import utc_now
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._format_selection import collect_json_allowlist_violations
from scripts._shared._format_selection import collect_json_violations
from scripts._shared._script_utils import ensure_output_file
from scripts._shared._script_utils import format_path
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_OUTPUT = SCRIPT_ROOT / 'var' / 'reports' / 'compliance' / 'format-migration-audit.json'
DEFAULT_OUTPUT_MD = SCRIPT_ROOT / 'var' / 'reports' / 'compliance' / 'format-migration-audit.md'

_PRIORITY_PREFIXES: Tuple[Tuple[str, int], ...] = (
    ('packages/', 1),
    ('resources/', 2),
    ('rules/', 3),
    ('.config/', 3),
    ('.github/', 3),
    ('tools/', 4),
    ('examples/', 5),
    ('docs/', 6),
)

_TOOL_PREFIXES = ('.config/', '.github/', 'tools/', 'rules/')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate format migration backlog.', add_completion=False)

_OUTPUT_OPTION = typer.Option(DEFAULT_OUTPUT, '--output', help='Output JSON report path.')
_OUTPUT_MD_OPTION = typer.Option(
    DEFAULT_OUTPUT_MD,
    '--output-md',
    help='Output Markdown report path (use "-" to skip).',
)
_CHECK_OPTION = typer.Option(False, '--check', help='Check without writing output.')


@app.command()
def run(
    ctx: typer.Context,
    output: Path = _OUTPUT_OPTION,
    output_md: str = _OUTPUT_MD_OPTION,
    check: bool = _CHECK_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(output=output, output_md=output_md, check=check)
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


def _priority_for(path: str) -> int:
    for prefix, priority in _PRIORITY_PREFIXES:
        if path.startswith(prefix):
            return priority
    return 9


def _classify_candidate(path: str) -> Dict[str, object]:
    action = 'migrate_to_toml'
    recommended = 'toml'
    rationale = 'Human-authored config default.'
    if _is_test_path(path):
        action = 'allowlist_json'
        recommended = 'json'
        rationale = 'Test artifacts should remain JSON.'
    elif _is_schema_path(path):
        action = 'allowlist_json'
        recommended = 'json'
        rationale = 'Schema artifacts should remain JSON.'
    elif _is_lock_path(path):
        action = 'allowlist_json'
        recommended = 'json'
        rationale = 'Lock artifacts should remain JSON.'
    elif path.startswith(_TOOL_PREFIXES):
        action = 'tool_bound_review'
        recommended = 'tool-mandated'
        rationale = 'Tool-bound config: confirm tool format or relocate.'
    return {
        'priority': _priority_for(path),
        'action': action,
        'recommended_format': recommended,
        'rationale': rationale,
    }


def _build_report(root: Path) -> Dict[str, object]:
    allowlist_violations = collect_json_allowlist_violations(root)
    disallowed = collect_json_violations(root)

    candidates: List[Dict[str, object]] = []
    for path in sorted(set(allowlist_violations)):
        entry = {'path': path, 'status': 'allowlist_violation'}
        entry.update(_classify_candidate(path))
        candidates.append(entry)

    for path, reason in sorted(disallowed):
        entry = {'path': path, 'status': 'disallowed_json', 'policy_reason': reason}
        entry.update(_classify_candidate(path))
        candidates.append(entry)

    counts_by_action: Dict[str, int] = {}
    counts_by_status: Dict[str, int] = {}
    for entry in candidates:
        action = entry.get('action', 'unknown')
        status = entry.get('status', 'unknown')
        counts_by_action[action] = counts_by_action.get(action, 0) + 1
        counts_by_status[status] = counts_by_status.get(status, 0) + 1

    candidates_sorted = sorted(candidates, key=lambda item: (item['priority'], item['path']))

    return {
        'generated_at': utc_now(),
        'root': str(root),
        'total_candidates': len(candidates_sorted),
        'counts_by_action': counts_by_action,
        'counts_by_status': counts_by_status,
        'candidates': candidates_sorted,
    }


def _format_markdown(report: Dict[str, object]) -> str:
    lines = [
        '# Format Migration Backlog',
        '',
        f'Generated: {report.get("generated_at", "")}',
        '',
        '| Priority | Path | Status | Action | Recommended | Rationale |',
        '| --- | --- | --- | --- | --- | --- |',
    ]
    for entry in report.get('candidates', []):
        lines.append(
            '| {0} | `{1}` | {2} | {3} | {4} | {5} |'.format(
                entry.get('priority', ''),
                entry.get('path', ''),
                entry.get('status', ''),
                entry.get('action', ''),
                entry.get('recommended_format', ''),
                entry.get('rationale', ''),
            )
        )
    return '\n'.join(lines) + '\n'


def _write_report(
    report: Dict[str, object],
    output: Path,
    output_md: str,
    *,
    check: bool,
    root: Path,
) -> int:
    output = ensure_output_file(output)
    content = json.dumps(report, indent=2, sort_keys=True) + '\n'
    if check:
        if not output.exists():
            emit_line(f'Missing migration report at {format_path(output, root)}.')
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
            emit_line('Format migration audit is out of date.')
            return 1
        emit_line('Format migration audit is up to date.')
        return 0
    write_text(output, content, encoding='utf-8', newline='\n')
    emit_line(f'Format migration audit: {format_path(output, root)}')

    if output_md and output_md != '-':
        md_path = ensure_output_file(Path(output_md))
        md_content = _format_markdown(report)
        write_text(md_path, md_content, encoding='utf-8', newline='\n')
        emit_line(f'Format migration audit (md): {format_path(md_path, root)}')
    return 0


def _run(args, *, root: Path) -> int:
    report = _build_report(root)
    return _write_report(
        report,
        args.output,
        args.output_md,
        check=args.check,
        root=root,
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

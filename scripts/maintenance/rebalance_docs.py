#!/usr/bin/env python
"""Generate DocOS rebalance suggestions for document structure health."""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_ROOT = 'docs/ssot'
DEFAULT_OUTPUT_JSON = 'var/reports/docos/rebalance.json'
DEFAULT_OUTPUT_MD = 'var/reports/docos/rebalance.md'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate DocOS rebalance suggestions.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(None, help='Files or directories to scan.')


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    root: str = typer.Option(DEFAULT_ROOT, '--root', help='Scan root.'),
    min_lines: int = typer.Option(40, '--min-lines', help='Merge candidate threshold.'),
    max_lines: int = typer.Option(500, '--max-lines', help='Split candidate threshold.'),
    max_depth: int = typer.Option(4, '--max-depth', help='Max allowed depth.'),
    output_json: str = typer.Option(DEFAULT_OUTPUT_JSON, '--output-json', help='JSON report path.'),
    output_md: str = typer.Option(DEFAULT_OUTPUT_MD, '--output-md', help='Markdown report path.'),
    fail_on_findings: bool = typer.Option(
        False,
        '--fail-on-findings',
        help='Return non-zero when any finding exists.',
    ),
    paths: List[Path] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run rebalance analysis."""
    args = SimpleNamespace(
        root=root,
        min_lines=min_lines,
        max_lines=max_lines,
        max_depth=max_depth,
        output_json=output_json,
        output_md=output_md,
        fail_on_findings=fail_on_findings,
        paths=paths,
    )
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


def _run(args: SimpleNamespace) -> int:
    """Execute rebalance analysis and write reports."""
    root = repo_root()
    scan_root = _resolve_path(root, args.root)
    docs = resolve_doc_paths(scan_root, paths=args.paths or None, repo_root=root)

    findings = _collect_findings(
        docs,
        root=scan_root,
        min_lines=args.min_lines,
        max_lines=args.max_lines,
        max_depth=args.max_depth,
    )
    payload = {
        'generated_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'scan_root': scan_root.as_posix(),
        'summary': {
            'total_docs': len(docs),
            'findings': len(findings),
            'merge_candidates': sum(1 for item in findings if item['kind'] == 'merge_candidate'),
            'split_candidates': sum(1 for item in findings if item['kind'] == 'split_candidate'),
            'depth_violations': sum(1 for item in findings if item['kind'] == 'depth_violation'),
        },
        'findings': findings,
    }

    _write_json(_resolve_path(root, args.output_json), payload)
    _write_markdown(_resolve_path(root, args.output_md), payload)
    emit_line('Rebalance report written with {0} findings.'.format(len(findings)))

    if findings and args.fail_on_findings:
        return 1
    return 0


def _resolve_path(root: Path, value: str) -> Path:
    """Resolve path relative to repo root."""
    path = Path(value)
    if path.is_absolute():
        return path
    return (root / path).resolve()


def _collect_findings(
    docs: List[Path],
    *,
    root: Path,
    min_lines: int,
    max_lines: int,
    max_depth: int,
) -> List[Dict[str, object]]:
    """Collect structural findings."""
    findings: List[Dict[str, object]] = []
    for path in docs:
        rel = path.relative_to(root).as_posix()
        line_count = len(read_text(path, encoding='utf-8-sig').splitlines())
        depth = len(Path(rel).parts)
        if line_count < min_lines and path.name != 'README.md':
            findings.append(
                {
                    'kind': 'merge_candidate',
                    'path': rel,
                    'lines': line_count,
                    'reason': 'below min_lines threshold',
                }
            )
        if line_count > max_lines:
            findings.append(
                {
                    'kind': 'split_candidate',
                    'path': rel,
                    'lines': line_count,
                    'reason': 'above max_lines threshold',
                }
            )
        if depth > max_depth:
            findings.append(
                {
                    'kind': 'depth_violation',
                    'path': rel,
                    'depth': depth,
                    'reason': 'directory depth exceeds limit',
                }
            )
    return findings


def _write_json(path: Path, payload: dict) -> None:
    """Write JSON report."""
    file_path = ensure_output_file(path)
    write_text(file_path, json.dumps(payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def _write_markdown(path: Path, payload: dict) -> None:
    """Write Markdown summary report."""
    summary = payload['summary']
    lines = [
        '# DocOS Rebalance Report',
        '',
        '- Generated At: {0}'.format(payload['generated_at']),
        '- Scan Root: {0}'.format(payload['scan_root']),
        '- Total Docs: {0}'.format(summary['total_docs']),
        '- Findings: {0}'.format(summary['findings']),
        '- Merge Candidates: {0}'.format(summary['merge_candidates']),
        '- Split Candidates: {0}'.format(summary['split_candidates']),
        '- Depth Violations: {0}'.format(summary['depth_violations']),
        '',
        '## Findings',
        '',
    ]

    if not payload['findings']:
        lines.extend(['No findings.', ''])
    else:
        for item in payload['findings']:
            reason = item.get('reason', '')
            lines.append(
                '- `{0}` {1}: {2}'.format(item.get('kind', 'finding'), item.get('path', ''), reason)
            )
        lines.append('')

    file_path = ensure_output_file(path)
    write_text(file_path, '\n'.join(lines).rstrip() + '\n', encoding='utf-8', newline='\n')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

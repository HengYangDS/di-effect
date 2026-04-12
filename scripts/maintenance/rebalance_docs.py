#!/usr/bin/env python
"""Generate DocOS rebalance suggestions for document structure health."""

# ============================================================================
# Imports
# ============================================================================

import fnmatch
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.text import read_text_lines
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.control_plane import resolve_repo_path
from di_effect_tooling.docs.control_plane import utc_now_timestamp
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_ROOT = 'docs'
DEFAULT_OUTPUT_JSON = 'var/reports/docos/rebalance.json'
DEFAULT_OUTPUT_MD = 'var/reports/docos/rebalance.md'
NUMERIC_STEM_RE = re.compile(r'^\d{2}[_-]')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate DocOS rebalance suggestions.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(None, help='Files or directories to scan.')
EXCLUDE_GLOB_OPTION = typer.Option(
    None,
    '--exclude-glob',
    help='Glob patterns to exclude from analysis.',
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    root: str = typer.Option(DEFAULT_ROOT, '--root', help='Scan root.'),
    min_lines: int = typer.Option(40, '--min-lines', help='Merge candidate threshold.'),
    min_chars: int = typer.Option(1200, '--min-chars', help='Merge candidate char threshold.'),
    max_merge_headings: int = typer.Option(
        2,
        '--max-merge-headings',
        help='Merge candidate max heading count.',
    ),
    max_lines: int = typer.Option(500, '--max-lines', help='Split candidate threshold.'),
    max_depth: int = typer.Option(6, '--max-depth', help='Max allowed depth.'),
    output_json: str = typer.Option(DEFAULT_OUTPUT_JSON, '--output-json', help='JSON report path.'),
    output_md: str = typer.Option(DEFAULT_OUTPUT_MD, '--output-md', help='Markdown report path.'),
    exclude_glob: Optional[List[str]] = EXCLUDE_GLOB_OPTION,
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
    args = prepare_cli_args(
        ctx,
        root=root,
        min_lines=min_lines,
        min_chars=min_chars,
        max_merge_headings=max_merge_headings,
        max_lines=max_lines,
        max_depth=max_depth,
        output_json=output_json,
        output_md=output_md,
        exclude_glob=exclude_glob or [],
        fail_on_findings=fail_on_findings,
        paths=paths,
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
    scan_root = resolve_repo_path(root, args.root)
    docs = resolve_doc_paths(scan_root, paths=args.paths or None, repo_root=root)

    findings = _collect_findings(
        docs,
        root=scan_root,
        min_lines=args.min_lines,
        min_chars=args.min_chars,
        max_merge_headings=args.max_merge_headings,
        max_lines=args.max_lines,
        max_depth=args.max_depth,
        exclude_glob=args.exclude_glob,
    )
    payload = {
        'generated_at': utc_now_timestamp(),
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

    _write_json(resolve_repo_path(root, args.output_json), payload)
    _write_markdown(resolve_repo_path(root, args.output_md), payload)
    emit_line('Rebalance report written with {0} findings.'.format(len(findings)))

    if findings and args.fail_on_findings:
        return 1
    return 0


def _collect_findings(
    docs: List[Path],
    *,
    root: Path,
    min_lines: int,
    min_chars: int,
    max_merge_headings: int,
    max_lines: int,
    max_depth: int,
    exclude_glob: List[str],
) -> List[Dict[str, object]]:
    """Collect structural findings."""
    findings: List[Dict[str, object]] = []
    profiles = _build_directory_profiles(docs, root=root)
    for path in docs:
        rel = path.relative_to(root).as_posix()
        if _is_excluded(rel, exclude_glob):
            continue
        directory = path.parent.relative_to(root).as_posix()
        content, lines = read_text_lines(path, encoding='utf-8')
        line_count = len(lines)
        char_count = len(content)
        heading_count = sum(1 for line in lines if line.lstrip().startswith('#'))
        depth = len(Path(rel).parts)
        if (
            line_count < min_lines
            and char_count < min_chars
            and heading_count <= max_merge_headings
            and path.name != 'README.md'
            and not _is_sharded_directory(directory, profiles)
            and not _has_parent_aggregate(path, root)
        ):
            findings.append(
                {
                    'kind': 'merge_candidate',
                    'path': rel,
                    'lines': line_count,
                    'chars': char_count,
                    'headings': heading_count,
                    'reason': 'below min_lines threshold',
                }
            )
        if line_count > max_lines:
            findings.append(
                {
                    'kind': 'split_candidate',
                    'path': rel,
                    'lines': line_count,
                    'chars': char_count,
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


def _is_excluded(rel_path: str, patterns: List[str]) -> bool:
    """Return whether relative path matches any exclusion pattern."""
    return any(fnmatch.fnmatch(rel_path, pattern) for pattern in patterns)


def _build_directory_profiles(docs: List[Path], *, root: Path) -> Dict[str, Dict[str, int]]:
    """Build per-directory shape profile for shard-aware heuristics."""
    profiles: Dict[str, Dict[str, int]] = {}
    for path in docs:
        directory = path.parent.relative_to(root).as_posix()
        profile = profiles.setdefault(directory, {'total': 0, 'numeric': 0, 'has_index': 0})
        profile['total'] += 1
        name = path.name
        if name == 'README.md' or name.endswith('_index.md'):
            profile['has_index'] = 1
        if NUMERIC_STEM_RE.match(path.stem):
            profile['numeric'] += 1
    return profiles


def _is_sharded_directory(directory: str, profiles: Dict[str, Dict[str, int]]) -> bool:
    """Return whether directory looks intentionally sharded into numbered chunks."""
    profile = profiles.get(directory)
    if not profile:
        return False
    numeric = int(profile.get('numeric', 0))
    has_index = bool(profile.get('has_index', 0))
    return numeric >= 8 or (numeric >= 5 and has_index)


def _has_parent_aggregate(path: Path, root: Path) -> bool:
    """Return whether path belongs to an extracted section with a parent aggregate doc."""
    rel = path.relative_to(root)
    if len(rel.parts) < 2:
        return False
    directory = rel.parent
    aggregate = directory.parent / '{0}.md'.format(directory.name)
    return (root / aggregate).exists()


def _write_json(path: Path, payload: dict) -> None:
    """Write JSON report."""
    file_path = ensure_output_file(path)
    write_json_document(
        file_path,
        payload,
        indent=2,
        sort_keys=True,
        encoding='utf-8',
    )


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

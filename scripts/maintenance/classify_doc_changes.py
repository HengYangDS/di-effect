#!/usr/bin/env python
"""Classify Markdown changes as format-only or content updates."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.files import dump_json_document
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_ROOTS
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import reject_utf8_bom
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_BASE = 'HEAD'
DEFAULT_OUTPUT = SCRIPT_ROOT / 'var' / 'reports' / 'docs' / 'doc-change-classifier.json'
DEFAULT_OUTPUT_MD = SCRIPT_ROOT / 'var' / 'reports' / 'docs' / 'doc-change-classifier.md'
WHITESPACE_RE = re.compile(r'\s+')
MARKDOWN_GLOB = '*.md'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Classify Markdown changes against a git base.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to classify (defaults to git diff).',
)

_BASE_OPTION = typer.Option(DEFAULT_BASE, '--base', help='Git base ref to compare against.')
_OUTPUT_OPTION = typer.Option(DEFAULT_OUTPUT, '--output', help='Write JSON report to path.')
_OUTPUT_MD_OPTION = typer.Option(None, '--output-md', help='Write Markdown summary report to path.')
_CHECK_OPTION = typer.Option(False, '--check', help='Check report freshness without writing.')


@app.command()
def run(
    ctx: typer.Context,
    base: str = _BASE_OPTION,
    output: Path = _OUTPUT_OPTION,
    output_md: Optional[Path] = _OUTPUT_MD_OPTION,
    check: bool = _CHECK_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Run the doc change classifier."""
    args = prepare_cli_args(
        ctx,
        base=base,
        output=output,
        output_md=output_md,
        check=check,
        paths=paths,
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


def _normalize_text(text: str) -> str:
    """Normalize text for format-only comparison."""
    cleaned = reject_utf8_bom(text, source='doc change classifier text')
    return WHITESPACE_RE.sub(' ', cleaned).strip()


def _is_skipped_path(path: Path) -> bool:
    """Return True when a path should be skipped."""
    parts = set(path.parts)
    if parts & set(DEFAULT_SKIP_ROOTS):
        return True
    return bool(parts & set(DEFAULT_SKIP_PARTS))


def _expand_paths(root: Path, paths: List[Path]) -> List[Path]:
    """Expand input paths into markdown files."""
    candidates = iter_paths_by_glob(
        root,
        [MARKDOWN_GLOB],
        paths=paths,
        skip_roots=DEFAULT_SKIP_ROOTS,
        skip_parts=DEFAULT_SKIP_PARTS,
    )
    return [path for path in candidates if not _is_skipped_path(path)]


def _git_output(root: Path, command: List[str]) -> List[str]:
    """Run a git command and return trimmed output lines."""
    result = run_command(
        command,
        cwd=root,
        capture_output=True,
        text=True,
        encoding='utf-8',
    )
    if result.returncode != 0:
        emit_line('Git command failed: {0}'.format(' '.join(command)), file=sys.stderr)
        emit_line(result.stderr or '', file=sys.stderr)
        raise SystemExit(1)
    return [line.strip() for line in (result.stdout or '').splitlines() if line.strip()]


def _git_diff_paths(root: Path, base: str) -> List[Path]:
    """Return paths changed since the git base."""
    lines = _git_output(root, ['git', 'diff', '--name-only', base])
    return [root / Path(line) for line in lines]


def _git_untracked_paths(root: Path) -> List[Path]:
    """Return untracked file paths."""
    lines = _git_output(root, ['git', 'ls-files', '--others', '--exclude-standard'])
    return [root / Path(line) for line in lines]


def _collect_candidate_paths(root: Path, base: str, paths: List[Path]) -> List[Path]:
    """Collect candidate markdown paths to classify."""
    if paths:
        return _expand_paths(root, paths)
    candidates = _git_diff_paths(root, base) + _git_untracked_paths(root)
    unique: Dict[str, Path] = {}
    for path in candidates:
        if path.suffix.lower() != '.md':
            continue
        if _is_skipped_path(path):
            continue
        unique[str(path)] = path
    return sorted(unique.values())


def _git_show_text(root: Path, base: str, rel_path: Path) -> Optional[str]:
    """Return file contents at base for a path, if present."""
    command = ['git', 'show', '{0}:{1}'.format(base, rel_path.as_posix())]
    result = run_command(
        command,
        cwd=root,
        capture_output=True,
        text=True,
        encoding='utf-8',
    )
    if result.returncode != 0:
        return None
    return result.stdout or ''


def _read_current_text(path: Path) -> str:
    """Read the current file contents."""
    return read_text(path, encoding='utf-8')


def _classify_file(root: Path, base: str, path: Path) -> Dict[str, object]:
    """Classify a markdown file change."""
    rel_path = path.relative_to(root)
    entry: Dict[str, object] = {
        'path': rel_path.as_posix(),
        'status': 'content',
    }
    if not path.exists():
        entry['status'] = 'deleted'
        return entry
    base_text = _git_show_text(root, base, rel_path)
    if base_text is None:
        entry['status'] = 'new'
        return entry
    current_text = _read_current_text(path)
    entry['old_lines'] = base_text.count('\n') + 1 if base_text else 0
    entry['new_lines'] = current_text.count('\n') + 1 if current_text else 0
    if _normalize_text(base_text) == _normalize_text(current_text):
        entry['status'] = 'format-only'
    return entry


def _summarize(entries: List[Dict[str, object]]) -> Dict[str, int]:
    """Summarize classification results."""
    summary = {'total': len(entries), 'format-only': 0, 'content': 0, 'new': 0, 'deleted': 0}
    for entry in entries:
        status = entry.get('status', 'content')
        if status in summary:
            summary[status] += 1
        else:
            summary['content'] += 1
    return summary


def _render_markdown(base: str, summary: Dict[str, int], entries: List[Dict[str, object]]) -> str:
    """Render a markdown summary report."""
    lines = [
        '# Doc Change Classification',
        '',
        '- Base: {0}'.format(base),
        '- Total: {0}'.format(summary['total']),
        '- Format-only: {0}'.format(summary['format-only']),
        '- Content: {0}'.format(summary['content']),
        '- New: {0}'.format(summary['new']),
        '- Deleted: {0}'.format(summary['deleted']),
        '',
    ]
    sections = ['format-only', 'content', 'new', 'deleted']
    for section in sections:
        items = [entry['path'] for entry in entries if entry.get('status') == section]
        if not items:
            continue
        title = section.replace('-', ' ').title()
        lines.append('## {0}'.format(title))
        lines.append('')
        lines.extend(['- {0}'.format(item) for item in items])
        lines.append('')
    return '\n'.join(lines).rstrip() + '\n'


def _write_report(path: Path, content: str, *, check: bool) -> bool:
    """Write or check a report file, returning dirty status."""
    output_path = ensure_output_file(path)
    if check:
        if output_path.exists() and read_text(output_path, encoding='utf-8') == content:
            return False
        emit_line('Report out of date: {0}'.format(format_path(output_path, SCRIPT_ROOT)))
        return True
    write_text(output_path, content, encoding='utf-8', newline='\n')
    emit_line('Wrote report: {0}'.format(format_path(output_path, SCRIPT_ROOT)))
    return False


def _run(args: SimpleNamespace, *, root: Path) -> int:
    """Execute the classification workflow."""
    candidates = _collect_candidate_paths(root, args.base, args.paths)
    if not candidates:
        emit_line('No Markdown files to classify.')
    entries = [_classify_file(root, args.base, path) for path in candidates]
    summary = _summarize(entries)
    payload = {
        'base': args.base,
        'generated_at': utc_now(),
        'summary': summary,
        'files': entries,
    }
    json_text = dump_json_document(payload, indent=2, sort_keys=True) + '\n'
    dirty = _write_report(Path(args.output), json_text, check=args.check)
    if args.output_md is not None:
        md_text = _render_markdown(args.base, summary, entries)
        dirty = _write_report(Path(args.output_md), md_text, check=args.check) or dirty
    if args.check and dirty:
        return 1
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

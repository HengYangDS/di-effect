#!/usr/bin/env python
"""Scan Markdown files for Mermaid labels longer than a threshold.

Usage:
  python -m scripts.checks.check_mermaid_label_len --root docs --max-len 18
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import print_function

import re
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


FENCE_START = re.compile(r'^```mermaid\s*$')
FENCE_END = re.compile(r'^```\s*$')

LABEL_PATTERNS = [
    re.compile(r'\["([^"]+)"\]'),
    re.compile(r'\[([^\]\"]+)\]'),
    re.compile(r'\("([^"]+)"\)'),
    re.compile(r'\(([^)]+)\)'),
    re.compile(r'\{"([^"]+)"\}'),
    re.compile(r'\{([^}]+)\}'),
]
BR_TAG_RE = re.compile(r'<br\s*/?>', re.IGNORECASE)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Mermaid label length lint', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)


@app.command()
def run(
    ctx: typer.Context,
    root: str = typer.Option('.', '--root', help='Root directory to scan.'),
    max_len: int = typer.Option(18, '--max-len', help='Max label length.'),
    paths: List[Path] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(root=root, max_len=max_len, paths=paths)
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


def _toggle_mermaid_state(stripped: str, in_mermaid: bool) -> Tuple[bool, bool]:
    """Build toggle mermaid state."""
    if FENCE_START.match(stripped):
        return True, True
    if in_mermaid and FENCE_END.match(stripped):
        return False, True
    return in_mermaid, False


def _iter_labels(line: str) -> Iterable[str]:
    """Return iter labels."""
    for pat in LABEL_PATTERNS:
        for match in pat.finditer(line):
            yield match.group(1).strip()


def _max_visible_segment_len(label: str) -> int:
    """Return max segment length after splitting by explicit Mermaid break tags."""
    segments = [segment.strip() for segment in BR_TAG_RE.split(label)]
    if not segments:
        return 0
    return max((len(segment) for segment in segments if segment), default=0)


def _scan_file(path: Path, max_len: int):
    """Scan file."""
    hits = []
    in_mermaid = False
    try:
        lines = read_text(path, encoding='utf-8-sig', errors='ignore').splitlines()
    except OSError:
        return hits
    for idx, line in enumerate(lines, 1):
        stripped = line.strip()
        in_mermaid, handled = _toggle_mermaid_state(stripped, in_mermaid)
        if handled:
            continue
        if not in_mermaid:
            continue
        if stripped.startswith(('%%', 'classDef')):
            continue
        for label in _iter_labels(line):
            if not label or label.startswith('http'):
                continue
            if _max_visible_segment_len(label) > max_len:
                hits.append((idx, label))
    return hits


def _render_repo_relative_path(repo: Path, path: Path) -> str:
    """Render one path relative to the repo root when possible."""
    try:
        return path.relative_to(repo).as_posix()
    except ValueError:
        return path.as_posix()


def _render_file_count(count: int) -> str:
    """Render one human-facing markdown file count."""
    if count == 1:
        return '1 markdown file'
    return '{0} markdown files'.format(count)


def _run(args) -> int:
    """Run."""
    repo = repo_root()
    root = Path(args.root)
    if not root.is_absolute():
        root = (repo / root).resolve()
    total = 0
    raw_paths = [Path(item) for item in (args.paths or [])]
    candidates = resolve_doc_paths(root, paths=raw_paths, repo_root=repo)
    if not candidates:
        emit_check_skip('Mermaid label length', reason='no markdown files to check')
        return 0
    issues = []
    for md in candidates:
        try:
            md.relative_to(root)
        except ValueError:
            continue
        hits = _scan_file(md, args.max_len)
        if not hits:
            continue
        rel = _render_repo_relative_path(repo, md)
        for line_no, label in hits:
            visible_len = _max_visible_segment_len(label)
            total += 1
            issues.append(
                '{0}:{1} visible segment {2} > {3}: {4}'.format(
                    rel,
                    line_no,
                    visible_len,
                    args.max_len,
                    label,
                )
            )

    if total:
        emit_check_failure_report(
            'Mermaid label length',
            rows=[
                ('Files checked', len(candidates)),
                ('Max label length', args.max_len),
            ],
            issues=issues,
            hint='shorten long Mermaid labels or add <br/> breaks so each visible segment fits the limit',
            issue_title='Labels',
        )
        return 1
    emit_check_success(
        'Mermaid label length',
        detail='checked {0}'.format(_render_file_count(len(candidates))),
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

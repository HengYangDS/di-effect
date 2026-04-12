#!/usr/bin/env python
"""Fail if superseded ADRs are referenced without annotation."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


EXCLUDE_DIRS = {'adr', 'archives'}
SUPERSEDED_LINE_RE = re.compile(r'\|\s*(ADR-\d+)\s*\|.*\|\s*Superseded\s*\|', re.IGNORECASE)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check superseded ADR references.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)


@app.command()
def run(
    ctx: typer.Context,
    root: str = typer.Option('docs', '--root', help='Root directory to scan.'),
    index: str = typer.Option('docs/adr/adr-index.md', '--index', help='ADR index path.'),
    paths: List[Path] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        root=root,
        index=index,
        paths=paths,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _load_superseded_ids(index_path: Path) -> list:
    """Load superseded ids."""
    if not index_path.exists():
        raise FileNotFoundError(f'missing ADR index at {index_path}')
    ids = []
    for line in read_lines(index_path, encoding='utf-8'):
        match = SUPERSEDED_LINE_RE.match(line.strip())
        if match:
            ids.append(match.group(1))
    return ids


def _is_excluded(path: Path) -> bool:
    """Return whether excluded."""
    return any(part in EXCLUDE_DIRS for part in path.parts)


def _scan_file(path: Path, superseded_ids: list) -> list:
    """Return scan file."""
    try:
        lines = read_lines(path, encoding='utf-8')
    except OSError:
        return []
    issues = []
    for idx, line in enumerate(lines, start=1):
        lower_line = line.lower()
        for adr_id in superseded_ids:
            if adr_id in line and 'superseded' not in lower_line:
                issues.append(f'{path}:{idx}: {line.strip()}')
    return issues


def _collect_issues(scan_root: Path, superseded_ids: list, paths: Optional[List[Path]]) -> list:
    """Return collect issues."""
    issues = []
    candidates = resolve_doc_paths(scan_root, paths=paths, repo_root=repo_root())
    for path in candidates:
        try:
            path.relative_to(scan_root)
        except ValueError:
            continue
        if _is_excluded(path):
            continue
        issues.extend(_scan_file(path, superseded_ids))
    return issues


def _run(args) -> int:
    """Run."""
    root = repo_root()
    scan_root = resolve_repo_path(root, args.root)
    index_path = resolve_repo_path(root, args.index)

    try:
        superseded_ids = _load_superseded_ids(index_path)
    except FileNotFoundError as exc:
        emit_check_error('Superseded ADR references', reason=str(exc))
        return 2

    if not superseded_ids:
        emit_check_skip(
            'Superseded ADR references',
            reason='no superseded ADRs found in index',
        )
        return 0

    issues = _collect_issues(scan_root, superseded_ids, args.paths)

    if issues:
        emit_check_failure_report(
            'Superseded ADR references',
            issues=issues,
            hint='annotate superseded ADR references explicitly in prose',
        )
        return 1

    emit_check_success('Superseded ADR references')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

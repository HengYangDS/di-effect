#!/usr/bin/env python
"""Flag unlinked rules/guidelines*.md references outside docs/.

This check ensures references to rules/guidelines*.md are actual markdown links, so readers can
navigate directly without scanning large files.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

SCAN_SUFFIXES = ('.md',)

SKIP_PREFIXES = (
    'docs/',
    'var/',
    '.git/',
    '.idea/',
    'tools/',
    'venvs/',
    '.venv/',
    'venv/',
    'build/',
    'dist/',
    '.build/',
)

TARGET_RE = re.compile(r'rules/guidelines(?:/[^\s)\]]+)?\.md')
INLINE_LINK_RE = re.compile(r'\[[^\]]+\]\([^\)]+\)')
REF_LINK_RE = re.compile(r'\[[^\]]+\]\[[^\]]+\]')
REF_DEF_RE = re.compile(r'^\[[^\]]+\]:\s*\S+')
FENCE_RE = re.compile(r'^\s*(```|~~~)')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check unlinked rules/guidelines*.md references.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan (defaults to repo root).',
)

ROOT_OPTION = typer.Option(
    '.',
    '--root',
    help='Repo root to scan (defaults to current repo root).',
)

INCLUDE_VAR_OPTION = typer.Option(
    False,
    '--include-var',
    help='Include var/ in scan (default: false).',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    root: str = ROOT_OPTION,
    include_var: bool = INCLUDE_VAR_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(
        paths=paths,
        root=root,
        include_var=include_var,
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


def _iter_scan_paths(root: Path, include_var: bool) -> Iterable[Path]:
    """Iterate scan paths."""
    skip_prefixes = tuple(prefix for prefix in SKIP_PREFIXES if include_var or prefix != 'var/')
    for path in iter_repo_paths_by_suffix(root, suffixes=SCAN_SUFFIXES):
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if any(rel.startswith(prefix) for prefix in skip_prefixes):
            continue
        yield path


def _iter_explicit_paths(
    paths: List[Path],
    root: Path,
    include_var: bool,
) -> Iterable[Path]:
    """Iterate explicit paths."""
    skip_prefixes = tuple(prefix for prefix in SKIP_PREFIXES if include_var or prefix != 'var/')
    for item in paths:
        path = item if item.is_absolute() else (root / item)
        candidates = path.rglob('*.md') if path.is_dir() else [path]
        for candidate in candidates:
            if candidate.suffix.lower() != '.md':
                continue
            try:
                rel = candidate.relative_to(root).as_posix()
            except ValueError:
                continue
            if any(rel.startswith(prefix) for prefix in skip_prefixes):
                continue
            yield candidate


def _collect_issues(path: Path, root: Path) -> List[str]:
    """Collect issues."""
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return []
    try:
        lines = read_text(path, encoding='utf-8-sig', errors='replace').splitlines()
    except OSError:
        return []

    issues: List[str] = []
    in_fence = False
    for idx, line in enumerate(lines, 1):
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if REF_DEF_RE.match(line):
            continue
        filtered = INLINE_LINK_RE.sub('', line)
        filtered = REF_LINK_RE.sub('', filtered)
        for match in TARGET_RE.finditer(filtered):
            issues.append(f'{rel}:{idx} contains unlinked guidelines reference: {match.group(0)}')
    return issues


def _run(args: SimpleNamespace) -> int:
    """Run."""
    repo = repo_root()
    root = Path(args.root)
    if not root.is_absolute():
        root = (repo / root).resolve()
    if not root.exists():
        emit_check_error('Guidelines link check', reason='root not found: {0}'.format(root))
        return 2

    if args.paths:
        candidates = list(_iter_explicit_paths(args.paths, root, args.include_var))
    else:
        candidates = list(_iter_scan_paths(root, args.include_var))

    if not candidates:
        emit_check_skip('Guidelines link check', reason='no markdown files found to scan')
        return 0

    offenders: List[str] = []
    for path in candidates:
        offenders.extend(_collect_issues(path, root))

    if offenders:
        emit_check_failure_report(
            'Guidelines link check',
            issues=offenders,
            hint='replace with markdown links such as [rules/guidelines.md](../rules/guidelines.md)',
        )
        return 1

    emit_check_success('Guidelines link check')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

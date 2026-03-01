#!/usr/bin/env python
"""Scan documentation for placeholder tokens outside template roots."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.text import read_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._doc_utils import is_translation_backup
from scripts._shared._doc_utils import resolve_doc_paths
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_ROOT = 'docs/ssot'
DEFAULT_ALLOW_ROOTS = (Path('docs/ssot/adr/templates'),)
DEFAULT_EXTENSIONS = ('.md',)
PLACEHOLDER_TOKENS = ('TODO', 'TBD', 'XXX', 'FIXME')
CODE_FENCE_RE = re.compile(r'^\s*(```|~~~)')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Scan docs for placeholder tokens.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan (defaults to docs/ssot).',
)
ALLOW_PATHS_OPTION = typer.Option(
    None,
    '--allow-path',
    help='Paths allowed to contain placeholders (repeatable, repo-relative).',
)


@app.command()
def run(
    ctx: typer.Context,
    root: str = typer.Option(DEFAULT_ROOT, '--root', help='Root directory to scan.'),
    paths: List[Path] = PATHS_ARGUMENT,
    allow_paths: Optional[List[Path]] = ALLOW_PATHS_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Scan documentation for placeholder tokens.

    Args:
        ctx: Typer context.
        root: Root directory to scan.
        paths: Explicit files or directories to scan.
        allow_paths: Repo-relative paths allowed to contain placeholders.
        config_path: Optional configuration file path.
        config_section: Optional configuration section name.
        log_json: When True, emit log output as JSON.

    Returns:
        Process exit code, where 0 is success.
    """
    args = SimpleNamespace(root=root, paths=paths, allow_paths=allow_paths or [])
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


def _resolve_root(raw: str, repo: Path) -> Path:
    """Resolve the scan root relative to the repository.

    Args:
        raw: Raw root path.
        repo: Repository root.

    Returns:
        Absolute scan root path.
    """
    root = Path(raw)
    if not root.is_absolute():
        root = (repo / root).resolve()
    return root


def _resolve_allow_roots(repo: Path, values: Sequence[Path]) -> List[Path]:
    """Resolve allowed placeholder roots from defaults and CLI input.

    Args:
        repo: Repository root.
        values: Additional allowed paths.

    Returns:
        List of absolute allowed roots.
    """
    roots: List[Path] = []
    for entry in DEFAULT_ALLOW_ROOTS:
        roots.append((repo / entry).resolve())
    for value in values:
        candidate = value
        if not candidate.is_absolute():
            candidate = (repo / candidate).resolve()
        roots.append(candidate)
    return _dedupe_paths(roots)


def _dedupe_paths(paths: Iterable[Path]) -> List[Path]:
    """Deduplicate a sequence of paths while preserving order."""
    seen = set()
    normalized: List[Path] = []
    for path in paths:
        if path in seen:
            continue
        seen.add(path)
        normalized.append(path)
    return normalized


def _iter_candidates(root: Path, repo: Path, paths: Sequence[Path]) -> List[Path]:
    """Resolve candidate markdown files to scan.

    Args:
        root: Scan root directory.
        repo: Repository root.
        paths: Explicit paths to scan.

    Returns:
        List of markdown files to inspect.
    """
    if paths:
        return resolve_doc_paths(
            root,
            paths=paths,
            repo_root=repo,
            extensions=DEFAULT_EXTENSIONS,
            skip_parts=DEFAULT_SKIP_PARTS,
        )
    return resolve_doc_paths(
        root,
        repo_root=repo,
        extensions=DEFAULT_EXTENSIONS,
        skip_parts=DEFAULT_SKIP_PARTS,
    )


def _is_allowed(path: Path, allow_roots: Sequence[Path]) -> bool:
    """Return True when the path is within an allowed root."""
    for root in allow_roots:
        try:
            path.relative_to(root)
        except ValueError:
            continue
        return True
    return False


def _iter_hits(path: Path, pattern: re.Pattern) -> List[Tuple[int, str, str]]:
    """Collect placeholder hits in a file outside code fences.

    Args:
        path: File to scan.
        pattern: Compiled regex for placeholder tokens.

    Returns:
        List of (line number, token, snippet) tuples.
    """
    hits: List[Tuple[int, str, str]] = []
    text = read_text(path, encoding='utf-8')
    in_fence = False
    for idx, line in enumerate(text.splitlines(), start=1):
        if CODE_FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for match in pattern.finditer(line):
            hits.append((idx, match.group(0), line.strip()))
    return hits


def _run(args: SimpleNamespace) -> int:
    """Execute the placeholder scan.

    Args:
        args: Parsed CLI arguments.

    Returns:
        Process exit code, where 0 is success.
    """
    repo = repo_root()
    root = _resolve_root(args.root, repo)
    if not root.exists():
        emit_line(f'Root not found: {root}', file=sys.stderr)
        return 2
    allow_roots = _resolve_allow_roots(repo, args.allow_paths)
    token_pattern = re.compile(r'\b({0})\b'.format('|'.join(PLACEHOLDER_TOKENS)))
    candidates = _iter_candidates(root, repo, args.paths)

    findings: List[str] = []
    for path in candidates:
        if is_translation_backup(path):
            continue
        if _is_allowed(path, allow_roots):
            continue
        for line_no, token, snippet in _iter_hits(path, token_pattern):
            rel = path.relative_to(repo).as_posix()
            findings.append(f'{rel}:{line_no}: {token} {snippet}')

    if findings:
        emit_line('Placeholder scan found disallowed tokens:')
        for entry in findings:
            emit_line(f'- {entry}')
        return 1

    emit_line('Placeholder scan passed.')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

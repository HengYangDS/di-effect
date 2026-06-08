"""Documentation guidelines-links governance runtime.

Responsibility: scan tracked markdown content for unlinked ``rules/guidelines.md`` references.
Usage: imported by ``di_effect_tooling.docs.checks.commands.governance`` and focused package tests.
Boundary: markdown scanning plus report emission only; CLI parsing stays in the family command surface.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Iterable
from collections.abc import Sequence
from pathlib import Path

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check
from di_effect_tooling.repo.runtime.markdown.fences import update_fence_state
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import path_sequence

# ============================================================================
# Types and Constants
# ============================================================================

_SCAN_SUFFIXES = ('.md',)
_SKIP_PREFIXES = (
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
_GUIDELINES_TARGET_RE = re.compile(r'rules/guidelines(?:/[^\s)\]]+)?\.md')
_GUIDELINES_INLINE_LINK_RE = re.compile(r'\[[^\]]+\]\([^\)]+\)')
_GUIDELINES_REF_LINK_RE = re.compile(r'\[[^\]]+\]\[[^\]]+\]')
_GUIDELINES_REF_DEF_RE = re.compile(r'^\[[^\]]+\]:\s*\S+')

# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute the guidelines-link validation workflow."""
    root = Path(args.root)
    repo = repo_root()
    if not root.is_absolute():
        root = (repo / root).resolve()
    if not root.exists():
        emit_check_error('Guidelines link check', reason=f'root not found: {root}')
        return 2

    paths = path_sequence(args.paths)
    if paths:
        candidates = list(_iter_explicit_paths(paths, root, args.include_var))
    else:
        candidates = list(_iter_scan_paths(root, args.include_var))

    if not candidates:
        emit_check_skip('Guidelines link check', reason='no markdown files found to scan')
        return 0

    offenders: list[str] = []
    for path in candidates:
        offenders.extend(_collect_guidelines_link_issues(path, root))

    return emit_issue_check(
        'Guidelines link check',
        tuple(candidates),
        collect_issues=lambda _paths: offenders,
        hint='replace with markdown links such as [rules/guidelines.md](../rules/guidelines.md)',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_scan_paths(root: Path, include_var: bool) -> Iterable[Path]:
    skip_prefixes = tuple(prefix for prefix in _SKIP_PREFIXES if include_var or prefix != 'var/')
    for path in iter_repo_paths_by_suffix(root, suffixes=_SCAN_SUFFIXES):
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if any(rel.startswith(prefix) for prefix in skip_prefixes):
            continue
        yield path


def _iter_explicit_paths(
    paths: Sequence[Path],
    root: Path,
    include_var: bool,
) -> Iterable[Path]:
    skip_prefixes = tuple(prefix for prefix in _SKIP_PREFIXES if include_var or prefix != 'var/')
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


def _collect_guidelines_link_issues(path: Path, root: Path) -> list[str]:
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return []
    try:
        lines = read_lines(path, encoding='utf-8')
    except OSError:
        return []

    issues: list[str] = []
    fence = None
    fence_len = 0
    for idx, line in enumerate(lines, 1):
        fence, fence_len, is_fence = update_fence_state(line, fence, fence_len)
        if is_fence:
            continue
        if fence is not None:
            continue
        if _GUIDELINES_REF_DEF_RE.match(line):
            continue
        filtered = _GUIDELINES_INLINE_LINK_RE.sub('', line)
        filtered = _GUIDELINES_REF_LINK_RE.sub('', filtered)
        issues.extend(
            f'{rel}:{idx} contains unlinked guidelines reference: {match.group(0)}'
            for match in _GUIDELINES_TARGET_RE.finditer(filtered)
        )
    return issues

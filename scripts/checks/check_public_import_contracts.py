#!/usr/bin/env python
"""Fail when public docs/examples drift from canonical import paths."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.public_import_contracts_policy import (
    PUBLIC_IMPORT_CONTRACTS_ALLOW_CONTEXT_TOKENS,
)
from di_effect_tooling.repo.public_import_contracts_policy import (
    PUBLIC_IMPORT_CONTRACTS_CODE_FENCE_LANGUAGES,
)
from di_effect_tooling.repo.public_import_contracts_policy import PUBLIC_IMPORT_CONTRACTS_CONTRACTS
from di_effect_tooling.repo.public_import_contracts_policy import PUBLIC_IMPORT_CONTRACTS_TARGETS
from di_effect_tooling.repo.public_import_contracts_policy import PublicImportContract
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

TARGET_PATTERNS = tuple(PUBLIC_IMPORT_CONTRACTS_TARGETS)
SUPPORTED_FENCE_LANGUAGES = frozenset(
    str(lang).strip().lower() for lang in PUBLIC_IMPORT_CONTRACTS_CODE_FENCE_LANGUAGES
)
ALLOW_CONTEXT_TOKENS = tuple(
    str(token).strip().lower() for token in PUBLIC_IMPORT_CONTRACTS_ALLOW_CONTEXT_TOKENS
)
CONTRACTS_BY_SYMBOL: Dict[str, PublicImportContract] = {
    contract.symbol: contract for contract in PUBLIC_IMPORT_CONTRACTS_CONTRACTS
}
IMPORT_RE = re.compile(r'^\s*(?:>>> ?)?from\s+([A-Za-z_][A-Za-z0-9_.]*)\s+import\s+(.+)$')

# ============================================================================
# Helpers
# ============================================================================


def _iter_targets(root: Path, paths: Optional[Sequence[str]] = None) -> Iterable[Path]:
    """Yield unique target files in deterministic order."""
    candidates: List[Path] = []
    seen = set()
    if paths:
        raw_paths = [Path(item) for item in paths if str(item).strip()]
    else:
        raw_paths = []
        for pattern in TARGET_PATTERNS:
            raw_paths.extend(root.glob(pattern))
    for raw_path in raw_paths:
        path = raw_path if raw_path.is_absolute() else root / raw_path
        if path.is_dir():
            for nested in sorted(path.rglob('*')):
                if not nested.is_file():
                    continue
                if nested.suffix not in {'.md', '.py'}:
                    continue
                rel = nested.relative_to(root).as_posix()
                if rel in seen:
                    continue
                seen.add(rel)
                candidates.append(nested)
            continue
        if not path.is_file():
            continue
        if path.suffix not in {'.md', '.py'}:
            continue
        rel = path.relative_to(root).as_posix()
        if rel in seen:
            continue
        seen.add(rel)
        candidates.append(path)
    return sorted(candidates)


def _allows_context(current_line: str, previous_line: str) -> bool:
    """Return whether surrounding text marks one import as intentionally invalid."""
    haystack = '\n'.join(part for part in (previous_line, current_line) if part)
    return any(token in haystack for token in ALLOW_CONTEXT_TOKENS)


def _split_imported_symbols(raw: str) -> Tuple[str, ...]:
    """Return normalized imported symbol names from one import tail."""
    commentless = raw.split('#', 1)[0].replace('(', ' ').replace(')', ' ').strip()
    if not commentless:
        return ()
    symbols = []
    for chunk in commentless.split(','):
        token = chunk.strip()
        if not token:
            continue
        base = token.split(' as ', 1)[0].strip()
        if base:
            symbols.append(base)
    return tuple(symbols)


def _scan_numbered_lines(
    rel_path: str,
    numbered_lines: Sequence[Tuple[int, str]],
) -> List[str]:
    """Return import contract issues from one numbered line sequence."""
    issues: List[str] = []
    previous_line = ''
    for line_no, raw_line in numbered_lines:
        line = str(raw_line or '')
        lower = line.lower()
        match = IMPORT_RE.match(line)
        if match is not None and not _allows_context(lower, previous_line):
            module = str(match.group(1)).strip()
            for symbol in _split_imported_symbols(str(match.group(2) or '')):
                contract = CONTRACTS_BY_SYMBOL.get(symbol)
                if contract is None:
                    continue
                if module not in contract.forbidden_from:
                    continue
                issues.append(
                    (
                        '{0}:{1}: public symbol `{2}` must use `{3}` instead of '
                        '`from {4} import {2}`'
                    ).format(
                        rel_path,
                        line_no,
                        symbol,
                        contract.canonical_import,
                        module,
                    )
                )
        previous_line = lower.strip() if line.strip() else ''
    return issues


def _scan_markdown(rel_path: str, text: str) -> List[str]:
    """Return import contract issues from supported markdown code fences."""
    issues: List[str] = []
    in_fence = False
    active_language = ''
    block: List[Tuple[int, str]] = []
    for line_no, line in enumerate(text.splitlines(), 1):
        if line.startswith('```'):
            if in_fence and active_language in SUPPORTED_FENCE_LANGUAGES:
                issues.extend(_scan_numbered_lines(rel_path, block))
            if in_fence:
                in_fence = False
                active_language = ''
                block = []
                continue
            in_fence = True
            active_language = line[3:].strip().lower()
            block = []
            continue
        if in_fence and active_language in SUPPORTED_FENCE_LANGUAGES:
            block.append((line_no, line))
    if in_fence and active_language in SUPPORTED_FENCE_LANGUAGES and block:
        issues.extend(_scan_numbered_lines(rel_path, block))
    return issues


def _collect_issues(root: Path, paths: Optional[Sequence[str]] = None) -> List[str]:
    """Collect public import contract drift issues."""
    issues: List[str] = []
    for path in _iter_targets(root, paths):
        rel = path.relative_to(root).as_posix()
        text = read_text(path, encoding='utf-8-sig', errors='replace')
        if path.suffix == '.md':
            issues.extend(_scan_markdown(rel, text))
            continue
        numbered_lines = [(idx, line) for idx, line in enumerate(text.splitlines(), 1)]
        issues.extend(_scan_numbered_lines(rel, numbered_lines))
    return issues


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    issues = _collect_issues(repo_root(), list(argv or sys.argv[1:]) or None)
    if issues:
        emit_line('Public import contract violations detected:')
        for issue in issues:
            emit_line('- {0}'.format(issue))
        emit_line('Use canonical concrete-module imports; do not add package-root alias surfaces.')
        return 1
    emit_line('Public import contract check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

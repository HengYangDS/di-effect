#!/usr/bin/env python
"""Fail when public docs/examples drift from canonical import paths."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from typing import Dict
from typing import FrozenSet
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.import_surface_analysis import child_module_exists
from di_effect_tooling.repo.import_surface_analysis import resolve_module_dir
from di_effect_tooling.repo.import_surface_analysis import resolve_package_root_dir
from di_effect_tooling.repo.import_surface_analysis import source_roots
from di_effect_tooling.repo.package_init_boundary_analysis import boundary_only_package_init_path
from di_effect_tooling.repo.package_init_boundary_analysis import is_package_init_boundary_exempt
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
_BOUNDARY_ONLY_SUBPACKAGE_MODULES_CACHE: Dict[str, FrozenSet[str]] = {}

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


def _allows_context(comment_fragment: str, previous_line: str) -> bool:
    """Return whether surrounding text marks one import as intentionally invalid."""
    haystack = '\n'.join(part for part in (previous_line, comment_fragment) if part)
    return any(token in haystack for token in ALLOW_CONTEXT_TOKENS)


def _comment_fragment(line: str) -> str:
    """Return the inline comment fragment for one line, normalized for matching."""
    parts = line.split('#', 1)
    if len(parts) < 2:
        return ''
    return '# {0}'.format(parts[1].strip())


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


def _split_imported_bindings(raw: str) -> Tuple[Tuple[str, str], ...]:
    """Return imported symbol/alias pairs from one import tail."""
    commentless = raw.split('#', 1)[0].replace('(', ' ').replace(')', ' ').strip()
    if not commentless:
        return ()
    bindings = []
    for chunk in commentless.split(','):
        token = chunk.strip()
        if not token:
            continue
        parts = token.split(' as ', 1)
        symbol = parts[0].strip()
        if not symbol:
            continue
        alias = parts[1].strip() if len(parts) > 1 and parts[1].strip() else symbol
        bindings.append((symbol, alias))
    return tuple(bindings)


def _package_root_dir(root: Path, module: str) -> Optional[Path]:
    """Return the directory for one top-level repo package module."""
    return resolve_package_root_dir(root, module)


def _module_dir(root: Path, module: str) -> Optional[Path]:
    """Return the directory for one repository package or subpackage module."""
    return resolve_module_dir(root, module)


def _package_root_submodule_issues(
    *,
    root: Path,
    rel_path: str,
    line_no: int,
    module: str,
    import_tail: str,
) -> List[str]:
    """Return issues for top-level package-root child-module imports."""
    package_dir = _package_root_dir(root, module)
    if package_dir is None:
        return []
    issues: List[str] = []
    for symbol, alias in _split_imported_bindings(import_tail):
        if symbol in CONTRACTS_BY_SYMBOL:
            continue
        if not child_module_exists(package_dir, symbol):
            continue
        canonical = 'import {0}.{1} as {2}'.format(module, symbol, alias)
        issues.append(
            (
                '{0}:{1}: top-level package import must use explicit submodule import `{2}` '
                'instead of `from {3} import {4}`'
            ).format(rel_path, line_no, canonical, module, symbol)
        )
    return issues


def _boundary_only_subpackage_modules(root: Path) -> FrozenSet[str]:
    """Return repo subpackage modules whose init files remain declaration-only."""
    key = root.resolve().as_posix()
    cached = _BOUNDARY_ONLY_SUBPACKAGE_MODULES_CACHE.get(key)
    if cached is not None:
        return cached
    modules = set()
    for src_root in source_roots(root):
        for init_path in sorted(src_root.rglob('__init__.py')):
            relative = init_path.relative_to(src_root)
            if len(relative.parts) <= 2:
                continue
            rel_path = init_path.relative_to(root).as_posix()
            if is_package_init_boundary_exempt(rel_path):
                continue
            package_root_name = relative.parts[0]
            if not boundary_only_package_init_path(
                init_path,
                package_root_name=package_root_name,
            ):
                continue
            modules.add('.'.join(relative.parts[:-1]))
    result = frozenset(modules)
    _BOUNDARY_ONLY_SUBPACKAGE_MODULES_CACHE[key] = result
    return result


def _boundary_only_subpackage_issues(
    *,
    root: Path,
    rel_path: str,
    line_no: int,
    module: str,
    import_tail: str,
) -> List[str]:
    """Return issues for boundary-only subpackage child-module imports."""
    if '.' not in module or module not in _boundary_only_subpackage_modules(root):
        return []
    package_dir = _module_dir(root, module)
    if package_dir is None:
        return []
    issues: List[str] = []
    for symbol, alias in _split_imported_bindings(import_tail):
        if symbol in CONTRACTS_BY_SYMBOL:
            continue
        if not child_module_exists(package_dir, symbol):
            continue
        canonical = 'import {0}.{1} as {2}'.format(module, symbol, alias)
        issues.append(
            (
                '{0}:{1}: boundary-only subpackage import must use explicit submodule import '
                '`{2}` instead of `from {3} import {4}`'
            ).format(rel_path, line_no, canonical, module, symbol)
        )
    return issues


def _scan_numbered_lines(
    root: Path,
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
        comment_fragment = _comment_fragment(lower)
        if match is not None and not _allows_context(comment_fragment, previous_line):
            module = str(match.group(1)).strip()
            issues.extend(
                _package_root_submodule_issues(
                    root=root,
                    rel_path=rel_path,
                    line_no=line_no,
                    module=module,
                    import_tail=str(match.group(2) or ''),
                )
            )
            issues.extend(
                _boundary_only_subpackage_issues(
                    root=root,
                    rel_path=rel_path,
                    line_no=line_no,
                    module=module,
                    import_tail=str(match.group(2) or ''),
                )
            )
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


def _scan_markdown(rel_path: str, text: str, root: Optional[Path] = None) -> List[str]:
    """Return import contract issues from supported markdown code fences."""
    resolved_root = root or repo_root()
    issues: List[str] = []
    in_fence = False
    active_language = ''
    block: List[Tuple[int, str]] = []
    for line_no, line in enumerate(text.splitlines(), 1):
        if line.startswith('```'):
            if in_fence and active_language in SUPPORTED_FENCE_LANGUAGES:
                issues.extend(_scan_numbered_lines(resolved_root, rel_path, block))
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
        issues.extend(_scan_numbered_lines(resolved_root, rel_path, block))
    return issues


def _collect_issues(root: Path, paths: Optional[Sequence[str]] = None) -> List[str]:
    """Collect public import contract drift issues."""
    issues: List[str] = []
    for path in _iter_targets(root, paths):
        rel = path.relative_to(root).as_posix()
        text = read_text(path, encoding='utf-8-sig', errors='replace')
        if path.suffix == '.md':
            issues.extend(_scan_markdown(rel, text, root))
            continue
        numbered_lines = [(idx, line) for idx, line in enumerate(text.splitlines(), 1)]
        issues.extend(_scan_numbered_lines(root, rel, numbered_lines))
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

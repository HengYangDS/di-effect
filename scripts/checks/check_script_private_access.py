"""Fail on cross-module script private-symbol imports outside allowlist."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.python_ast_scan import iter_import_targets
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.script_private_access_policy import SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIRS
from di_effect_tooling.repo.script_private_access_policy import SCRIPT_PRIVATE_ACCESS_EXCLUDE_PATHS
from di_effect_tooling.repo.script_private_access_policy import (
    SCRIPT_PRIVATE_ACCESS_FAIL_ON_STALE_ALLOWLIST,
)
from di_effect_tooling.repo.script_private_access_policy import SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS
from di_effect_tooling.repo.script_private_access_policy import SCRIPT_PRIVATE_ACCESS_SCAN_SUFFIXES

# ============================================================================
# Config
# ============================================================================

_ = bootstrap_script(Path(__file__))

SCAN_ROOTS = SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS
SCAN_SUFFIXES = SCRIPT_PRIVATE_ACCESS_SCAN_SUFFIXES
EXCLUDE_PATHS = frozenset(SCRIPT_PRIVATE_ACCESS_EXCLUDE_PATHS)
ALLOWED_PAIRS = frozenset(SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIRS)
FAIL_ON_STALE_ALLOWLIST = SCRIPT_PRIVATE_ACCESS_FAIL_ON_STALE_ALLOWLIST

# ============================================================================
# Helpers
# ============================================================================


def _normalize_rel(root: Path, path: Path) -> str:
    """Return normalized repo-relative path string."""
    try:
        rel = path.relative_to(root)
    except ValueError:
        return ''
    return rel.as_posix()


def _iter_scan_paths(root: Path) -> List[Path]:
    """Collect scan target files from configured script roots."""
    found: Dict[str, Path] = {}
    for rel_root in SCAN_ROOTS:
        base = root / rel_root
        if not base.exists():
            continue
        for path in iter_repo_paths_by_suffix(base, suffixes=SCAN_SUFFIXES):
            rel = _normalize_rel(root, path)
            if not rel or rel in EXCLUDE_PATHS:
                continue
            found.setdefault(rel, path)
    return [found[key] for key in sorted(found)]


def _source_module_for_relpath(rel: str) -> Optional[str]:
    """Return script module path for repo-relative Python file."""
    if not rel.startswith('scripts/') or not rel.endswith('.py'):
        return None
    module = rel[:-3].replace('/', '.')
    if module.endswith('.__init__'):
        module = module[: -len('.__init__')]
    return module or None


def _has_private_segment(module: str) -> bool:
    """Return whether module path contains a private segment."""
    return any(part.startswith('_') and not part.startswith('__') for part in module.split('.'))


def _collect_pairs(root: Path) -> Tuple[Set[str], List[str]]:
    """Collect observed private-access pairs and parse errors."""
    pairs: Set[str] = set()
    issues: List[str] = []
    for path in _iter_scan_paths(root):
        rel = _normalize_rel(root, path)
        source_module = _source_module_for_relpath(rel)
        if not source_module:
            continue
        text = read_text(path, encoding='utf-8', errors='ignore')
        if text.startswith('\ufeff'):
            text = text.lstrip('\ufeff')
        try:
            tree = ast.parse(text)
        except SyntaxError as exc:
            issues.append(
                'parse_error:{0}:{1}:{2}'.format(
                    rel,
                    int(exc.lineno or 1),
                    str(exc.msg or 'syntax error'),
                )
            )
            continue
        for target in iter_import_targets(tree, include_private_from_aliases=True):
            module = target.module
            if not module.startswith('scripts.') or not _has_private_segment(module):
                continue
            if module == source_module or module.startswith(source_module + '.'):
                continue
            pairs.add('{0}|{1}'.format(rel, module))
    return pairs, issues


def _collect_issues(root: Path) -> List[str]:
    """Collect policy violations from observed private-access pairs."""
    pairs, issues = _collect_pairs(root)
    for pair in sorted(pairs):
        if pair in ALLOWED_PAIRS:
            continue
        issues.append('forbidden_private_access:{0}'.format(pair))
    if FAIL_ON_STALE_ALLOWLIST:
        for pair in sorted(ALLOWED_PAIRS):
            if pair in pairs:
                continue
            issues.append('stale_allowlist_pair:{0}'.format(pair))
    return issues


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    _ = argv
    root = repo_root()
    issues = _collect_issues(root)
    if issues:
        emit_check_failure_report('Script private access', issues=issues)
        return 1
    emit_check_success('Script private access')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

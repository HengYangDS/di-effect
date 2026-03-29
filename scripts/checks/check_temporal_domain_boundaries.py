"""Enforce Temporal domain boundaries and remove compatibility-residue imports."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

_ = bootstrap_script(Path(__file__))

_SCAN_ROOTS: Sequence[str] = ('scripts', 'packages', 'tests')
_SCAN_SUFFIXES: Sequence[str] = ('.py',)
_SCAN_EXCLUDE_PREFIXES: Sequence[str] = ('var/', 'openspec/changes/', '.git/', '__pycache__/')
_SCAN_EXCLUDE_PATHS: Sequence[str] = (
    'scripts/checks/check_temporal_domain_boundaries.py',
    'tests/unit/scripts/test_check_temporal_domain_boundaries.py',
)

_FORBIDDEN_PATHS: Sequence[str] = ('packages/di-effect-tooling/src/di_effect_tooling/autonomy',)
_FORBIDDEN_IMPORT_TOKEN = 'di_effect_tooling.autonomy.temporal'
_REQUIRED_DOMAIN_TOKENS: Dict[str, Sequence[str]] = {
    'scripts/maintenance/manage_temporal_schedules.py': (
        'di_effect_orchestration.temporal_autonomy',
    ),
    'scripts/maintenance/run_temporal_worker.py': ('di_effect_orchestration.temporal_autonomy',),
    'scripts/maintenance/manage_temporal_runtime.py': ('di_effect_governance.temporal_namespace',),
}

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


def _should_skip(rel: str) -> bool:
    """Return whether scan path should be excluded."""
    if not rel:
        return True
    if rel in _SCAN_EXCLUDE_PATHS:
        return True
    return rel.startswith(tuple(_SCAN_EXCLUDE_PREFIXES))


def _iter_scan_paths(root: Path) -> List[Path]:
    """Collect Python files for residue scanning."""
    found: Dict[str, Path] = {}
    for rel_root in _SCAN_ROOTS:
        base = root / rel_root
        if not base.exists():
            continue
        for path in iter_repo_paths_by_suffix(base, suffixes=tuple(_SCAN_SUFFIXES)):
            rel = _normalize_rel(root, path)
            if _should_skip(rel):
                continue
            found.setdefault(rel, path)
    return [found[key] for key in sorted(found)]


def _check_forbidden_paths(root: Path) -> List[str]:
    """Ensure deleted compatibility locations do not reappear."""
    issues: List[str] = []
    for rel in _FORBIDDEN_PATHS:
        if (root / rel).exists():
            issues.append(f'forbidden_path_present:{rel}')
    return issues


def _check_forbidden_import_tokens(root: Path) -> List[str]:
    """Ensure removed compatibility import token is not referenced."""
    issues: List[str] = []
    for path in _iter_scan_paths(root):
        rel = _normalize_rel(root, path)
        text = read_text(path, encoding='utf-8', errors='replace')
        if _FORBIDDEN_IMPORT_TOKEN in text:
            issues.append(f'forbidden_import_token:{_FORBIDDEN_IMPORT_TOKEN}:{rel}')
    return issues


def _check_required_domain_tokens(root: Path) -> List[str]:
    """Ensure Temporal scripts remain bound to orchestration/governance domain modules."""
    issues: List[str] = []
    for rel, tokens in _REQUIRED_DOMAIN_TOKENS.items():
        path = root / rel
        if not path.exists():
            issues.append(f'missing_file:{rel}')
            continue
        text = read_text(path, encoding='utf-8', errors='replace')
        for token in tokens:
            if token not in text:
                issues.append(f'missing_required_domain_token:{token}:{rel}')
    return issues


def _collect_issues(root: Path) -> List[str]:
    """Collect all Temporal-domain boundary violations."""
    issues: List[str] = []
    issues.extend(_check_forbidden_paths(root))
    issues.extend(_check_forbidden_import_tokens(root))
    issues.extend(_check_required_domain_tokens(root))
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
        emit_check_failure_report(
            'Temporal domain boundaries',
            issues=issues,
            hint='bind Temporal scripts to orchestration/governance domain modules and remove compatibility residue',
        )
        return 1
    emit_check_success('Temporal domain boundaries')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

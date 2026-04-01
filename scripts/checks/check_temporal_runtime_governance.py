"""Enforce Temporal-only runtime governance and block legacy scheduler regressions."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_REL

# ============================================================================
# Config
# ============================================================================

_ = bootstrap_script(Path(__file__))

_SCAN_SUFFIXES: Sequence[str] = ('.py', '.md', '.yml', '.yaml', '.toml', '.txt')
_SCAN_PATHS_EXTRA: Sequence[str] = ('justfile',)
_SCAN_EXCLUDE_PREFIXES: Sequence[str] = ('var/', 'openspec/changes/', '.git/', '__pycache__/')
_SCAN_EXCLUDE_PATHS: Sequence[str] = (
    'docs/_generated/quality_tooling_inventory.md',
    'scripts/checks/check_temporal_runtime_governance.py',
    'tests/unit/scripts/test_check_temporal_runtime_governance.py',
)

_FORBIDDEN_FILES: Sequence[str] = (
    'scripts/maintenance/manage_local_scheduler.py',
    'scripts/maintenance/run_local_scheduler.py',
    'scripts/maintenance/install_local_scheduler_startup.py',
    'scripts/maintenance/schedule_autonomous_evolve.py',
    'tests/unit/scripts/test_manage_local_scheduler.py',
    'tests/unit/scripts/test_run_local_scheduler.py',
    'tests/unit/scripts/test_install_local_scheduler_startup.py',
    'tests/unit/scripts/test_schedule_autonomous_evolve.py',
)

_FORBIDDEN_TOKENS: Sequence[str] = (
    'run_local_scheduler',
    'manage_local_scheduler',
    'install_local_scheduler_startup',
    'schedule_autonomous_evolve',
    'apscheduler',
    'remain_on_apscheduler',
    'T1_shadow',
)

_TOKEN_ALLOWLIST: Dict[str, Set[str]] = {}

_AUTONOMY_HEALTHCHECK_REQUIRED = 'scripts.maintenance.manage_temporal_schedules doctor'
_AUTONOMY_HEALTHCHECK_FORBIDDEN = 'scripts.maintenance.manage_local_scheduler'

_TOOLING_PYPROJECT_PATH = 'packages/di-effect-tooling/pyproject.toml'
_DEV_REQUIREMENTS_PATH = '.config/requirements/requirements-dev.txt'
_DEV_REQUIREMENTS_LOCK_PATH = '.config/requirements/requirements-dev.lock'

# ============================================================================
# Helpers
# ============================================================================


def _normalize_rel(root: Path, path: Path) -> str:
    """Return normalized repo-relative path string."""
    try:
        rel = path.relative_to(root)
    except ValueError:
        return ''
    return str(rel).replace('\\', '/')


def _should_skip_path(rel: str) -> bool:
    """Return True when path should be skipped from token scanning."""
    if not rel:
        return True
    if rel in _SCAN_EXCLUDE_PATHS:
        return True
    return rel.startswith(tuple(_SCAN_EXCLUDE_PREFIXES))


def _iter_scan_paths(root: Path) -> List[Path]:
    """Collect text-like repo files for governance token scanning."""
    return _iter_requested_scan_paths(root, None)


def _iter_requested_scan_paths(root: Path, requested_paths: Optional[Sequence[Path]]) -> List[Path]:
    """Collect text-like repo files for governance token scanning."""
    found: Dict[str, Path] = {}
    if not requested_paths:
        for path in iter_repo_paths_by_suffix(root, suffixes=tuple(_SCAN_SUFFIXES)):
            rel = _normalize_rel(root, path)
            if _should_skip_path(rel):
                continue
            found.setdefault(rel, path)
    else:
        suffixes = tuple(_SCAN_SUFFIXES)
        for raw in requested_paths:
            candidate = raw if raw.is_absolute() else (root / raw)
            if not candidate.exists():
                continue
            if candidate.is_file():
                rel = _normalize_rel(root, candidate)
                if candidate.suffix.lower() in suffixes and rel and not _should_skip_path(rel):
                    found.setdefault(rel, candidate)
                continue
            for path in iter_repo_paths_by_suffix(root, paths=[candidate], suffixes=suffixes):
                rel = _normalize_rel(root, path)
                if _should_skip_path(rel):
                    continue
                found.setdefault(rel, path)
    for raw in _SCAN_PATHS_EXTRA:
        candidate = root / raw
        if candidate.exists() and candidate.is_file():
            rel = _normalize_rel(root, candidate)
            if rel and not _should_skip_path(rel):
                found.setdefault(rel, candidate)
    return [found[key] for key in sorted(found)]


def _check_forbidden_files(root: Path) -> List[str]:
    """Ensure removed legacy files remain absent."""
    issues: List[str] = []
    for rel in _FORBIDDEN_FILES:
        if (root / rel).exists():
            issues.append(f'forbidden_file_present: {rel}')
    return issues


def _check_forbidden_tokens(root: Path, paths: Optional[Sequence[Path]] = None) -> List[str]:
    """Ensure forbidden legacy tokens do not reappear outside allowed residue signatures."""
    issues: List[str] = []
    lowered_tokens = {token.lower(): token for token in _FORBIDDEN_TOKENS}
    for path in _iter_requested_scan_paths(root, paths):
        rel = _normalize_rel(root, path)
        text = read_text(path, encoding='utf-8', errors='replace')
        lowered = text.lower()
        for lowered_token, original_token in lowered_tokens.items():
            if lowered_token not in lowered:
                continue
            allowed = _TOKEN_ALLOWLIST.get(original_token, set())
            if rel in allowed:
                continue
            issues.append(f'forbidden_token:{original_token}:{rel}')
    return issues


def _check_autonomy_compose_healthcheck(root: Path) -> List[str]:
    """Validate runtime healthcheck points to Temporal schedules doctor."""
    path = root / AUTONOMY_COMPOSE_REL
    if not path.exists():
        return [f'missing_file: {AUTONOMY_COMPOSE_REL}']
    text = read_text(path, encoding='utf-8', errors='replace')
    issues: List[str] = []
    if _AUTONOMY_HEALTHCHECK_REQUIRED not in text:
        issues.append('runtime_healthcheck_not_temporal_doctor')
    if _AUTONOMY_HEALTHCHECK_FORBIDDEN in text:
        issues.append('runtime_healthcheck_references_legacy_scheduler_manager')
    return issues


def _check_dependencies(root: Path) -> List[str]:
    """Ensure APScheduler is absent from canonical runtime dependency surfaces."""
    issues: List[str] = []
    for rel in (
        _TOOLING_PYPROJECT_PATH,
        _DEV_REQUIREMENTS_PATH,
        _DEV_REQUIREMENTS_LOCK_PATH,
    ):
        path = root / rel
        if not path.exists():
            issues.append(f'missing_file: {rel}')
            continue
        text = read_text(path, encoding='utf-8', errors='replace')
        if 'apscheduler' in text.lower():
            issues.append(f'forbidden_dependency_token:apscheduler:{rel}')
    return issues


def _collect_issues(root: Path, paths: Optional[Sequence[Path]] = None) -> List[str]:
    """Collect all Temporal-governance violations."""
    issues: List[str] = []
    issues.extend(_check_forbidden_files(root))
    issues.extend(_check_forbidden_tokens(root, paths))
    issues.extend(_check_autonomy_compose_healthcheck(root))
    issues.extend(_check_dependencies(root))
    return issues


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    requested_paths = [Path(item) for item in list(argv or sys.argv[1:])]
    root = repo_root()
    issues = _collect_issues(root, requested_paths or None)
    if issues:
        emit_check_failure_report(
            'Temporal runtime governance',
            issues=issues,
            hint='keep Temporal-only runtime surfaces and block legacy local-scheduler residue',
        )
        return 1
    emit_check_success('Temporal runtime governance')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

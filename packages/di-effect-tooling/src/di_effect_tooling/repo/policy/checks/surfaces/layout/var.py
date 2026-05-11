"""Var-layout issue collection helpers.

Responsibility: enforce canonical ``var/`` top-level buckets and registered artifact roots.
Usage: import from package-owned CLI surfaces or focused regression tests.
Boundary: repository issue collection only; no CLI bootstrap or terminal emission.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from di_effect_tooling.artifacts.policy import VAR_POLICY
from di_effect_tooling.repo.layout.dirnames import ARTIFACTS_DIRNAME
from di_effect_tooling.repo.layout.dirnames import EVIDENCE_DIRNAME
from di_effect_tooling.repo.layout.dirnames import REPORTS_DIRNAME
from di_effect_tooling.repo.layout.dirnames import TOOLS_STATE_DIRNAME
from di_effect_tooling.repo.layout.dirnames import VAR_DIRNAME

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Var layout'
CHECK_HINT_NORMALIZE_COMMAND = '`di-effect repo normalize layout-state-var --apply`'
_NONCANONICAL_VENV_ALIAS_ROOT = 'var/venv'
_NONCANONICAL_AGENTS_RUNTIME_ROOT = 'var/tools/agents'

# ============================================================================
# Public API
# ============================================================================


def collect_var_layout_issues(root: Path) -> List[str]:
    """Collect unexpected ``var/`` layout entries for one repository root."""
    var_root = root / VAR_DIRNAME
    offenders: List[Path] = []
    for entry in sorted(var_root.iterdir()):
        name = entry.name
        if name in VAR_POLICY.canonical_dirs:
            if entry.is_file():
                offenders.append(entry)
            continue
        offenders.append(entry)

    issues = [entry.relative_to(root).as_posix() for entry in offenders]
    issues.extend(_collect_artifacts_root_issues(root, var_root))
    issues.extend(_collect_reports_root_issues(root, var_root))
    issues.extend(_collect_report_singleton_issues(root, var_root))
    issues.extend(_collect_evidence_root_issues(root, var_root))
    issues.extend(_collect_tools_root_issues(root, var_root))
    return sorted(issues)


def render_var_layout_failure_hint(issues: List[str]) -> str:
    """Return the remediation hint for one failing ``var/`` layout result."""
    if any(
        issue == _NONCANONICAL_VENV_ALIAS_ROOT
        or issue.startswith(_NONCANONICAL_VENV_ALIAS_ROOT + '/')
        for issue in issues
    ):
        return (
            '`var/venv/` is a noncanonical singular alias. Repo-local virtualenvs belong under '
            '`var/venvs/`; keep var/ top-level limited to registered artifact classes plus '
            f'explicit runtime-subject projections (system/, tools/) and run {CHECK_HINT_NORMALIZE_COMMAND} to move the '
            'alias into the canonical tree'
        )
    if any(
        issue == _NONCANONICAL_AGENTS_RUNTIME_ROOT
        or issue.startswith(_NONCANONICAL_AGENTS_RUNTIME_ROOT + '/')
        for issue in issues
    ):
        return (
            '`var/tools/agents/` is a retired control-plane runtime projection. Current '
            'control-plane state belongs under `var/tools/control_plane/`; keep `var/tools/` '
            f'limited to registered runtime subjects and run {CHECK_HINT_NORMALIZE_COMMAND} to '
            'quarantine retired projections'
        )
    return (
        'keep var/ top-level limited to registered artifact classes plus explicit '
        'runtime-subject projections (system/, tools/); register var/artifacts/ and '
        'var/reports/ subject buckets plus var/tools/ runtime subjects in '
        '`.config/tooling/repo/artifacts.toml`; only '
        f'registered singleton indexes may live at var/evidence/ root; use {CHECK_HINT_NORMALIZE_COMMAND} to normalize '
        'residue'
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_artifacts_root_issues(root: Path, var_root: Path) -> List[str]:
    artifacts_root = var_root / ARTIFACTS_DIRNAME
    if not artifacts_root.is_dir():
        return []

    registered = frozenset(VAR_POLICY.artifact_subdirs)
    issues = []
    for entry in sorted(artifacts_root.iterdir()):
        if entry.is_dir() and entry.name in registered:
            continue
        issues.append(entry.relative_to(root).as_posix())
    return issues


def _collect_reports_root_issues(root: Path, var_root: Path) -> List[str]:
    reports_root = var_root / REPORTS_DIRNAME
    if not reports_root.is_dir():
        return []

    registered_dirs = frozenset(VAR_POLICY.report_subdirs)
    allowed_files = frozenset(VAR_POLICY.report_root_files)
    issues = []
    for entry in sorted(reports_root.iterdir()):
        if entry.is_dir() and entry.name in registered_dirs:
            continue
        if entry.is_file() and entry.name in allowed_files:
            continue
        issues.append(entry.relative_to(root).as_posix())
    return issues


def _collect_report_singleton_issues(root: Path, var_root: Path) -> List[str]:
    reports_root = var_root / REPORTS_DIRNAME
    if not reports_root.is_dir():
        return []

    issues = []
    for relative_path in VAR_POLICY.report_singleton_files:
        singleton_rel = Path(relative_path)
        canonical_path = reports_root / singleton_rel
        parent = canonical_path.parent
        if not parent.is_dir():
            continue
        stem = canonical_path.stem
        suffix = canonical_path.suffix
        prefix = f'{stem}_'
        for entry in sorted(parent.iterdir()):
            if not entry.is_file() or entry.name == canonical_path.name:
                continue
            if entry.name.startswith(prefix) and entry.suffix == suffix:
                issues.append(entry.relative_to(root).as_posix())
    return issues


def _collect_evidence_root_issues(root: Path, var_root: Path) -> List[str]:
    evidence_root = var_root / EVIDENCE_DIRNAME
    if not evidence_root.is_dir():
        return []

    allowed_files = frozenset(VAR_POLICY.evidence_root_files)
    issues = []
    for entry in sorted(evidence_root.iterdir()):
        if entry.is_dir():
            continue
        if entry.name in allowed_files:
            continue
        issues.append(entry.relative_to(root).as_posix())
    return issues


def _collect_tools_root_issues(root: Path, var_root: Path) -> List[str]:
    tools_root = var_root / TOOLS_STATE_DIRNAME
    if not tools_root.is_dir():
        return []

    registered = frozenset(VAR_POLICY.tools_subdirs)
    issues = []
    for entry in sorted(tools_root.iterdir()):
        if entry.is_dir() and entry.name in registered:
            continue
        issues.append(entry.relative_to(root).as_posix())
    return issues

"""Convergence-volume control.

Responsibility: collect, evaluate, and render convergence-volume pressure by semantic owner.
Usage: import from the convergence-volume CLI and focused governance tests.
Boundary: read-only git inspection and pure budget/report data; no command-plane registration.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.budget import (
    ConvergenceBudget,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.records import (
    OwnerVolume,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.records import (
    VolumeSnapshot,
)

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Convergence volume'
CHECK_HINT = (
    'reduce migration volume at the semantic owner, or run with explicit budgets only when the '
    'remaining net growth is intentional and tracked'
)
CONVERGENCE_BASE_ENV = 'DI_EFFECT_CONVERGENCE_BASE'
CONVERGENCE_STRICT_ENV = 'DI_EFFECT_CONVERGENCE_VOLUME_STRICT'
_BASE_REF_CANDIDATES = (
    'dev',
    'origin/dev',
    'main',
    'origin/main',
    'master',
    'origin/master',
)
_NUMSTAT_COLUMNS = 3
_CONFIG_OWNER_PARTS = 2
_PACKAGE_OWNER_PARTS = 2
_TEST_OWNER_PARTS = 3

# ============================================================================
# Public API
# ============================================================================


def collect_convergence_volume_snapshot(
    root: Path,
    *,
    base_ref: str = '',
) -> VolumeSnapshot:
    """Collect a convergence-volume snapshot from `git diff --numstat`."""
    resolved_base = resolve_convergence_base_ref(root, base_ref)
    owner_rows: Dict[str, _MutableOwnerVolume] = {}
    total_files = 0
    total_added = 0
    total_removed = 0
    for added, removed, rel_path in _iter_numstat_rows(
        _git_numstat_output(root, resolved_base).splitlines()
    ):
        owner = _semantic_owner(rel_path)
        current = owner_rows.get(owner, _MutableOwnerVolume(files=0, added=0, removed=0))
        owner_rows[owner] = _MutableOwnerVolume(
            files=current.files + 1,
            added=current.added + added,
            removed=current.removed + removed,
        )
        total_files += 1
        total_added += added
        total_removed += removed
    owners = tuple(
        sorted(
            (
                OwnerVolume(
                    owner=owner,
                    files=row.files,
                    added=row.added,
                    removed=row.removed,
                    net=row.added - row.removed,
                )
                for owner, row in owner_rows.items()
            ),
            key=lambda row: (row.net, row.added, row.files, row.owner),
            reverse=True,
        )
    )
    return VolumeSnapshot(
        base_ref=resolved_base,
        files=total_files,
        added=total_added,
        removed=total_removed,
        net=total_added - total_removed,
        owners=owners,
    )


def build_convergence_budget(
    *,
    strict: bool,
    integer_values: Mapping[str, Optional[int]],
) -> ConvergenceBudget:
    """Build convergence-volume budget values from parsed integer options."""
    return ConvergenceBudget(
        strict=strict,
        max_net_lines=integer_values.get('max_net_lines'),
        max_changed_files=integer_values.get('max_changed_files'),
        max_owner_net_lines=integer_values.get('max_owner_net_lines'),
    )


def resolve_convergence_base_ref(root: Path, explicit_base_ref: str = '') -> str:
    """Resolve the git ref used as the convergence-volume comparison base."""
    explicit = str(explicit_base_ref or '').strip()
    if explicit:
        return explicit
    env_base = str(os.environ.get(CONVERGENCE_BASE_ENV) or '').strip()
    if env_base:
        return env_base
    for candidate in _BASE_REF_CANDIDATES:
        if _git_ref_exists(root, candidate):
            return candidate
    return 'HEAD'


def convergence_volume_issues(
    snapshot: VolumeSnapshot,
    *,
    budget: Optional[ConvergenceBudget] = None,
) -> List[str]:
    """Return hard-fail convergence-volume issues for one snapshot and budget."""
    effective_budget = budget or ConvergenceBudget()
    effective_max_net_lines = effective_budget.max_net_lines
    if effective_budget.strict and effective_max_net_lines is None:
        effective_max_net_lines = 0
    issues: List[str] = []
    if effective_max_net_lines is not None and snapshot.net > effective_max_net_lines:
        issues.append(
            f'net_line_delta:{_signed_delta(snapshot.net)}: exceeds max {_signed_delta(effective_max_net_lines)} against base {snapshot.base_ref}'
        )
    if (
        effective_budget.max_changed_files is not None
        and snapshot.files > effective_budget.max_changed_files
    ):
        issues.append(
            f'changed_files:{snapshot.files}: exceeds max {effective_budget.max_changed_files} against base {snapshot.base_ref}'
        )
    if effective_budget.max_owner_net_lines is not None:
        for owner in snapshot.owners:
            if owner.net <= effective_budget.max_owner_net_lines:
                continue
            issues.append(
                f'owner_net_line_delta:{owner.owner}:{_signed_delta(owner.net)}: exceeds max {_signed_delta(effective_budget.max_owner_net_lines)}'
            )
    return issues


def collect_convergence_volume_issues(
    root: Path,
    *,
    base_ref: str = '',
    budget: Optional[ConvergenceBudget] = None,
) -> List[str]:
    """Collect convergence-volume hard-fail issues from the repository."""
    return convergence_volume_issues(
        collect_convergence_volume_snapshot(root, base_ref=base_ref),
        budget=budget,
    )


def render_convergence_summary(snapshot: VolumeSnapshot, *, top: int = 5) -> str:
    """Render a compact convergence-volume summary."""
    top_owners = ', '.join(
        f'{row.owner} {_signed_delta(row.net)}' for row in snapshot.owners[: max(0, top)]
    )
    suffix = f'; top owners: {top_owners}' if top_owners else ''
    return f'base {snapshot.base_ref}; files {snapshot.files}; added {snapshot.added}; removed {snapshot.removed}; net {_signed_delta(snapshot.net)}{suffix}'


def convergence_volume_summary_rows(
    snapshot: VolumeSnapshot,
    *,
    top: int,
) -> List[Tuple[str, object]]:
    """Return report rows for one convergence-volume snapshot."""
    rows: List[Tuple[str, object]] = [
        ('Base', snapshot.base_ref),
        ('Changed files', snapshot.files),
        ('Added lines', snapshot.added),
        ('Removed lines', snapshot.removed),
        ('Net lines', _signed_delta(snapshot.net)),
    ]
    for owner in snapshot.owners[: max(0, top)]:
        rows.append(
            (
                f'Owner {owner.owner}',
                f'files={owner.files}, added={owner.added}, removed={owner.removed}, net={_signed_delta(owner.net)}',
            )
        )
    return rows


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _MutableOwnerVolume:
    """Internal owner-volume accumulator."""

    files: int
    added: int
    removed: int


def _git_ref_exists(root: Path, ref: str) -> bool:
    result = run_command(
        ['git', 'rev-parse', '--verify', '--quiet', ref],
        cwd=root,
        capture_output=True,
        check=False,
    )
    return command_ok(result)


def _git_numstat_output(root: Path, base_ref: str) -> str:
    result = run_command(
        ['git', 'diff', '--no-renames', '--numstat', base_ref, '--'],
        cwd=root,
        capture_output=True,
        check=False,
    )
    if command_exit_code(result) != 0:
        output = str(result.stderr or result.stdout or '').strip()
        message = output or 'git diff --numstat failed'
        raise RuntimeError(message)
    return str(result.stdout or '')


def _iter_numstat_rows(lines: Iterable[str]) -> Iterable[Tuple[int, int, str]]:
    for line in lines:
        parts = str(line).rstrip('\n').split('\t', _NUMSTAT_COLUMNS - 1)
        if len(parts) != _NUMSTAT_COLUMNS:
            continue
        rel_path = str(parts[2] or '').strip()
        if not rel_path:
            continue
        yield _safe_int(parts[0]), _safe_int(parts[1]), rel_path


def _semantic_owner(rel_path: str) -> str:
    parts = [part for part in str(rel_path or '').split('/') if part]
    if not parts:
        return '(unknown)'
    head = parts[0]
    if head == 'packages' and len(parts) >= _PACKAGE_OWNER_PARTS:
        return '/'.join(parts[:_PACKAGE_OWNER_PARTS])
    if head == 'tests' and len(parts) >= _TEST_OWNER_PARTS:
        return '/'.join(parts[:_TEST_OWNER_PARTS])
    if head == '.config' and len(parts) >= _CONFIG_OWNER_PARTS:
        return '/'.join(parts[:_CONFIG_OWNER_PARTS])
    if head == '.githooks':
        return '.githooks'
    return head


def _safe_int(value: object) -> int:
    try:
        return int(str(value).strip())
    except ValueError:
        return 0


def _signed_delta(value: int) -> str:
    return f'{int(value):+d}'

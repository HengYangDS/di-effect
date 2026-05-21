"""Skill activation phase-contract checks.

Responsibility: validate pre-reads, broadcast targets, module-layout hooks, and post-check commands.
Usage: called by the aggregate skill activation contract policy engine.
Boundary: phase validation only; subject ownership and repo closure are separate rule modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

from di_effect_core.normalize.tokens.text import text_token
from di_effect_tooling.repo.runtime.skill_activation.model.post_checks import (
    collect_post_check_command_issues,
)
from di_effect_tooling.repo.runtime.skill_activation.policy.module_layout_front_door import (
    collect_module_layout_front_door_issues,
)

# ============================================================================
# Types and Constants
# ============================================================================

_ALLOWED_BROADCAST_TARGETS = frozenset(
    (
        'build',
        'coordinator',
        'design',
        'guard',
        'knowledge',
        'run',
        'spec',
        'verify',
    )
)

# ============================================================================
# Public API
# ============================================================================


def collect_phase_contract_issues(
    root: Path,
    rows: Sequence[Mapping[str, object]],
    *,
    policy_path: Path,
) -> list[str]:
    """Collect phase contract issues for all skill rows."""
    issues: list[str] = []
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        skill_name = text_token(row.get('name'))
        if not skill_name:
            continue
        issues.extend(
            _collect_phase_contract_row_issues(
                root,
                row,
                skill_name=skill_name,
                policy_path=policy_path,
            )
        )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_phase_contract_row_issues(
    root: Path,
    row: Mapping[str, object],
    *,
    skill_name: str,
    policy_path: Path,
) -> list[str]:
    skill_path = f'skills/{skill_name}/SKILL.md'
    issues = _collect_skill_surface_issues(
        root,
        row,
        skill_name=skill_name,
        skill_path=skill_path,
        policy_path=policy_path,
    )
    broadcast_targets = row.get('broadcast_targets')
    if isinstance(broadcast_targets, tuple):
        for target in broadcast_targets:
            token = text_token(target)
            if token not in _ALLOWED_BROADCAST_TARGETS:
                issues.append(
                    f'{policy_path.as_posix()}: skill activation contract {skill_name!r} uses unsupported broadcast target {token!r}'
                )
    issues.extend(
        collect_module_layout_front_door_issues(
            row,
            skill_name=skill_name,
            policy_path=policy_path,
        )
    )
    issues.extend(
        collect_post_check_command_issues(
            row,
            skill_name=skill_name,
            policy_path=policy_path,
        )
    )
    return issues


def _collect_skill_surface_issues(
    root: Path,
    row: Mapping[str, object],
    *,
    skill_name: str,
    skill_path: str,
    policy_path: Path,
) -> list[str]:
    issues: list[str] = []
    if not (root / skill_path).is_file():
        issues.append(
            f'{policy_path.as_posix()}: skill activation contract {skill_name!r} references missing skill surface {skill_path!r}'
        )
    pre_reads = row.get('pre_reads')
    if not isinstance(pre_reads, tuple):
        return issues
    if skill_path not in pre_reads:
        issues.append(
            f'{policy_path.as_posix()}: skill activation contract {skill_name!r} must include {skill_path!r} in pre_reads'
        )
    for pre_read in pre_reads:
        token = text_token(pre_read)
        if token and not (root / token).is_file():
            issues.append(
                f'{policy_path.as_posix()}: skill activation contract {skill_name!r} pre_read path not found: {token}'
            )
    return issues

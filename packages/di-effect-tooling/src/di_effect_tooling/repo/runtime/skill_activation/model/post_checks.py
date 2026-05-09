"""Skill-activation post-check command governance.

Responsibility: validate ``di-effect`` command literals declared by skill activation contracts.
Usage: import from skill activation contract checks that need command-plane resolution.
Boundary: resolves command registry ownership only; contract loading and path coverage stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Mapping
from typing import Sequence

from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_prefix,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.text import (
    extract_di_effect_command_tokens,
)

# ============================================================================
# Public API
# ============================================================================


def collect_post_check_command_issues(
    row: Mapping[str, object],
    *,
    skill_name: str,
    policy_path: Path,
) -> List[str]:
    """Collect unresolved ``di-effect`` command literals from post-check contracts."""
    post_checks = row.get('post_checks')
    if not isinstance(post_checks, tuple):
        return []
    issues: List[str] = []
    for post_check in post_checks:
        command_tokens = extract_di_effect_command_tokens(str(post_check))
        if not command_tokens:
            continue
        command_path = command_tokens[1:]
        if _post_check_command_resolves(command_path):
            continue
        issues.append(
            f'{policy_path.as_posix()}: skill activation contract {skill_name!r} '
            f'post_check command is not registered on the command plane: '
            f'{" ".join(command_tokens)}'
        )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _post_check_command_resolves(command_path: Sequence[str]) -> bool:
    normalized = tuple(str(token or '').strip() for token in command_path if str(token).strip())
    if not normalized:
        return False
    return resolve_command_plane_command_spec_prefix(normalized) is not None

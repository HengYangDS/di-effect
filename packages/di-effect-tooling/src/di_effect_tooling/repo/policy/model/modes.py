"""Policy mode normalization and stage resolution.

Responsibility: normalize policy-mode inputs and resolve section-governance execution stage.
Usage: import from policy CLI and runtime assembly when reading operator-facing mode inputs.
Boundary: mode normalization only; no step execution or reporting.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_stdlib.config.env import get_env
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.policy.model.constants import POLICY_MODE_ENV
from di_effect_tooling.repo.policy.model.constants import POLICY_MODE_FAST
from di_effect_tooling.repo.policy.model.constants import POLICY_MODE_FULL
from di_effect_tooling.repo.policy.model.constants import POLICY_MODE_LOCAL
from di_effect_tooling.repo.policy.model.constants import POLICY_MODE_SCHEDULED
from di_effect_tooling.repo.policy.model.constants import SECTION_GOVERNANCE_STAGE_CHANGED
from di_effect_tooling.repo.policy.model.constants import SECTION_GOVERNANCE_STAGE_ENV
from di_effect_tooling.repo.policy.model.constants import SECTION_GOVERNANCE_STAGE_FULL
from di_effect_tooling.repo.policy.model.constants import SECTION_GOVERNANCE_STAGE_WARN
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _validate_list_mode(args: RuntimeNamespace) -> None:
    """Validate list-mode CLI flags."""
    if args.list_json and not args.list_gates:
        raise typer.BadParameter('--json requires --list.')
    if args.list_verbose and not args.list_gates:
        raise typer.BadParameter('--list-verbose requires --list.')


def _normalize_policy_mode(raw: Optional[str]) -> Optional[str]:
    """Normalize policy mode aliases."""
    if not raw:
        return None
    value = raw.strip().lower()
    if not value:
        return None
    if value in {'fast', 'changed', 'changed-only'}:
        return POLICY_MODE_FAST
    if value in {'local', 'fast-local', 'fast_local'}:
        return POLICY_MODE_LOCAL
    if value in {'full', 'all'}:
        return POLICY_MODE_FULL
    if value in {'scheduled', 'schedule', 'periodic'}:
        return POLICY_MODE_SCHEDULED
    raise typer.BadParameter(f'Invalid policy mode {raw!r}. Use fast, local, full, or scheduled.')


def _apply_policy_mode(args: RuntimeNamespace) -> None:
    mode = _normalize_policy_mode(args.policy_mode)
    if mode is None:
        mode = _normalize_policy_mode(_optional_env_text(POLICY_MODE_ENV))
    if mode is not None:
        args.policy_mode = mode
        if mode in {POLICY_MODE_FAST, POLICY_MODE_LOCAL}:
            args.fast = True
            args.changed_only = True
        else:
            args.fast = False
            args.changed_only = False
        return
    if args.fast or args.changed_only:
        args.policy_mode = POLICY_MODE_FAST
    else:
        args.policy_mode = POLICY_MODE_FULL


def _normalize_section_governance_stage(raw: Optional[str]) -> Optional[str]:
    """Normalize section-governance stage aliases."""
    if not raw:
        return None
    value = raw.strip().lower()
    if not value:
        return None
    if value in {'warn', 'warning', 'warn-only', 'warning-only'}:
        return SECTION_GOVERNANCE_STAGE_WARN
    if value in {'changed', 'changed-only', 'delta'}:
        return SECTION_GOVERNANCE_STAGE_CHANGED
    if value in {'full', 'strict', 'blocking'}:
        return SECTION_GOVERNANCE_STAGE_FULL
    message = f'Invalid section governance stage {raw!r}. Use warn, changed, or full.'
    raise typer.BadParameter(message)


def _optional_env_text(name: str) -> Optional[str]:
    raw = get_env(name, default=None)
    if raw is None:
        return None
    return str(raw)


def _resolve_section_governance_stage(policy_mode: str) -> str:
    stage = _normalize_section_governance_stage(_optional_env_text(SECTION_GOVERNANCE_STAGE_ENV))
    if stage is not None:
        return stage
    if policy_mode in {POLICY_MODE_FAST, POLICY_MODE_LOCAL}:
        return SECTION_GOVERNANCE_STAGE_CHANGED
    return SECTION_GOVERNANCE_STAGE_FULL

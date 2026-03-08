"""Policy mode normalization and stage resolution."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace
from typing import Optional

from di_effect_stdlib.config.env import get_env
from di_effect_tooling.cli.runtime import typer
from scripts.run.policy.constants import POLICY_MODE_ENV
from scripts.run.policy.constants import POLICY_MODE_FAST
from scripts.run.policy.constants import POLICY_MODE_FULL
from scripts.run.policy.constants import POLICY_MODE_LOCAL
from scripts.run.policy.constants import POLICY_MODE_SCHEDULED
from scripts.run.policy.constants import SECTION_GOVERNANCE_STAGE_CHANGED
from scripts.run.policy.constants import SECTION_GOVERNANCE_STAGE_ENV
from scripts.run.policy.constants import SECTION_GOVERNANCE_STAGE_FULL
from scripts.run.policy.constants import SECTION_GOVERNANCE_STAGE_WARN

# ============================================================================
# Public API
# ============================================================================


def validate_list_mode(args: SimpleNamespace) -> None:
    """Validate list-mode CLI flags."""
    _validate_list_mode(args)


def normalize_policy_mode(raw: Optional[str]) -> Optional[str]:
    """Normalize policy mode aliases."""
    return _normalize_policy_mode(raw)


def apply_policy_mode(args: SimpleNamespace) -> None:
    """Apply mode defaults from CLI/env to args."""
    _apply_policy_mode(args)


def normalize_section_governance_stage(raw: Optional[str]) -> Optional[str]:
    """Normalize section-governance stage aliases."""
    return _normalize_section_governance_stage(raw)


def resolve_section_governance_stage(policy_mode: str) -> str:
    """Resolve governance stage with mode-aware defaults."""
    return _resolve_section_governance_stage(policy_mode)


# ============================================================================
# Helpers
# ============================================================================


def _validate_list_mode(args: SimpleNamespace) -> None:
    """Validate list-mode CLI flags."""
    if args.list_json and not args.list_gates:
        raise typer.BadParameter('--json requires --list.')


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


def _apply_policy_mode(args: SimpleNamespace) -> None:
    """Apply mode defaults from CLI/env to args."""
    mode = _normalize_policy_mode(args.policy_mode)
    if mode is None:
        mode = _normalize_policy_mode(get_env(POLICY_MODE_ENV, default=None))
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
    message = 'Invalid section governance stage {0!r}. Use warn, changed, or full.'.format(raw)
    raise typer.BadParameter(message)


def _resolve_section_governance_stage(policy_mode: str) -> str:
    """Resolve governance stage with mode-aware defaults."""
    stage = _normalize_section_governance_stage(
        get_env(SECTION_GOVERNANCE_STAGE_ENV, default=None)
    )
    if stage is not None:
        return stage
    if policy_mode in {POLICY_MODE_FAST, POLICY_MODE_LOCAL}:
        return SECTION_GOVERNANCE_STAGE_CHANGED
    return SECTION_GOVERNANCE_STAGE_FULL

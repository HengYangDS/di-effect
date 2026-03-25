"""Tool stack registry policy helpers.

Responsibility: Load the canonical tool stack posture registry from policy TOML.
Usage: Import constants in repo checks and discovery surfaces.
Boundary: Parse tracked policy only; no repository scanning here.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TOOL_STACK_POLICY_ALLOWED_PROOF_LANES',
    'TOOL_STACK_POLICY_ALLOWED_TIERS',
    'TOOL_STACK_REGISTRY',
    'TOOL_STACK_REGISTRY_POLICY_DEFAULT_PATH',
    'TOOL_STACK_REGISTRY_POLICY_ENV',
    'TOOL_STACK_REGISTRY_POLICY_PATH',
    'ToolStackRegistryEntry',
    'validate_tool_stack_registry',
]

# ============================================================================
# Types and Constants
# ============================================================================

TOOL_STACK_REGISTRY_POLICY_ENV = 'DI_EFFECT_TOOL_STACK_REGISTRY_POLICY_PATH'
TOOL_STACK_REGISTRY_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/tool_stack_registry.toml')
TOOL_STACK_REGISTRY_POLICY_PATH = TOOL_STACK_REGISTRY_POLICY_DEFAULT_PATH.as_posix()

TOOL_STACK_POLICY_ALLOWED_TIERS = ('primary', 'extended', 'exploratory')
TOOL_STACK_POLICY_ALLOWED_PROOF_LANES = ('default', 'scheduled', 'manual')

TOOL_STACK_REGISTRY: object


@frozen
class ToolStackRegistryEntry:
    """Tracked posture for one tool stack.

    Attributes:
        name (str): Registry key for the tool stack.
        area (str): Governance area the tool stack belongs to.
        tier (str): Support tier for the tool stack.
        proof_lane (str): Proof lane used to validate the tool stack.
        default_enabled (bool): Whether the tool stack is enabled by default.
        readme (str): Relative path to the stack README, when declared.
        compose (Tuple[str, ...]): Relative compose files owned by the stack.
    """

    name: str
    area: str
    tier: str
    proof_lane: str
    default_enabled: bool
    readme: str
    compose: Tuple[str, ...]


# ============================================================================
# Public API
# ============================================================================


def validate_tool_stack_registry(
    entries: Tuple[ToolStackRegistryEntry, ...],
) -> Tuple[str, ...]:
    """Return semantic posture issues for registry entries.

    Args:
        entries (Tuple[ToolStackRegistryEntry, ...]): Registry entries to validate.

    Returns:
        Tuple[str, ...]: Semantic posture issues discovered for the registry.
    """
    issues = []
    compose_owners = {}
    for entry in entries:
        if entry.tier == 'primary' and not entry.default_enabled:
            issues.append(f'primary stack `{entry.name}` must be default_enabled')
        if entry.tier == 'primary' and entry.proof_lane == 'manual':
            issues.append(f'primary stack `{entry.name}` must not use proof_lane `manual`')
        if entry.tier == 'exploratory' and entry.default_enabled:
            issues.append(f'exploratory stack `{entry.name}` must not be default_enabled')
        if entry.tier == 'exploratory' and entry.proof_lane != 'manual':
            issues.append(f'exploratory stack `{entry.name}` must use proof_lane `manual`')
        if entry.proof_lane == 'default' and not entry.default_enabled:
            issues.append(f'default proof stack `{entry.name}` must be default_enabled')
        if entry.proof_lane == 'default' and not entry.readme:
            issues.append(f'default proof stack `{entry.name}` must declare a readme path')
        for compose_path in entry.compose:
            owner = compose_owners.setdefault(compose_path, entry.name)
            if owner != entry.name:
                issues.append(
                    'stack `{0}` reuses compose path `{1}` already declared by `{2}`'.format(
                        entry.name,
                        compose_path,
                        owner,
                    )
                )
    return tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _as_string(
    raw: object,
    *,
    field: str,
    allow_empty: bool = False,
    normalize_paths: bool = False,
) -> str:
    """Return normalized string payload.

    Args:
        raw (object): Candidate string payload.
        field (str): Field label used in validation errors.
        allow_empty (bool): Whether an empty normalized value is permitted.
        normalize_paths (bool): Whether to normalize the payload as a relative path.

    Returns:
        str: Normalized string payload.

    Raises:
        TypeError: Raised when ``raw`` is not a string.
        ValueError: Raised when the normalized value is empty but required.
    """
    if not isinstance(raw, str):
        raise TypeError(f'Expected {field} str, got {type(raw).__name__}')
    value = normalize_rel_path(raw) if normalize_paths else raw.strip()
    if not value and not allow_empty:
        raise ValueError(f'{field} requires a non-empty string')
    return value


def _as_string_tuple(
    raw: object,
    *,
    field: str,
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    """Return normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.
        field (str): Field label used in validation errors.
        normalize_paths (bool): Whether to normalize each item as a relative path.

    Returns:
        Tuple[str, ...]: Normalized non-empty string values.

    Raises:
        TypeError: Raised when ``raw`` is not a list of strings.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected {field} list[str], got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected {field} list[str], got {type(item).__name__}')
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _as_entries(raw: object) -> Tuple[ToolStackRegistryEntry, ...]:
    """Return normalized registry entries.

    Args:
        raw (object): Candidate ``stack`` payload from the policy file.

    Returns:
        Tuple[ToolStackRegistryEntry, ...]: Normalized registry entries in source order.

    Raises:
        TypeError: Raised when the payload shape or field types are invalid.
        ValueError: Raised when semantic registry invariants are violated.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected stack list, got {type(raw).__name__}')
    entries = []
    seen_names = set()
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected stack list[dict], got {type(item).__name__}')
        name = _as_string(item.get('name', ''), field='stack.name')
        if name in seen_names:
            raise ValueError(f'Duplicate tool stack `{name}`')
        seen_names.add(name)
        area = _as_string(item.get('area', ''), field=f'stack[{name}].area')
        tier = _as_string(item.get('tier', ''), field=f'stack[{name}].tier')
        if tier not in TOOL_STACK_POLICY_ALLOWED_TIERS:
            allowed = ', '.join(TOOL_STACK_POLICY_ALLOWED_TIERS)
            raise ValueError(f'stack `{name}` tier must be one of: {allowed}')
        proof_lane = _as_string(
            item.get('proof_lane', ''),
            field=f'stack[{name}].proof_lane',
        )
        if proof_lane not in TOOL_STACK_POLICY_ALLOWED_PROOF_LANES:
            allowed = ', '.join(TOOL_STACK_POLICY_ALLOWED_PROOF_LANES)
            raise ValueError(f'stack `{name}` proof_lane must be one of: {allowed}')
        default_enabled = item.get('default_enabled')
        if not isinstance(default_enabled, bool):
            raise TypeError(
                f'stack `{name}` default_enabled must be bool, got {type(default_enabled).__name__}'
            )
        readme = _as_string(
            item.get('readme', ''),
            field=f'stack[{name}].readme',
            allow_empty=True,
            normalize_paths=True,
        )
        compose = _as_string_tuple(
            item.get('compose', []),
            field=f'stack[{name}].compose',
            normalize_paths=True,
        )
        entries.append(
            ToolStackRegistryEntry(
                name=name,
                area=area,
                tier=tier,
                proof_lane=proof_lane,
                default_enabled=default_enabled,
                readme=readme,
                compose=compose,
            )
        )
    return tuple(entries)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global TOOL_STACK_REGISTRY  # noqa: PLW0603
    TOOL_STACK_REGISTRY = _as_entries(payload['stack'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=TOOL_STACK_REGISTRY_POLICY_ENV,
    default_rel=TOOL_STACK_REGISTRY_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)

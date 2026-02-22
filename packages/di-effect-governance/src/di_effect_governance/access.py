"""Governance access control helpers.

Responsibility: Model access rules and evaluation helpers.
Usage: Use for governance policy checks.
Boundary: Does not integrate with identity providers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AccessDecision',
    'AccessPolicy',
    'AccessRule',
    'evaluate_access',
    'resolve_access_context',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class AccessRule:
    """Single access control rule."""

    allow: bool
    roles: Tuple[str, ...] = field(factory=tuple)
    tiers: Tuple[str, ...] = field(factory=tuple)
    classifications: Tuple[str, ...] = field(factory=tuple)
    regions: Tuple[str, ...] = field(factory=tuple)
    envs: Tuple[str, ...] = field(factory=tuple)
    reason: Optional[str] = None

    def __attrs_post_init__(self) -> None:
        """Normalize rule fields."""
        object.__setattr__(self, 'roles', _normalize_seq(self.roles, field_name='roles'))
        object.__setattr__(self, 'tiers', _normalize_seq(self.tiers, field_name='tiers'))
        object.__setattr__(
            self,
            'classifications',
            _normalize_seq(self.classifications, field_name='classifications'),
        )
        object.__setattr__(self, 'regions', _normalize_seq(self.regions, field_name='regions'))
        object.__setattr__(self, 'envs', _normalize_seq(self.envs, field_name='envs'))
        if self.reason is not None:
            object.__setattr__(self, 'reason', normalize_non_empty_str(self.reason, field='reason'))

    def matches(
        self,
        *,
        role: Optional[str],
        tier: Optional[str],
        classification: Optional[str],
        region: Optional[str],
        env: Optional[str],
    ) -> bool:
        """Check whether the rule matches the provided context.

        Args:
            role: Role identifier.
            tier: Tier identifier.
            classification: Classification label.
            region: Region label.
            env: Environment identifier.

        Returns:
            True if the rule matches, otherwise False.
        """
        if self.roles and (role is None or role not in self.roles):
            return False
        if self.tiers and (tier is None or tier not in self.tiers):
            return False
        if self.classifications and (
            classification is None or classification not in self.classifications
        ):
            return False
        if self.regions and (region is None or region not in self.regions):
            return False
        return not (self.envs and (env is None or env not in self.envs))


@frozen
class AccessDecision:
    """Result of an access policy evaluation."""

    allowed: bool
    rule: Optional[AccessRule] = None
    reason: Optional[str] = None


class AccessPolicy:
    """Access policy with ordered allow/deny rules."""

    def __init__(
        self,
        *,
        allow: Sequence[AccessRule] = (),
        deny: Sequence[AccessRule] = (),
        default_allow: bool = False,
    ) -> None:
        """Initialize an access policy.

        Args:
            allow: Ordered allow rules.
            deny: Ordered deny rules.
            default_allow: Default decision when no rule matches.
        """
        self._allow = tuple(allow)
        self._deny = tuple(deny)
        self._default_allow = bool(default_allow)

    def evaluate(
        self,
        *,
        role: Optional[str] = None,
        tier: Optional[str] = None,
        classification: Optional[str] = None,
        region: Optional[str] = None,
        env: Optional[str] = None,
    ) -> AccessDecision:
        """Evaluate access against policy rules.

        Args:
            role: Role identifier.
            tier: Tier identifier.
            classification: Classification label.
            region: Region label.
            env: Environment identifier.

        Returns:
            Access decision.
        """
        for rule in self._deny:
            if rule.matches(
                role=role, tier=tier, classification=classification, region=region, env=env
            ):
                return AccessDecision(False, rule=rule, reason=rule.reason or 'denied')
        for rule in self._allow:
            if rule.matches(
                role=role, tier=tier, classification=classification, region=region, env=env
            ):
                return AccessDecision(True, rule=rule, reason=rule.reason or 'allowed')
        return AccessDecision(
            self._default_allow, reason='default_allow' if self._default_allow else 'default_deny'
        )


def resolve_access_context(metadata: Mapping[str, object]) -> Mapping[str, Optional[str]]:
    """Resolve tier/classification/region fields from metadata."""
    if not isinstance(metadata, Mapping):
        raise TypeError('metadata must be a mapping')
    tier = metadata.get('catalog.tier')
    classification = metadata.get('governance.classification')
    region = metadata.get('governance.region')
    return {
        'tier': str(tier) if tier is not None else None,
        'classification': str(classification) if classification is not None else None,
        'region': str(region) if region is not None else None,
    }


def evaluate_access(
    policy: AccessPolicy,
    *,
    metadata: Mapping[str, object],
    role: Optional[str] = None,
    env: Optional[str] = None,
) -> AccessDecision:
    """Evaluate access for a role/env against pipeline metadata."""
    context = resolve_access_context(metadata)
    return policy.evaluate(
        role=role,
        tier=context.get('tier'),
        classification=context.get('classification'),
        region=context.get('region'),
        env=env,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_seq(values: Sequence[str], *, field_name: str) -> Tuple[str, ...]:
    """Normalize seq."""
    return tuple(normalize_non_empty_str(value, field=field_name) for value in values)

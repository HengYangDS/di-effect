"""Declarative policy list and its compilation to native grants.

Responsibility: define the Git policy list (subject, team, actions, resource, conditions,
obligations)
and compile it once to each native owner's grant list.
Usage: import from governance projections, gateway and focused tests.
Boundary: declaration and projection only; no runtime policy decision point and no provider client.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from datetime import datetime
from types import MappingProxyType

from attrs import field
from attrs import frozen

from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Types and Constants
# ============================================================================

ACTIONS = ("discover", "read", "write", "export", "correct", "approve", "waive", "administer")
NATIVE_OWNERS = (
    "catalog",
    "storage",
    "kubernetes",
    "openmetadata",
    "orchestrator",
    "gateway",
    "audit",
)
CONDITION_KEYS = ("purpose", "environment", "region", "classification", "licence", "expires_at")
_RULE_KEYS = (
    "rule_id",
    "subject",
    "team",
    "actions",
    "resource",
    "conditions",
    "obligations",
)

__all__ = (
    "ACTIONS",
    "CONDITION_KEYS",
    "NATIVE_OWNERS",
    "Grant",
    "NativeGrants",
    "PolicyList",
    "PolicyRule",
    "compile_grants",
)

# ============================================================================
# Public API
# ============================================================================


def _text(value: object, name: str) -> str:
    """Return non-empty stripped text or refuse the value."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def _text_sequence(value: object, name: str, *, allow_empty: bool = False) -> tuple[str, ...]:
    """Return a normalized text sequence or refuse the value."""
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise TypeError(f"{name} must be a sequence of strings")
    items = tuple(_text(item, name) for item in value)
    if not items and not allow_empty:
        raise ValueError(f"{name} must not be empty")
    return items


@frozen
class PolicyRule:
    """One declarative rule: who may do which actions on which resource under which conditions."""

    rule_id: str
    subject: str
    team: str
    actions: tuple[str, ...] = field(converter=lambda value: _text_sequence(value, "actions"))
    resource: str = ""
    conditions: Mapping[str, object] = field(factory=dict)
    obligations: tuple[str, ...] = field(
        default=(), converter=lambda value: _text_sequence(value, "obligations", allow_empty=True)
    )

    def __attrs_post_init__(self) -> None:
        """Validate the rule."""
        object.__setattr__(self, "rule_id", normalize_non_empty_str(self.rule_id, field="rule_id"))
        object.__setattr__(self, "subject", _text(self.subject, "subject"))
        object.__setattr__(self, "team", _text(self.team, "team"))
        object.__setattr__(self, "resource", _text(self.resource, "resource"))
        unknown = tuple(action for action in self.actions if action not in ACTIONS)
        if unknown:
            raise ValueError(f"unknown action {unknown[0]!r}; expected one of {', '.join(ACTIONS)}")
        if len(set(self.actions)) != len(self.actions):
            raise ValueError("actions must not repeat")
        if not isinstance(self.conditions, Mapping):
            raise TypeError("conditions must be a mapping")
        bad_keys = tuple(key for key in self.conditions if key not in CONDITION_KEYS)
        if bad_keys:
            raise ValueError(
                f"unknown condition {bad_keys[0]!r}; expected one of {', '.join(CONDITION_KEYS)}"
            )
        expires_at = self.conditions.get("expires_at")
        if expires_at is not None:
            try:
                datetime.fromisoformat(str(expires_at))
            except ValueError as exc:
                raise ValueError("expires_at must be an ISO-8601 timestamp") from exc
        object.__setattr__(self, "conditions", MappingProxyType(dict(self.conditions)))

    def to_payload(self) -> Mapping[str, object]:
        """Return a deterministic payload."""
        return {
            "rule_id": self.rule_id,
            "subject": self.subject,
            "team": self.team,
            "actions": self.actions,
            "resource": self.resource,
            "conditions": dict(self.conditions),
            "obligations": self.obligations,
        }

    @classmethod
    def from_payload(cls, payload: Mapping[str, object]) -> PolicyRule:
        """Build one rule from its payload, refusing unknown keys and malformed values."""
        if not isinstance(payload, Mapping):
            raise TypeError("policy rule payload must be a mapping")
        unknown = sorted(set(payload) - set(_RULE_KEYS))
        if unknown:
            raise ValueError(f"unknown policy rule key {unknown[0]!r}")
        actions = payload.get("actions")
        if isinstance(actions, (str, bytes)) or not isinstance(actions, Sequence):
            raise TypeError("actions must be a sequence of strings")
        obligations = payload.get("obligations", ())
        if isinstance(obligations, (str, bytes)) or not isinstance(obligations, Sequence):
            raise TypeError("obligations must be a sequence of strings")
        conditions = payload.get("conditions", {})
        if not isinstance(conditions, Mapping):
            raise TypeError("conditions must be a mapping")
        return cls(
            rule_id=_text(payload.get("rule_id"), "rule_id"),
            subject=_text(payload.get("subject"), "subject"),
            team=_text(payload.get("team"), "team"),
            actions=tuple(_text(action, "actions") for action in actions),
            resource=_text(payload.get("resource"), "resource"),
            conditions=dict(conditions),
            obligations=tuple(_text(item, "obligations") for item in obligations),
        )


@frozen
class PolicyList:
    """The versioned policy list in Git; it is the one source every native grant derives from."""

    version: str
    rules: tuple[PolicyRule, ...] = field(converter=tuple)

    def __attrs_post_init__(self) -> None:
        """Validate the version and unique rule ids."""
        object.__setattr__(self, "version", normalize_non_empty_str(self.version, field="version"))
        rules = tuple(self.rules)
        if any(not isinstance(rule, PolicyRule) for rule in rules):
            raise TypeError("rules must be PolicyRule declarations")
        ids = [rule.rule_id for rule in rules]
        if len(set(ids)) != len(ids):
            raise ValueError("rule_id must be unique in the policy list")
        object.__setattr__(self, "rules", rules)

    def to_payload(self) -> Mapping[str, object]:
        """Return a deterministic payload."""
        return {
            "version": self.version,
            "rules": tuple(rule.to_payload() for rule in self.rules),
        }

    @classmethod
    def from_payload(cls, payload: Mapping[str, object]) -> PolicyList:
        """Build one policy list from its payload, refusing unknown keys and malformed rules."""
        if not isinstance(payload, Mapping):
            raise TypeError("policy list payload must be a mapping")
        unknown = sorted(set(payload) - {"version", "rules"})
        if unknown:
            raise ValueError(f"unknown policy list key {unknown[0]!r}")
        rules = payload.get("rules")
        if isinstance(rules, (str, bytes)) or not isinstance(rules, Sequence):
            raise TypeError("rules must be a sequence of rule mappings")
        return cls(
            version=_text(payload.get("version"), "version"),
            rules=tuple(PolicyRule.from_payload(rule) for rule in rules),
        )


@frozen
class Grant:
    """One native grant projected from one rule for one native owner."""

    owner: str
    rule_id: str
    subject: str
    team: str
    action: str
    resource: str
    conditions: Mapping[str, object]
    obligations: tuple[str, ...]

    def to_payload(self) -> Mapping[str, object]:
        """Return a deterministic payload."""
        return {
            "owner": self.owner,
            "rule_id": self.rule_id,
            "subject": self.subject,
            "team": self.team,
            "action": self.action,
            "resource": self.resource,
            "conditions": dict(self.conditions),
            "obligations": self.obligations,
        }


@frozen
class NativeGrants:
    """Grants per native owner compiled from one policy list."""

    version: str
    by_owner: Mapping[str, tuple[Grant, ...]]

    def for_owner(self, owner: str) -> tuple[Grant, ...]:
        """Return one native owner's grants."""
        return self.by_owner.get(owner, ())

    def to_payload(self) -> Mapping[str, object]:
        """Return a deterministic payload."""
        return {
            "version": self.version,
            "owners": {
                owner: tuple(grant.to_payload() for grant in grants)
                for owner, grants in self.by_owner.items()
            },
        }


def compile_grants(policy: PolicyList) -> NativeGrants:
    """Compile the policy list to every native owner; one grant per rule, action and owner."""
    by_owner: dict[str, tuple[Grant, ...]] = {}
    for owner in NATIVE_OWNERS:
        by_owner[owner] = tuple(
            Grant(
                owner=owner,
                rule_id=rule.rule_id,
                subject=rule.subject,
                team=rule.team,
                action=action,
                resource=rule.resource,
                conditions=dict(rule.conditions),
                obligations=rule.obligations,
            )
            for rule in policy.rules
            for action in rule.actions
        )
    return NativeGrants(version=policy.version, by_owner=by_owner)

"""Minimal agent read gateway and controlled writer admission.

Responsibility: answer which tables a principal may read, refuse direct bucket reads and admit a
prefix-only write from the controlled writer's service account.
Usage: import from the governance guide and focused tests.
Boundary: a small enforcement point over the compiled policy list; no query execution, no masking
engine and no runtime general-purpose policy decision point.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from datetime import UTC
from datetime import datetime

from attrs import frozen

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_governance.identity.principals import Principal
from di_effect_governance.policy.declaration import PolicyList

# ============================================================================
# Types and Constants
# ============================================================================

READ_MODES = ("final", "provisional", "as_of", "pinned", "audit")
_DIRECT_PATH_SCHEMES = ("s3://", "gs://", "oss://", "abfs://", "abfss://", "file://", "/")

# ============================================================================
# Public API
# ============================================================================


class AccessDeniedError(PermissionError):
    """A principal asked for an access path the policy list or the writer boundary refuses."""


@frozen
class GatewayRead:
    """One admitted gateway read: table, read mode and the policy version that allowed it."""

    table: str
    read_mode: str
    purpose: str
    policy_version: str


@frozen
class ControlledWriter:
    """The one writer of a catalog: a service account under one prefix, with no other path."""

    catalog: str
    prefix: str
    service_account: str

    def __attrs_post_init__(self) -> None:
        """Validate the writer declaration."""
        object.__setattr__(self, "catalog", normalize_non_empty_str(self.catalog, field="catalog"))
        prefix = normalize_non_empty_str(self.prefix, field="prefix").rstrip("/")
        object.__setattr__(self, "prefix", _normalize_path(prefix, "prefix"))
        object.__setattr__(
            self,
            "service_account",
            normalize_non_empty_str(self.service_account, field="service_account"),
        )

    def admit_write(self, principal: Principal, target: str) -> str:
        """Admit a write only from the writer's service account inside the declared prefix."""
        path = _normalize_path(target, "target")
        if principal.kind != "service_account" or principal.subject != self.service_account:
            raise AccessDeniedError(
                f"only the controlled writer service account may write catalog {self.catalog}"
            )
        if not (path == self.prefix or path.startswith(f"{self.prefix}/")):
            raise AccessDeniedError(
                f"write target {path!r} is outside the prefix {self.prefix!r} of {self.catalog}"
            )
        return path


@frozen
class AgentReadGateway:
    """The minimal gateway between a reader and the lake's tables."""

    policy: PolicyList
    at: datetime | None = None

    def visible_tables(
        self,
        principal: Principal,
        *,
        purpose: str,
        candidates: tuple[str, ...] | list[str],
    ) -> tuple[str, ...]:
        """Return the candidate tables the principal may discover or read for the purpose."""
        wanted_purpose = normalize_non_empty_str(purpose, field="purpose").strip()
        allowed = {
            rule.resource
            for rule in self.policy.rules
            if _rule_admits(
                rule,
                principal,
                purpose=wanted_purpose,
                actions=("read", "discover"),
                at=self._at(),
            )
        }
        return tuple(table for table in candidates if table in allowed)

    def read(
        self,
        principal: Principal,
        *,
        table: str,
        purpose: str,
        read_mode: str = "final",
        direct_bucket_uri: str | None = None,
    ) -> GatewayRead:
        """Admit one read of a table; a direct bucket read is always refused."""
        if direct_bucket_uri is not None:
            raise AccessDeniedError(
                "a direct bucket read is refused; read through the gateway with a reader identity"
            )
        if read_mode not in READ_MODES:
            raise ValueError(
                f"read_mode must be one of {', '.join(READ_MODES)} (got {read_mode!r})"
            )
        name = normalize_non_empty_str(table, field="table").strip()
        wanted_purpose = normalize_non_empty_str(purpose, field="purpose").strip()
        allowed = any(
            _rule_admits(
                rule,
                principal,
                purpose=wanted_purpose,
                actions=("read",),
                at=self._at(),
            )
            and rule.resource == name
            for rule in self.policy.rules
        )
        if not allowed:
            raise AccessDeniedError(
                f"{principal.subject} may not read {name} for purpose {wanted_purpose!r}"
            )
        return GatewayRead(
            table=name,
            read_mode=read_mode,
            purpose=wanted_purpose,
            policy_version=self.policy.version,
        )

    def _at(self) -> datetime:
        """Return the instant the gateway evaluates rule expiry against."""
        if self.at is None:
            return datetime.now(UTC)
        return self.at if self.at.tzinfo is not None else self.at.replace(tzinfo=UTC)


def refuse_direct_bucket_read(uri: str) -> None:
    """Refuse an object-storage or local path read outside the gateway."""
    text = normalize_non_empty_str(uri, field="uri")
    if text.startswith(_DIRECT_PATH_SCHEMES):
        raise AccessDeniedError(
            "a direct bucket read is refused; read through the gateway with a reader identity"
        )
    raise AccessDeniedError("only the gateway may read the lake; a direct path is refused")


def _normalize_path(value: object, name: str) -> str:
    """Return a relative path with no empty, ``.`` or ``..`` segment, or refuse the value."""
    text = normalize_non_empty_str(value, field=name).strip()
    segments = text.split("/")
    if any(segment in ("", ".", "..") for segment in segments):
        raise ValueError(f"{name} must be a relative path without empty, '.' or '..' segments")
    return text


def _subject_matches(rule_subject: str, principal: Principal) -> bool:
    """Return whether a rule subject names the principal (``*`` means any subject)."""
    return rule_subject in ("*", principal.subject)


def _rule_admits(
    rule: object,
    principal: Principal,
    *,
    purpose: str,
    actions: tuple[str, ...],
    at: datetime,
) -> bool:
    """Return whether a rule admits the principal's team, subject, purpose and action."""
    conditions = getattr(rule, "conditions", {})
    return (
        getattr(rule, "team", "") == principal.team
        and _subject_matches(getattr(rule, "subject", ""), principal)
        and bool(set(getattr(rule, "actions", ())) & set(actions))
        and _purpose_allowed(conditions, purpose)
        and _not_expired(conditions, at)
    )


def _not_expired(conditions: Mapping[str, object], at: datetime) -> bool:
    """Return whether a rule without ``expires_at`` or with a future expiry is active."""
    expires_at = conditions.get("expires_at")
    if expires_at is None:
        return True
    moment = datetime.fromisoformat(str(expires_at))
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return at <= moment


def _purpose_allowed(conditions: Mapping[str, object], purpose: str) -> bool:
    """Return whether a rule's purpose condition admits the purpose; absent allows all."""
    allowed = conditions.get("purpose")
    if allowed is None:
        return True
    if isinstance(allowed, str):
        return allowed == purpose
    if isinstance(allowed, Sequence):
        return purpose in tuple(str(item) for item in allowed)
    return False

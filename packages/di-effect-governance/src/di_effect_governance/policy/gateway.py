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
from di_effect_governance.policy.audit import READ_MODES
from di_effect_governance.policy.audit import AuditLog
from di_effect_governance.policy.audit import build_audit_record
from di_effect_governance.policy.declaration import PolicyList

# ============================================================================
# Types and Constants
# ============================================================================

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
    """The one writer of a catalog: a service account under one prefix, for one purpose.

    It declares the purpose and policy version its write decisions are recorded under, and with
    an ``audit`` log it records one closed audit record for every decision.
    """

    catalog: str
    prefix: str
    service_account: str
    purpose: str
    policy_version: str
    audit: AuditLog | None = None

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
        object.__setattr__(self, "purpose", normalize_non_empty_str(self.purpose, field="purpose"))
        object.__setattr__(
            self,
            "policy_version",
            normalize_non_empty_str(self.policy_version, field="policy_version"),
        )

    def admit_write(self, principal: Principal, target: str) -> str:
        """Admit a write only from the writer's service account inside the declared prefix."""
        path = _normalize_path(target, "target")
        if principal.kind != "service_account" or principal.subject != self.service_account:
            _record_decision(
                self.audit,
                principal,
                action="write",
                resource_type="catalog",
                purpose=self.purpose,
                policy_version=self.policy_version,
                decision="deny",
                dataset_id=self.catalog,
                physical_binding=path,
                reason_code="not_writer_account",
            )
            raise AccessDeniedError(
                f"only the controlled writer service account may write catalog {self.catalog}"
            )
        if not (path == self.prefix or path.startswith(f"{self.prefix}/")):
            _record_decision(
                self.audit,
                principal,
                action="write",
                resource_type="catalog",
                purpose=self.purpose,
                policy_version=self.policy_version,
                decision="deny",
                dataset_id=self.catalog,
                physical_binding=path,
                reason_code="outside_prefix",
            )
            raise AccessDeniedError(
                f"write target {path!r} is outside the prefix {self.prefix!r} of {self.catalog}"
            )
        _record_decision(
            self.audit,
            principal,
            action="write",
            resource_type="catalog",
            purpose=self.purpose,
            policy_version=self.policy_version,
            decision="allow",
            dataset_id=self.catalog,
            physical_binding=path,
        )
        return path


@frozen
class AgentReadGateway:
    """The minimal gateway between a reader and the lake's tables.

    With an ``audit`` log it records one closed audit record for every read decision.
    """

    policy: PolicyList
    at: datetime | None = None
    audit: AuditLog | None = None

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
        """Admit one read of a table; a direct bucket read is always refused and audited."""
        if read_mode not in READ_MODES:
            raise ValueError(
                f"read_mode must be one of {', '.join(READ_MODES)} (got {read_mode!r})"
            )
        name = normalize_non_empty_str(table, field="table").strip()
        wanted_purpose = normalize_non_empty_str(purpose, field="purpose").strip()
        if direct_bucket_uri is not None:
            self._record(
                principal,
                table=name,
                purpose=wanted_purpose,
                read_mode=read_mode,
                decision="deny",
                reason_code="direct_bucket_read",
            )
            raise AccessDeniedError(
                "a direct bucket read is refused; read through the gateway with a reader identity"
            )
        matched = next(
            (
                rule
                for rule in self.policy.rules
                if _rule_admits(
                    rule,
                    principal,
                    purpose=wanted_purpose,
                    actions=("read",),
                    at=self._at(),
                )
                and rule.resource == name
            ),
            None,
        )
        if matched is None:
            self._record(
                principal,
                table=name,
                purpose=wanted_purpose,
                read_mode=read_mode,
                decision="deny",
                reason_code="access_denied",
            )
            raise AccessDeniedError(
                f"{principal.subject} may not read {name} for purpose {wanted_purpose!r}"
            )
        self._record(
            principal,
            table=name,
            purpose=wanted_purpose,
            read_mode=read_mode,
            decision="allow",
            matched_rule_id=matched.rule_id,
        )
        return GatewayRead(
            table=name,
            read_mode=read_mode,
            purpose=wanted_purpose,
            policy_version=self.policy.version,
        )

    def _record(
        self,
        principal: Principal,
        *,
        table: str,
        purpose: str,
        read_mode: str,
        decision: str,
        matched_rule_id: str | None = None,
        reason_code: str | None = None,
    ) -> None:
        """Record one closed read decision in the audit log, when the gateway has one."""
        _record_decision(
            self.audit,
            principal,
            action="read",
            resource_type="table",
            purpose=purpose,
            policy_version=self.policy.version,
            decision=decision,
            read_mode=read_mode,
            dataset_id=table,
            matched_rule_id=matched_rule_id,
            reason_code=reason_code,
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


def _record_decision(  # noqa: PLR0913
    audit: AuditLog | None,
    principal: Principal,
    *,
    action: str,
    resource_type: str,
    purpose: str,
    policy_version: str,
    decision: str,
    read_mode: str | None = None,
    dataset_id: str | None = None,
    physical_binding: str | None = None,
    matched_rule_id: str | None = None,
    reason_code: str | None = None,
) -> None:
    """Record one closed access decision in the audit log, when the boundary has one."""
    if audit is None:
        return
    audit.record(
        build_audit_record(
            subject=principal.subject,
            team=principal.team,
            actor=principal.actor,
            acting_on_behalf_of=principal.on_behalf_of,
            auth_method=principal.auth_method,
            purpose=purpose,
            policy_version=policy_version,
            read_mode=read_mode,
            input_pins=(),
            action=action,
            resource_type=resource_type,
            dataset_id=dataset_id,
            physical_binding=physical_binding,
            decision=decision,
            matched_rule_id=matched_rule_id,
            reason_code=reason_code,
        )
    )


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
    if any(key not in _EVALUATED_CONDITIONS for key in conditions):
        return False
    return (
        getattr(rule, "team", "") == principal.team
        and _subject_matches(getattr(rule, "subject", ""), principal)
        and bool(set(getattr(rule, "actions", ())) & set(actions))
        and _purpose_allowed(conditions, purpose)
        and _not_expired(conditions, at)
    )


_EVALUATED_CONDITIONS = frozenset(("purpose", "expires_at"))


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

"""Audit event helpers.

Responsibility: normalize the minimal audit record and the legacy audit payload for governance.
Usage: use the closed ``AuditEvent`` for the append-only audit schema and the filters that find
events by subject, actor, purpose, policy version, read mode and pin vector.
Boundary: builds, filters and keeps an append-only log of records; does not ship them to an
external audit sink and holds no raw row values.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import threading
import uuid
from collections.abc import Mapping
from collections.abc import Sequence
from datetime import UTC
from datetime import datetime
from pathlib import Path

from attrs import field
from attrs import frozen

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_governance.catalog.assets import DataAssetRef
from di_effect_stdlib.runtime.time import utc_now

# ============================================================================
# Types and Constants
# ============================================================================

DECISIONS = ("allow", "deny")
READ_MODES = ("final", "provisional", "as_of", "pinned", "audit")

# ============================================================================
# Public API
# ============================================================================


def _matches(filter_value: str | None, value: str | None) -> bool:
    """Return whether an absent or blank filter matches, or the stripped filter equals the value."""
    if filter_value is None or not filter_value.strip():
        return True
    return value == filter_value.strip()


def _optional_text(value: object, name: str) -> str | None:
    """Return optional stripped text."""
    if value is None:
        return None
    return _text(value, name)


def _pin_catalog(value: object) -> str:
    """Return a pin catalog name or refuse the value."""
    return _text(value, "catalog")


def _snapshot_id(value: object) -> int:
    """Return a non-negative integer snapshot id or refuse the value."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("snapshot_id must be an integer")
    if value < 0:
        raise ValueError("snapshot_id must be non-negative")
    return value


@frozen
class PinRef:
    """One entry of the input pin vector: a catalog snapshot a run read."""

    catalog: str = field(converter=_pin_catalog)
    snapshot_id: int = field(converter=_snapshot_id)

    def to_payload(self) -> Mapping[str, object]:
        """Return a deterministic payload."""
        return {"catalog": self.catalog, "snapshot_id": self.snapshot_id}


def build_audit_event(
    action: str,
    *,
    actor: object,
    asset: object,
    run_id: str | None = None,
    ir: Mapping[str, object] | None = None,
    metadata: Mapping[str, object] | None = None,
    timestamp: str | None = None,
) -> Mapping[str, object]:
    """Build a minimal audit event payload."""
    payload: dict[str, object] = {
        "action": normalize_non_empty_str(action, field="action"),
        "actor": _normalize_actor(actor),
        "asset": _normalize_asset(asset),
        "timestamp": timestamp or _utc_iso(),
    }
    if run_id:
        payload["run_id"] = normalize_non_empty_str(run_id, field="run_id")
    if ir:
        payload["ir"] = dict(ir)
    if metadata:
        payload["metadata"] = dict(metadata)
    return payload


@frozen
class AuditEvent:
    """The closed audit record; it carries identity, purpose, policy version, read mode and pins.

    It has a fixed field set and no free-form payload, so raw row values cannot enter it. The
    read mode belongs to a read record: required for a read, absent for any other action.
    """

    event_id: str
    occurred_at: str
    recorded_at: str
    subject: str
    team: str
    actor: str | None
    acting_on_behalf_of: str | None
    auth_method: str
    action: str
    resource_type: str
    dataset_id: str | None
    physical_binding: str | None
    alias: str | None
    alias_version: str | None
    run_id: str | None
    pipeline_ir_hash: str | None
    code_version: str | None
    parameters_digest: str | None
    input_pins: tuple[PinRef, ...]
    output_snapshot: int | None
    read_mode: str | None
    knowledge_cutoff: str | None
    purpose: str
    environment: str | None
    region: str | None
    decision: str
    policy_version: str
    matched_rule_id: str | None
    obligations: tuple[str, ...]
    result: str | None
    reason_code: str | None
    approval_id: str | None
    exception_id: str | None

    def __attrs_post_init__(self) -> None:
        """Validate the closed record."""
        if self.decision not in DECISIONS:
            raise ValueError(f"decision must be one of {', '.join(DECISIONS)}")
        _validate_read_mode(self.action, self.read_mode)
        pins = tuple(self.input_pins)
        if any(not isinstance(pin, PinRef) for pin in pins):
            raise TypeError("input_pins must be PinRef entries")
        if len(set(pins)) != len(pins):
            raise ValueError("input_pins must not repeat a pin")
        object.__setattr__(
            self, "input_pins", tuple(sorted(pins, key=lambda pin: (pin.catalog, pin.snapshot_id)))
        )
        obligations = tuple(self.obligations)
        if any(not isinstance(item, str) or not item.strip() for item in obligations):
            raise ValueError("obligations must be non-empty strings")
        object.__setattr__(self, "obligations", obligations)
        for name in (
            "event_id",
            "occurred_at",
            "recorded_at",
            "subject",
            "team",
            "action",
            "resource_type",
            "purpose",
            "policy_version",
            "auth_method",
        ):
            object.__setattr__(self, name, _text(getattr(self, name), name))
        for name in ("actor", "acting_on_behalf_of"):
            object.__setattr__(self, name, _optional_text(getattr(self, name), name))

    def to_payload(self) -> Mapping[str, object]:
        """Return a deterministic payload; tuple fields become lists."""
        return {
            "event_id": self.event_id,
            "occurred_at": self.occurred_at,
            "recorded_at": self.recorded_at,
            "subject": self.subject,
            "team": self.team,
            "actor": self.actor,
            "acting_on_behalf_of": self.acting_on_behalf_of,
            "auth_method": self.auth_method,
            "action": self.action,
            "resource_type": self.resource_type,
            "dataset_id": self.dataset_id,
            "physical_binding": self.physical_binding,
            "alias": self.alias,
            "alias_version": self.alias_version,
            "run_id": self.run_id,
            "pipeline_ir_hash": self.pipeline_ir_hash,
            "code_version": self.code_version,
            "parameters_digest": self.parameters_digest,
            "input_pins": [pin.to_payload() for pin in self.input_pins],
            "output_snapshot": self.output_snapshot,
            "read_mode": self.read_mode,
            "knowledge_cutoff": self.knowledge_cutoff,
            "purpose": self.purpose,
            "environment": self.environment,
            "region": self.region,
            "decision": self.decision,
            "policy_version": self.policy_version,
            "matched_rule_id": self.matched_rule_id,
            "obligations": list(self.obligations),
            "result": self.result,
            "reason_code": self.reason_code,
            "approval_id": self.approval_id,
            "exception_id": self.exception_id,
        }


def build_audit_record(  # noqa: PLR0913
    *,
    subject: str,
    team: str,
    actor: str | None,
    purpose: str,
    policy_version: str,
    input_pins: Sequence[PinRef],
    read_mode: str | None = None,
    action: str,
    resource_type: str,
    decision: str,
    auth_method: str = "oidc",
    acting_on_behalf_of: str | None = None,
    dataset_id: str | None = None,
    physical_binding: str | None = None,
    alias: str | None = None,
    alias_version: str | None = None,
    run_id: str | None = None,
    pipeline_ir_hash: str | None = None,
    code_version: str | None = None,
    parameters_digest: str | None = None,
    output_snapshot: int | None = None,
    knowledge_cutoff: str | None = None,
    environment: str | None = None,
    region: str | None = None,
    matched_rule_id: str | None = None,
    obligations: Sequence[str] = (),
    result: str | None = None,
    reason_code: str | None = None,
    approval_id: str | None = None,
    exception_id: str | None = None,
    event_id: str | None = None,
    occurred_at: str | None = None,
    recorded_at: str | None = None,
) -> AuditEvent:
    """Build one closed audit record with the required identity, purpose and pin fields."""
    now = datetime.now(UTC).isoformat()
    return AuditEvent(
        event_id=event_id or uuid.uuid4().hex,
        occurred_at=occurred_at or now,
        recorded_at=recorded_at or now,
        subject=subject,
        team=team,
        actor=actor,
        acting_on_behalf_of=acting_on_behalf_of,
        auth_method=auth_method,
        action=action,
        resource_type=resource_type,
        dataset_id=dataset_id,
        physical_binding=physical_binding,
        alias=alias,
        alias_version=alias_version,
        run_id=run_id,
        pipeline_ir_hash=pipeline_ir_hash,
        code_version=code_version,
        parameters_digest=parameters_digest,
        input_pins=tuple(input_pins),
        output_snapshot=output_snapshot,
        read_mode=read_mode,
        knowledge_cutoff=knowledge_cutoff,
        purpose=purpose,
        environment=environment,
        region=region,
        decision=decision,
        policy_version=policy_version,
        matched_rule_id=matched_rule_id,
        obligations=tuple(obligations),
        result=result,
        reason_code=reason_code,
        approval_id=approval_id,
        exception_id=exception_id,
    )


def find_audit_records(
    records: Sequence[AuditEvent],
    *,
    subject: str | None = None,
    team: str | None = None,
    actor: str | None = None,
    purpose: str | None = None,
    policy_version: str | None = None,
    read_mode: str | None = None,
    pins: Sequence[PinRef] | None = None,
) -> tuple[AuditEvent, ...]:
    """Return the records matching every given filter; ``pins`` matches the whole pin vector."""
    wanted_pins = (
        tuple(sorted((pins or ()), key=lambda pin: (pin.catalog, pin.snapshot_id)))
        if pins is not None
        else None
    )
    return tuple(
        record
        for record in records
        if _matches(subject, record.subject)
        and _matches(team, record.team)
        and _matches(actor, record.actor)
        and _matches(purpose, record.purpose)
        and _matches(policy_version, record.policy_version)
        and _matches(read_mode, record.read_mode)
        and (wanted_pins is None or record.input_pins == wanted_pins)
    )


class AuditLog:
    """Append-only log of closed audit records: in memory, or in a JSON-lines file.

    Without a path the records stay in memory and ``find`` filters them. With a path each record
    is one JSON line appended to that file and nothing stays in memory: the file is the log. A
    failed append raises, leaves no record and truncates any partial line back, so a caller can
    refuse the audited action.
    """

    def __init__(self, path: Path | None = None) -> None:
        """Keep records in memory, or append each one as a JSON line to ``path``."""
        self._path = path
        self._records: list[AuditEvent] = []
        self._lock = threading.Lock()

    def record(self, event: AuditEvent) -> None:
        """Append one record, or raise when its JSON line cannot be written."""
        with self._lock:
            if self._path is None:
                self._records.append(event)
                return
            line = (json.dumps(event.to_payload(), sort_keys=True) + "\n").encode("utf-8")
            with self._path.open("ab") as stream:
                size = stream.tell()
                try:
                    stream.write(line)
                    stream.flush()
                except OSError:
                    stream.truncate(size)
                    raise

    @property
    def records(self) -> tuple[AuditEvent, ...]:
        """Return the in-memory records, oldest first; empty when the log is a file."""
        with self._lock:
            return tuple(self._records)

    def find(
        self,
        *,
        subject: str | None = None,
        team: str | None = None,
        actor: str | None = None,
        purpose: str | None = None,
        policy_version: str | None = None,
        read_mode: str | None = None,
        pins: Sequence[PinRef] | None = None,
    ) -> tuple[AuditEvent, ...]:
        """Return the records matching every given filter."""
        return find_audit_records(
            self.records,
            subject=subject,
            team=team,
            actor=actor,
            purpose=purpose,
            policy_version=policy_version,
            read_mode=read_mode,
            pins=pins,
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_read_mode(action: object, read_mode: str | None) -> None:
    """Refuse an invalid mode, a read without one and a non-read record with one."""
    if read_mode is not None and read_mode not in READ_MODES:
        raise ValueError(f"read_mode must be one of {', '.join(READ_MODES)}")
    is_read = isinstance(action, str) and action.strip() == "read"
    if is_read and read_mode is None:
        raise ValueError("a read record requires a read_mode")
    if not is_read and read_mode is not None:
        raise ValueError("only a read record carries a read_mode")


def _text(value: object, name: str) -> str:
    """Return non-empty stripped text or refuse the value."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def _utc_iso() -> str:
    """Return the current UTC timestamp in ISO-like format."""
    return utc_now(suffix="")


def _normalize_actor(actor: object) -> str:
    """Normalize an audit actor identifier."""
    return normalize_non_empty_str(actor, field="actor")


def _normalize_asset(asset: object) -> str:
    """Normalize an audit asset identifier."""
    if isinstance(asset, DataAssetRef):
        return normalize_non_empty_str(asset.key, field="asset")
    return normalize_non_empty_str(asset, field="asset")

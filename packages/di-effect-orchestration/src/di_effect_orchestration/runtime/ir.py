"""Orchestration IR declarations.

Responsibility: define the kit-owned declarations an orchestrator projects, never redefines.
Usage: import from orchestration compilation, provider projections and IR consumers.
Boundary: immutable value models and their metadata readers only; no provider SDK imports.
"""

# ============================================================================
# Imports
# ============================================================================

import math
import re
from collections.abc import Mapping
from collections.abc import Sequence

from attrs import field
from attrs import frozen

from di_effect_data.cdc.late_policy import DEFAULT_LATE_POLICY
from di_effect_data.cdc.late_policy import LATE_POLICIES
from di_effect_data.io.storage.lakehouse.run_manifest import Cut
from di_effect_data.io.storage.lakehouse.run_manifest import CutEntry
from di_effect_data.pipeline.spec.dataset import is_dataset_id

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_CLASSES = ("dqc", "compare", "reconcile")
BACKFILL_ORDERS = ("oldest_first", "newest_first")

_PLAIN_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]*$")
_DNS_SUBDOMAIN = re.compile(r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?(\.[a-z0-9]([-a-z0-9]*[a-z0-9])?)*$")
_DNS_MAX_LENGTH = 253
_LABEL_VALUE = re.compile(r"^[A-Za-z0-9]([-A-Za-z0-9_.]*[A-Za-z0-9])?$")
_LABEL_MAX_LENGTH = 63
_BUDGET_TOLERANCE = 1e-9

__all__ = (
    "BACKFILL_ORDERS",
    "CHECK_CLASSES",
    "AssetDecl",
    "Backfill",
    "BackfillPlan",
    "Check",
    "Cut",
    "CutEntry",
    "LatePolicy",
    "Resource",
    "plan_backfill",
)

# ============================================================================
# Public API
# ============================================================================


def _text(value: object, name: str) -> str:
    """Return a non-empty stripped text or refuse the value."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def _optional_text(value: object, name: str) -> str | None:
    """Return optional stripped text; a blank string is absent."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a string")
    stripped = value.strip()
    return stripped or None


def _positive_number(value: object, name: str) -> float:
    """Return a positive finite float or refuse the value."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{name} must be a positive number")
    return number


def _positive_int(value: object, name: str) -> int:
    """Return a positive integer or refuse the value."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer")
    if value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _plain_name(value: object, name: str) -> str:
    """Return a plain identifier or refuse the value."""
    text = _text(value, name)
    if not _PLAIN_NAME.match(text):
        raise ValueError(f"{name} must be a plain identifier")
    return text


def _dns_subdomain(value: object, name: str) -> str:
    """Return a Kubernetes DNS-1123 subdomain name or refuse the value."""
    text = _text(value, name)
    if len(text) > _DNS_MAX_LENGTH or not _DNS_SUBDOMAIN.match(text):
        raise ValueError(f"{name} must be a Kubernetes DNS-1123 subdomain name")
    return text


def _queue_name(value: object) -> str:
    """Return a Kubernetes label value naming the queue, or refuse the value."""
    text = _text(value, "queue")
    if len(text) > _LABEL_MAX_LENGTH or not _LABEL_VALUE.match(text):
        raise ValueError("queue must be a Kubernetes label value")
    return text


def _optional_priority(value: object) -> str | None:
    """Return an optional Kubernetes PriorityClass name."""
    if value is None:
        return None
    return _dns_subdomain(value, "priority")


def _optional_service_account(value: object) -> str | None:
    """Return an optional ServiceAccount name."""
    if value is None:
        return None
    return _dns_subdomain(value, "service_account")


def _partitions(value: object) -> tuple[str, ...]:
    """Return normalized partition columns; a bare string is refused."""
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise TypeError("partitions must be a sequence of partition columns")
    return tuple(_plain_name(item, "partition") for item in value)


@frozen
class Resource:
    """Per-task compute declaration that reaches the Pod."""

    cpu: float = field(converter=lambda value: _positive_number(value, "cpu"))
    memory_mb: int = field(converter=lambda value: _positive_int(value, "memory_mb"))
    queue: str = field(default="daily", converter=_queue_name)
    priority: str | None = field(default=None, converter=_optional_priority)
    service_account: str | None = field(default=None, converter=_optional_service_account)

    def to_payload(self) -> Mapping[str, object]:
        """Return a deterministic payload."""
        return {
            "cpu": self.cpu,
            "memory_mb": self.memory_mb,
            "queue": self.queue,
            "priority": self.priority,
            "service_account": self.service_account,
        }

    @classmethod
    def from_metadata(cls, metadata: Mapping[str, object]) -> Resource | None:
        """Read a resource from metadata; absent cpu and memory declare no resource."""
        if "resource.cpu" not in metadata and "resource.memory_mb" not in metadata:
            return None
        return cls(
            cpu=metadata.get("resource.cpu"),  # type: ignore[arg-type]
            memory_mb=metadata.get("resource.memory_mb"),  # type: ignore[arg-type]
            queue=metadata.get("resource.queue", "daily"),
            priority=metadata.get("resource.priority"),
            service_account=metadata.get("resource.service_account"),
        )


@frozen
class LatePolicy:
    """Late-event policy read by the kit step, not the orchestrator."""

    policy: str = DEFAULT_LATE_POLICY
    window: str | None = None

    def __attrs_post_init__(self) -> None:
        """Validate the policy name and the quarantine window."""
        if self.policy not in LATE_POLICIES:
            raise ValueError(
                f"late policy must be one of {', '.join(LATE_POLICIES)} (got {self.policy!r})"
            )
        window = _optional_text(self.window, "window")
        if self.policy == "quarantine" and window is None:
            raise ValueError("a quarantine late policy requires a window")
        object.__setattr__(self, "window", window)

    def to_payload(self) -> Mapping[str, object]:
        """Return a deterministic payload."""
        return {"policy": self.policy, "window": self.window}

    @classmethod
    def from_metadata(cls, metadata: Mapping[str, object]) -> LatePolicy:
        """Read the late policy and its window from pipeline metadata."""
        value = metadata.get("backfill.late_policy")
        policy = DEFAULT_LATE_POLICY if value is None else str(value).strip().lower()
        return cls(
            policy=policy, window=_optional_text(metadata.get("backfill.late_window"), "window")
        )


@frozen
class Check:
    """One quality, compare or reconcile check and where its result is recorded."""

    id: str
    target: str
    check_class: str
    blocking: bool = True
    timeout_s: int | None = None
    result_table: str | None = None

    def __attrs_post_init__(self) -> None:
        """Validate the check declaration."""
        object.__setattr__(self, "id", _plain_name(self.id, "id"))
        object.__setattr__(self, "target", _text(self.target, "target"))
        if self.check_class not in CHECK_CLASSES:
            raise ValueError(
                f"check_class must be one of {', '.join(CHECK_CLASSES)} (got {self.check_class!r})"
            )
        if not isinstance(self.blocking, bool):
            raise TypeError("blocking must be a boolean")
        if self.timeout_s is not None:
            object.__setattr__(self, "timeout_s", _positive_int(self.timeout_s, "timeout_s"))
        object.__setattr__(self, "result_table", _optional_text(self.result_table, "result_table"))

    def to_payload(self) -> Mapping[str, object]:
        """Return a deterministic payload."""
        return {
            "id": self.id,
            "target": self.target,
            "check_class": self.check_class,
            "blocking": self.blocking,
            "timeout_s": self.timeout_s,
            "result_table": self.result_table,
        }

    @classmethod
    def from_quality_metadata(
        cls,
        metadata: Mapping[str, object],
        *,
        target: str,
    ) -> tuple[Check, ...]:
        """Declare one DQC check per quality check name; severity ``warn`` is non-blocking."""
        names = metadata.get("quality.checks")
        if not isinstance(names, (list, tuple)):
            return ()
        blocking = str(metadata.get("quality.severity", "fail")).strip().lower() != "warn"
        names = tuple(str(name) for name in names)
        if len(set(names)) != len(names):
            raise ValueError("quality.checks must not repeat a check name")
        return tuple(
            cls(id=name, target=target, check_class="dqc", blocking=blocking) for name in names
        )


@frozen
class AssetDecl:
    """The asset an orchestrator holds a projection of; the kit owns the graph."""

    dataset_id: str
    partitions: tuple[str, ...] = field(default=(), converter=_partitions)
    contract_version: str | None = None
    expected_arrival: str | None = None
    owner: str | None = None
    classification: str | None = None
    retention_days: int | None = None

    def __attrs_post_init__(self) -> None:
        """Validate the asset declaration."""
        if not is_dataset_id(self.dataset_id):
            raise ValueError(f"dataset_id must be a dataset id (got {self.dataset_id!r})")
        object.__setattr__(self, "partitions", _partitions(self.partitions))
        object.__setattr__(
            self, "contract_version", _optional_text(self.contract_version, "contract_version")
        )
        object.__setattr__(
            self, "expected_arrival", _optional_text(self.expected_arrival, "expected_arrival")
        )
        object.__setattr__(self, "owner", _optional_text(self.owner, "owner"))
        object.__setattr__(
            self, "classification", _optional_text(self.classification, "classification")
        )
        if self.retention_days is not None:
            object.__setattr__(
                self, "retention_days", _positive_int(self.retention_days, "retention_days")
            )

    def to_payload(self) -> Mapping[str, object]:
        """Return a deterministic payload."""
        return {
            "dataset_id": self.dataset_id,
            "partitions": self.partitions,
            "contract_version": self.contract_version,
            "expected_arrival": self.expected_arrival,
            "owner": self.owner,
            "classification": self.classification,
            "retention_days": self.retention_days,
        }

    @classmethod
    def from_metadata(cls, metadata: Mapping[str, object]) -> AssetDecl | None:
        """Read an asset declaration from pipeline metadata; absent ``dataset.id`` declares none."""
        dataset_id = metadata.get("dataset.id")
        if dataset_id is None:
            return None
        partition = metadata.get("partition.key")
        retention = metadata.get("lifecycle.retention_days")
        return cls(
            dataset_id=str(dataset_id),
            partitions=(str(partition),) if partition is not None else (),
            contract_version=_optional_text(
                metadata.get("dataset.contract_version"), "contract_version"
            ),
            expected_arrival=_optional_text(
                metadata.get("dataset.expected_arrival"), "expected_arrival"
            ),
            owner=_optional_text(
                metadata.get("dataset.owner") or metadata.get("catalog.owner"), "owner"
            ),
            classification=_optional_text(metadata.get("dataset.classification"), "classification"),
            retention_days=_optional_positive_int(retention, "retention_days"),
        )


@frozen
class Backfill:
    """Backfill budget and concurrency; ``max_runs`` is concurrency, never a budget."""

    budget_core_hours: float = field(
        converter=lambda value: _positive_number(value, "budget_core_hours")
    )
    max_runs: int | None = field(
        default=None, converter=lambda value: _optional_positive_int(value, "max_runs")
    )
    order: str = "oldest_first"

    def __attrs_post_init__(self) -> None:
        """Validate the order."""
        if self.order not in BACKFILL_ORDERS:
            raise ValueError(
                f"order must be one of {', '.join(BACKFILL_ORDERS)} (got {self.order!r})"
            )

    def to_payload(self) -> Mapping[str, object]:
        """Return a deterministic payload."""
        return {
            "budget_core_hours": self.budget_core_hours,
            "max_runs": self.max_runs,
            "order": self.order,
        }

    @classmethod
    def from_metadata(cls, metadata: Mapping[str, object]) -> Backfill | None:
        """Read the backfill declaration; absent budget metadata declares none."""
        if "backfill.budget_core_hours" not in metadata:
            return None
        return cls(
            budget_core_hours=metadata.get("backfill.budget_core_hours"),  # type: ignore[arg-type]
            max_runs=metadata.get("backfill.max_runs"),  # type: ignore[arg-type]
            order=str(metadata.get("backfill.order", "oldest_first")),
        )


def _optional_positive_int(value: object, name: str) -> int | None:
    """Return an optional positive integer."""
    if value is None:
        return None
    return _positive_int(value, name)


@frozen
class BackfillPlan:
    """The partitions a backfill runs inside its core-hour budget, and the rest deferred."""

    selected: tuple[str, ...]
    deferred: tuple[str, ...]
    core_hours: float

    def to_payload(self) -> Mapping[str, object]:
        """Return a deterministic payload."""
        return {
            "selected": self.selected,
            "deferred": self.deferred,
            "core_hours": self.core_hours,
        }


def plan_backfill(
    partitions: Sequence[str],
    *,
    resource: Resource,
    estimate_hours: float,
    backfill: Backfill,
) -> BackfillPlan:
    """Select partitions in order while their CPU core-hours stay inside the budget.

    Each partition costs ``resource.cpu * estimate_hours`` core-hours. A partition that would
    exceed the budget ends the selection; it and every later partition are deferred.
    """
    hours = _positive_number(estimate_hours, "estimate_hours")
    names = tuple(str(item) for item in partitions)
    if len(set(names)) != len(names):
        raise ValueError("partitions must be unique")
    ordered = names if backfill.order == "oldest_first" else tuple(reversed(names))
    cost = resource.cpu * hours
    selected: list[str] = []
    spent = 0.0
    for partition in ordered:
        if spent + cost > backfill.budget_core_hours + _BUDGET_TOLERANCE:
            break
        selected.append(partition)
        spent += cost
    selected_set = set(selected)
    deferred = tuple(item for item in ordered if item not in selected_set)
    return BackfillPlan(selected=tuple(selected), deferred=deferred, core_hours=spent)

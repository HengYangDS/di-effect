"""Compiled orchestration plan models.

Responsibility: define immutable compiled task and plan models for adapter-facing projections.
Usage: import from orchestration compilation and provider contract tests.
Boundary: plan normalization only; source wrappers and provider projection assembly live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Mapping as MappingABC
from collections.abc import Sequence

from attrs import field
from attrs import frozen

from di_effect_core.normalize.sequence import normalize_choice
from di_effect_core.normalize.sequence import normalize_str_sequence
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.strings import normalize_optional_str
from di_effect_orchestration.runtime.compiled.artifacts import CompiledAssetBinding
from di_effect_orchestration.runtime.compiled.artifacts import CompiledOrchestrationTrigger
from di_effect_orchestration.runtime.ir import AssetDecl
from di_effect_orchestration.runtime.ir import Backfill
from di_effect_orchestration.runtime.ir import Check
from di_effect_orchestration.runtime.ir import LatePolicy
from di_effect_orchestration.runtime.ir import Resource
from di_effect_orchestration.runtime.providers.policies import provider_policy

# ============================================================================
# Types and Constants
# ============================================================================

_IO_KINDS = ("compute", "source", "sink")
_EDGE_TUPLE_SIZE = 2

# ============================================================================
# Public API
# ============================================================================


@frozen
class CompiledOrchestrationTask:
    """Compiled task semantics shared across provider projections."""

    name: str
    callable: str
    inputs: tuple[str, ...] = field(factory=tuple)
    outputs: tuple[str, ...] = field(factory=tuple)
    upstream_tasks: tuple[str, ...] = field(factory=tuple)
    downstream_tasks: tuple[str, ...] = field(factory=tuple)
    retries: int = 0
    timeout_s: int | None = None
    tags: tuple[str, ...] = field(factory=tuple)
    metadata: Mapping[str, object] = field(factory=dict)
    provider_policies: Mapping[str, Mapping[str, object]] = field(factory=dict)
    run_context: Mapping[str, object] | None = None
    io_kind: str = "compute"
    asset_inputs: tuple[CompiledAssetBinding, ...] = field(factory=tuple)
    asset_outputs: tuple[CompiledAssetBinding, ...] = field(factory=tuple)
    resource: Resource | None = None
    late_policy: LatePolicy | None = None
    checks: tuple[Check, ...] = field(factory=tuple)

    def __attrs_post_init__(self) -> None:
        """Normalize task-plan fields."""
        object.__setattr__(self, "name", normalize_non_empty_str(self.name, field="name"))
        object.__setattr__(
            self,
            "callable",
            normalize_non_empty_str(self.callable, field="callable"),
        )
        object.__setattr__(self, "inputs", normalize_str_sequence(self.inputs, field="inputs"))
        object.__setattr__(self, "outputs", normalize_str_sequence(self.outputs, field="outputs"))
        object.__setattr__(
            self,
            "upstream_tasks",
            normalize_str_sequence(self.upstream_tasks, field="upstream_tasks"),
        )
        object.__setattr__(
            self,
            "downstream_tasks",
            normalize_str_sequence(self.downstream_tasks, field="downstream_tasks"),
        )
        object.__setattr__(self, "tags", normalize_str_sequence(self.tags, field="tags"))
        if not isinstance(self.retries, int) or self.retries < 0:
            raise ValueError("retries must be a non-negative integer")
        if self.timeout_s is not None and self.timeout_s <= 0:
            raise ValueError("timeout_s must be positive when set")
        object.__setattr__(
            self,
            "io_kind",
            normalize_choice(
                self.io_kind,
                field="io_kind",
                allowed=_IO_KINDS,
                missing_message="io_kind is required",
                invalid_message=("io_kind must be one of compute, source, sink (got '{value}')"),
            ),
        )
        object.__setattr__(self, "metadata", dict(self.metadata or {}))
        object.__setattr__(
            self,
            "provider_policies",
            _normalize_provider_policies(self.provider_policies),
        )
        object.__setattr__(
            self,
            "run_context",
            dict(self.run_context) if self.run_context is not None else None,
        )
        object.__setattr__(self, "asset_inputs", tuple(self.asset_inputs or ()))
        object.__setattr__(self, "asset_outputs", tuple(self.asset_outputs or ()))
        if self.resource is not None and not isinstance(self.resource, Resource):
            raise TypeError("resource must be a Resource")
        if self.late_policy is not None and not isinstance(self.late_policy, LatePolicy):
            raise TypeError("late_policy must be a LatePolicy")
        object.__setattr__(self, "checks", tuple(self.checks or ()))
        if any(not isinstance(item, Check) for item in self.checks):
            raise TypeError("checks must be Check declarations")

    def to_payload(self) -> Mapping[str, object]:
        """Return a deterministic task payload."""
        return {
            "task_id": self.name,
            "callable": self.callable,
            "inputs": self.inputs,
            "outputs": self.outputs,
            "upstream_tasks": self.upstream_tasks,
            "downstream_tasks": self.downstream_tasks,
            "retries": self.retries,
            "timeout_s": self.timeout_s,
            "tags": self.tags,
            "metadata": dict(self.metadata),
            "run_context": dict(self.run_context) if self.run_context is not None else None,
            "io_kind": self.io_kind,
            "assets": {
                "inputs": tuple(binding.to_payload() for binding in self.asset_inputs),
                "outputs": tuple(binding.to_payload() for binding in self.asset_outputs),
            },
            "resource": self.resource.to_payload() if self.resource is not None else None,
            "late_policy": (
                self.late_policy.to_payload() if self.late_policy is not None else None
            ),
            "checks": tuple(check.to_payload() for check in self.checks),
        }

    def provider_policy(self, provider: str) -> Mapping[str, object]:
        """Return one provider-policy facet for this task."""
        return provider_policy(self.provider_policies, provider)


@frozen
class CompiledOrchestrationPlan:
    """Canonical adapter-facing compilation result for one pipeline."""

    name: str
    description: str | None = None
    schedule: str | None = None
    order: tuple[str, ...] = field(factory=tuple)
    edges: tuple[tuple[str, str], ...] = field(factory=tuple)
    roots: tuple[str, ...] = field(factory=tuple)
    metadata: Mapping[str, object] = field(factory=dict)
    provider_policies: Mapping[str, Mapping[str, object]] = field(factory=dict)
    trigger: CompiledOrchestrationTrigger = field(factory=CompiledOrchestrationTrigger)
    governance: Mapping[str, object] = field(factory=dict)
    context: Mapping[str, object] = field(factory=dict)
    run_context: Mapping[str, object] | None = None
    tasks: tuple[CompiledOrchestrationTask, ...] = field(factory=tuple)
    issues: tuple[object, ...] = field(factory=tuple)
    ir: Mapping[str, object] = field(factory=dict)
    assets: tuple[AssetDecl, ...] = field(factory=tuple)
    backfill: Backfill | None = None

    def __attrs_post_init__(self) -> None:
        """Normalize plan fields."""
        object.__setattr__(self, "name", normalize_non_empty_str(self.name, field="name"))
        object.__setattr__(
            self,
            "description",
            normalize_optional_str(self.description, field="description"),
        )
        object.__setattr__(
            self,
            "schedule",
            normalize_optional_str(self.schedule, field="schedule"),
        )
        object.__setattr__(self, "metadata", dict(self.metadata or {}))
        object.__setattr__(
            self,
            "provider_policies",
            _normalize_provider_policies(self.provider_policies),
        )
        object.__setattr__(self, "governance", dict(self.governance or {}))
        object.__setattr__(self, "context", dict(self.context or {}))
        object.__setattr__(
            self,
            "run_context",
            dict(self.run_context) if self.run_context is not None else None,
        )
        object.__setattr__(self, "tasks", tuple(self.tasks or ()))
        _validate_task_names(self.tasks)
        object.__setattr__(self, "edges", _normalized_edges(self.edges))
        object.__setattr__(self, "order", _normalized_task_order(self.order, self.tasks))
        _validate_order_topology(self.order, self.edges)
        _validate_task_graph(self.tasks, self.edges)
        object.__setattr__(self, "roots", _normalized_roots(self.roots, self.order, self.edges))
        object.__setattr__(self, "issues", tuple(self.issues or ()))
        object.__setattr__(self, "ir", dict(self.ir or {}))
        object.__setattr__(self, "assets", tuple(self.assets or ()))
        if any(not isinstance(item, AssetDecl) for item in self.assets):
            raise TypeError("assets must be AssetDecl declarations")
        if self.backfill is not None and not isinstance(self.backfill, Backfill):
            raise TypeError("backfill must be a Backfill declaration")

    def to_payload(self) -> Mapping[str, object]:
        """Return a deterministic payload for adapter exports."""
        return {
            "name": self.name,
            "description": self.description,
            "schedule": self.schedule,
            "order": self.order,
            "edges": self.edges,
            "roots": self.roots,
            "pipeline_metadata": dict(self.metadata),
            "trigger": self.trigger.to_payload(),
            "governance": dict(self.governance),
            "run_context": dict(self.run_context) if self.run_context is not None else None,
            "context": dict(self.context),
            "tasks": tuple(task.to_payload() for task in self.tasks),
            "lineage": _lineage_payload(self.tasks),
            "issues": self.issues,
            "ir": dict(self.ir),
            "assets": tuple(asset.to_payload() for asset in self.assets),
            "backfill": self.backfill.to_payload() if self.backfill is not None else None,
        }

    def task(self, name: str) -> CompiledOrchestrationTask:
        """Return one compiled task by canonical name."""
        task_name = normalize_non_empty_str(name, field="task name")
        for task in self.tasks:
            if task.name == task_name:
                return task
        raise KeyError(task_name)

    def ordered_tasks(self) -> tuple[CompiledOrchestrationTask, ...]:
        """Return compiled tasks in deterministic execution order."""
        return tuple(self.task(name) for name in self.order)

    def provider_policy(self, provider: str) -> Mapping[str, object]:
        """Return one provider-policy facet for this plan."""
        return provider_policy(self.provider_policies, provider)


# ============================================================================
# Private Helpers
# ============================================================================


def _lineage_payload(tasks: Sequence[CompiledOrchestrationTask]) -> Mapping[str, object]:
    """Return deterministic lineage payloads derived from compiled tasks."""
    assets = []
    seen = set()
    datasets = []
    for task in tasks:
        for binding in task.asset_inputs + task.asset_outputs:
            binding_payload = binding.to_payload()
            signature = (binding_payload["name"], binding_payload["kind"], binding_payload["key"])
            if signature in seen:
                continue
            seen.add(signature)
            assets.append(binding_payload)
            if binding.kind == "dataset":
                datasets.append(binding.name)
    return {
        "assets": tuple(assets),
        "datasets": tuple(dict.fromkeys(datasets)),
        "tasks": tuple(
            {
                "task_id": task.name,
                "inputs": tuple(binding.to_payload() for binding in task.asset_inputs),
                "outputs": tuple(binding.to_payload() for binding in task.asset_outputs),
            }
            for task in tasks
        ),
    }


def _validate_task_names(tasks: Sequence[CompiledOrchestrationTask]) -> None:
    """Reject duplicate compiled task names."""
    seen = set()
    for task in tasks:
        if not isinstance(task, CompiledOrchestrationTask):
            raise TypeError("tasks must contain CompiledOrchestrationTask values")
        if task.name in seen:
            raise ValueError("compiled plan task names must be unique")
        seen.add(task.name)


def _normalize_provider_policies(
    provider_policies: Mapping[str, Mapping[str, object]],
) -> Mapping[str, Mapping[str, object]]:
    """Normalize nested provider-policy payloads."""
    normalized = {}
    for provider_name, policy in dict(provider_policies or {}).items():
        provider_key = normalize_non_empty_str(provider_name, field="provider")
        if not isinstance(policy, MappingABC):
            raise TypeError("provider policies must map provider names to mapping payloads")
        normalized[provider_key] = dict(policy)
    return normalized


def _normalized_edges(edges: Sequence[tuple[str, str]]) -> tuple[tuple[str, str], ...]:
    """Normalize compiled graph edges and reject invalid pairs."""
    normalized = []
    seen = set()
    for edge in tuple(edges or ()):
        if not isinstance(edge, tuple) or len(edge) != _EDGE_TUPLE_SIZE:
            raise TypeError("edges must contain (upstream, downstream) tuples")
        upstream = normalize_non_empty_str(edge[0], field="edge upstream")
        downstream = normalize_non_empty_str(edge[1], field="edge downstream")
        if upstream == downstream:
            raise ValueError("compiled plan edges must not self-reference")
        if (upstream, downstream) in seen:
            raise ValueError("compiled plan edges must be unique")
        normalized.append((upstream, downstream))
        seen.add((upstream, downstream))
    return tuple(normalized)


def _normalized_task_order(
    order: Sequence[str],
    tasks: Sequence[CompiledOrchestrationTask],
) -> tuple[str, ...]:
    """Return one deterministic order aligned with compiled task names."""
    task_names = tuple(task.name for task in tasks)
    if not order:
        return task_names
    normalized = normalize_str_sequence(order, field="order")
    missing = tuple(name for name in normalized if name not in task_names)
    extras = tuple(name for name in task_names if name not in normalized)
    if missing or extras:
        msg = (
            f"compiled plan order must match compiled task names; missing={missing} extra={extras}"
        )
        raise ValueError(msg)
    return normalized


def _validate_order_topology(
    order: Sequence[str],
    edges: Sequence[tuple[str, str]],
) -> None:
    """Reject orders that violate edge topology."""
    positions = {name: index for index, name in enumerate(order)}
    for upstream, downstream in edges:
        if upstream not in positions or downstream not in positions:
            raise ValueError("compiled plan edges must reference compiled task names")
        if positions[upstream] >= positions[downstream]:
            raise ValueError("compiled plan order must be topological for compiled edges")


def _validate_task_graph(
    tasks: Sequence[CompiledOrchestrationTask],
    edges: Sequence[tuple[str, str]],
) -> None:
    """Reject graph topology that drifts from compiled task topology."""
    task_names = tuple(task.name for task in tasks)
    task_name_set = set(task_names)
    upstream_map = {name: [] for name in task_names}
    downstream_map = {name: [] for name in task_names}

    for upstream, downstream in edges:
        if upstream not in task_name_set or downstream not in task_name_set:
            raise ValueError("compiled plan edges must reference compiled task names")
        upstream_map[downstream].append(upstream)
        downstream_map[upstream].append(downstream)

    for task in tasks:
        expected_upstreams = tuple(sorted(upstream_map[task.name]))
        expected_downstreams = tuple(sorted(downstream_map[task.name]))
        if tuple(sorted(task.upstream_tasks)) != expected_upstreams:
            raise ValueError("compiled task upstream topology must match compiled plan edges")
        if tuple(sorted(task.downstream_tasks)) != expected_downstreams:
            raise ValueError("compiled task downstream topology must match compiled plan edges")


def _normalized_roots(
    roots: Sequence[str],
    order: Sequence[str],
    edges: Sequence[tuple[str, str]],
) -> tuple[str, ...]:
    """Return one deterministic root set aligned with compiled edges."""
    downstream_targets = {downstream for _, downstream in edges}
    expected_roots = tuple(name for name in order if name not in downstream_targets)
    if not roots:
        return expected_roots
    normalized = normalize_str_sequence(roots, field="roots")
    if normalized != expected_roots:
        raise ValueError("compiled plan roots must match edge-derived roots")
    return normalized

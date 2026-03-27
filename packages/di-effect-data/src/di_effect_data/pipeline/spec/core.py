"""Pipeline specification types.

Responsibility: Define pipeline specification types.
Usage: Import shared types and aliases.
Boundary: No runtime behavior beyond definitions.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from collections import Counter
from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_core.collections.pmap import PMap
from di_effect_core.collections.pmap import pmap
from di_effect_core.computation.core import Computation
from di_effect_core.diagnostics.validation import issue
from di_effect_core.normalize.sequence import normalize_str_sequence
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.policy.engine import PolicyEngine
from di_effect_core.runtime.effect import Effect
from di_effect_data.metadata_registry.constants import LEVEL_ERROR
from di_effect_data.metadata_registry.constants import LEVEL_WARNING
from di_effect_data.metadata_registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.metadata_registry.merge import merge_metadata
from di_effect_data.metadata_registry.registry import MetadataRegistry
from di_effect_data.metadata_validation import validate_metadata
from di_effect_data.pipeline.dataset import _collect_dataset_ids
from di_effect_data.pipeline.dataset import _is_dataset_id
from di_effect_data.pipeline.spec.normalization import Edge
from di_effect_data.pipeline.spec.normalization import StepCallable
from di_effect_data.pipeline.spec.normalization import _infer_edges_from_io
from di_effect_data.pipeline.spec.normalization import _infer_schedule_granularity
from di_effect_data.pipeline.spec.normalization import _normalize_deps
from di_effect_data.pipeline.spec.normalization import _step_computation
from di_effect_data.pipeline.spec.normalization import _to_deps
from di_effect_data.pipeline.spec.normalization import _to_edges
from di_effect_data.pipeline.spec.normalization import _to_metadata
from di_effect_data.pipeline.spec.normalization import _to_tuple
from di_effect_data.pipeline.spec.normalization import _topological_order
from di_effect_data.pipeline.spec.normalization import _unique_edges
from di_effect_data.runtime import RunContext

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PipelineSpec',
    'StepSpec',
]

# ============================================================================
# Types and Constants
# ============================================================================

_GRAPHLIB = cast(Any, importlib.import_module('graphlib'))
CycleError = _GRAPHLIB.CycleError

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class StepSpec:
    """Pipeline step definition for orchestration export.

    Attributes:
        name (str): Stored name.
        fn (StepCallable): Stored fn.
        deps (Optional[PMap[str, object]]): Stored deps.
        inputs (Tuple[str, ...]): Stored inputs.
        outputs (Tuple[str, ...]): Stored outputs.
        retries (int): Stored retries.
        timeout_s (Optional[int]): Stored timeout s.
        tags (Tuple[str, ...]): Stored tags.
        metadata (PMap[str, object]): Stored metadata.
        run_context (Optional[RunContext]): Stored run context.
    """

    name: str
    fn: StepCallable
    deps: Optional[PMap[str, object]] = attrs.field(
        default=None,
        converter=_to_deps,
    )
    inputs: Tuple[str, ...] = attrs.field(
        default=(),
        converter=_to_tuple,
    )
    outputs: Tuple[str, ...] = attrs.field(
        default=(),
        converter=_to_tuple,
    )
    retries: int = 0
    timeout_s: Optional[int] = None
    tags: Tuple[str, ...] = attrs.field(
        default=(),
        converter=_to_tuple,
    )
    metadata: PMap[str, object] = attrs.field(
        factory=pmap,
        converter=_to_metadata,
    )
    run_context: Optional[RunContext] = None

    def __attrs_post_init__(self) -> None:
        """Normalize and validate StepSpec fields after attrs init.

        Raises:
            TypeError: When fn or run_context types are invalid.
            ValueError: When retry/timeout settings are invalid.
        """
        name = normalize_non_empty_str(self.name, field='StepSpec name')
        object.__setattr__(self, 'name', name)
        if not callable(self.fn) and not isinstance(self.fn, (Computation, Effect)):
            raise TypeError('StepSpec fn must be callable, Effect, or Computation')
        deps = _normalize_deps(self.fn, self.deps)
        object.__setattr__(self, 'deps', deps)
        object.__setattr__(self, 'inputs', normalize_str_sequence(self.inputs, field='inputs'))
        object.__setattr__(self, 'outputs', normalize_str_sequence(self.outputs, field='outputs'))
        object.__setattr__(self, 'tags', normalize_str_sequence(self.tags, field='tags'))
        if not isinstance(self.retries, int) or self.retries < 0:
            raise ValueError('retries must be a non-negative integer')
        if self.timeout_s is not None and self.timeout_s <= 0:
            raise ValueError('timeout_s must be positive when set')
        if self.run_context is not None and not isinstance(self.run_context, RunContext):
            raise TypeError('run_context must be a RunContext')

    def to_computation(self) -> Computation:
        """Return a Computation wrapper for the step callable.

        Returns:
            Computation: Computation instance for execution.
        """
        return _step_computation(self.fn)


@attrs.frozen
class PipelineSpec:
    """Orchestrator-neutral pipeline specification.

    Attributes:
        name (str): Stored name.
        steps (Tuple[StepSpec, ...]): Stored steps.
        edges (Tuple[Edge, ...]): Stored edges.
        run_context (Optional[RunContext]): Stored run context.
        schedule (Optional[str]): Stored schedule.
        mode (str): Stored mode.
        owner (Optional[str]): Stored owner.
        tags (Tuple[str, ...]): Stored tags.
        metadata (PMap[str, object]): Stored metadata.
    """

    name: str
    steps: Tuple[StepSpec, ...] = attrs.field(converter=_to_tuple)
    edges: Tuple[Edge, ...] = attrs.field(
        default=(),
        converter=_to_edges,
    )
    _explicit_edges: Tuple[Edge, ...] = attrs.field(default=(), init=False, repr=False, eq=False)
    run_context: Optional[RunContext] = None
    schedule: Optional[str] = None
    mode: str = 'batch'
    owner: Optional[str] = None
    tags: Tuple[str, ...] = attrs.field(
        default=(),
        converter=_to_tuple,
    )
    metadata: PMap[str, object] = attrs.field(
        factory=pmap,
        converter=_to_metadata,
    )

    # Lifecycle
    def __attrs_post_init__(self) -> None:
        """Normalize and validate PipelineSpec fields after attrs init.

        Raises:
            TypeError: When run_context is not a RunContext.
        """
        name = normalize_non_empty_str(self.name, field='PipelineSpec name')
        object.__setattr__(self, 'name', name)
        mode = normalize_non_empty_str(self.mode, field='mode')
        object.__setattr__(self, 'mode', mode)
        object.__setattr__(self, 'tags', normalize_str_sequence(self.tags, field='tags'))
        object.__setattr__(self, '_explicit_edges', tuple(self.edges))
        if self.run_context is not None and not isinstance(self.run_context, RunContext):
            raise TypeError('run_context must be a RunContext')
        if self.steps:
            inferred = _infer_edges_from_io(self.steps)
            if inferred:
                merged = _unique_edges(tuple(self.edges) + inferred)
                object.__setattr__(self, 'edges', merged)
            elif not self.edges:
                ordered = list(self.steps)
                edges = tuple(
                    (ordered[i].name, ordered[i + 1].name) for i in range(len(ordered) - 1)
                )
                object.__setattr__(self, 'edges', edges)

    # Accessors
    def step_names(self) -> Tuple[str, ...]:
        """Return step names in the current order.

        Returns:
            Tuple[str, ...]: Tuple of step names.
        """
        return tuple(step.name for step in self.steps)

    def step_map(self) -> Dict[str, StepSpec]:
        """Return a mapping of step name to StepSpec.

        Returns:
            Dict[str, StepSpec]: Mapping of step names to specs.
        """
        return {step.name: step for step in self.steps}

    def step(self, name: str) -> StepSpec:
        """Return the StepSpec for a named step.

        Args:
            name (str): Step name to resolve.

        Returns:
            StepSpec: StepSpec instance.
        """
        return self.step_map()[name]

    def run_context_for_step(self, step: StepSpec) -> Optional[RunContext]:
        """Return the effective RunContext for a step.

        Args:
            step (StepSpec): StepSpec to resolve.

        Returns:
            Optional[RunContext]: Step-level RunContext or pipeline RunContext.
        """
        if step.run_context is not None:
            return step.run_context
        return self.run_context

    # Ordering
    def deterministic_edges(self) -> Tuple[Edge, ...]:
        """Return edges in deterministic order.

        Returns:
            Tuple[Edge, ...]: Tuple of unique edges.
        """
        return _unique_edges(self.edges)

    def ordered_step_names(self) -> Tuple[str, ...]:
        """Return topologically ordered step names.

        Returns:
            Tuple[str, ...]: Tuple of ordered step names.
        """
        return _topological_order(self.step_names(), self.deterministic_edges())

    def ordered_steps(self) -> Tuple[StepSpec, ...]:
        """Return topologically ordered StepSpec instances.

        Returns:
            Tuple[StepSpec, ...]: Tuple of ordered step specs.
        """
        step_map = self.step_map()
        return tuple(step_map[name] for name in self.ordered_step_names())

    # Metadata
    def metadata_for_step(
        self,
        step: StepSpec,
        *,
        defaults: Optional[Mapping[str, object]] = None,
    ) -> PMap[str, object]:
        """Merge pipeline and step metadata for execution.

        Args:
            step (StepSpec): StepSpec to resolve.
            defaults (Optional[Mapping[str, object]]): Optional default metadata mapping.

        Returns:
            PMap[str, object]: Combined metadata for the step.
        """
        return merge_metadata(self.metadata, step.metadata, defaults=defaults)

    # Validation
    def validate(  # noqa: C901, PLR0912 - explicit validation phases
        self,
        *,
        registry: Optional[MetadataRegistry] = None,
        strict: bool = False,
        profile: Optional[str] = 'base',
        policy_engine: Optional[PolicyEngine] = None,
    ) -> list:
        """Validate pipeline structure and metadata.

        Args:
            registry (Optional[MetadataRegistry]): Optional metadata registry override.
            strict (bool): Whether to escalate warnings to errors.
            profile (Optional[str]): Metadata validation profile name.
            policy_engine (Optional[PolicyEngine]): Optional policy engine override.

        Returns:
            list: List of validation issues.
        """
        issues = []
        registry = registry or DEFAULT_METADATA_REGISTRY

        step_names = [step.name for step in self.steps]
        duplicates = sorted(name for name, count in Counter(step_names).items() if count > 1)
        for name in duplicates:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message="duplicate step name: '{0}'".format(name),
                    key=name,
                )
            )

        known = set(step_names)
        for upstream, downstream in self.edges:
            if upstream not in known or downstream not in known:
                issues.append(
                    issue(
                        level=LEVEL_ERROR,
                        message='edge references unknown step: {0} -> {1}'.format(
                            upstream,
                            downstream,
                        ),
                    )
                )

        if self._explicit_edges and self.steps:
            inferred = _infer_edges_from_io(self.steps)
            redundant = tuple(edge for edge in self._explicit_edges if edge in inferred)
            if redundant:
                level = LEVEL_ERROR if strict else LEVEL_WARNING
                issues.append(
                    issue(
                        level=level,
                        message=('redundant edges already implied by inputs/outputs: {0}').format(
                            redundant
                        ),
                        key='edges.redundant',
                    )
                )

        try:
            _topological_order(
                step_names,
                [edge for edge in self.edges if edge[0] in known and edge[1] in known],
            )
        except CycleError:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='pipeline graph contains a cycle',
                )
            )

        issues.extend(
            validate_metadata(
                cast(Mapping[object, object], self.metadata),
                registry=registry,
                strict=strict,
                scope='pipeline',
                profile=profile,
                policy_engine=policy_engine,
            )
        )

        dataset_ids = _collect_dataset_ids(self.steps)
        if dataset_ids:
            level = LEVEL_ERROR if strict else LEVEL_WARNING
            dataset_id_raw = self.metadata.get('dataset.id')
            dataset_id = str(dataset_id_raw).strip() if dataset_id_raw is not None else ''
            if not dataset_id:
                issues.append(
                    issue(
                        level=level,
                        message=('dataset.id is required when dataset inputs/outputs are present'),
                        key='dataset.id',
                    )
                )
            elif not _is_dataset_id(dataset_id):
                issues.append(
                    issue(
                        level=level,
                        message="dataset.id must start with 'ds://'",
                        key='dataset.id',
                    )
                )
            elif dataset_id not in dataset_ids:
                issues.append(
                    issue(
                        level=level,
                        message=('dataset.id must match a dataset in inputs/outputs: {0}').format(
                            dataset_ids
                        ),
                        key='dataset.id',
                    )
                )

            release_raw = self.metadata.get('release.version')
            release_version = str(release_raw).strip() if release_raw is not None else ''
            if not release_version:
                issues.append(
                    issue(
                        level=level,
                        message=(
                            'release.version is required when dataset inputs/outputs are present'
                        ),
                        key='release.version',
                    )
                )

        if self.metadata.get('run.context.required') and self.run_context is None:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='run_context is required when run.context.required is true',
                    key='run_context',
                )
            )

        trigger_type = self.metadata.get('trigger.type')
        if self.schedule and trigger_type == 'event':
            level = LEVEL_ERROR if strict else LEVEL_WARNING
            issues.append(
                issue(
                    level=level,
                    message='schedule conflicts with trigger.type=event',
                    key='schedule',
                )
            )

        granularity = self.metadata.get('partition.granularity')
        if self.schedule and isinstance(granularity, str) and granularity:
            inferred_granularity = _infer_schedule_granularity(self.schedule)
            if inferred_granularity and inferred_granularity != granularity:
                level = LEVEL_ERROR if strict else LEVEL_WARNING
                issues.append(
                    issue(
                        level=level,
                        message=(
                            "partition.granularity '{0}' conflicts with schedule '{1}'"
                        ).format(
                            granularity,
                            self.schedule,
                        ),
                        key='partition.granularity',
                    )
                )

        for step in self.steps:
            for meta_issue in validate_metadata(
                cast(Mapping[object, object], step.metadata),
                registry=registry,
                strict=strict,
                scope='step',
                profile=profile,
                policy_engine=policy_engine,
            ):
                issues.append(
                    issue(
                        level=meta_issue.level,
                        message="step '{0}': {1}".format(step.name, meta_issue.message),
                        key=meta_issue.key,
                    )
                )

        return issues

    def assert_valid(
        self,
        *,
        registry: Optional[MetadataRegistry] = None,
        strict: bool = False,
        profile: Optional[str] = 'base',
        policy_engine: Optional[PolicyEngine] = None,
    ) -> None:
        """Raise when validation detects errors.

        Args:
            registry (Optional[MetadataRegistry]): Optional metadata registry override.
            strict (bool): Whether to escalate warnings to errors.
            profile (Optional[str]): Metadata validation profile name.
            policy_engine (Optional[PolicyEngine]): Optional policy engine override.

        Raises:
            ValueError: When validation errors are present.
        """
        issues = self.validate(
            registry=registry,
            strict=strict,
            profile=profile,
            policy_engine=policy_engine,
        )
        errors = [issue for issue in issues if issue.level == LEVEL_ERROR]
        if errors:
            message = '; '.join(issue.message for issue in errors)
            raise ValueError(message)

"""Pipeline DSL specification for orchestration adapters."""

from collections import Counter
from datetime import datetime
from datetime import timezone
from typing import Callable
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import TypeVar
from typing import Union

from graphlib import CycleError
from graphlib import TopologicalSorter
from pyrsistent import pmap
from pyrsistent.typing import PMap

import di_effect_compat.patches as attrs
from di_effect_core.computation import Computation
from di_effect_core.injector import Injector
from di_effect_core.optional import optional
from di_effect_core.optional import optional_available
from di_effect_core.policy import PolicyEngine
from di_effect_core.result.core import Result
from di_effect_core.spec_plan import compile_spec
from di_effect_core.spec_plan import run_plan
from di_effect_core.normalize import normalize_non_empty_str
from di_effect_core.normalize import normalize_str_sequence
from di_effect_core.pmap_utils import to_pmap
from di_effect_core.validation import issue
from di_effect_data.metadata import DEFAULT_METADATA_REGISTRY
from di_effect_data.metadata import LEVEL_ERROR
from di_effect_data.metadata import LEVEL_WARNING
from di_effect_data.metadata import MetadataRegistry
from di_effect_data.metadata import merge_metadata
from di_effect_data.metadata import validate_metadata

__all__ = [
    'PipelineBuilder',
    'PipelineCompiler',
    'PipelinePlan',
    'PipelineRunner',
    'PipelineSpec',
    'StepSpec',
    'compile_pipeline',
    'DEFAULT_PIPELINE_COMPILER',
    'DEFAULT_PIPELINE_RUNNER',
    'dolphindb_step',
    'export_mermaid',
    'extract_step',
    'etl',
    'etl_fanout',
    'load_step',
    'run_pipeline_locally',
    'sql_step',
    'validate_spec',
    'pipeline',
    'step',
]

Edge = Tuple[str, str]
StepLike = Union['StepSpec', Callable[..., object]]
StepRef = Union[str, StepLike]
EdgeRef = Tuple[StepRef, StepRef]
_STEP_ATTR = '__di_effect_step_spec__'
_CRONITER = optional('croniter')
_EDGE_PAIR_LEN = 2
_CRON_FIELD_COUNT = 5
_CRON_BASELINE = datetime(2020, 1, 1, tzinfo=timezone.utc)
T = TypeVar('T')


def _to_tuple(value: Optional[Sequence[T]]) -> Tuple[T, ...]:
    if not value:
        return ()
    return tuple(value)


def _to_metadata(value: Optional[Mapping[str, object]]) -> PMap[str, object]:
    return to_pmap(value)


def _to_edges(value: Sequence[Edge]) -> Tuple[Edge, ...]:
    if not value:
        return ()
    edges = []
    for edge in value:
        pair = tuple(edge)
        if len(pair) != _EDGE_PAIR_LEN:
            raise ValueError('edges must be pairs of step names')
        edges.append(
            (
                normalize_non_empty_str(pair[0], field='edge source'),
                normalize_non_empty_str(pair[1], field='edge target'),
            )
        )
    return tuple(edges)


def _merge_steps(
    existing: Tuple['StepSpec', ...],
    additions: Iterable['StepSpec'],
) -> Tuple['StepSpec', ...]:
    if not additions:
        return existing
    step_map = {step.name: step for step in existing}
    ordered = list(existing)
    for step in additions:
        prior = step_map.get(step.name)
        if prior is None:
            step_map[step.name] = step
            ordered.append(step)
        elif prior != step:
            raise ValueError(f"duplicate step name with different spec: '{step.name}'")
    return tuple(ordered)


def _resolve_step_ref(value: StepRef, *, field: str) -> Tuple[str, Optional['StepSpec']]:
    if isinstance(value, str):
        return normalize_non_empty_str(value, field=field), None
    spec = _resolve_step(value)
    return spec.name, spec


def _normalize_edge_refs(edges: Sequence[EdgeRef]) -> Tuple[Tuple[Edge, ...], Tuple['StepSpec', ...]]:
    if not edges:
        return (), ()
    normalized = []
    steps = []
    for edge in edges:
        pair = tuple(edge)
        if len(pair) != _EDGE_PAIR_LEN:
            raise ValueError('edges must be pairs of step names')
        upstream, upstream_spec = _resolve_step_ref(pair[0], field='edge source')
        downstream, downstream_spec = _resolve_step_ref(pair[1], field='edge target')
        normalized.append((upstream, downstream))
        if upstream_spec is not None:
            steps.append(upstream_spec)
        if downstream_spec is not None:
            steps.append(downstream_spec)
    return tuple(normalized), tuple(steps)


def _to_deps(value: Optional[Mapping[str, object]]) -> Optional[PMap[str, object]]:
    if value is None:
        return None
    return to_pmap(value)


def _unique_edges(edges: Tuple[Edge, ...]) -> Tuple[Edge, ...]:
    seen = set()
    ordered = []
    for edge in edges:
        if edge in seen:
            continue
        seen.add(edge)
        ordered.append(edge)
    return tuple(sorted(ordered))


def _infer_edges_from_io(steps: Sequence['StepSpec']) -> Tuple[Edge, ...]:
    producers = {}
    for step in steps:
        for output in step.outputs:
            producers.setdefault(output, []).append(step.name)

    edges = []
    for step in steps:
        for input_id in step.inputs:
            for upstream in producers.get(input_id, ()):
                if upstream == step.name:
                    continue
                edges.append((upstream, step.name))

    return _unique_edges(tuple(edges))


def _topological_order(step_names: Iterable[str], edges: Iterable[Edge]) -> Tuple[str, ...]:
    sorter = TopologicalSorter()
    names = sorted(set(step_names))
    for name in names:
        sorter.add(name)
    for upstream, downstream in sorted(edges):
        sorter.add(downstream, upstream)
    return tuple(sorter.static_order())


def _infer_schedule_granularity(schedule: str) -> Optional[str]:
    if not schedule or not isinstance(schedule, str):
        return None
    raw = schedule.strip()
    if not raw:
        return None
    lowered = raw.lower()
    keyword = {
        '@hourly': 'hour',
        '@daily': 'day',
        '@weekly': 'week',
        '@monthly': 'month',
    }.get(lowered)
    if keyword:
        return keyword
    inferred = _infer_schedule_granularity_with_croniter(raw)
    if inferred:
        return inferred
    return _infer_schedule_granularity_from_fields(lowered)


def _infer_schedule_granularity_with_croniter(schedule: str) -> Optional[str]:
    if not optional_available(_CRONITER):
        return None
    try:
        croniter = _CRONITER.require('croniter')
    except Exception:
        return None
    try:
        base = _CRON_BASELINE
        iterator = croniter.croniter(schedule, base)
        first = iterator.get_next(datetime)
        second = iterator.get_next(datetime)
    except Exception:
        return None
    return _granularity_from_seconds((second - first).total_seconds())


def _granularity_from_seconds(seconds: float) -> Optional[str]:
    if seconds <= 0:
        return None
    day = 24 * 60 * 60
    week = 7 * day
    month = 28 * day
    if seconds < day:
        return 'hour'
    if seconds < week:
        return 'day'
    if seconds < month:
        return 'week'
    return 'month'


def _infer_schedule_granularity_from_fields(value: str) -> Optional[str]:
    parts = value.split()
    if len(parts) != _CRON_FIELD_COUNT:
        return None
    _minute, hour, day, month, dow = parts
    if dow != '*' and day == '*':
        return 'week'
    if day != '*' and month == '*':
        return 'month'
    if hour != '*' and day == '*' and dow == '*':
        return 'day'
    if hour == '*' and day == '*' and dow == '*':
        return 'hour'
    return None


def _infer_deps(fn: Callable[..., object]) -> PMap[str, object]:
    comp = Computation.from_function(fn)
    return pmap(dict(comp.dep.items()))


def _normalize_deps(fn: Callable[..., object], deps: Optional[PMap[str, object]]) -> PMap[str, object]:
    if deps is None:
        return _infer_deps(fn)
    for key in deps:
        normalized = normalize_non_empty_str(key, field='deps key')
        if normalized != key:
            raise ValueError('deps keys must be normalized')
    return deps


@attrs.frozen
class StepSpec:
    """Pipeline step definition for orchestration export."""

    name: str
    fn: Callable[..., object]
    deps: Optional[PMap[str, object]] = attrs.field(default=None, converter=_to_deps)
    inputs: Tuple[str, ...] = attrs.field(default=(), converter=_to_tuple)
    outputs: Tuple[str, ...] = attrs.field(default=(), converter=_to_tuple)
    retries: int = 0
    timeout_s: Optional[int] = None
    tags: Tuple[str, ...] = attrs.field(default=(), converter=_to_tuple)
    metadata: PMap[str, object] = attrs.field(factory=pmap, converter=_to_metadata)

    def __attrs_post_init__(self) -> None:
        name = normalize_non_empty_str(self.name, field='StepSpec name')
        object.__setattr__(self, 'name', name)
        if not callable(self.fn):
            raise TypeError('StepSpec fn must be callable')
        deps = _normalize_deps(self.fn, self.deps)
        object.__setattr__(self, 'deps', deps)
        object.__setattr__(self, 'inputs', normalize_str_sequence(self.inputs, field='inputs'))
        object.__setattr__(self, 'outputs', normalize_str_sequence(self.outputs, field='outputs'))
        object.__setattr__(self, 'tags', normalize_str_sequence(self.tags, field='tags'))
        if not isinstance(self.retries, int) or self.retries < 0:
            raise ValueError('retries must be a non-negative integer')
        if self.timeout_s is not None and self.timeout_s <= 0:
            raise ValueError('timeout_s must be positive when set')

    def to_computation(self) -> Computation:
        return Computation.from_function(self.fn)


@attrs.frozen
class PipelineSpec:
    """Orchestrator-neutral pipeline specification."""

    name: str
    steps: Tuple[StepSpec, ...] = attrs.field(converter=_to_tuple)
    edges: Tuple[Edge, ...] = attrs.field(default=(), converter=_to_edges)
    schedule: Optional[str] = None
    mode: str = 'batch'
    owner: Optional[str] = None
    tags: Tuple[str, ...] = attrs.field(default=(), converter=_to_tuple)
    metadata: PMap[str, object] = attrs.field(factory=pmap, converter=_to_metadata)

    def __attrs_post_init__(self) -> None:
        name = normalize_non_empty_str(self.name, field='PipelineSpec name')
        object.__setattr__(self, 'name', name)
        mode = normalize_non_empty_str(self.mode, field='mode')
        object.__setattr__(self, 'mode', mode)
        object.__setattr__(self, 'tags', normalize_str_sequence(self.tags, field='tags'))
        if self.steps:
            inferred = _infer_edges_from_io(self.steps)
            if inferred:
                merged = _unique_edges(tuple(self.edges) + inferred)
                object.__setattr__(self, 'edges', merged)

    def step_names(self) -> Tuple[str, ...]:
        return tuple(step.name for step in self.steps)

    def step_map(self) -> dict:
        return {step.name: step for step in self.steps}

    def step(self, name: str) -> StepSpec:
        return self.step_map()[name]

    def deterministic_edges(self) -> Tuple[Edge, ...]:
        return _unique_edges(self.edges)

    def ordered_step_names(self) -> Tuple[str, ...]:
        return _topological_order(self.step_names(), self.deterministic_edges())

    def ordered_steps(self) -> Tuple[StepSpec, ...]:
        step_map = self.step_map()
        return tuple(step_map[name] for name in self.ordered_step_names())

    def metadata_for_step(
        self,
        step: StepSpec,
        *,
        defaults: Optional[Mapping[str, object]] = None,
    ) -> PMap[str, object]:
        return merge_metadata(self.metadata, step.metadata, defaults=defaults)

    def validate(
        self,
        *,
        registry: Optional[MetadataRegistry] = None,
        strict: bool = False,
        profile: Optional[str] = 'base',
        policy_engine: Optional[PolicyEngine] = None,
    ) -> list:
        issues = []
        registry = registry or DEFAULT_METADATA_REGISTRY

        step_names = [step.name for step in self.steps]
        duplicates = sorted(name for name, count in Counter(step_names).items() if count > 1)
        for name in duplicates:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message=f"duplicate step name: '{name}'",
                    key=name,
                )
            )

        known = set(step_names)
        for upstream, downstream in self.edges:
            if upstream not in known or downstream not in known:
                issues.append(
                    issue(
                        level=LEVEL_ERROR,
                        message=f'edge references unknown step: {upstream} -> {downstream}',
                    )
                )

        try:
            _topological_order(step_names, [edge for edge in self.edges if edge[0] in known and edge[1] in known])
        except CycleError:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='pipeline graph contains a cycle',
                )
            )

        issues.extend(
            validate_metadata(
                self.metadata,
                registry=registry,
                strict=strict,
                scope='pipeline',
                profile=profile,
                policy_engine=policy_engine,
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
            inferred = _infer_schedule_granularity(self.schedule)
            if inferred and inferred != granularity:
                level = LEVEL_ERROR if strict else LEVEL_WARNING
                issues.append(
                    issue(
                        level=level,
                        message=(
                            f"partition.granularity '{granularity}' conflicts with schedule '{self.schedule}'"
                        ),
                        key='partition.granularity',
                    )
                )

        for step in self.steps:
            for meta_issue in validate_metadata(
                step.metadata,
                registry=registry,
                strict=strict,
                scope='step',
                profile=profile,
                policy_engine=policy_engine,
            ):
                issues.append(
                    issue(
                        level=meta_issue.level,
                        message=f"step '{step.name}': {meta_issue.message}",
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


@attrs.frozen
class PipelinePlan:
    """Compiled pipeline with deterministic ordering."""

    spec: PipelineSpec
    computations: PMap[str, Computation]
    order: Tuple[str, ...]
    edges: Tuple[Edge, ...]

    def ordered_steps(self) -> Tuple[StepSpec, ...]:
        step_map = self.spec.step_map()
        return tuple(step_map[name] for name in self.order)


@attrs.frozen
class PipelineCompiler:
    """Compile PipelineSpec into PipelinePlan."""

    def compile_spec(
        self,
        spec: PipelineSpec,
        *,
        registry: Optional[MetadataRegistry] = None,
        strict: bool = False,
        profile: Optional[str] = 'base',
        policy_engine: Optional[PolicyEngine] = None,
    ) -> PipelinePlan:
        spec.assert_valid(
            registry=registry,
            strict=strict,
            profile=profile,
            policy_engine=policy_engine,
        )
        computations = pmap({step.name: step.to_computation() for step in spec.steps})
        order = spec.ordered_step_names()
        edges = spec.deterministic_edges()
        return PipelinePlan(
            spec=spec,
            computations=computations,
            order=order,
            edges=edges,
        )


@attrs.frozen
class PipelineRunner:
    """Execute PipelinePlan locally using Injector."""

    def run_plan(
        self,
        plan: PipelinePlan,
        overrides: Optional[Mapping[str, object]] = None,
        *,
        injector: Optional[Injector] = None,
    ) -> Mapping[str, Result]:
        overrides = dict(overrides or {})
        injector = injector or Injector()
        step_map = plan.spec.step_map()
        results = {}
        for step_name in plan.order:
            step = step_map[step_name]
            results[step_name] = injector.run(step.fn, **overrides)
        return results


DEFAULT_PIPELINE_COMPILER = PipelineCompiler()
DEFAULT_PIPELINE_RUNNER = PipelineRunner()


def compile_pipeline(
    spec: PipelineSpec,
    *,
    registry: Optional[MetadataRegistry] = None,
    strict: bool = False,
    profile: Optional[str] = 'base',
    policy_engine: Optional[PolicyEngine] = None,
) -> PipelinePlan:
    return compile_spec(
        spec,
        DEFAULT_PIPELINE_COMPILER,
        registry=registry,
        strict=strict,
        profile=profile,
        policy_engine=policy_engine,
    )


def validate_spec(
    spec: PipelineSpec,
    *,
    registry: Optional[MetadataRegistry] = None,
    strict: bool = False,
    profile: Optional[str] = 'base',
    policy_engine: Optional[PolicyEngine] = None,
) -> Tuple[str, ...]:
    """Validate a pipeline spec and return deterministic order."""
    plan = compile_pipeline(
        spec,
        registry=registry,
        strict=strict,
        profile=profile,
        policy_engine=policy_engine,
    )
    return plan.order


def run_pipeline_locally(
    spec: PipelineSpec,
    overrides: Optional[Mapping[str, object]] = None,
    *,
    injector: Optional[Injector] = None,
    registry: Optional[MetadataRegistry] = None,
    strict: bool = False,
    profile: Optional[str] = 'base',
    policy_engine: Optional[PolicyEngine] = None,
) -> Mapping[str, Result]:
    """Execute a pipeline locally with Injector."""
    plan = compile_pipeline(
        spec,
        registry=registry,
        strict=strict,
        profile=profile,
        policy_engine=policy_engine,
    )
    return run_plan(
        plan,
        DEFAULT_PIPELINE_RUNNER,
        overrides=overrides,
        injector=injector,
    )


def export_mermaid(spec: PipelineSpec) -> str:
    """Export a PipelineSpec as a Mermaid flowchart."""
    lines = ['flowchart TD']
    for name in spec.ordered_step_names():
        lines.append(f'    {name}')
    for upstream, downstream in spec.deterministic_edges():
        lines.append(f'    {upstream} --> {downstream}')
    return '\n'.join(lines)


@attrs.define(slots=True)
class PipelineBuilder:
    """Fluent builder for PipelineSpec."""

    name: str
    _steps: Tuple[StepSpec, ...] = attrs.field(factory=tuple)
    _edges: Tuple[Edge, ...] = attrs.field(factory=tuple)
    _schedule: Optional[str] = None
    _mode: str = 'batch'
    _owner: Optional[str] = None
    _tags: Tuple[str, ...] = attrs.field(factory=tuple)
    _metadata: PMap[str, object] = attrs.field(factory=pmap, converter=_to_metadata)
    _default_retries: Optional[int] = None
    _default_timeout_s: Optional[int] = None

    def steps(self, *steps: StepLike) -> 'PipelineBuilder':
        self._steps = tuple(_resolve_step(step) for step in steps)
        return self

    def edges(self, *edges: EdgeRef) -> 'PipelineBuilder':
        normalized, steps = _normalize_edge_refs(edges)
        self._steps = _merge_steps(self._steps, steps)
        self._edges = _to_edges(normalized)
        return self

    def connect(self, upstream: StepRef, downstream: StepRef) -> 'PipelineBuilder':
        normalized, steps = _normalize_edge_refs(((upstream, downstream),))
        self._steps = _merge_steps(self._steps, steps)
        self._edges = _to_edges((*self._edges, *normalized))
        return self

    def fanout(self, upstream: StepRef, *downstreams: StepRef) -> 'PipelineBuilder':
        if not downstreams:
            raise ValueError('fanout requires at least one downstream')
        upstream_name, upstream_step = _resolve_step_ref(upstream, field='fanout upstream')
        extra_steps = []
        if upstream_step is not None:
            extra_steps.append(upstream_step)
        downstream_names = []
        for value in downstreams:
            name, step = _resolve_step_ref(value, field='fanout downstream')
            downstream_names.append(name)
            if step is not None:
                extra_steps.append(step)
        if extra_steps:
            self._steps = _merge_steps(self._steps, extra_steps)
        edges = _fanout_edges_from_steps(self._steps, upstream_name, downstream_names)
        self._edges = _to_edges((*self._edges, *edges))
        return self

    def schedule(self, value: str) -> 'PipelineBuilder':
        self._schedule = value
        return self

    def mode(self, value: str) -> 'PipelineBuilder':
        self._mode = value
        return self

    def owner(self, value: str) -> 'PipelineBuilder':
        self._owner = value
        return self

    def tags(self, *values: str) -> 'PipelineBuilder':
        self._tags = _to_tuple(values)
        return self

    def metadata(self, values: Mapping[str, object]) -> 'PipelineBuilder':
        current = dict(self._metadata)
        current.update(values)
        self._metadata = pmap(current)
        return self

    def retries(self, value: int) -> 'PipelineBuilder':
        if value < 0:
            raise ValueError('retries must be non-negative')
        self._default_retries = value
        return self

    def timeout_s(self, value: int) -> 'PipelineBuilder':
        if value <= 0:
            raise ValueError('timeout_s must be positive')
        self._default_timeout_s = value
        return self

    def build(self) -> PipelineSpec:
        steps = [_apply_defaults(step, self._default_retries, self._default_timeout_s) for step in self._steps]
        edges = _unique_edges(self._edges)
        if steps:
            inferred = _infer_edges_from_io(steps)
            if inferred:
                edges = _unique_edges(edges + inferred)
            if not edges:
                edges = tuple((steps[i].name, steps[i + 1].name) for i in range(len(steps) - 1))
        return PipelineSpec(
            name=self.name,
            steps=tuple(steps),
            edges=edges,
            schedule=self._schedule,
            mode=self._mode,
            owner=self._owner,
            tags=self._tags,
            metadata=self._metadata,
        )


def _apply_defaults(
    step: StepSpec,
    default_retries: Optional[int],
    default_timeout_s: Optional[int],
) -> StepSpec:
    retries = step.retries
    if default_retries is not None and retries == 0:
        retries = default_retries
    timeout_s = step.timeout_s
    if default_timeout_s is not None and timeout_s is None:
        timeout_s = default_timeout_s
    if retries != step.retries or timeout_s != step.timeout_s:
        return attrs.evolve(step, retries=retries, timeout_s=timeout_s)
    return step


def _resolve_step(step: StepLike) -> StepSpec:
    if isinstance(step, StepSpec):
        return step
    if callable(step):
        spec = getattr(step, _STEP_ATTR, None)
        if isinstance(spec, StepSpec):
            return spec
        return StepSpec(name=getattr(step, '__name__', 'step'), fn=step)
    raise TypeError('step must be a StepSpec or callable')


def _noop_step() -> None:
    return None


_SOURCE_ALIASES = {
    'type': 'source.type',
    'path': 'source.path',
    'uri': 'source.uri',
    'format': 'source.format',
    'params': 'source.params',
    'table': 'source.table',
    'url': 'source.url',
    'pk': 'source.pk',
}
_SINK_ALIASES = {
    'type': 'sink.type',
    'path': 'sink.path',
    'uri': 'sink.uri',
    'format': 'sink.format',
    'table': 'sink.table',
    'database': 'sink.database',
    'mode': 'sink.mode',
}


def _apply_prefix_aliases(
    values: Mapping[str, object],
    prefix: str,
    aliases: Mapping[str, str],
) -> dict:
    mapped = {}
    for key, value in values.items():
        if key.startswith(prefix):
            mapped[key] = value
            continue
        alias = aliases.get(key)
        if alias:
            if alias not in mapped:
                mapped[alias] = value
            continue
        mapped[key] = value
    return mapped


def _merge_step_metadata(
    base: Mapping[str, object],
    metadata: Optional[Mapping[str, object]],
) -> Mapping[str, object]:
    merged = dict(metadata or {})
    merged.update(base)
    return merged


def step(
    _fn: Optional[Callable[..., object]] = None,
    *,
    name: Optional[str] = None,
    deps: Optional[Mapping[str, object]] = None,
    inputs: Optional[Sequence[str]] = None,
    outputs: Optional[Sequence[str]] = None,
    retries: int = 0,
    timeout_s: Optional[int] = None,
    tags: Optional[Sequence[str]] = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> Callable[..., object]:
    """Decorate a function as a pipeline step."""

    def decorator(fn: Callable[..., object]) -> Callable[..., object]:
        spec = StepSpec(
            name=name or getattr(fn, '__name__', 'step'),
            fn=fn,
            deps=deps,
            inputs=inputs,
            outputs=outputs,
            retries=retries,
            timeout_s=timeout_s,
            tags=tags,
            metadata=metadata,
        )
        setattr(fn, _STEP_ATTR, spec)
        return fn

    if _fn is None:
        return decorator
    return decorator(_fn)


def extract_step(
    *,
    name: str,
    source: Mapping[str, object],
    outputs: Optional[Sequence[str]] = None,
    inputs: Optional[Sequence[str]] = None,
    retries: int = 0,
    timeout_s: Optional[int] = None,
    tags: Optional[Sequence[str]] = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> StepSpec:
    """Create a metadata-driven extract step."""
    if not isinstance(source, Mapping):
        raise TypeError('source must be a mapping')
    normalized = _apply_prefix_aliases(source, 'source.', _SOURCE_ALIASES)
    merged = _merge_step_metadata(normalized, metadata)
    return StepSpec(
        name=name,
        fn=_noop_step,
        inputs=inputs,
        outputs=outputs,
        retries=retries,
        timeout_s=timeout_s,
        tags=tags,
        metadata=merged,
    )


def load_step(
    *,
    name: str,
    sink: Mapping[str, object],
    inputs: Optional[Sequence[str]] = None,
    outputs: Optional[Sequence[str]] = None,
    retries: int = 0,
    timeout_s: Optional[int] = None,
    tags: Optional[Sequence[str]] = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> StepSpec:
    """Create a metadata-driven load step."""
    if not isinstance(sink, Mapping):
        raise TypeError('sink must be a mapping')
    normalized = _apply_prefix_aliases(sink, 'sink.', _SINK_ALIASES)
    merged = _merge_step_metadata(normalized, metadata)
    return StepSpec(
        name=name,
        fn=_noop_step,
        inputs=inputs,
        outputs=outputs,
        retries=retries,
        timeout_s=timeout_s,
        tags=tags,
        metadata=merged,
    )


def sql_step(
    *,
    name: str,
    path: str,
    dialect: str,
    inputs: Optional[Sequence[str]] = None,
    outputs: Optional[Sequence[str]] = None,
    mode: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
    retries: int = 0,
    timeout_s: Optional[int] = None,
    tags: Optional[Sequence[str]] = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> StepSpec:
    """Create a SQL step with script metadata."""
    sql_path = normalize_non_empty_str(path, field='sql.path')
    sql_dialect = normalize_non_empty_str(dialect, field='sql.dialect')
    merged = dict(metadata or {})
    merged['sql.path'] = sql_path
    merged['sql.dialect'] = sql_dialect
    if mode is not None:
        merged['sql.mode'] = normalize_non_empty_str(mode, field='sql.mode')
    if params:
        if not isinstance(params, Mapping):
            raise TypeError('params must be a mapping')
        merged['sql.params'] = dict(params)
    return StepSpec(
        name=name,
        fn=_noop_step,
        inputs=inputs,
        outputs=outputs,
        retries=retries,
        timeout_s=timeout_s,
        tags=tags,
        metadata=merged,
    )


def dolphindb_step(
    *,
    name: str,
    script_path: str,
    inputs: Optional[Sequence[str]] = None,
    outputs: Optional[Sequence[str]] = None,
    database: Optional[str] = None,
    target_table: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
    retries: int = 0,
    timeout_s: Optional[int] = None,
    tags: Optional[Sequence[str]] = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> StepSpec:
    """Create a DolphinDB in-db transform step."""
    script_path = normalize_non_empty_str(script_path, field='ddb.script.path')
    merged = dict(metadata or {})
    merged['ddb.script.path'] = script_path
    if database is not None:
        merged['ddb.database'] = normalize_non_empty_str(database, field='ddb.database')
    if target_table is not None:
        merged['ddb.target.table'] = normalize_non_empty_str(target_table, field='ddb.target.table')
    if params:
        if not isinstance(params, Mapping):
            raise TypeError('params must be a mapping')
        merged['ddb.params'] = dict(params)
    return StepSpec(
        name=name,
        fn=_noop_step,
        inputs=inputs,
        outputs=outputs,
        retries=retries,
        timeout_s=timeout_s,
        tags=tags,
        metadata=merged,
    )


def pipeline(name: str, *, metadata: Optional[Mapping[str, object]] = None) -> PipelineBuilder:
    """Create a pipeline builder."""
    return PipelineBuilder(name=name, metadata=metadata or {})


def _apply_builder_options(
    builder: PipelineBuilder,
    *,
    schedule: Optional[str],
    mode: Optional[str],
    owner: Optional[str],
    tags: Optional[Sequence[str]],
    retries: Optional[int],
    timeout_s: Optional[int],
) -> PipelineBuilder:
    if schedule is not None:
        builder.schedule(schedule)
    if mode is not None:
        builder.mode(mode)
    if owner is not None:
        builder.owner(owner)
    if tags is not None:
        builder.tags(*tags)
    if retries is not None:
        builder.retries(retries)
    if timeout_s is not None:
        builder.timeout_s(timeout_s)
    return builder


def etl(
    name: str,
    *steps: StepLike,
    metadata: Optional[Mapping[str, object]] = None,
    schedule: Optional[str] = None,
    mode: Optional[str] = None,
    owner: Optional[str] = None,
    tags: Optional[Sequence[str]] = None,
    retries: Optional[int] = None,
    timeout_s: Optional[int] = None,
) -> PipelineSpec:
    """Create a PipelineSpec from steps using the default builder."""
    builder = pipeline(name, metadata=metadata).steps(*steps)
    builder = _apply_builder_options(
        builder,
        schedule=schedule,
        mode=mode,
        owner=owner,
        tags=tags,
        retries=retries,
        timeout_s=timeout_s,
    )
    return builder.build()


def _fanout_edges_from_steps(
    steps: Tuple[StepSpec, ...],
    upstream: str,
    downstreams: Sequence[str],
) -> Tuple[Edge, ...]:
    upstream = normalize_non_empty_str(upstream, field='fanout upstream')
    downstreams = normalize_str_sequence(downstreams, field='fanout downstreams')
    if not downstreams:
        raise ValueError('fanout downstreams must be non-empty')
    if upstream in downstreams:
        raise ValueError('fanout downstreams must not include upstream')
    step_names = tuple(step.name for step in steps)
    if upstream not in step_names:
        raise ValueError('fanout upstream must be present in steps')
    missing = [name for name in downstreams if name not in step_names]
    if missing:
        raise ValueError('fanout downstreams must be present in steps')
    upstream_index = step_names.index(upstream)
    edges = [(step_names[i], step_names[i + 1]) for i in range(upstream_index)]
    edges.extend((upstream, name) for name in downstreams)
    return tuple(edges)


def etl_fanout(
    name: str,
    *steps: StepLike,
    upstream: str,
    downstreams: Sequence[str],
    metadata: Optional[Mapping[str, object]] = None,
    schedule: Optional[str] = None,
    mode: Optional[str] = None,
    owner: Optional[str] = None,
    tags: Optional[Sequence[str]] = None,
    retries: Optional[int] = None,
    timeout_s: Optional[int] = None,
) -> PipelineSpec:
    """Create a fan-out PipelineSpec from steps using the default builder."""
    builder = pipeline(name, metadata=metadata).steps(*steps)
    edges = _fanout_edges_from_steps(builder._steps, upstream, downstreams)
    builder.edges(*edges)
    builder = _apply_builder_options(
        builder,
        schedule=schedule,
        mode=mode,
        owner=owner,
        tags=tags,
        retries=retries,
        timeout_s=timeout_s,
    )
    return builder.build()

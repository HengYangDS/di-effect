"""Pipeline step factories.

Responsibility: Define reusable step helpers and defaults for pipeline specs.
Usage: Use to declare extract/load/sql steps.
Boundary: Does not execute steps.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat import attrs
from di_effect_core.computation.core import Computation
from di_effect_core.normalize.sequence import normalize_str_sequence
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.runtime.effect import Effect
from di_effect_data.metadata_keys import DDB_DATABASE
from di_effect_data.metadata_keys import DDB_PARAMS
from di_effect_data.metadata_keys import DDB_SCRIPT_PATH
from di_effect_data.metadata_keys import DDB_TARGET_TABLE
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.metadata_keys import SQL_MODE
from di_effect_data.metadata_keys import SQL_PARAMS
from di_effect_data.metadata_keys import SQL_PATH
from di_effect_data.runtime import RunContext

if TYPE_CHECKING:
    from di_effect_data.pipeline.builder import PipelineBuilder
    from di_effect_data.pipeline.spec.core import StepSpec
    from di_effect_data.pipeline.spec.helpers import Edge
    from di_effect_data.pipeline.spec.helpers import StepLike

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'dolphindb_step',
    'extract_step',
    'load_step',
    'pipeline',
    'sql_step',
    'step',
]

# ============================================================================
# Types and Constants
# ============================================================================

_STEP_ATTR = '__di_effect_step_spec__'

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
    'params': 'sink.params',
}

# ============================================================================
# Public API
# ============================================================================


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
    run_context: Optional[RunContext] = None,
) -> Callable[..., object]:
    """Decorate a function as a pipeline step."""
    from di_effect_data.pipeline.spec.core import StepSpec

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
            run_context=run_context,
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
    run_context: Optional[RunContext] = None,
) -> 'StepSpec':
    """Create a metadata-driven extract step."""
    from di_effect_data.pipeline.spec.core import StepSpec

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
        run_context=run_context,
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
    run_context: Optional[RunContext] = None,
) -> 'StepSpec':
    """Create a metadata-driven load step."""
    from di_effect_data.pipeline.spec.core import StepSpec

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
        run_context=run_context,
    )


def sql_step(  # noqa: PLR0913 - pipeline step parameters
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
    run_context: Optional[RunContext] = None,
) -> 'StepSpec':
    """Create a SQL step with script metadata."""
    from di_effect_data.pipeline.spec.core import StepSpec

    sql_path = normalize_non_empty_str(path, field=SQL_PATH)
    sql_dialect = normalize_non_empty_str(dialect, field=SQL_DIALECT)
    merged = dict(metadata or {})
    merged[SQL_PATH] = sql_path
    merged[SQL_DIALECT] = sql_dialect
    if mode is not None:
        merged[SQL_MODE] = normalize_non_empty_str(mode, field=SQL_MODE)
    if params:
        if not isinstance(params, Mapping):
            raise TypeError('params must be a mapping')
        merged[SQL_PARAMS] = dict(params)
    return StepSpec(
        name=name,
        fn=_noop_step,
        inputs=inputs,
        outputs=outputs,
        retries=retries,
        timeout_s=timeout_s,
        tags=tags,
        metadata=merged,
        run_context=run_context,
    )


def dolphindb_step(  # noqa: PLR0913 - pipeline step parameters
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
    run_context: Optional[RunContext] = None,
) -> 'StepSpec':
    """Create a DolphinDB in-db transform step."""
    from di_effect_data.pipeline.spec.core import StepSpec

    script_path = normalize_non_empty_str(script_path, field=DDB_SCRIPT_PATH)
    merged = dict(metadata or {})
    merged[DDB_SCRIPT_PATH] = script_path
    if database is not None:
        merged[DDB_DATABASE] = normalize_non_empty_str(database, field=DDB_DATABASE)
    if target_table is not None:
        merged[DDB_TARGET_TABLE] = normalize_non_empty_str(
            target_table,
            field=DDB_TARGET_TABLE,
        )
    if params:
        if not isinstance(params, Mapping):
            raise TypeError('params must be a mapping')
        merged[DDB_PARAMS] = dict(params)
    return StepSpec(
        name=name,
        fn=_noop_step,
        inputs=inputs,
        outputs=outputs,
        retries=retries,
        timeout_s=timeout_s,
        tags=tags,
        metadata=merged,
        run_context=run_context,
    )


def pipeline(
    name: str,
    *,
    metadata: Optional[Mapping[str, object]] = None,
    run_context: Optional[RunContext] = None,
    require_run_context: bool = False,
) -> 'PipelineBuilder':
    """Create a pipeline builder."""
    from di_effect_data.pipeline.builder import PipelineBuilder

    builder = PipelineBuilder(name=name, metadata=metadata or {}, run_context=run_context)
    if require_run_context:
        builder.metadata({'run.context.required': True})
    return builder


# ============================================================================
# Private Helpers
# ============================================================================


def _apply_defaults(
    step: 'StepSpec',
    default_retries: Optional[int],
    default_timeout_s: Optional[int],
) -> 'StepSpec':
    """Apply defaults."""
    retries = step.retries
    if default_retries is not None and retries == 0:
        retries = default_retries
    timeout_s = step.timeout_s
    if default_timeout_s is not None and timeout_s is None:
        timeout_s = default_timeout_s
    if retries != step.retries or timeout_s != step.timeout_s:
        return attrs.evolve(step, retries=retries, timeout_s=timeout_s)
    return step


def _resolve_step(step: 'StepLike') -> 'StepSpec':
    """Resolve step."""
    from di_effect_data.pipeline.spec.core import StepSpec

    if isinstance(step, StepSpec):
        return step
    if isinstance(step, Computation):
        return StepSpec(name=_step_name(step._fn), fn=step)
    if isinstance(step, Effect):
        return StepSpec(name=_step_name(step._fn), fn=step)
    if callable(step):
        spec = getattr(step, _STEP_ATTR, None)
        if isinstance(spec, StepSpec):
            return spec
        return StepSpec(name=_step_name(step), fn=step)
    raise TypeError('step must be a StepSpec, callable, Effect, or Computation')


def _step_name(value: object) -> str:
    """Return step name."""
    name = getattr(value, '__name__', None)
    if name:
        return name
    return 'step'


def _noop_step() -> None:
    return None


def _apply_prefix_aliases(
    values: Mapping[str, object],
    prefix: str,
    aliases: Mapping[str, str],
) -> dict:
    """Apply prefix aliases."""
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
    """Merge step metadata."""
    merged = dict(metadata or {})
    merged.update(base)
    return merged


def _fanout_edges_from_steps(
    steps: Tuple['StepSpec', ...],
    upstream: str,
    downstreams: Sequence[str],
) -> Tuple['Edge', ...]:
    """Return fanout edges from steps."""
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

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
from typing import cast

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_core.computation.core import Computation
from di_effect_core.normalize.sequence import normalize_str_sequence
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.runtime.effect import Effect
from di_effect_data.metadata_keys import DDB_DATABASE
from di_effect_data.metadata_keys import DDB_PARAMS
from di_effect_data.metadata_keys import DDB_TARGET_TABLE
from di_effect_data.metadata_keys import RESOURCE_TYPE
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.metadata_keys import SQL_MODE
from di_effect_data.metadata_keys import SQL_PARAMS
from di_effect_data.runtime import RunContext

if TYPE_CHECKING:
    from di_effect_data.pipeline.builder import PipelineBuilder
    from di_effect_data.pipeline.spec.core import StepSpec
    from di_effect_data.pipeline.spec.normalization import Edge
    from di_effect_data.pipeline.spec.normalization import StepLike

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

_METADATA_NAMESPACE_SEPARATOR = '.'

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
    """Decorate a function as a pipeline step.

    Args:
        _fn (Optional[Callable[..., object]]): Input  fn.
        name (Optional[str]): Item name.
        deps (Optional[Mapping[str, object]]): Input deps.
        inputs (Optional[Sequence[str]]): Input inputs.
        outputs (Optional[Sequence[str]]): Input outputs.
        retries (int): Input retries.
        timeout_s (Optional[int]): Input timeout s.
        tags (Optional[Sequence[str]]): Input tags.
        metadata (Optional[Mapping[str, object]]): Metadata mapping.
        run_context (Optional[RunContext]): Input run context.

    Returns:
        Callable[..., object]: Computed result.
    """
    from di_effect_data.pipeline.spec.core import StepSpec

    normalized_inputs = _normalize_optional_names(inputs, field='step inputs')
    normalized_outputs = _normalize_optional_names(outputs, field='step outputs')
    normalized_tags = _normalize_optional_names(tags, field='step tags')

    def decorator(fn: Callable[..., object]) -> Callable[..., object]:
        spec = StepSpec(
            name=name or getattr(fn, '__name__', 'step'),
            fn=fn,
            deps=deps,
            inputs=normalized_inputs,
            outputs=normalized_outputs,
            retries=retries,
            timeout_s=timeout_s,
            tags=normalized_tags,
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
    """Create a metadata-driven extract step.

    Args:
        name (str): Step name.
        source (Mapping[str, object]): Source metadata mapping (keys must be namespaced, for example source.type).
        outputs (Optional[Sequence[str]]): Optional output dataset names.
        inputs (Optional[Sequence[str]]): Optional input dataset names.
        retries (int): Retry count.
        timeout_s (Optional[int]): Optional timeout in seconds.
        tags (Optional[Sequence[str]]): Optional tags.
        metadata (Optional[Mapping[str, object]]): Optional additional metadata.
        run_context (Optional[RunContext]): Optional run context override.

    Returns:
        StepSpec: Step specification.

    Raises:
        TypeError: If source is not a mapping.
        ValueError: If source metadata keys are not namespaced.
    """
    from di_effect_data.pipeline.spec.core import StepSpec

    if not isinstance(source, Mapping):
        raise TypeError('source must be a mapping')
    normalized_inputs = _normalize_optional_names(inputs, field='extract inputs')
    normalized_outputs = _normalize_optional_names(outputs, field='extract outputs')
    normalized_tags = _normalize_optional_names(tags, field='extract tags')
    normalized, invalid = _validate_namespaced_keys(source)
    if invalid:
        raise ValueError(_format_namespaced_key_error('source', invalid))
    merged = _merge_step_metadata(normalized, metadata)
    return StepSpec(
        name=name,
        fn=_noop_step,
        inputs=normalized_inputs,
        outputs=normalized_outputs,
        retries=retries,
        timeout_s=timeout_s,
        tags=normalized_tags,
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
    """Create a metadata-driven load step.

    Args:
        name (str): Step name.
        sink (Mapping[str, object]): Sink metadata mapping (keys must be namespaced, for example sink.type).
        inputs (Optional[Sequence[str]]): Optional input dataset names.
        outputs (Optional[Sequence[str]]): Optional output dataset names.
        retries (int): Retry count.
        timeout_s (Optional[int]): Optional timeout in seconds.
        tags (Optional[Sequence[str]]): Optional tags.
        metadata (Optional[Mapping[str, object]]): Optional additional metadata.
        run_context (Optional[RunContext]): Optional run context override.

    Returns:
        StepSpec: Step specification.

    Raises:
        TypeError: If sink is not a mapping.
        ValueError: If sink metadata keys are not namespaced.
    """
    from di_effect_data.pipeline.spec.core import StepSpec

    if not isinstance(sink, Mapping):
        raise TypeError('sink must be a mapping')
    normalized_inputs = _normalize_optional_names(inputs, field='load inputs')
    normalized_outputs = _normalize_optional_names(outputs, field='load outputs')
    normalized_tags = _normalize_optional_names(tags, field='load tags')
    normalized, invalid = _validate_namespaced_keys(sink)
    if invalid:
        raise ValueError(_format_namespaced_key_error('sink', invalid))
    merged = _merge_step_metadata(normalized, metadata)
    return StepSpec(
        name=name,
        fn=_noop_step,
        inputs=normalized_inputs,
        outputs=normalized_outputs,
        retries=retries,
        timeout_s=timeout_s,
        tags=normalized_tags,
        metadata=merged,
        run_context=run_context,
    )


def sql_step(  # noqa: PLR0913 - pipeline step parameters
    *,
    name: str,
    resource_uri: str,
    dialect: Optional[str] = None,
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
    """Create a SQL step with resource metadata.

    Args:
        name (str): Step name.
        resource_uri (str): SQL resource URI or path.
        dialect (Optional[str]): SQL dialect when resource_uri is not a res:// URI.
        inputs (Optional[Sequence[str]]): Input dataset names.
        outputs (Optional[Sequence[str]]): Output dataset names.
        mode (Optional[str]): Optional execution mode.
        params (Optional[Mapping[str, object]]): Optional SQL parameter mapping.
        retries (int): Retry count.
        timeout_s (Optional[int]): Timeout in seconds.
        tags (Optional[Sequence[str]]): Optional tags.
        metadata (Optional[Mapping[str, object]]): Additional step metadata.
        run_context (Optional[RunContext]): Optional run context override.

    Returns:
        StepSpec: Step specification.

    Raises:
        ValueError: If dialect is missing for non-resource URIs or conflicts with resource_uri.
        TypeError: If params is not a mapping.
    """
    from di_effect_data.pipeline.spec.core import StepSpec
    from di_effect_stdlib.resources.resolver import is_resource_uri
    from di_effect_stdlib.resources.resolver import parse_resource_uri

    normalized_inputs = _normalize_optional_names(inputs, field='sql inputs')
    normalized_outputs = _normalize_optional_names(outputs, field='sql outputs')
    normalized_tags = _normalize_optional_names(tags, field='sql tags')
    resolved_uri = normalize_non_empty_str(resource_uri, field=RESOURCE_URI)
    merged = dict(metadata or {})
    merged[RESOURCE_URI] = resolved_uri
    merged[RESOURCE_TYPE] = 'sql'
    resolved_dialect = dialect
    parsed = None
    if is_resource_uri(resolved_uri):
        parsed = parse_resource_uri(resolved_uri)
        if resolved_dialect is None:
            resolved_dialect = parsed.dialect
    if resolved_dialect is None and parsed is None:
        raise ValueError('sql.dialect is required when resource.uri is not a res:// URI')
    if resolved_dialect is not None:
        normalized_dialect = normalize_non_empty_str(resolved_dialect, field=SQL_DIALECT)
        if parsed is not None and parsed.dialect and parsed.dialect != normalized_dialect:
            raise ValueError('sql.dialect must match resource.uri dialect')
        merged[SQL_DIALECT] = normalized_dialect
    if mode is not None:
        merged[SQL_MODE] = normalize_non_empty_str(mode, field=SQL_MODE)
    if params:
        if not isinstance(params, Mapping):
            raise TypeError('params must be a mapping')
        merged[SQL_PARAMS] = dict(params)
    return StepSpec(
        name=name,
        fn=_noop_step,
        inputs=normalized_inputs,
        outputs=normalized_outputs,
        retries=retries,
        timeout_s=timeout_s,
        tags=normalized_tags,
        metadata=merged,
        run_context=run_context,
    )


def dolphindb_step(  # noqa: PLR0913 - pipeline step parameters
    *,
    name: str,
    resource_uri: str,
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
    """Create a DolphinDB in-db transform step.

    Args:
        name (str): Step name.
        resource_uri (str): DolphinDB resource URI or path.
        inputs (Optional[Sequence[str]]): Input dataset names.
        outputs (Optional[Sequence[str]]): Output dataset names.
        database (Optional[str]): Optional database name.
        target_table (Optional[str]): Optional target table name.
        params (Optional[Mapping[str, object]]): Optional DolphinDB parameter mapping.
        retries (int): Retry count.
        timeout_s (Optional[int]): Timeout in seconds.
        tags (Optional[Sequence[str]]): Optional tags.
        metadata (Optional[Mapping[str, object]]): Additional step metadata.
        run_context (Optional[RunContext]): Optional run context override.

    Returns:
        StepSpec: Step specification.

    Raises:
        TypeError: If params is not a mapping.
    """
    from di_effect_data.pipeline.spec.core import StepSpec

    normalized_inputs = _normalize_optional_names(inputs, field='ddb inputs')
    normalized_outputs = _normalize_optional_names(outputs, field='ddb outputs')
    normalized_tags = _normalize_optional_names(tags, field='ddb tags')
    resolved_uri = normalize_non_empty_str(resource_uri, field=RESOURCE_URI)
    merged = dict(metadata or {})
    merged[RESOURCE_URI] = resolved_uri
    merged[RESOURCE_TYPE] = 'ddb'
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
        inputs=normalized_inputs,
        outputs=normalized_outputs,
        retries=retries,
        timeout_s=timeout_s,
        tags=normalized_tags,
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
    """Create a pipeline builder.

    Args:
        name (str): Item name.
        metadata (Optional[Mapping[str, object]]): Metadata mapping.
        run_context (Optional[RunContext]): Input run context.
        require_run_context (bool): Input require run context.

    Returns:
        PipelineBuilder: Computed result.
    """
    from di_effect_data.pipeline.builder import PipelineBuilder

    builder = PipelineBuilder(name=name)
    if metadata is not None:
        builder.metadata(metadata)
    if run_context is not None:
        builder.run_context(run_context)
    if require_run_context:
        builder.require_run_context()
    return builder


# ============================================================================
# Private Helpers
# ============================================================================


def _apply_defaults(
    step: 'StepSpec',
    default_retries: Optional[int],
    default_timeout_s: Optional[int],
) -> 'StepSpec':
    """Apply defaults.

    Args:
        step (StepSpec): Input step.
        default_retries (Optional[int]): Input default retries.
        default_timeout_s (Optional[int]): Input default timeout s.

    Returns:
        StepSpec: Computed result.
    """
    retries = step.retries
    if default_retries is not None and retries == 0:
        retries = default_retries
    timeout_s = step.timeout_s
    if default_timeout_s is not None and timeout_s is None:
        timeout_s = default_timeout_s
    if retries != step.retries or timeout_s != step.timeout_s:
        return cast(
            'StepSpec',
            attrs.evolve(step, retries=retries, timeout_s=timeout_s),
        )
    return step


def _resolve_step(step: 'StepLike') -> 'StepSpec':
    """Resolve step.

    Args:
        step (StepLike): Input step.

    Returns:
        StepSpec: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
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
    """Return step name.

    Args:
        value (object): Input value.

    Returns:
        str: Computed result.
    """
    name = getattr(value, '__name__', None)
    if name:
        return str(name)
    return 'step'


def _noop_step() -> None:
    return None


def _normalize_optional_names(values: Optional[Sequence[str]], *, field: str) -> Tuple[str, ...]:
    """Return normalized string values as a tuple.

    Args:
        values (Optional[Sequence[str]]): Raw values to normalize.
        field (str): Field name used in validation errors.

    Returns:
        Tuple[str, ...]: Normalized string tuple.
    """
    return normalize_str_sequence(values or (), field=field)


def _validate_namespaced_keys(
    values: Mapping[str, object],
) -> Tuple[Mapping[str, object], Sequence[str]]:
    """Return normalized metadata and any un-namespaced keys.

    Args:
        values (Mapping[str, object]): Metadata mapping to validate.

    Returns:
        Tuple[Mapping[str, object], Sequence[str]]: The metadata mapping and any invalid keys.
    """
    mapped = dict(values)
    invalid = [
        key for key in mapped if isinstance(key, str) and _METADATA_NAMESPACE_SEPARATOR not in key
    ]
    return mapped, invalid


def _format_namespaced_key_error(context: str, invalid: Sequence[str]) -> str:
    """Return a consistent invalid-key error message.

    Args:
        context (str): Metadata namespace context (for example, source or sink).
        invalid (Sequence[str]): Invalid metadata keys.

    Returns:
        str: Error message describing invalid keys.
    """
    sample = ', '.join(repr(key) for key in invalid[:5])
    return (
        f'{context} metadata keys must be namespaced (example: {context}.type); '
        f'invalid keys: {sample}'
    )


def _merge_step_metadata(
    base: Mapping[str, object],
    metadata: Optional[Mapping[str, object]],
) -> Mapping[str, object]:
    """Merge step metadata.

    Args:
        base (Mapping[str, object]): Input base.
        metadata (Optional[Mapping[str, object]]): Metadata mapping.

    Returns:
        Mapping[str, object]: Computed result.
    """
    merged = dict(metadata or {})
    merged.update(base)
    return merged


def _fanout_edges_from_steps(
    steps: Tuple['StepSpec', ...],
    upstream: str,
    downstreams: Sequence[str],
) -> Tuple['Edge', ...]:
    """Return fanout edges from steps.

    Args:
        steps (Tuple['StepSpec', ...]): Input steps.
        upstream (str): Input upstream.
        downstreams (Sequence[str]): Input downstreams.

    Returns:
        Tuple['Edge', ...]: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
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

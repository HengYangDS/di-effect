"""Pipeline step factories.

Responsibility: Define reusable step helpers and defaults for pipeline specs.
Usage: Use to declare extract/load/sql steps.
Boundary: Does not execute steps.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Sequence
from typing import TYPE_CHECKING
from typing import overload

import attrs

from di_effect_adapters.database.sql.keys import SQL_DIALECT
from di_effect_adapters.database.sql.keys import SQL_MODE
from di_effect_adapters.database.sql.keys import SQL_PARAMS
from di_effect_core.computation.core import Computation
from di_effect_core.effect.core import Effect
from di_effect_core.normalize.sequence import normalize_str_sequence
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.metadata.keys.database import DDB_DATABASE
from di_effect_data.metadata.keys.database import DDB_PARAMS
from di_effect_data.metadata.keys.database import DDB_TARGET_TABLE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE_DDB
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE_SQL
from di_effect_data.metadata.keys.resource import RESOURCE_URI
from di_effect_data.runtime.context import RunContext

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_data.pipeline.dsl.builder import PipelineBuilder
    from di_effect_data.pipeline.spec.core import StepSpec
    from di_effect_data.pipeline.spec.normalization import Edge
    from di_effect_data.pipeline.spec.normalization import StepLike

# ============================================================================
# Types and Constants
# ============================================================================

_STEP_ATTR = "__di_effect_step_spec__"
_METADATA_NAMESPACE_SEPARATOR = "."

# ============================================================================
# Public API
# ============================================================================


@overload
def step[**P, R](
    _fn: Callable[P, R],
    *,
    name: str | None = None,
    deps: Mapping[str, object] | None = None,
    inputs: Sequence[str] | None = None,
    outputs: Sequence[str] | None = None,
    retries: int = 0,
    timeout_s: int | None = None,
    tags: Sequence[str] | None = None,
    metadata: Mapping[str, object] | None = None,
    run_context: RunContext | None = None,
) -> Callable[P, R]:
    """Mark a function as a pipeline step and return it."""


@overload
def step[**P, R](
    _fn: None = None,
    *,
    name: str | None = None,
    deps: Mapping[str, object] | None = None,
    inputs: Sequence[str] | None = None,
    outputs: Sequence[str] | None = None,
    retries: int = 0,
    timeout_s: int | None = None,
    tags: Sequence[str] | None = None,
    metadata: Mapping[str, object] | None = None,
    run_context: RunContext | None = None,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Return a decorator that marks a function as a pipeline step."""


def step[**P, R](
    _fn: Callable[P, R] | None = None,
    *,
    name: str | None = None,
    deps: Mapping[str, object] | None = None,
    inputs: Sequence[str] | None = None,
    outputs: Sequence[str] | None = None,
    retries: int = 0,
    timeout_s: int | None = None,
    tags: Sequence[str] | None = None,
    metadata: Mapping[str, object] | None = None,
    run_context: RunContext | None = None,
) -> Callable[P, R] | Callable[[Callable[P, R]], Callable[P, R]]:
    """Decorate a function as a pipeline step."""
    from di_effect_data.pipeline.spec.core import StepSpec

    normalized_inputs = _normalize_optional_names(inputs, field="step inputs")
    normalized_outputs = _normalize_optional_names(outputs, field="step outputs")
    normalized_tags = _normalize_optional_names(tags, field="step tags")

    def decorator(fn: Callable[P, R]) -> Callable[P, R]:
        spec = StepSpec(
            name=name or getattr(fn, "__name__", "step"),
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
    outputs: Sequence[str] | None = None,
    inputs: Sequence[str] | None = None,
    retries: int = 0,
    timeout_s: int | None = None,
    tags: Sequence[str] | None = None,
    metadata: Mapping[str, object] | None = None,
    run_context: RunContext | None = None,
) -> "StepSpec":
    """Create a metadata-driven extract step."""
    from di_effect_data.pipeline.spec.core import StepSpec

    if not isinstance(source, Mapping):
        raise TypeError("source must be a mapping")
    normalized_inputs = _normalize_optional_names(inputs, field="extract inputs")
    normalized_outputs = _normalize_optional_names(outputs, field="extract outputs")
    normalized_tags = _normalize_optional_names(tags, field="extract tags")
    normalized, invalid = _validate_namespaced_keys(source)
    if invalid:
        raise ValueError(_format_namespaced_key_error("source", invalid))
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
    inputs: Sequence[str] | None = None,
    outputs: Sequence[str] | None = None,
    retries: int = 0,
    timeout_s: int | None = None,
    tags: Sequence[str] | None = None,
    metadata: Mapping[str, object] | None = None,
    run_context: RunContext | None = None,
) -> "StepSpec":
    """Create a metadata-driven load step."""
    from di_effect_data.pipeline.spec.core import StepSpec

    if not isinstance(sink, Mapping):
        raise TypeError("sink must be a mapping")
    normalized_inputs = _normalize_optional_names(inputs, field="load inputs")
    normalized_outputs = _normalize_optional_names(outputs, field="load outputs")
    normalized_tags = _normalize_optional_names(tags, field="load tags")
    normalized, invalid = _validate_namespaced_keys(sink)
    if invalid:
        raise ValueError(_format_namespaced_key_error("sink", invalid))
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


def sql_step(  # noqa: PLR0913
    *,
    name: str,
    resource_uri: str,
    dialect: str | None = None,
    inputs: Sequence[str] | None = None,
    outputs: Sequence[str] | None = None,
    mode: str | None = None,
    params: Mapping[str, object] | None = None,
    retries: int = 0,
    timeout_s: int | None = None,
    tags: Sequence[str] | None = None,
    metadata: Mapping[str, object] | None = None,
    run_context: RunContext | None = None,
) -> "StepSpec":
    """Create a SQL step with resource metadata."""
    from di_effect_data.pipeline.spec.core import StepSpec
    from di_effect_stdlib.resources.resolver import is_resource_uri
    from di_effect_stdlib.resources.resolver import parse_resource_uri

    normalized_inputs = _normalize_optional_names(inputs, field="sql inputs")
    normalized_outputs = _normalize_optional_names(outputs, field="sql outputs")
    normalized_tags = _normalize_optional_names(tags, field="sql tags")
    resolved_uri = normalize_non_empty_str(resource_uri, field=RESOURCE_URI)
    merged = dict(metadata or {})
    merged[RESOURCE_URI] = resolved_uri
    merged[RESOURCE_TYPE] = RESOURCE_TYPE_SQL
    resolved_dialect = dialect
    parsed = None
    if is_resource_uri(resolved_uri):
        parsed = parse_resource_uri(resolved_uri)
        if resolved_dialect is None:
            resolved_dialect = parsed.dialect
    if resolved_dialect is None and parsed is None:
        raise ValueError("sql.dialect is required when resource.uri is not a res:// URI")
    if resolved_dialect is not None:
        normalized_dialect = normalize_non_empty_str(resolved_dialect, field=SQL_DIALECT)
        if parsed is not None and parsed.dialect and parsed.dialect != normalized_dialect:
            raise ValueError("sql.dialect must match resource.uri dialect")
        merged[SQL_DIALECT] = normalized_dialect
    if mode is not None:
        merged[SQL_MODE] = normalize_non_empty_str(mode, field=SQL_MODE)
    if params:
        if not isinstance(params, Mapping):
            raise TypeError("params must be a mapping")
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


def dolphindb_step(  # noqa: PLR0913
    *,
    name: str,
    resource_uri: str,
    inputs: Sequence[str] | None = None,
    outputs: Sequence[str] | None = None,
    database: str | None = None,
    target_table: str | None = None,
    params: Mapping[str, object] | None = None,
    retries: int = 0,
    timeout_s: int | None = None,
    tags: Sequence[str] | None = None,
    metadata: Mapping[str, object] | None = None,
    run_context: RunContext | None = None,
) -> "StepSpec":
    """Create a DolphinDB in-db transform step."""
    from di_effect_data.pipeline.spec.core import StepSpec

    normalized_inputs = _normalize_optional_names(inputs, field="ddb inputs")
    normalized_outputs = _normalize_optional_names(outputs, field="ddb outputs")
    normalized_tags = _normalize_optional_names(tags, field="ddb tags")
    resolved_uri = normalize_non_empty_str(resource_uri, field=RESOURCE_URI)
    merged = dict(metadata or {})
    merged[RESOURCE_URI] = resolved_uri
    merged[RESOURCE_TYPE] = RESOURCE_TYPE_DDB
    if database is not None:
        merged[DDB_DATABASE] = normalize_non_empty_str(database, field=DDB_DATABASE)
    if target_table is not None:
        merged[DDB_TARGET_TABLE] = normalize_non_empty_str(
            target_table,
            field=DDB_TARGET_TABLE,
        )
    if params:
        if not isinstance(params, Mapping):
            raise TypeError("params must be a mapping")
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
    metadata: Mapping[str, object] | None = None,
    run_context: RunContext | None = None,
    require_run_context: bool = False,
) -> "PipelineBuilder":
    """Create a pipeline builder."""
    from di_effect_data.pipeline.dsl.builder import PipelineBuilder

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
    step: "StepSpec",
    default_retries: int | None,
    default_timeout_s: int | None,
) -> "StepSpec":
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


def _resolve_step(step: "StepLike") -> "StepSpec":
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
    raise TypeError("step must be a StepSpec, callable, Effect, or Computation")


def _step_name(value: object) -> str:
    """Return step name."""
    name = getattr(value, "__name__", None)
    if name:
        return str(name)
    return "step"


def _noop_step() -> None:
    return None


def _normalize_optional_names(values: Sequence[str] | None, *, field: str) -> tuple[str, ...]:
    """Return normalized string values as a tuple."""
    return normalize_str_sequence(values or (), field=field)


def _validate_namespaced_keys(
    values: Mapping[str, object],
) -> tuple[Mapping[str, object], Sequence[str]]:
    """Return normalized metadata and any un-namespaced keys."""
    mapped = dict(values)
    invalid = [
        key for key in mapped if isinstance(key, str) and _METADATA_NAMESPACE_SEPARATOR not in key
    ]
    return mapped, invalid


def _format_namespaced_key_error(context: str, invalid: Sequence[str]) -> str:
    """Return a consistent invalid-key error message."""
    sample = ", ".join(repr(key) for key in invalid[:5])
    return (
        f"{context} metadata keys must be namespaced (example: {context}.type); "
        f"invalid keys: {sample}"
    )


def _merge_step_metadata(
    base: Mapping[str, object],
    metadata: Mapping[str, object] | None,
) -> Mapping[str, object]:
    """Merge step metadata."""
    merged = dict(metadata or {})
    merged.update(base)
    return merged


def _fanout_edges_from_steps(
    steps: tuple["StepSpec", ...],
    upstream: str,
    downstreams: Sequence[str],
) -> tuple["Edge", ...]:
    """Return fanout edges from steps."""
    upstream = normalize_non_empty_str(upstream, field="fanout upstream")
    downstreams = normalize_str_sequence(downstreams, field="fanout downstreams")
    if not downstreams:
        raise ValueError("fanout downstreams must be non-empty")
    if upstream in downstreams:
        raise ValueError("fanout downstreams must not include upstream")
    step_names = tuple(step.name for step in steps)
    if upstream not in step_names:
        raise ValueError("fanout upstream must be present in steps")
    missing = [name for name in downstreams if name not in step_names]
    if missing:
        raise ValueError("fanout downstreams must be present in steps")
    upstream_index = step_names.index(upstream)
    edges = [(step_names[i], step_names[i + 1]) for i in range(upstream_index)]
    edges.extend((upstream, name) for name in downstreams)
    return tuple(edges)

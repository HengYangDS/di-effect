"""Memmap pipeline steps.

Responsibility: Define pipeline steps that operate on memmap datasets.
Usage: Use when building pipeline specs with memmap IO.
Boundary: Does not execute steps.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_data.io.connectors.semantics import CONNECTOR_MEMMAP
from di_effect_data.io.connectors.semantics import SINK_PATH_KEY
from di_effect_data.io.connectors.semantics import SINK_TYPE_KEY
from di_effect_data.io.connectors.semantics import SOURCE_PATH_KEY
from di_effect_data.io.connectors.semantics import SOURCE_TYPE_KEY
from di_effect_data.memmap.spec.payload import build_memmap_metadata
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.spec.core import StepSpec

# ============================================================================
# Public API
# ============================================================================


def memmap_source_step(  # noqa: PLR0913
    *,
    name: str,
    path: str,
    dtype: str,
    shape: Sequence[int],
    outputs: Optional[Sequence[str]] = None,
    mode: str = 'r',
    order: str = 'C',
    offset: int = 0,
    layout: Optional[str] = None,
    manifest: Optional[str] = None,
    shard_rows: Optional[int] = None,
    files: Optional[Sequence[str]] = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> StepSpec:
    """Build a memmap source step specification."""
    source = {
        SOURCE_TYPE_KEY: CONNECTOR_MEMMAP,
        SOURCE_PATH_KEY: path,
    }
    mem_meta = build_memmap_metadata(
        dtype=dtype,
        shape=shape,
        mode=mode,
        order=order,
        offset=offset,
        layout=layout,
        manifest=manifest,
        shard_rows=shard_rows,
        files=files,
    )
    merged = dict(mem_meta)
    if metadata:
        merged.update(metadata)
    return extract_step(
        name=name,
        source=source,
        outputs=outputs,
        metadata=merged,
    )


def memmap_sink_step(  # noqa: PLR0913
    *,
    name: str,
    path: str,
    dtype: str,
    shape: Sequence[int],
    inputs: Optional[Sequence[str]] = None,
    mode: str = 'w+',
    order: str = 'C',
    offset: int = 0,
    layout: Optional[str] = None,
    manifest: Optional[str] = None,
    shard_rows: Optional[int] = None,
    files: Optional[Sequence[str]] = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> StepSpec:
    """Build a memmap sink step specification."""
    sink = {
        SINK_TYPE_KEY: CONNECTOR_MEMMAP,
        SINK_PATH_KEY: path,
    }
    mem_meta = build_memmap_metadata(
        dtype=dtype,
        shape=shape,
        mode=mode,
        order=order,
        offset=offset,
        layout=layout,
        manifest=manifest,
        shard_rows=shard_rows,
        files=files,
    )
    merged = dict(mem_meta)
    if metadata:
        merged.update(metadata)
    return load_step(
        name=name,
        sink=sink,
        inputs=inputs,
        metadata=merged,
    )

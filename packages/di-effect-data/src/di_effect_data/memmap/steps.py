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

from di_effect_data.memmap.spec import memmap_metadata
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_data.pipeline.steps import extract_step
from di_effect_data.pipeline.steps import load_step

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'memmap_sink_step',
    'memmap_source_step',
]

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
    """Build a memmap source step specification.

    Args:
        name (str): Step name.
        path (str): Memmap path.
        dtype (str): Data type.
        shape (Sequence[int]): Memmap shape.
        outputs (Optional[Sequence[str]]): Optional output names.
        mode (str): Memmap mode.
        order (str): Memory order.
        offset (int): Byte offset.
        layout (Optional[str]): Optional layout identifier.
        manifest (Optional[str]): Optional manifest filename.
        shard_rows (Optional[int]): Optional shard rows count.
        files (Optional[Sequence[str]]): Optional list of filenames.
        metadata (Optional[Mapping[str, object]]): Optional extra metadata.

    Returns:
        StepSpec: Step specification.
    """
    source = {
        'source.type': 'memmap',
        'source.path': path,
    }
    mem_meta = memmap_metadata(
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
    """Build a memmap sink step specification.

    Args:
        name (str): Step name.
        path (str): Memmap path.
        dtype (str): Data type.
        shape (Sequence[int]): Memmap shape.
        inputs (Optional[Sequence[str]]): Optional input names.
        mode (str): Memmap mode.
        order (str): Memory order.
        offset (int): Byte offset.
        layout (Optional[str]): Optional layout identifier.
        manifest (Optional[str]): Optional manifest filename.
        shard_rows (Optional[int]): Optional shard rows count.
        files (Optional[Sequence[str]]): Optional list of filenames.
        metadata (Optional[Mapping[str, object]]): Optional extra metadata.

    Returns:
        StepSpec: Step specification.
    """
    sink = {
        'sink.type': 'memmap',
        'sink.path': path,
    }
    mem_meta = memmap_metadata(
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

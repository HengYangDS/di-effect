"""Memmap helpers for data-platform IO and low-code pipelines."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.memmap_io import open_memmap
from di_effect_data.memmap_io import open_memmap_dir
from di_effect_data.memmap_io import read_memmap_source
from di_effect_data.memmap_io import register_memmap_io
from di_effect_data.memmap_io import write_memmap_sink
from di_effect_data.memmap_runtime import NUMPY
from di_effect_data.memmap_spec import MemmapDir
from di_effect_data.memmap_spec import MemmapDirSpec
from di_effect_data.memmap_spec import MemmapSpec
from di_effect_data.memmap_spec import format_memmap_shape
from di_effect_data.memmap_spec import memmap_dir_spec_from_metadata
from di_effect_data.memmap_spec import memmap_metadata
from di_effect_data.memmap_spec import memmap_spec_from_metadata
from di_effect_data.memmap_steps import memmap_sink_step
from di_effect_data.memmap_steps import memmap_source_step

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'MemmapDir',
    'MemmapDirSpec',
    'MemmapSpec',
    'format_memmap_shape',
    'memmap_metadata',
    'memmap_dir_spec_from_metadata',
    'memmap_spec_from_metadata',
    'NUMPY',
    'memmap_source_step',
    'memmap_sink_step',
    'open_memmap',
    'open_memmap_dir',
    'read_memmap_source',
    'register_memmap_io',
    'write_memmap_sink',
]

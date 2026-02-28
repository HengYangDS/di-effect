"""IR helpers for di-effect-data.

Responsibility: Expose IR builders and CAS helpers.
Usage: Import from this package when emitting IR artifacts.
Boundary: No execution or orchestration logic.
"""

from typing import Tuple

from di_effect_data.ir.canonical import canonicalize_value
from di_effect_data.ir.cas import cas_root
from di_effect_data.ir.cas import write_cas_json
from di_effect_data.ir.envelope import build_ir_envelope
from di_effect_data.ir.pipeline import build_pipeline_ir
from di_effect_data.ir.query import build_query_logical_ir
from di_effect_data.ir.runtime import emit_pipeline_ir

__all__ = [
    'build_ir_envelope',
    'build_pipeline_ir',
    'build_query_logical_ir',
    'canonicalize_value',
    'cas_root',
    'emit_pipeline_ir',
    'ir_exports',
    'write_cas_json',
]


def ir_exports() -> Tuple[str, ...]:
    """Return public IR helper names.

    Returns:
        Tuple[str, ...]: Tuple of exported helper names.
    """
    return tuple(__all__)

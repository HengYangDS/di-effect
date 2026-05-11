"""Work-tracking report envelope helpers.

Responsibility: expose work-tracking-owned report payload builders on top of shared workflow reporting laws.
Usage: import from work-tracking runtimes that need canonical report envelopes without binding to workflow internals.
Boundary: payload shaping only; file IO and runtime diagnostics stay in caller-owned modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_tooling.workflow.opportunity.reporting import build_report_payload

# ============================================================================
# Public API
# ============================================================================


def build_work_tracking_report_payload(  # noqa: PLR0913
    source: Mapping[str, object],
    *,
    generated_at: object = None,
    static_fields: Optional[Mapping[str, object]] = None,
    str_fields: Sequence[str] = (),
    int_fields: Sequence[str] = (),
    float_fields: Sequence[str] = (),
    bool_fields: Sequence[str] = (),
    list_fields: Sequence[str] = (),
    mapping_fields: Sequence[str] = (),
    input_source: Optional[Mapping[str, object]] = None,
    input_static_fields: Optional[Mapping[str, object]] = None,
    input_str_fields: Sequence[str] = (),
    input_int_fields: Sequence[str] = (),
    input_float_fields: Sequence[str] = (),
    input_bool_fields: Sequence[str] = (),
    input_list_fields: Sequence[str] = (),
    input_mapping_fields: Sequence[str] = (),
) -> Dict[str, object]:
    """Build one work-tracking report envelope from the shared reporting projection laws."""
    return build_report_payload(
        source,
        generated_at=generated_at,
        static_fields=static_fields,
        str_fields=str_fields,
        int_fields=int_fields,
        float_fields=float_fields,
        bool_fields=bool_fields,
        list_fields=list_fields,
        mapping_fields=mapping_fields,
        input_source=input_source,
        input_static_fields=input_static_fields,
        input_str_fields=input_str_fields,
        input_int_fields=input_int_fields,
        input_float_fields=input_float_fields,
        input_bool_fields=input_bool_fields,
        input_list_fields=input_list_fields,
        input_mapping_fields=input_mapping_fields,
    )

"""Docs-owned report payload helpers.

Responsibility: expose docs-domain adapters for shared command-result and report-envelope builders.
Usage: import from docs or repo-docs runtimes that need canonical reporting payloads without
binding directly to process or workflow internals.
Boundary: pure in-memory payload shaping only; file IO and runtime orchestration stay with callers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_tooling.process.commands.results.reporting import build_command_result_row
from di_effect_tooling.workflow.opportunity.reporting import build_report_payload

# ============================================================================
# Public API
# ============================================================================


def build_docs_command_result_row(
    command: Sequence[str],
    exit_code: int,
    stdout: str,
    stderr: str,
    *,
    ok: Optional[bool] = None,
    static_fields: Optional[Mapping[str, object]] = None,
    max_tail_lines: Optional[int] = None,
    max_tail_chars: Optional[int] = None,
) -> Dict[str, object]:
    """Build one docs-owned command-result row from the shared reporting kernel."""
    return build_command_result_row(
        command,
        exit_code,
        stdout,
        stderr,
        ok=ok,
        static_fields=static_fields,
        max_tail_lines=max_tail_lines,
        max_tail_chars=max_tail_chars,
    )


def build_docs_report_payload(  # noqa: PLR0913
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
    """Build one docs-owned report envelope from the shared workflow reporting kernel."""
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

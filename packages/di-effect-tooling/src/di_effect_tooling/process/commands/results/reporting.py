"""Process command reporting helpers.

Responsibility: build JSON-friendly command/result payloads and bounded text tails.
Usage: import from runtime, autonomy, and orchestration layers that need stable result rows.
Boundary: reporting/projection only; execution and raw result access stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Mapping
from collections.abc import Sequence
from contextlib import suppress
from typing import Dict
from typing import Optional

# ============================================================================
# Public API
# ============================================================================


def parse_json_text(text: str) -> Optional[object]:
    """Return parsed JSON when one text blob is valid JSON."""
    candidate = str(text or '').strip()
    if not candidate:
        return None
    with suppress(json.JSONDecodeError):
        return json.loads(candidate)
    return None


def tail_text(
    text: str,
    *,
    max_lines: Optional[int] = None,
    max_chars: Optional[int] = None,
) -> str:
    """Return a normalized tail slice for one text blob."""
    normalized = str(text or '')
    if max_lines is not None:
        normalized = '\n'.join(normalized.splitlines()[-max_lines:])
    normalized = normalized.strip()
    return (
        normalized if max_chars is None or len(normalized) <= max_chars else normalized[-max_chars:]
    )


def build_process_result(
    exit_code: int,
    stdout: str,
    stderr: str,
    *,
    ok: Optional[bool] = None,
    static_fields: Optional[Mapping[str, object]] = None,
    stdout_field: str = 'stdout',
    stderr_field: str = 'stderr',
) -> Dict[str, object]:
    """Return one normalized process-result payload."""
    exit_code = int(exit_code)
    return {
        **(static_fields or {}),
        'exit_code': exit_code,
        'ok': exit_code == 0 if ok is None else bool(ok),
        stdout_field: str(stdout or ''),
        stderr_field: str(stderr or ''),
    }


def build_command_payload(
    command: Sequence[str],
    exit_code: int,
    stdout: str,
    stderr: str,
    *,
    static_fields: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Return one JSON-friendly command payload with full captured output."""
    payload = {
        'command': [str(part) for part in command],
        **build_process_result(exit_code, stdout, stderr, static_fields=static_fields),
    }
    stdout_json = parse_json_text(stdout)
    if stdout_json is not None:
        payload['stdout_json'] = stdout_json
    return payload


def build_command_payload_from_mapping(
    command: Sequence[str],
    result: Mapping[str, object],
    *,
    static_fields: Optional[Mapping[str, object]] = None,
    code_field: str = 'exit_code',
    stdout_field: str = 'stdout',
    stderr_field: str = 'stderr',
    strip_output: bool = False,
) -> Dict[str, object]:
    """Return one JSON-friendly command payload from one mapping result surface."""
    stdout = str(result.get(stdout_field) or '')
    stderr = str(result.get(stderr_field) or '')
    if strip_output:
        stdout, stderr = stdout.strip(), stderr.strip()
    return build_command_payload(
        command,
        _safe_int(result.get(code_field), default=1),
        stdout,
        stderr,
        static_fields=static_fields,
    )


def build_command_result_row(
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
    """Return one stable command-result row with tailed output fields."""
    return {
        'command': [str(part) for part in command],
        **build_process_result(
            exit_code,
            tail_text(stdout, max_lines=max_tail_lines, max_chars=max_tail_chars),
            tail_text(stderr, max_lines=max_tail_lines, max_chars=max_tail_chars),
            ok=ok,
            static_fields=static_fields,
            stdout_field='stdout_tail',
            stderr_field='stderr_tail',
        ),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _safe_int(raw: object, *, default: int) -> int:
    try:
        if raw is None:
            return default
        if isinstance(raw, bool):
            return int(raw)
        if isinstance(raw, int):
            return raw
        if isinstance(raw, float):
            return int(raw)
        token = str(raw).strip()
        return int(token) if token else default
    except (TypeError, ValueError):
        return default

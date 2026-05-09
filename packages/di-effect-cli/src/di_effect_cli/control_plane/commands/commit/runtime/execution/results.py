"""Commit workflow result emission helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue

# ============================================================================
# Public API
# ============================================================================


def quiet_commit_result(
    *,
    deps: Mapping[str, DynamicValue],
    args: DynamicValue,
    json_context: Dict[str, object],
    message: str,
    extra_payload: Optional[Mapping[str, object]] = None,
    benign: bool = False,
) -> int:
    """Emit the canonical quiet or JSON commit result for one terminal outcome."""
    if args.json:
        payload: Dict[str, object] = dict(json_context)
        if extra_payload:
            payload.update(dict(extra_payload))
        if benign:
            if args.error_only:
                return 0
            payload.update({'ok': True, 'skipped': True, 'reason': message})
            deps['emit_json'](payload, json_lines=args.json_lines)
            return 0
        payload.update({'ok': False, 'error': message})
        deps['emit_json'](payload, json_lines=args.json_lines)
        return 1
    if args.quiet:
        return 0 if benign else 1
    return deps['fail'](message)

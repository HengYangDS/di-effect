"""DolphinDB script execution surface.

Responsibility: Execute DolphinDB script files or inline text on an existing session.
Usage: Import when a caller already owns a DolphinDB session object.
Boundary: No session creation, pooling, or DI provider wiring.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.resources.resolver import resolve_resource_path

# ============================================================================
# Public API
# ============================================================================


def run_dolphindb_script(
    session: DynamicValue,
    script_path: str,
    params: Optional[Mapping[str, object]] = None,
) -> object:
    """Execute a DolphinDB script on an existing session."""
    params = params or {}
    resolved_path = resolve_resource_path(script_path, resource_type='ddb')
    script_path = str(resolved_path)
    try:
        run_file = resolve_run_file(session)
    except AttributeError as exc:
        run_inline = resolve_run_inline(session)
        script = read_text(resolved_path, encoding='utf-8')
        payload = call_with_params(run_inline, script, params)
        if payload is not None:
            return payload
        raise RuntimeError('DolphinDB did not return a result') from exc
    payload = call_with_params(run_file, script_path, params)
    if payload is not None:
        return payload
    raise RuntimeError('DolphinDB did not return a result')


def call_with_params(handler: DynamicValue, arg: object, params: Mapping[str, object]) -> object:
    """Invoke a DolphinDB run handler with best-effort parameter adaptation."""
    if params:
        try:
            return handler(arg, params)
        except TypeError:
            try:
                return handler(arg, **params)
            except TypeError:
                return handler(arg)
    return handler(arg)


def resolve_run_inline(session: DynamicValue) -> DynamicValue:
    """Resolve the DolphinDB inline execution method."""
    for name in ('run', 'runScript', 'runStream'):
        handler = getattr(session, name, None)
        if callable(handler):
            return handler
    raise AttributeError('dolphindb inline run method not found')


def resolve_run_file(session: DynamicValue) -> DynamicValue:
    """Resolve the DolphinDB file execution method."""
    for name in ('runFile',):
        handler = getattr(session, name, None)
        if callable(handler):
            return handler
    raise AttributeError('dolphindb run file method not found')

"""DolphinDB script execution surface.

Responsibility: Run DolphinDB script files or inline text on an existing session, with their
parameters and data uploaded as session variables for the run.
Usage: Import when a caller already owns a DolphinDB session object.
Boundary: No session creation, pooling, or DI provider wiring.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_adapters.integrations.dependencies import adapter_optional_dependency
from di_effect_adapters.integrations.registry import DEPENDENCY_PANDAS
from di_effect_core.typing.dynamic import DynamicValue
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.resources.resolver import resolve_resource_path

# ============================================================================
# Types and Constants
# ============================================================================

PARAMS_VARIABLE = "params"
DATA_VARIABLE = "data"
_PANDAS = adapter_optional_dependency(DEPENDENCY_PANDAS)

# ============================================================================
# Public API
# ============================================================================


def run_dolphindb_script(
    session: DynamicValue,
    script_path: str,
    params: Mapping[str, object] | None = None,
    *,
    data: object | None = None,
) -> object:
    """Run a DolphinDB script resource; a script without a result returns `None`."""
    resolved_path = resolve_resource_path(script_path, resource_type="ddb")
    script = read_text(resolved_path, encoding="utf-8")
    return run_dolphindb_inline(session, script, params, data=data)


def run_dolphindb_inline(
    session: DynamicValue,
    script: str,
    params: Mapping[str, object] | None = None,
    *,
    data: object | None = None,
) -> object:
    """Run DolphinDB script text with `params` and `data` defined on the session for the run.

    The inputs are removed after the run. When the script fails, its error is raised, with a failure
    to remove them added as a note; after a successful run, that failure is raised.
    """
    inputs = _inputs(params, data)
    if not inputs:
        return session.run(script)
    try:
        session.upload(inputs)
        result = session.run(script)
    except BaseException as error:
        try:
            _remove(session, inputs)
        except Exception as cleanup:  # noqa: BLE001 - the script's error is the one raised
            error.add_note(f"removing the DolphinDB inputs also failed: {cleanup!r}")
        raise
    _remove(session, inputs)
    return result


# ============================================================================
# Private Helpers
# ============================================================================


def _inputs(params: Mapping[str, object] | None, data: object | None) -> dict[str, object]:
    """Return the session variables of one run; the client refuses an empty dictionary."""
    inputs: dict[str, object] = {}
    if params:
        inputs[PARAMS_VARIABLE] = dict(params)
    if data is not None:
        inputs[DATA_VARIABLE] = _table(data)
    return inputs


def _remove(session: DynamicValue, inputs: Mapping[str, object]) -> None:
    """Undefine the session variables of one run."""
    session.run(f"undef({''.join(f'`{name}' for name in inputs)})")


def _table(data: object) -> object:
    """Return row mappings as a DataFrame, which the client uploads as a table."""
    if isinstance(data, list | tuple) and not data:
        message = "DolphinDB data has no rows; a table without rows has no columns to upload"
        raise ValueError(message)
    if isinstance(data, list | tuple) and all(isinstance(row, Mapping) for row in data):
        pandas = _PANDAS.require("run_dolphindb_inline")
        return pandas.DataFrame([dict(row) for row in data])
    return data

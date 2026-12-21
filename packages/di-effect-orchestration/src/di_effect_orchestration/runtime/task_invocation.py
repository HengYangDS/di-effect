"""Compiled orchestration task invocation runner.

Responsibility: execute one importable compiled task callable from provider shell projections.
Usage: invoked by external orchestrators through ``di-effect orchestration task invoke``; the
di-effect CLI discovers ``app`` through its plugin entry-point group.
Boundary: callable invocation only; pipeline compilation and provider lifecycle stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import json
import sys
from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import Annotated
from typing import cast

from cyclopts import App
from cyclopts import Parameter

from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_stdlib.logging.diagnostics import configure_diagnostics
from di_effect_stdlib.logging.diagnostics import diagnostic_logger
from di_effect_stdlib.presentation import emit_document

# ============================================================================
# CLI
# ============================================================================

app = App(name="orchestration", help="Orchestration runtime workflows.", version_flags=[])
task_app = App(name="task", help="Orchestration task workflows.", version_flags=[])
app.command(task_app)
_SCHEMA_VERSION = 1
_LOGGER = diagnostic_logger(__name__)

# ============================================================================
# Public API
# ============================================================================


def resolve_callable_ref(reference: str) -> object:
    """Resolve an importable ``module.qualname`` callable reference."""
    token = str(reference or "").strip()
    if not token or "." not in token:
        raise ValueError("callable reference must be module-qualified")
    parts = token.split(".")
    last_error: Exception | None = None
    for index in range(len(parts) - 1, 0, -1):
        module_name = ".".join(parts[:index])
        attr_parts = parts[index:]
        try:
            target = importlib.import_module(module_name)
        except ModuleNotFoundError as exc:
            if exc.name is None or not (
                module_name == exc.name or module_name.startswith(f"{exc.name}.")
            ):
                raise
            last_error = exc
            continue
        for attr in attr_parts:
            if attr == "<locals>":
                raise ValueError("local callables are not importable by external orchestrators")
            target = getattr(target, attr)
        if not callable(target):
            message = f"resolved task target is not callable: {reference}"
            raise TypeError(message)
        return target
    message = f"could not import callable reference {reference}: {last_error}"
    raise ImportError(message)


def run_task_callable(
    *,
    task_name: str,
    callable_ref: str,
    inputs: Sequence[object] = (),
    io_kind: str = "compute",
) -> Mapping[str, object]:
    """Execute one compiled task callable and return a JSON-oriented payload."""
    task_callable = cast("Callable[..., object]", resolve_callable_ref(callable_ref))
    result = task_callable(*list(inputs or ()))
    return {
        "task_id": str(task_name),
        "callable": str(callable_ref),
        "io_kind": str(io_kind),
        "result": _json_safe(result),
    }


@task_app.command(name="invoke")
def invoke(
    *,
    task: Annotated[str, Parameter(name="--task", help="Compiled task name.")],
    callable_ref: Annotated[str, Parameter(name="--callable", help="Callable reference.")],
    io_kind: Annotated[str, Parameter(name="--io-kind", help="Compiled IO kind.")] = "compute",
    inputs_json: Annotated[
        str, Parameter(name="--inputs-json", help="JSON list of positional inputs.")
    ] = "[]",
    output_json: Annotated[
        str, Parameter(name="--output-json", help="Optional output JSON path.")
    ] = "",
) -> int:
    """Run one compiled di-effect orchestration task."""
    configure_diagnostics()
    try:
        inputs = _parse_inputs(inputs_json)
        payload = run_task_callable(
            task_name=task,
            callable_ref=callable_ref,
            inputs=inputs,
            io_kind=io_kind,
        )
    except Exception as exc:
        _LOGGER.exception(
            "task invoke failed", extra={"fields": {"task": task, "callable": callable_ref}}
        )
        emit_document(_refusal_document(exc))
        return 1
    document: dict[str, object] = {"schema_version": _SCHEMA_VERSION, "ok": True, **payload}
    if not output_json.strip():
        emit_document(document)
        return 0
    try:
        write_json_document(Path(output_json).expanduser(), document, ensure_parent=True)
    except OSError as exc:
        _LOGGER.exception(
            "task invoke failed", extra={"fields": {"task": task, "callable": callable_ref}}
        )
        emit_document(_refusal_document(exc))
        return 1
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _refusal_document(exc: Exception) -> dict[str, object]:
    """Return the refusal document for one failed invocation."""
    return {
        "schema_version": _SCHEMA_VERSION,
        "ok": False,
        "problem": {
            "title": "task invoke failed",
            "evidence": str(exc),
            "impact": "The task did not complete or its result was not written.",
            "fix": (
                "Correct the task arguments, callable reference or output path, or the "
                "task's own error, then run the command again."
            ),
        },
    }


def _parse_inputs(raw: object) -> Sequence[object]:
    """Return task input values from one JSON list payload."""
    payload = json.loads(str(raw or "[]"))
    if not isinstance(payload, list):
        raise TypeError("--inputs-json must decode to a JSON list")
    return payload


def _json_safe(value: object) -> object:
    """Return a JSON-serializable value, falling back to repr for opaque objects."""
    try:
        json.dumps(value)
    except TypeError:
        return repr(value)
    return value


# ============================================================================
# Main
# ============================================================================


def main(argv: Sequence[str] | None = None) -> int:
    """Run the invoke command on its own options and return its exit code."""
    tokens = sys.argv[1:] if argv is None else list(argv)
    return app(["task", "invoke", *tokens], result_action="return_int_as_exit_code_else_zero")


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == "__main__":
    raise SystemExit(main())

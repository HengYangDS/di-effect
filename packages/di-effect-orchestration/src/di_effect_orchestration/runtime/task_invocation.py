"""Compiled orchestration task invocation runner.

Responsibility: execute one importable compiled task callable from provider shell projections.
Usage: invoked by external orchestrators through ``di-effect orchestration task invoke``.
Boundary: callable invocation only; pipeline compilation and provider lifecycle stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
import importlib
import json
import sys
from pathlib import Path
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping

# ============================================================================
# Public API
# ============================================================================


def resolve_callable_ref(reference: str) -> object:
    """Resolve an importable ``module.qualname`` callable reference."""
    token = str(reference or '').strip()
    if not token or '.' not in token:
        raise ValueError('callable reference must be module-qualified')
    parts = token.split('.')
    last_error: Optional[Exception] = None
    for index in range(len(parts) - 1, 0, -1):
        module_name = '.'.join(parts[:index])
        attr_parts = parts[index:]
        try:
            target = importlib.import_module(module_name)
        except ImportError as exc:
            last_error = exc
            continue
        for attr in attr_parts:
            if attr == '<locals>':
                raise ValueError('local callables are not importable by external orchestrators')
            target = getattr(target, attr)
        if not callable(target):
            message = f'resolved task target is not callable: {reference}'
            raise TypeError(message)
        return target
    message = f'could not import callable reference {reference}: {last_error}'
    raise ImportError(message)


def run_task_callable(
    *,
    task_name: str,
    callable_ref: str,
    inputs: Sequence[object] = (),
    io_kind: str = 'compute',
) -> Mapping[str, object]:
    """Execute one compiled task callable and return a JSON-oriented payload."""
    task_callable = cast(Callable[..., object], resolve_callable_ref(callable_ref))
    result = task_callable(*list(inputs or ()))
    return {
        'task_id': str(task_name),
        'callable': str(callable_ref),
        'io_kind': str(io_kind),
        'result': _json_safe(result),
    }


def build_parser() -> argparse.ArgumentParser:
    """Build the task invocation CLI parser."""
    parser = argparse.ArgumentParser(description='Run one compiled di-effect orchestration task.')
    parser.add_argument('--task', required=True, help='Compiled task name.')
    parser.add_argument(
        '--callable', required=True, dest='callable_ref', help='Callable reference.'
    )
    parser.add_argument('--io-kind', default='compute', help='Compiled IO kind.')
    parser.add_argument('--inputs-json', default='[]', help='JSON list of positional inputs.')
    parser.add_argument('--output-json', default='', help='Optional output JSON path.')
    return parser


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_inputs(raw: object) -> Sequence[object]:
    """Return task input values from one JSON list payload."""
    payload = json.loads(str(raw or '[]'))
    if not isinstance(payload, list):
        raise TypeError('--inputs-json must decode to a JSON list')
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


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Execute one compiled task callable from CLI arguments."""
    args = build_parser().parse_args(list(sys.argv[1:] if argv is None else argv))
    try:
        inputs = _parse_inputs(args.inputs_json)
        payload = run_task_callable(
            task_name=args.task,
            callable_ref=args.callable_ref,
            inputs=inputs,
            io_kind=args.io_kind,
        )
    except Exception as exc:  # noqa: BLE001 - CLI boundary must return normalized failure.
        sys.stderr.write(str(exc) + '\n')
        return 1
    text = json.dumps(payload, sort_keys=True, ensure_ascii=True)
    if str(args.output_json or '').strip():
        output_path = Path(str(args.output_json)).expanduser()
        write_json_mapping(output_path, payload, ensure_parent=True)
    else:
        sys.stdout.write(text + '\n')
    return 0


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

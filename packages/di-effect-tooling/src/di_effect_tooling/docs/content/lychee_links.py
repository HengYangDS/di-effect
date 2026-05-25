"""Lychee-backed documentation link probes.

Responsibility: run lychee with repo-owned probe labels and compact summaries.
Usage: called by ``di-effect docs check content link-probe``.
Boundary: executes lychee only; docs-check planning decides when probes are required.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.lint.gate_policy import DOC_CHECKS_LYCHEE_SCOPE
from di_effect_tooling.process.commands.discovery import find_executable
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import EXTERNAL_TEXT_ERRORS
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout

# ============================================================================
# Types and Constants
# ============================================================================

_PROBE_LABELS = {
    'external-links': 'external links',
    'local-anchors': 'local anchors',
}
_PROBE_SCHEMES = {
    'external-links': ('http', 'https', 'mailto'),
    'local-anchors': ('file',),
}
_PROBE_INCLUDE_FRAGMENTS = frozenset({'local-anchors'})

# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Run one lychee probe and emit a labeled summary."""
    probe = str(args.probe)
    label = _PROBE_LABELS.get(probe)
    if label is None:
        emit_line(f'Unknown lychee link probe: {probe}')
        return 2
    executable = find_executable('lychee')
    if executable is None:
        emit_line(f'lychee is not available; skipping {label} link check for this run')
        return 0
    result = run_command(
        _build_command(
            executable=executable,
            config=Path(args.lychee_config),
            probe=probe,
            targets=_target_strings(args.paths),
        ),
        capture_output=True,
        encoding='utf-8',
        errors=EXTERNAL_TEXT_ERRORS,
    )
    return _emit_result(label=label, exit_code=command_exit_code(result), result=result)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_command(
    *,
    executable: str,
    config: Path,
    probe: str,
    targets: Sequence[str],
) -> list[str]:
    command = [
        executable,
        '--config',
        config.as_posix(),
        '--format',
        'json',
        '--no-progress',
    ]
    for scheme in _PROBE_SCHEMES[probe]:
        command.extend(['--scheme', scheme])
    if probe in _PROBE_INCLUDE_FRAGMENTS:
        command.append('--include-fragments')
    command.extend(targets)
    return command


def _target_strings(paths: object) -> tuple[str, ...]:
    if isinstance(paths, Sequence) and not isinstance(paths, (str, bytes, bytearray)):
        values = tuple(_path_string(path) for path in paths)
        if values:
            return values
    return tuple(DOC_CHECKS_LYCHEE_SCOPE)


def _path_string(path: object) -> str:
    if isinstance(path, Path):
        return path.as_posix()
    return str(path)


def _emit_result(*, label: str, exit_code: int, result: object) -> int:
    stdout = command_stdout(result)
    stderr = command_stderr(result)
    payload = _json_payload(stdout)
    if payload is None:
        return _emit_raw_result(label=label, exit_code=exit_code, stdout=stdout, stderr=stderr)
    status = 'passed' if exit_code == 0 else 'failed'
    emit_line(f'Lychee {label} {status}: {_summary(payload)}')
    if exit_code != 0:
        _emit_failure_details(payload=payload, stdout=stdout, stderr=stderr)
    return exit_code


def _json_payload(text: str) -> Mapping[str, object] | None:
    try:
        payload = json.loads(text)
    except ValueError:
        return None
    return payload if isinstance(payload, Mapping) else None


def _summary(payload: Mapping[str, object]) -> str:
    successful = _int_field(payload, 'successful')
    errors = _int_field(payload, 'errors')
    unknown = _int_field(payload, 'unknown')
    unsupported = _int_field(payload, 'unsupported')
    timeouts = _int_field(payload, 'timeouts')
    checked = successful + errors + unknown + unsupported + timeouts
    return (
        f'checked={checked} total={_int_field(payload, "total")} '
        f'unique={_int_field(payload, "unique")} ok={successful} '
        f'errors={errors} excluded={_int_field(payload, "excludes")}'
    )


def _int_field(payload: Mapping[str, object], key: str) -> int:
    value = payload.get(key)
    return int(value) if isinstance(value, int) else 0


def _emit_failure_details(*, payload: Mapping[str, object], stdout: str, stderr: str) -> None:
    details = {
        key: value
        for key, value in payload.items()
        if key.endswith('_map') and isinstance(value, Mapping) and value
    }
    if details:
        emit_line(json.dumps(details, ensure_ascii=True, indent=2, sort_keys=True))
        return
    _emit_non_empty(stdout)
    _emit_non_empty(stderr)


def _emit_raw_result(*, label: str, exit_code: int, stdout: str, stderr: str) -> int:
    status = 'passed' if exit_code == 0 else 'failed'
    emit_line(f'Lychee {label} {status}: unable to parse lychee JSON output')
    _emit_non_empty(stdout)
    _emit_non_empty(stderr)
    return exit_code


def _emit_non_empty(text: str) -> None:
    stripped = text.strip()
    if stripped:
        emit_line(stripped)

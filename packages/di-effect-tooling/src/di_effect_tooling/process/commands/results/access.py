"""Process command-result helpers.

Responsibility: normalize raw subprocess results and external text payloads.
Usage: import from command, git, repo, or script layers that need exit-code and output accessors.
Boundary: result inspection only; command execution and timed wrappers stay in sibling modules.
"""

# ============================================================================
# Types and Constants
# ============================================================================

EXTERNAL_TEXT_ERRORS = 'replace'

# ============================================================================
# Public API
# ============================================================================


def decode_external_text(
    value: object,
    *,
    encoding: str = 'utf-8',
) -> str:
    """Decode one external boundary payload into text with best-effort UTF-8."""
    if value is None:
        return ''
    if isinstance(value, bytes):
        return value.decode(encoding, errors=EXTERNAL_TEXT_ERRORS)
    if isinstance(value, str):
        return value
    return str(value)


def command_exit_code(result: object, *, default: int = 1) -> int:
    """Return one raw subprocess exit code through the canonical boundary accessor."""
    if isinstance(result, int):
        return int(result)
    value = getattr(result, 'returncode', default)
    if value is None:
        return int(default)
    try:
        return int(value)
    except (TypeError, ValueError):
        return int(default)


def command_ok(result: object, *, default: int = 1) -> bool:
    """Return whether one raw subprocess boundary result exited successfully."""
    return command_exit_code(result, default=default) == 0


def command_stdout(result: object) -> str:
    """Return canonical stdout text for one raw subprocess boundary result."""
    return decode_external_text(getattr(result, 'stdout', ''))


def command_stderr(result: object) -> str:
    """Return canonical stderr text for one raw subprocess boundary result."""
    return decode_external_text(getattr(result, 'stderr', ''))


def command_output(
    result: object,
    *,
    separator: str = '\n',
    stderr_first: bool = False,
) -> str:
    """Return canonical combined stdout/stderr text for one raw subprocess boundary result."""
    stdout_text = command_stdout(result)
    stderr_text = command_stderr(result)
    parts = (stderr_text, stdout_text) if stderr_first else (stdout_text, stderr_text)
    return separator.join(part for part in parts if part)


def command_detail(result: object) -> str:
    """Return trimmed stderr-first detail text for one raw subprocess boundary result."""
    stderr_text = command_stderr(result).strip()
    if stderr_text:
        return stderr_text
    return command_stdout(result).strip()

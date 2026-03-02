"""Run docformatter with environment guards."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import sys

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.process.commands import run_command

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    if sys.version_info >= (3, 14):
        emit_line('Docformatter skipped: unsupported Python version >= 3.14')
        return 0
    if importlib.util.find_spec('docformatter') is None:
        emit_line('Docformatter not installed; install dev requirements to enable')
        return 1
    command = [
        sys.executable,
        '-m',
        'docformatter',
        '--in-place',
        '--config',
        'pyproject.toml',
    ]
    if len(sys.argv) > 1:
        command.extend(sys.argv[1:])
    result = run_command(command)
    return result.returncode


if __name__ == '__main__':
    raise SystemExit(main())

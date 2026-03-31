#!/usr/bin/env python
"""Run MCP smoke with repo PYTHONPATH bootstrapped first."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import List
from typing import Sequence

from di_effect_tooling.process.commands import build_module_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.pythonpath import apply_pythonpath

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _normalize_remainder(raw_args: Sequence[str]) -> List[str]:
    """Normalize CLI remainder forwarded to the MCP smoke command."""
    remainder = [str(token) for token in raw_args if str(token)]
    if remainder and remainder[0] == 'run':
        remainder = remainder[1:]
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    return remainder


def _build_command(remainder: Sequence[str]) -> List[str]:
    """Build the canonical MCP smoke command."""
    return build_module_command('di_effect_tooling.mcp', 'smoke', *remainder)


def _run(raw_args: Sequence[str]) -> int:
    """Execute the MCP smoke command with repo PYTHONPATH applied."""
    remainder = _normalize_remainder(raw_args)
    env = apply_pythonpath(root=SCRIPT_ROOT)
    result = run_command(
        _build_command(remainder),
        cwd=SCRIPT_ROOT,
        env=env,
        check=False,
    )
    return int(result.returncode)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Module entrypoint."""
    return _run(sys.argv[1:])


if __name__ == '__main__':
    raise SystemExit(main())

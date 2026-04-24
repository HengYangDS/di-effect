#!/usr/bin/env python
"""Run the MCP CLI with repo PYTHONPATH bootstrapped first."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import List
from typing import Sequence
from typing import cast

from di_effect_tooling.process.commands import build_module_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.pythonpath import apply_pythonpath

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = cast(Path, bootstrap_script(Path(__file__)))

# ============================================================================
# Helpers
# ============================================================================


def _normalize_remainder(raw_args: Sequence[str]) -> List[str]:
    """Normalize CLI args forwarded to ``di_effect_tooling.mcp``."""
    remainder = [str(token) for token in raw_args if str(token)]
    if remainder and remainder[0] == 'run':
        remainder = remainder[1:]
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    return remainder



def _build_command(raw_args: Sequence[str]) -> List[str]:
    """Build the canonical MCP CLI command."""
    return cast(List[str], build_module_command('di_effect_tooling.mcp', *_normalize_remainder(raw_args)))



def _run(raw_args: Sequence[str]) -> int:
    """Execute the MCP CLI with repo PYTHONPATH applied."""
    env = apply_pythonpath(root=SCRIPT_ROOT)
    result = run_command(
        _build_command(raw_args),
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

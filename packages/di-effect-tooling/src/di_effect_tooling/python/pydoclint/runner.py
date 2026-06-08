"""Pydoclint compatibility runner.

Responsibility: run pydoclint after applying repo-owned dependency compatibility adapters.
Usage: invoked as a repo-local subprocess by the pydoclint CLI wrapper.
Boundary: pydoclint process adaptation only; lint policy and target selection live in the CLI wrapper.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from collections.abc import Sequence
from importlib import import_module
from typing import SupportsInt
from typing import cast

from di_effect_tooling.python.docstring_parser.runtime import (
    install_docstring_parser_runtime_adapter,
)


def main(argv: Sequence[str] | None = None) -> int:
    """Run pydoclint with the repository compatibility adapter installed."""
    install_docstring_parser_runtime_adapter()
    pydoclint_main = import_module('pydoclint.main').main

    try:
        result = pydoclint_main(
            args=list(sys.argv[1:] if argv is None else argv), standalone_mode=False
        )
    except SystemExit as exc:
        return _normalize_exit_code(exc.code)
    return _normalize_exit_code(result)


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_exit_code(value: object) -> int:
    if value is None:
        return 0
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        return int(value.strip() or 0)
    return int(cast('SupportsInt', value))


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

"""MCP smoke test for di-effect servers (STDIO)."""

# ============================================================================
# Imports
# ============================================================================

import sys

from tools.mcp.cli import _run_cli

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return _run_cli(['smoke', *sys.argv[1:]], prog_name='python -m tools.mcp.smoke')


if __name__ == '__main__':
    raise SystemExit(main())

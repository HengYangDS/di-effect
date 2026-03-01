"""Install di-effect MCP servers for supported clients."""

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
    return _run_cli(['install', *sys.argv[1:]], prog_name='python -m tools.mcp.install')


if __name__ == '__main__':
    raise SystemExit(main())

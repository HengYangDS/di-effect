"""MCP CLI module entrypoint.

Responsibility: Delegate `python -m di_effect_tooling.mcp` to the CLI.
Usage: Execute this module to run the MCP CLI.
Boundary: Imports the CLI only; no additional side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.mcp.cli import main as cli_main

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint.

    Returns:
        int: Exit code.
    """
    return cli_main()


if __name__ == '__main__':
    raise SystemExit(main())

"""Doctor CLI package.

Responsibility: Collect doctor command modules and shared helpers.
Usage: Imported by the doctor entrypoint to wire commands.
Boundary: Does not run diagnostics by itself.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_cli.doctor.app import build_app

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'main',
]

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the doctor CLI.

    Returns:
        Process exit code.
    """
    app = build_app()
    app()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

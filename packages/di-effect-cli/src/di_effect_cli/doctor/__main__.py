"""Doctor CLI entrypoint.

Responsibility: Launch the doctor CLI application.
Usage: Executed as the doctor module entrypoint.
Boundary: No library utilities beyond CLI startup.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_cli.doctor.app import build_app

# ============================================================================
# Exports
# ============================================================================

__all__ = ['main']

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the doctor CLI entrypoint.

    Returns:
        int: Exit code.
    """
    app = build_app()
    app()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

"""Layered defaults entrypoint aliases."""

# ============================================================================
# Imports
# ============================================================================

from scripts.checks.check_action_profile_contracts import main as _action_profile_contracts_main

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the canonical layered-defaults compatibility check."""
    return _action_profile_contracts_main()


if __name__ == '__main__':
    raise SystemExit(main())

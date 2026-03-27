"""Tier dependency entrypoint aliases."""

# ============================================================================
# Imports
# ============================================================================

from scripts.checks.check_assembly_dependency_contracts import (
    main as _assembly_dependency_contracts_main,
)

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the canonical tier-dependency compatibility check."""
    return _assembly_dependency_contracts_main()


if __name__ == '__main__':
    raise SystemExit(main())

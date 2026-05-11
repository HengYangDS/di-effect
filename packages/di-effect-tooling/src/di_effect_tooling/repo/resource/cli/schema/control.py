"""Resource schema CLI control.

Responsibility: expose resource schema validation as a callable CLI surface.
Usage: imported by the package-level resources command group.
Boundary: CLI adapter only; validation logic lives in repo.resource.schema.check.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.resource.schema.check import run_resource_schema_check

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the resource schema validation CLI."""
    return run_resource_schema_check()

"""Resource schema CLI control.

Responsibility: expose resource schema validation as a command.
Usage: register ``main`` as the ``schema`` command of the resources group.
Boundary: CLI adapter only; validation logic lives in the resource schema check.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_cli.resources.cli.entry import ProjectRoot
from di_effect_cli.resources.roots import resolve_root
from di_effect_cli.resources.schema.check import run_resource_schema_check

# ============================================================================
# Main
# ============================================================================


def main(*, project_root: ProjectRoot = None) -> int:
    """Validate resource manifests, metadata, registry, lock, and pack-source schemas."""
    return run_resource_schema_check(resolve_root(project_root))

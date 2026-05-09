"""Version history validation runtime."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.docs.quality.scan_runtime import run_simple_scan

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the command workflow."""
    return run_simple_scan(args, title='Version history')

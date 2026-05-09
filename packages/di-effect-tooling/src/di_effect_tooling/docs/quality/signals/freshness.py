"""Documentation freshness check runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.docs.quality.scan_runtime import run_simple_scan
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_GOVERNANCE = Path('.config/tooling/docs/governance.toml')
DEFAULT_CHANGED_ONLY = True

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the command workflow."""
    return run_simple_scan(
        args,
        title='Document freshness',
        path_glob_matcher=matches_any_path_glob,
    )

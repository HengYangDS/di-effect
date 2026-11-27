"""Resource catalog generation defaults.

Responsibility: define canonical resource catalog paths, schema versions, and path thresholds.
Usage: import from resource catalog generation and CLI option modules.
Boundary: constants only; no IO or workflow logic.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_PACKS_ROOT = Path("resources/packs")
DEFAULT_REGISTRY_PATH = Path("resources/registry/resources.json")
DEFAULT_LOCK_PATH = Path("resources/locks/release.lock.json")
DEFAULT_RELEASE = "local"
DEFAULT_SCHEMA_VERSION = 1
DEFAULT_RESOURCE_VERSION = "v1"
SQL_MIN_SEGMENTS = 4
DDB_MIN_SEGMENTS = 3
GENERIC_MIN_SEGMENTS = 3
RETIRED_PACK_LAYOUT_ROOT = "scripts"

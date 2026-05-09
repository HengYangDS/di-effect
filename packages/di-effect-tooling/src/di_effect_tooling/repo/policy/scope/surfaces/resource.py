"""Resource-related policy scope surfaces.

Responsibility: declare repo-relative surface paths that govern resource and URI scan scope.
Usage: import from scope change-flag and target-selection helpers.
Boundary: path contracts only; no filesystem inspection or command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import FrozenSet
from typing import Tuple

from di_effect_tooling.repo.resource.governance import RESOURCE_RULES_POLICY_PATH
from di_effect_tooling.repo.resource.governance import RESOURCE_URI_REGISTRY_PATH
from di_effect_tooling.repo.resource.governance import (
    RESOURCE_URI_SCAN_SUFFIXES as RESOURCE_URI_SOURCE_SCAN_SUFFIXES,
)
from di_effect_tooling.repo.runtime.surface_registry.projection import surface_module_source_path

# ============================================================================
# Types and Constants
# ============================================================================

RESOURCE_SCOPE_PATHS: FrozenSet[str] = frozenset(
    {
        RESOURCE_RULES_POLICY_PATH,
        Path(RESOURCE_URI_REGISTRY_PATH).as_posix(),
        'packages/di-effect-tooling/src/di_effect_tooling/repo/resource/governance.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/resource/registry.py',
        surface_module_source_path('di_effect_tooling.repo.resource.cli.schema.control'),
        surface_module_source_path('di_effect_tooling.repo.resource.cli.locations'),
        surface_module_source_path('di_effect_tooling.repo.resource.cli.uris.control'),
        'packages/di-effect-tooling/src/di_effect_tooling/repo/resource/cli/registry.py',
    }
)
RESOURCE_URI_FULL_SCAN_PATHS: FrozenSet[str] = frozenset(
    {
        RESOURCE_RULES_POLICY_PATH,
        Path(RESOURCE_URI_REGISTRY_PATH).as_posix(),
        'packages/di-effect-tooling/src/di_effect_tooling/repo/resource/governance.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/resource/registry.py',
    }
)
RESOURCE_URI_SCAN_SUFFIXES: Tuple[str, ...] = tuple(
    str(item).lower() for item in RESOURCE_URI_SOURCE_SCAN_SUFFIXES
)

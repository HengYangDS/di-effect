"""Root guidance document contracts.

Responsibility: define the canonical root-level guidance documents shared across repo checks.
Usage: import root guidance targets from doc-governance checks and CI advisory planners.
Boundary: constants only; derives from root-layout policy artifacts.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.policy.checks.artifacts.root.layout import (
    REPO_ROOT_REQUIRED_ENTRYPOINT_READMES,
)

# ============================================================================
# Types and Constants
# ============================================================================

ROOT_GUIDANCE_DOC_TARGETS = (
    'AGENTS.md',
    'README.md',
    *REPO_ROOT_REQUIRED_ENTRYPOINT_READMES,
)

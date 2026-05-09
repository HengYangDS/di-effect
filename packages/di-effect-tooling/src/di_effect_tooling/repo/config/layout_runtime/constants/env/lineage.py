"""Lineage tool-stack layout constants.

Responsibility: expose canonical lineage compose/config paths and runtime service name.
Usage: import from config env contract checks.
Boundary: lineage service constants only.
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.tool_stack.defaults as tool_stack_lineage_profile

# ============================================================================
# Types and Constants
# ============================================================================

LINEAGE_COMPOSE_REL_PATH = tool_stack_lineage_profile.LINEAGE_COMPOSE_REL_PATH
LINEAGE_MARQUEZ_CONFIG_REL_PATH = tool_stack_lineage_profile.LINEAGE_MARQUEZ_CONFIG_REL_PATH
LINEAGE_MARQUEZ_RUNTIME_SERVICE = tool_stack_lineage_profile.LINEAGE_MARQUEZ_RUNTIME_SERVICE

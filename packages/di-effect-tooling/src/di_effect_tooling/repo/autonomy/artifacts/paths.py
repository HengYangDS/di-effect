"""Autonomy runtime artifact constants.

Responsibility: declare canonical autonomy runtime report paths.
Usage: import constants from autonomy runtime checks and tests.
Boundary: constants only; no path creation or filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.autonomy.artifacts.base import AUTONOMY_ARTIFACTS_ROOT

# ============================================================================
# Types and Constants
# ============================================================================

AUTONOMY_RUNTIME_REPORT_JSON = AUTONOMY_ARTIFACTS_ROOT + '/runtime_report.json'

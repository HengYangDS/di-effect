"""Types for the stage 5 feature store example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping

# ============================================================================
# Types and Constants
# ============================================================================

Row = Mapping[str, object]
TrainingRow = Dict[str, object]

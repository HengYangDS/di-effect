"""Types for the quant daily factor pipeline example.

Responsibility: Provide local type aliases for example data payloads.
Usage: Imported by example modules.
Boundary: Example-only; not part of library APIs.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

# ============================================================================
# Types
# ============================================================================

Row = Dict[str, object]
Event = Dict[str, object]
FactorRow = Dict[str, object]

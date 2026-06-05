"""Types for the quant daily factor pipeline example.

Responsibility: Provide local type aliases for example data payloads.
Usage: Imported by example modules.
Boundary: Example-only; not part of library APIs.
"""

# ============================================================================
# Types and Constants
# ============================================================================

Row = dict[str, object]
Event = dict[str, object]
FactorRow = dict[str, object]

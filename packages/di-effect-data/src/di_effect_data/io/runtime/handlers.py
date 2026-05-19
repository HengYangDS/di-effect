"""IO runtime handler contracts.

Responsibility: Define callable contracts for IO source and sink handlers.
Usage: Import from IO runtime internals and connector registration code.
Boundary: Type declarations only; no runtime behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping

# ============================================================================
# Types and Constants
# ============================================================================

SourceHandler = Callable[[Mapping[str, object]], object]
SinkHandler = Callable[[Mapping[str, object], object], object]

"""Result subpackage namespace.

Responsibility: Define the result subpackage boundary so imports stay explicit.
Usage: Import concrete result modules for APIs.
Boundary: No API forwarding or runtime logic here.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Any
from typing import cast

import di_effect_core

# ============================================================================
# Package Binding
# ============================================================================

# Bind the subpackage on the parent package early so Python 3.6 absolute imports
# inside result descendants can resolve during package initialization.
cast(Any, di_effect_core).result = sys.modules[__name__]

from . import outcomes as outcomes  # noqa: E402

# ============================================================================
# Exports
# ============================================================================

__all__ = ['outcomes']

"""Package ``__init__`` boundary messages.

Responsibility: define stable issue text for package ``__init__`` boundary checks.
Usage: import from init inspection and collection helpers.
Boundary: constants only; no AST traversal, repository walking, or policy loading.
"""

# ============================================================================
# Types and Constants
# ============================================================================

DOCSTRING_ONLY_MESSAGE = (
    'package __init__ must be empty or contain one declaration docstring and no runtime body; move imports, '
    'definitions, and package state to concrete modules or add an explicit policy exemption'
)

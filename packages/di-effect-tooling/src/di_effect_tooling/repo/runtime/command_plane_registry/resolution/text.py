"""Command-plane text resolution helpers.

Responsibility: extract public ``di-effect`` command tokens from free-form text.
Usage: import from projection and validation code that resolves command literals against the registry.
Boundary: shell-token extraction only; registry lookup and command execution live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import shlex
from typing import Tuple

from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)

# ============================================================================
# Types and Constants
# ============================================================================

_SHELL_COMMAND_SEPARATORS = {'&&', '||', ';'}

# ============================================================================
# Public API
# ============================================================================


def extract_di_effect_command_tokens(value: str) -> Tuple[str, ...]:
    """Return one embedded ``di-effect`` command token sequence, including ``di-effect``."""
    try:
        tokens = tuple(shlex.split(value))
    except ValueError:
        return ()
    if COMMAND_PLANE_PUBLIC_ENTRYPOINT not in tokens:
        return ()
    start = tokens.index(COMMAND_PLANE_PUBLIC_ENTRYPOINT)
    command_tokens = []
    for token in tokens[start:]:
        if token in _SHELL_COMMAND_SEPARATORS:
            break
        command_tokens.append(token)
    return tuple(command_tokens)


def extract_di_effect_command_path(value: str) -> Tuple[str, ...]:
    """Return embedded command-plane path tokens after ``di-effect``."""
    tokens = extract_di_effect_command_tokens(value)
    return tokens[1:] if tokens else ()

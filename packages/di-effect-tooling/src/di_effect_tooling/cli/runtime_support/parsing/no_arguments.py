"""No-argument CLI parsing.

Responsibility: parse no-argument command surfaces with optional accepted positional aliases.
Usage: import in small command shims that only allow help or fixed positional aliases.
Boundary: no-argument token classification only; compact option parsing lives in `arguments`.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Sequence

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

_HELP_OPTIONS = frozenset({'-h', '--help'})

# ============================================================================
# Public API
# ============================================================================


@frozen
class NoArgumentCliArgs:
    """Parsed no-argument CLI command payload."""

    help_requested: bool = False
    error: Optional[str] = None


def parse_no_argument_cli_args(
    tokens: Sequence[str],
    *,
    accepted_positionals: Sequence[Sequence[str]] = (),
    unsupported_argument_message: str = 'Unsupported argument(s): {arguments}',
) -> NoArgumentCliArgs:
    """Parse a no-argument command, with optional accepted positional aliases."""
    normalized = tuple(str(token) for token in tokens if token)
    if any(token in _HELP_OPTIONS for token in normalized):
        return NoArgumentCliArgs(help_requested=True)
    accepted = {tuple(str(token) for token in items) for items in accepted_positionals}
    if not normalized or normalized in accepted:
        return NoArgumentCliArgs()
    return NoArgumentCliArgs(
        error=unsupported_argument_message.format(arguments=' '.join(normalized)),
    )

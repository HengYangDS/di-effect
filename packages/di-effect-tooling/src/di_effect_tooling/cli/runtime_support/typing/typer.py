"""Runtime typing for Typer-compatible CLI adapters.

Responsibility: centralize dynamic Typer app, module, and context aliases.
Usage: import these aliases in CLI registration modules that receive Typer-compatible objects.
Boundary: typing only; no command registration or runtime policy.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING

from di_effect_foundation.typing.dynamic import DynamicValue
from di_effect_tooling.cli.runtime_support.entrypoint import typer

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from typing import Any as TyperContext
else:
    TyperContext = typer.Context

# ============================================================================
# Types and Constants
# ============================================================================

TyperApp = DynamicValue
TyperModule = DynamicValue
TyperOptionFactory = DynamicValue

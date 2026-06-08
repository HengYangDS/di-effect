"""Env-file CLI contract declarations.

Responsibility: own shared Typer declarations for env-file selection.
Usage: import these declarations from command surfaces that accept env-file overlays.
Boundary: Typer declaration objects only; env resolution, loading, and validation stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_core.typing.dynamic import as_dynamic
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.typing.typer import TyperOptionFactory

# ============================================================================
# Types and Constants
# ============================================================================

_TYPER_OPTION_FACTORY = as_dynamic(typer)
ENV_FILE_OPTION: DynamicValue = as_dynamic(
    typer.Option(None, '--env-file', help='Environment file path.')
)
NO_ENV_FILE_OPTION: DynamicValue = as_dynamic(
    false_option('--no-env-file', help='Skip environment file loading.')
)

# ============================================================================
# Public API
# ============================================================================


def env_file_option(
    *,
    default: object = None,
    help_text: str = 'Environment file path.',
    typer_module: TyperOptionFactory = _TYPER_OPTION_FACTORY,
) -> DynamicValue:
    """Build the shared env-file Typer option."""
    return as_dynamic(typer_module.Option(default, '--env-file', help=help_text))


def no_env_file_option(
    *,
    default: bool = False,
    help_text: str = 'Skip environment file loading.',
    typer_module: TyperOptionFactory = _TYPER_OPTION_FACTORY,
) -> DynamicValue:
    """Build the shared no-env-file Typer option."""
    return as_dynamic(typer_module.Option(default, '--no-env-file', help=help_text))

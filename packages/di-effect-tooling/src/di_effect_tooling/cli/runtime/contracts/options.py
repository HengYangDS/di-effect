"""Shared Typer option builders.

Responsibility: expose typed builders for Typer option declarations whose upstream signature
places defaults before flag declarations.
Usage: import from CLI surfaces that need boolean option declarations without positional boolean
defaults.
Boundary: Typer declaration objects only; command behavior stays with callers.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_core.typing.dynamic import as_dynamic
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.typing.typer import TyperOptionFactory

# ============================================================================
# Types and Constants
# ============================================================================

_TYPER_OPTION_FACTORY = as_dynamic(typer)

# ============================================================================
# Public API
# ============================================================================


def boolean_option(
    *flags: str,
    default: bool,
    typer_module: TyperOptionFactory = _TYPER_OPTION_FACTORY,
    **kwargs: object,
) -> DynamicValue:
    """Build one boolean Typer option while keeping the default keyword-only."""
    return as_dynamic(typer_module.Option(default, *flags, **kwargs))


def false_option(
    *flags: str,
    typer_module: TyperOptionFactory = _TYPER_OPTION_FACTORY,
    **kwargs: object,
) -> DynamicValue:
    """Build one boolean Typer option with a false default."""
    return boolean_option(*flags, default=False, typer_module=typer_module, **kwargs)


def false_option_from(
    typer_module: TyperOptionFactory,
    *flags: str,
    **kwargs: object,
) -> DynamicValue:
    """Build one false-default boolean option from an injected Typer-compatible module."""
    return false_option(*flags, typer_module=typer_module, **kwargs)


def true_option(
    *flags: str,
    typer_module: TyperOptionFactory = _TYPER_OPTION_FACTORY,
    **kwargs: object,
) -> DynamicValue:
    """Build one boolean Typer option with a true default."""
    return boolean_option(*flags, default=True, typer_module=typer_module, **kwargs)


def true_option_from(
    typer_module: TyperOptionFactory,
    *flags: str,
    **kwargs: object,
) -> DynamicValue:
    """Build one true-default boolean option from an injected Typer-compatible module."""
    return true_option(*flags, typer_module=typer_module, **kwargs)

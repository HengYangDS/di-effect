"""Temporal runtime CLI contract declarations.

Responsibility: own shared Temporal report, event, and schedule CLI flag semantics.
Usage: combine these builders with artifact-path defaults in Temporal command surfaces.
Boundary: Typer declaration builders only; artifact ownership and command behavior stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.typing.dynamic import DynamicValue
from di_effect_foundation.typing.dynamic import as_dynamic
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.typing.typer import TyperOptionFactory

# ============================================================================
# Types and Constants
# ============================================================================

_TYPER_OPTION_FACTORY = as_dynamic(typer)

# ============================================================================
# Public API
# ============================================================================


def report_path_option(
    default: str,
    *,
    typer_module: TyperOptionFactory = _TYPER_OPTION_FACTORY,
) -> DynamicValue:
    """Build the shared Temporal report-path Typer option."""
    return as_dynamic(typer_module.Option(default, '--report-path'))


def events_path_option(
    default: str,
    *,
    typer_module: TyperOptionFactory = _TYPER_OPTION_FACTORY,
) -> DynamicValue:
    """Build the shared Temporal runtime-events Typer option."""
    return as_dynamic(typer_module.Option(default, '--events-path'))


def temporal_jobs_option(
    default: str = '',
    *,
    typer_module: TyperOptionFactory = _TYPER_OPTION_FACTORY,
) -> DynamicValue:
    """Build the shared Temporal jobs Typer option."""
    return as_dynamic(typer_module.Option(default, '--temporal-jobs'))

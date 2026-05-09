"""Command-surface CLI contract declarations.

Responsibility: own shared Typer declarations for cross-domain command mode and output controls.
Usage: import these declarations from command surfaces instead of re-declaring common flags.
Boundary: Typer declaration objects only; command behavior and output rendering stay with callers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Sequence

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_compat.typing.dynamic import as_dynamic
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.typing.typer import TyperOptionFactory

# ============================================================================
# Types and Constants
# ============================================================================

_TYPER_OPTION_FACTORY = as_dynamic(typer)
CHECK_OPTION: DynamicValue = as_dynamic(
    typer.Option(False, '--check', help='Check without writing changes.')
)
DRY_RUN_OPTION: DynamicValue = as_dynamic(
    typer.Option(False, '--dry-run', help='Preview without mutating.')
)
JSON_OPTION: DynamicValue = as_dynamic(typer.Option(False, '--json', help='Emit JSON output.'))
JSON_LINES_OPTION: DynamicValue = as_dynamic(
    typer.Option(False, '--json-lines', help='Emit JSON Lines output.')
)
QUIET_OPTION: DynamicValue = as_dynamic(
    typer.Option(False, '--quiet', help='Suppress non-essential output.')
)
STRICT_OPTION: DynamicValue = as_dynamic(
    typer.Option(False, '--strict', help='Fail on policy violations.')
)

# ============================================================================
# Public API
# ============================================================================


def check_option(
    *,
    default: bool = False,
    help_text: Optional[str] = 'Check without writing changes.',
    typer_module: TyperOptionFactory = _TYPER_OPTION_FACTORY,
) -> DynamicValue:
    """Build the shared check-only Typer option."""
    return as_dynamic(typer_module.Option(default, '--check', help=help_text))


def dry_run_option(
    *,
    default: bool = False,
    help_text: Optional[str] = 'Preview without mutating.',
    typer_module: TyperOptionFactory = _TYPER_OPTION_FACTORY,
) -> DynamicValue:
    """Build the shared dry-run Typer option."""
    return as_dynamic(typer_module.Option(default, '--dry-run', help=help_text))


def json_option(
    *,
    default: bool = False,
    help_text: Optional[str] = 'Emit JSON output.',
    typer_module: TyperOptionFactory = _TYPER_OPTION_FACTORY,
) -> DynamicValue:
    """Build the shared JSON-output Typer option."""
    return as_dynamic(typer_module.Option(default, '--json', help=help_text))


def json_lines_option(
    *,
    default: bool = False,
    help_text: Optional[str] = 'Emit JSON Lines output.',
    typer_module: TyperOptionFactory = _TYPER_OPTION_FACTORY,
) -> DynamicValue:
    """Build the shared JSON Lines Typer option."""
    return as_dynamic(typer_module.Option(default, '--json-lines', help=help_text))


def quiet_option(
    *,
    default: bool = False,
    flags: str = '--quiet',
    help_text: Optional[str] = 'Suppress non-essential output.',
    typer_module: TyperOptionFactory = _TYPER_OPTION_FACTORY,
) -> DynamicValue:
    """Build the shared quiet-output Typer option."""
    return as_dynamic(typer_module.Option(default, flags, help=help_text))


def strict_option(
    *,
    default: bool = False,
    flags: Sequence[str] = ('--strict',),
    help_text: Optional[str] = 'Fail on policy violations.',
    typer_module: TyperOptionFactory = _TYPER_OPTION_FACTORY,
) -> DynamicValue:
    """Build the shared strict-mode Typer option."""
    return as_dynamic(typer_module.Option(default, *tuple(flags), help=help_text))

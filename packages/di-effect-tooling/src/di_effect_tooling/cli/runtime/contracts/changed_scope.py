"""Changed-scope CLI contract declarations.

Responsibility: own shared changed-scope Typer argument semantics for command surfaces.
Usage: import these declarations from CLI modules instead of re-declaring diff-scope flags.
Boundary: Typer declaration objects only; parsing and changed-scope resolution stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_core.typing.dynamic import as_dynamic
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.entrypoint import typer

# ============================================================================
# Types and Constants
# ============================================================================

CHANGED_ONLY_OPTION: DynamicValue = as_dynamic(
    false_option('--changed-only', help='Check only changed files.')
)
CHANGED_ONLY_PYTHON_OPTION: DynamicValue = as_dynamic(
    false_option(
        '--changed-only',
        help='Check only changed Python files.',
    )
)
BASE_OPTION: DynamicValue = as_dynamic(
    typer.Option(
        None,
        '--base',
        help='Git base ref for changed-only scope resolution.',
    )
)
HEAD_OPTION: DynamicValue = as_dynamic(
    typer.Option(
        None,
        '--head',
        help='Git head ref for changed-only scope resolution.',
    )
)
BASE_SCAN_OPTION: DynamicValue = as_dynamic(
    typer.Option(None, '--base', help='Git base ref for changed-only scans.')
)
HEAD_SCAN_OPTION: DynamicValue = as_dynamic(
    typer.Option(None, '--head', help='Git head ref for changed-only scans.')
)
BASE_DIFF_OPTION: DynamicValue = as_dynamic(
    typer.Option(None, '--base', help='Git base ref for diff.')
)
HEAD_DIFF_OPTION: DynamicValue = as_dynamic(
    typer.Option(None, '--head', help='Git head ref for diff.')
)
CHANGED_SCOPE_PATHS_ARGUMENT: DynamicValue = as_dynamic(
    typer.Argument(
        None,
        help='Optional files to inspect instead of the default policy-governed repo scope.',
    )
)

# ============================================================================
# Public API
# ============================================================================


def changed_only_option(
    help_text: str,
    *,
    default: bool = False,
    flags: str = '--changed-only',
) -> DynamicValue:
    """Build one changed-scope boolean option for command-specific wording."""
    return as_dynamic(typer.Option(default, flags, help=help_text))


def base_ref_option(help_text: str, *, default: object = None) -> DynamicValue:
    """Build one changed-scope base-ref option for command-specific wording."""
    return as_dynamic(typer.Option(default, '--base', help=help_text))


def head_ref_option(help_text: str, *, default: object = None) -> DynamicValue:
    """Build one changed-scope head-ref option for command-specific wording."""
    return as_dynamic(typer.Option(default, '--head', help=help_text))

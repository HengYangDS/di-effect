"""Target-file CLI contract declarations.

Responsibility: own shared Typer declarations for newline-delimited scoped target files.
Usage: import from command surfaces that accept many explicit target paths.
Boundary: Typer declaration objects only; target-file reading stays with runtime helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.typing.dynamic import DynamicValue
from di_effect_foundation.typing.dynamic import as_dynamic
from di_effect_tooling.cli.runtime_support.entrypoint import typer

# ============================================================================
# Types and Constants
# ============================================================================

TARGETS_FILE_OPTION: DynamicValue = as_dynamic(
    typer.Option(
        None,
        '--targets-file',
        help='File containing newline-delimited target paths.',
    )
)

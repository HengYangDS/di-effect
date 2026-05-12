"""Typer callback context typing helpers.

Responsibility: keep runtime Typer callback annotations compatible with Typer context
detection while preserving optional static typing for command-kernel wrappers.
Usage: annotate command-kernel ``ctx`` parameters as ``CallbackContext``.
Boundary: typing only; no CLI dispatch, config loading, or runner invocation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING

from typing_extensions import TypeAlias

from di_effect_tooling.cli.runtime_support.entrypoint import click
from di_effect_tooling.cli.runtime_support.entrypoint import typer

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    CallbackContext: TypeAlias = typer.Context
else:
    CallbackContext = click.Context

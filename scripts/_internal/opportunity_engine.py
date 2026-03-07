"""Compatibility wrapper for opportunity engine helpers.

Prefer imports from ``scripts.maintenance.opportunity_engine``.
"""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import opportunity_engine as _opportunity_engine

# ============================================================================
# Public Re-Exports
# ============================================================================

CommandSpec = _opportunity_engine.CommandSpec
Detector = _opportunity_engine.Detector
CommandBuilder = _opportunity_engine.CommandBuilder
RemainingCounter = _opportunity_engine.RemainingCounter

run_command_specs = _opportunity_engine.run_command_specs
execute_opportunity_cycle = _opportunity_engine.execute_opportunity_cycle

# Backward-compatible aliases for legacy imports.
_run_command_specs = run_command_specs
_execute_opportunity_cycle = execute_opportunity_cycle


def __getattr__(name: str):
    """Delegate unknown attributes to the public module."""
    return getattr(_opportunity_engine, name)

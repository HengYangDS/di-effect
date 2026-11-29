"""Event names of the core.

Responsibility: Declare, once, the name of each event that the core emits.
Usage: Import a name to emit an event or to subscribe to one.
Boundary: Names only; the payloads live in `events.payloads`.
"""

# ============================================================================
# Types and Constants
# ============================================================================

RESOLVE_START = "di.resolve.start"
RESOLVE_END = "di.resolve.end"
RESOLVE_ERROR = "di.resolve.error"
SCOPE_ENTER = "di.scope.enter"
SCOPE_EXIT = "di.scope.exit"
COMPUTATION_START = "di.computation.start"
COMPUTATION_END = "di.computation.end"
PLAN_COMPILE = "di.plan.compile"
PLAN_RUN = "di.plan.run"
PLAN_PRUNE = "di.plan.prune"

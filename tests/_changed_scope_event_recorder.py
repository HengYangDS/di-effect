"""Changed-scope event recorder fixtures."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.hooks.core import hookimpl

# ============================================================================
# Public API
# ============================================================================


class ChangedScopeEventRecorder:
    """Collect changed-scope hook events for focused assertions."""

    def __init__(self) -> None:
        self.events: list[object] = []

    @hookimpl
    def on_event(self, event: object) -> None:
        self.events.append(event)

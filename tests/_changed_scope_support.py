"""Changed-scope test support."""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from di_effect_core.hooks.core import hookimpl

# ============================================================================
# Public API
# ============================================================================


class ChangedScopeEventRecorder:
    """Collect changed-scope hook events for focused assertions."""

    def __init__(self) -> None:
        self.events: List[object] = []

    @hookimpl
    def on_event(self, event: object) -> None:
        self.events.append(event)

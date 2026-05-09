"""Autonomy rollout planning primitives.

Responsibility: define declarative rollout command specifications.
Usage: import StageCommandSpec from rollout planning and assembly modules.
Boundary: data modeling only; command execution stays in runtime modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

# ============================================================================
# Public API
# ============================================================================


class StageCommandSpec:
    """Declarative command-row specification for rollout stage assembly."""

    def __init__(
        self,
        kind: str,
        target: str,
        args: Sequence[str] = (),
        args_by_mode: Optional[Mapping[str, Sequence[str]]] = None,
    ) -> None:
        """Initialize one stage command spec."""
        self.kind = str(kind or '').strip()
        self.target = str(target or '').strip()
        self.args = tuple(str(arg) for arg in args)
        self.args_by_mode = {
            str(mode): tuple(str(arg) for arg in mode_args)
            for mode, mode_args in (args_by_mode or {}).items()
        }

    def selected_args(self, *, mode: str = '') -> Tuple[str, ...]:
        """Return mode-specific args when present, otherwise default args."""
        mode_key = str(mode or '').strip()
        if mode_key and mode_key in self.args_by_mode:
            return self.args_by_mode[mode_key]
        return self.args

"""Full rollout context providers.

Responsibility: provide context defaults for full autonomy rollout assembly.
Usage: call from full rollout projection or monkeypatch in tests.
Boundary: pure context lookup only.
"""

# ============================================================================
# Imports
# ============================================================================

import os

from di_effect_tooling.repo.tool_stack.compose.identity import (
    autonomy_gate_image as tool_stack_autonomy_gate_image,
)

# ============================================================================
# Public API
# ============================================================================


def autonomy_gate_image() -> str:
    """Return the autonomy helper image used for gated runtime steps."""
    return os.environ.get('DI_EFFECT_AUTONOMY_GATE_IMAGE') or tool_stack_autonomy_gate_image()

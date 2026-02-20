"""Prompt template helpers.

Responsibility: Define string-based prompt templates.
Usage: Use to render prompts with format placeholders.
Boundary: No chat message or model invocation logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

from di_effect_compat.attrs import frozen

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PromptTemplate',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class PromptTemplate:
    """String-based prompt template."""

    template: str

    def render(self, **kwargs: Any) -> str:
        return self.template.format(**kwargs)

"""Prompt template helpers.

Responsibility: Define string-based prompt templates.
Usage: Use to render prompts with format placeholders.
Boundary: No chat message or model invocation logic.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class PromptTemplate:
    """String-based prompt template."""

    template: str

    def render(self, **kwargs: object) -> str:
        """Render the template with placeholder values."""
        return self.template.format(**kwargs)

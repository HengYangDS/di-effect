"""AI tool registry contracts.

Responsibility: Define normalized tool specifications and registry behavior for AI workflows.
Usage: Import when evaluating, registering, or exposing AI tool definitions.
Boundary: No provider invocation, prompt modeling, or orchestration behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Public API
# ============================================================================


@frozen
class ToolSpec:
    """Definition of a single tool."""

    name: str
    handler: Callable[..., object]
    description: Optional[str] = None
    metadata: dict = field(factory=dict)

    def __attrs_post_init__(self) -> None:
        """Normalize fields and copy mutable metadata."""
        name = normalize_non_empty_str(self.name, field='name')
        object.__setattr__(self, 'name', name)
        if self.description is not None:
            description = normalize_non_empty_str(self.description, field='description')
            object.__setattr__(self, 'description', description)
        object.__setattr__(self, 'metadata', dict(self.metadata))


class ToolRegistry:
    """Registry for tool specifications."""

    def __init__(self) -> None:
        """Initialize an empty tool registry."""
        self._tools: Dict[str, ToolSpec] = {}

    def register(self, tool: ToolSpec) -> None:
        """Register a tool specification."""
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[ToolSpec]:
        """Look up a tool by name."""
        return self._tools.get(normalize_non_empty_str(name, field='name'))

    def list_tools(self) -> Tuple[ToolSpec, ...]:
        """Return all registered tools."""
        return tuple(self._tools.values())

    def invoke(self, name: str, *args: object, **kwargs: object) -> object:
        """Invoke a registered tool handler."""
        tool = self.get(name)
        if tool is None:
            raise KeyError(f'tool not found: {name}')
        return tool.handler(*args, **kwargs)

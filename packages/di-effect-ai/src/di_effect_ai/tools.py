"""Tool registry for AI agents.

Responsibility: Define tool registry for AI agents.
Usage: Use when evaluating or registering rules.
Boundary: No execution or IO; defines rules or registrations only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ToolRegistry',
    'ToolSpec',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class ToolSpec:
    """Definition of a single tool.

    Attributes:
        name (str): Unique tool name.
        handler (Callable[..., Any]): Callable invoked for the tool.
        description (Optional[str]): Optional human-readable description.
        metadata (dict): Additional tool metadata.
    """

    name: str
    handler: Callable[..., Any]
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
        """Register a tool specification.

        Args:
            tool (ToolSpec): Tool definition to store.
        """
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[ToolSpec]:
        """Look up a tool by name.

        Args:
            name (str): Tool identifier.

        Returns:
            Optional[ToolSpec]: Tool specification if present, otherwise `None`.
        """
        return self._tools.get(normalize_non_empty_str(name, field='name'))

    def list_tools(self) -> Tuple[ToolSpec, ...]:
        """Return all registered tools.

        Returns:
            Tuple[ToolSpec, ...]: Registered tool specifications.
        """
        return tuple(self._tools.values())

    def invoke(self, name: str, *args: Any, **kwargs: Any) -> Any:
        """Invoke a registered tool handler.

        Args:
            name (str): Tool identifier to invoke.
            *args (Any): Positional arguments forwarded to the tool handler.
            **kwargs (Any): Keyword arguments forwarded to the tool handler.

        Returns:
            Any: Result returned by the tool handler.

        Raises:
            KeyError: If the tool name is not registered.
        """
        tool = self.get(name)
        if tool is None:
            raise KeyError(f'tool not found: {name}')
        return tool.handler(*args, **kwargs)

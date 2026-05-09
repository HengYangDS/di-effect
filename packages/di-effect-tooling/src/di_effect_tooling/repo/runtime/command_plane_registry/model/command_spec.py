"""Command-plane command spec model.

Responsibility: define the immutable command binding model and derived projection helpers.
Usage: import from command-plane catalog, lookup, CLI composition, and inventory code.
Boundary: command spec only; guidance contracts and constants live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

from .constants import COMMAND_PLANE_KIND_TYPER_APP
from .constants import COMMAND_PLANE_PUBLIC_ENTRYPOINT
from .guidance import ChangedScopeGuidanceSpec

# ============================================================================
# Public API
# ============================================================================


@frozen
class CommandPlaneCommandSpec:
    """One canonical public command binding."""

    path: Tuple[str, ...]
    module: str
    help: str
    kind: str = COMMAND_PLANE_KIND_TYPER_APP
    load_module: str = ''
    prefix: Tuple[str, ...] = ('run',)
    app_attr: str = 'app'
    callable_attr: str = 'main'
    doc_module: str = ''
    tool_id: str = ''
    example: str = ''
    changed_scope_guidance: Optional[ChangedScopeGuidanceSpec] = None
    bound_module_aliases: Tuple[str, ...] = ()

    @property
    def command(self) -> str:
        """Return the public command string."""
        return '{} {}'.format(COMMAND_PLANE_PUBLIC_ENTRYPOINT, ' '.join(self.path))

    @property
    def surface_id(self) -> str:
        """Return the canonical semantic surface identifier for this command."""
        token = str(self.tool_id or '').strip()
        if token:
            return token
        return '.'.join(self.path)

    @property
    def docstring_module(self) -> str:
        """Return the module used for inventory docstrings."""
        return self.doc_module or self.module

    @property
    def tool_token(self) -> str:
        """Return the canonical semantic tool identifier for inventory/reporting layers."""
        return str(self.tool_id or self.module)

    @property
    def safe_example(self) -> str:
        """Return the normalized example invocation for guidance surfaces."""
        token = str(self.example or '').strip()
        return token or self.command

    @property
    def bound_modules(self) -> Tuple[str, ...]:
        """Return all implementation modules absorbed by this command."""
        modules: List[str] = []
        for token in (self.module, self.load_module, *self.bound_module_aliases):
            normalized = str(token or '').strip()
            if normalized and normalized not in modules:
                modules.append(normalized)
        return tuple(modules)

"""Thread-safe injector (ADR-012)."""

# ============================================================================
# Imports
# ============================================================================

import threading
from typing import Optional

from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.core import Injector
from di_effect_core.scope import ScopeManager

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ThreadSafeInjector',
]

# ============================================================================
# Public API
# ============================================================================


class ThreadSafeInjector(Injector):
    """Read path lock-free, scope writes locked."""

    def __init__(self, config: Optional[DIConfig] = None) -> None:
        super().__init__(config=config)
        self._scope = ScopeManager(self._registry.get_global_version(), lock=threading.Lock())

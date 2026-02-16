"""DI error hierarchy (ADR-007)."""

# ============================================================================
# Imports
# ============================================================================

import difflib
from typing import Any
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence

from pyrsistent import pmap

from di_effect_core.diagnostics import DiagnosticsReport
from di_effect_core.keys import DepKey
from di_effect_core.keys import key_display
from di_effect_core.keys import key_id
from di_effect_core.keys import key_kind

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Error',
    'DependencyNotFoundError',
    'DependencyCycleError',
    'InvalidScopeError',
    'ContractError',
    'InjectionError',
    'DependencyError',
    'ConfigError',
]

# ============================================================================
# Types and Constants
# ============================================================================

MAX_CONTEXT_KEYS = 8

# ============================================================================
# Exceptions
# ============================================================================


class Error(Exception):
    """Framework base error with structured context."""

    __slots__ = ('code', 'context', 'diagnostics', 'message')
    default_code: Optional[str] = None

    def __init__(self, message: str, code: Optional[str] = None, **context: Any) -> None:
        super().__init__(message)
        self.message = message
        self.code = code if code is not None else self.default_code
        diagnostics = context.get('diagnostics')
        if diagnostics is not None:
            diagnostics = DiagnosticsReport.from_payload(
                diagnostics,
                code=self.code,
                message=message,
            )
            context['diagnostics'] = diagnostics
        self.diagnostics = diagnostics
        self.context = pmap(_limit_context(context))

    def with_context(self, **context: Any) -> 'Error':
        merged = dict(self.context)
        merged.update(context)
        return self.__class__(self.message, code=self.code, **_limit_context(merged))

    def with_code(self, code: str) -> 'Error':
        return self.__class__(self.message, code=code, **_limit_context(dict(self.context)))

    def to_log_dict(self) -> Dict[str, Any]:
        context = dict(self.context)
        diagnostics = context.get('diagnostics')
        if isinstance(diagnostics, DiagnosticsReport):
            context['diagnostics'] = diagnostics.to_dict()
        return {
            'type': self.__class__.__name__,
            'message': self.message,
            'code': self.code,
            'context': context,
        }

    @property
    def fingerprint(self) -> str:
        if self.code:
            return f'{self.__class__.__name__}:{self.code}'
        return self.__class__.__name__


# ============================================================================
# Public API
# ============================================================================


class DependencyNotFoundError(Error):
    """Dependency missing from registry with suggestions."""

    default_code = 'DI-REG-001'

    def __init__(
        self,
        dep_key: DepKey,
        path: Sequence[DepKey],
        registry_keys: Iterable[DepKey],
        registry_version: int,
        scope: Optional[str] = None,
    ) -> None:
        suggestions = self._suggest(dep_key, registry_keys)
        msg = f'Cannot resolve: {key_display(dep_key)}'
        if suggestions:
            msg += '\n\nDid you mean?\n  ' + '\n  '.join(suggestions)

        super().__init__(
            msg,
            **_build_context(
                dep_key=dep_key,
                path=path,
                registry_version=registry_version,
                scope=scope,
                cycle=None,
                suggestions=suggestions,
            ),
        )

    @staticmethod
    def _suggest(dep_key: DepKey, registry_keys: Iterable[DepKey]) -> List[str]:
        names = [key_display(key) for key in registry_keys]
        return difflib.get_close_matches(key_display(dep_key), names, n=3)


class DependencyCycleError(Error):
    """Dependency cycle detected."""

    default_code = 'DI-GRAPH-001'

    def __init__(
        self,
        cycle: Sequence[DepKey],
        *,
        entrypoint: Optional[DepKey] = None,
        registry_version: Optional[int] = None,
        scope: Optional[str] = None,
        path: Optional[Sequence[DepKey]] = None,
        lazy: bool = False,
    ) -> None:
        cycle_labels = [key_display(item) for item in cycle]
        cycle_str = ' -> '.join(cycle_labels)
        msg = f'Dependency cycle: {cycle_str}'
        if lazy:
            msg = f'Lazy dependency cycle: {cycle_str}'

        key = entrypoint or (cycle[0] if cycle else None)
        context = _build_context(
            dep_key=key,
            path=path or cycle,
            registry_version=registry_version,
            scope=scope,
            cycle=cycle,
            suggestions=[],
            lazy=lazy,
        )
        super().__init__(msg, **context)


class InvalidScopeError(Error):
    """Invalid scope usage."""

    default_code = 'DI-SCOPE-001'


class ContractError(Error):
    """Contract violation (version mismatch, etc.)."""

    default_code = 'DI-CONTRACT-001'


class InjectionError(Error):
    """Injection/runtime error."""

    default_code = 'DI-INJECT-001'


class DependencyError(Error):
    """Optional dependency resolution error."""

    default_code = 'DI-OPT-001'


class ConfigError(Error):
    """Configuration error with structured context."""


# ============================================================================
# Private Helpers
# ============================================================================


def _build_context(
    dep_key: Optional[DepKey],
    path: Sequence[DepKey],
    registry_version: Optional[int],
    scope: Optional[str],
    cycle: Optional[Sequence[DepKey]],
    suggestions: Sequence[str],
    lazy: Optional[bool] = None,
) -> Dict[str, Any]:
    context = {
        'key': key_id(dep_key) if dep_key is not None else None,
        'key_type': key_kind(dep_key) if dep_key is not None else None,
        'path': [key_id(item) for item in path],
        'registry_version': registry_version,
        'scope': scope,
        'cycle': [key_id(item) for item in cycle] if cycle else None,
        'suggestions': list(suggestions),
    }
    if lazy is not None:
        context['lazy'] = lazy
    return context


def _limit_context(context: Mapping[str, Any]) -> Dict[str, Any]:
    if len(context) <= MAX_CONTEXT_KEYS:
        return dict(context)
    items = list(context.items())[-MAX_CONTEXT_KEYS:]
    return dict(items)

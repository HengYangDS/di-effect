"""Optional dependency loader for feature gating.

Responsibility: Provide lazy optional imports and errors so call sites stay consistent.
Usage: Use to declare optional dependencies safely.
Boundary: No hook emission; use optional.hooks for observability.
"""

# ============================================================================
# Imports
# ============================================================================

import functools
import importlib
import threading
from typing import Callable
from typing import Optional
from typing import cast

from lazy_object_proxy import Proxy
from typing_extensions import Final
from typing_extensions import Protocol

import di_effect_compat.runtime.attrs as attrs
from di_effect_compat.packaging.distribution import metadata
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_compat.typing.dynamic import as_dynamic
from di_effect_core.exceptions.resolution.optional import DependencyError

# ============================================================================
# Types and Constants
# ============================================================================

try:
    from packaging.specifiers import SpecifierSet as _SpecifierSet
    from packaging.version import Version as _Version
except ModuleNotFoundError:

    class _SpecifierSet:  # type: ignore[no-redef]
        """Permissive fallback when ``packaging`` is unavailable at runtime."""

        def __init__(self, spec: str) -> None:
            self._spec = str(spec or '').strip()

        def __contains__(self, _version: object) -> bool:
            return True

        def __str__(self) -> str:
            return self._spec

    class _Version(str):  # type: ignore[no-redef]
        """String-backed fallback when ``packaging`` is unavailable at runtime."""

        def __new__(cls, value: str) -> '_Version':
            return str.__new__(cls, str(value))


_CACHE_SIZE: Final[int] = 256
_OPTIONAL_IMPORT_ERROR_EXCEPTIONS = (
    AttributeError,
    OSError,
    RuntimeError,
    TypeError,
    ValueError,
)
_OPTIONAL_SPEC_EXCEPTIONS = (ValueError, TypeError)
_OPTIONAL_REQUIRE_EXCEPTIONS = (ImportError, *_OPTIONAL_IMPORT_ERROR_EXCEPTIONS)
_OPTIONAL_VERSION_EXCEPTIONS = (
    ImportError,
    ValueError,
    TypeError,
    AttributeError,
    LookupError,
)
_ON_RESOLVE_EXCEPTIONS = (
    AttributeError,
    KeyError,
    LookupError,
    RuntimeError,
    TypeError,
    ValueError,
)

# ============================================================================
# Protocols
# ============================================================================


class OptionalDependency(Protocol):
    """Protocol for lazy optional dependency probes."""

    @property
    def available(self) -> bool:
        """Return True when the optional dependency is available."""

    @property
    def version(self) -> Optional[str]:
        """Return resolved dependency version if available."""

    def require(self, feature: str = '') -> DynamicValue:
        """Return the resolved module or raise when missing."""

    def __enter__(self) -> DynamicValue:
        """Return the resolved module in context-manager form."""

    def __exit__(self, *_: object) -> None:
        """Exit the optional dependency context."""


# ============================================================================
# Public API
# ============================================================================


def optional_available(option: object, override: Optional[bool] = None) -> bool:
    """Return availability for an optional dependency."""
    if override is not None:
        return bool(override)
    dependency = cast(OptionalDependency, option)
    return bool(dependency.available)


def require_optional(
    option: object,
    *,
    feature: str,
    label: str,
    module: Optional[object] = None,
) -> DynamicValue:
    """Resolve an optional dependency with consistent error handling."""
    if module is not None:
        return as_dynamic(module)
    try:
        dependency = cast(OptionalDependency, option)
        return dependency.require(feature)
    except DependencyError:
        raise
    except _OPTIONAL_REQUIRE_EXCEPTIONS as exc:
        raise DependencyError(f'Failed to import {label}: {exc}') from exc


def require_callable(value: object, *, message: str) -> Callable[..., object]:
    """Return a callable value or raise AttributeError.

    AttributeError is intentional to align with optional interface probing.

    """
    if not callable(value):
        raise AttributeError(message)  # noqa: TRY004
    return cast(Callable[..., object], value)


def optional(  # noqa: C901
    name: str,
    spec: Optional[str] = None,
    *,
    import_path: Optional[str] = None,
    on_resolve: Optional[Callable[['OptionalResolveEvent'], None]] = None,
) -> OptionalDependency:
    """Create a lazy-loading proxy for an optional dependency."""
    state = _State(name=name, import_path=import_path or name, spec=_parse_spec(spec))

    def _result() -> object:
        error = state.error
        if error is None:
            error = DependencyError(
                f"Package '{state.name}' is unavailable",
                package=state.name,
            )
        return state.module if state.available else _Missing(error)

    def factory() -> object:
        resolved = state.resolved
        if resolved:
            return _result()

        should_import = False
        with state.lock:
            if state.resolved:
                return _result()
            if state.importing:
                pass
            else:
                state.importing = True
                should_import = True

        if not should_import:
            state.import_done.wait()
            return _result()

        mod = None
        err = None
        version = None
        status = None
        try:
            mod = importlib.import_module(state.import_path)
            version = _get_version(name)
        except ImportError as exc:
            err = _err(
                name,
                f"Package '{name}' not installed",
                cause=str(exc),
                import_path=state.import_path,
            )
            status = 'missing'
        except _OPTIONAL_IMPORT_ERROR_EXCEPTIONS as exc:
            err = _err(
                name,
                f"Package '{name}' broken: {exc}",
                cause=str(exc),
                import_path=state.import_path,
            )
            status = 'error'

        with state.lock:
            if err:
                state.error = err
            else:
                state.version = str(version) if version else None
                if state.spec and version and version not in state.spec:
                    msg = f"Package '{name}' {version} not in {state.spec}"
                    state.error = _err(
                        name,
                        msg,
                        installed=state.version,
                        required=str(state.spec),
                    )
                    status = 'version_mismatch'
                else:
                    state.available = True
                    state.module = mod
                    status = 'available'
            state.status = status
            state.resolved = True
            state.import_done.set()

        if on_resolve is not None:
            _emit_on_resolve(
                on_resolve,
                OptionalResolveEvent(
                    name=state.name,
                    spec=str(state.spec) if state.spec else None,
                    status=state.status,
                    version=state.version,
                    error=state.error,
                ),
            )
        return _result()

    return _make_proxy(factory, state)


@attrs.frozen
class OptionalResolveEvent:
    """Normalized resolution event for one optional dependency."""

    name: str
    spec: Optional[str]
    status: Optional[str]
    version: Optional[str]
    error: Optional[DependencyError]


# ============================================================================
# Private Helpers
# ============================================================================


@functools.lru_cache(maxsize=_CACHE_SIZE)
def _get_version(name: str) -> Optional[_Version]:
    """Return version."""
    try:
        return _Version(metadata.version(name))
    except _OPTIONAL_VERSION_EXCEPTIONS:
        return None


def _parse_spec(spec: Optional[str]) -> Optional[_SpecifierSet]:
    """Parse spec."""
    if not spec:
        return None
    try:
        return _SpecifierSet(spec)
    except _OPTIONAL_SPEC_EXCEPTIONS:
        return None


@attrs.define
class _State:
    name: str
    import_path: str
    spec: Optional[_SpecifierSet]
    resolved: bool = False
    importing: bool = False
    available: bool = False
    version: Optional[str] = None
    module: Optional[object] = None
    error: Optional[DependencyError] = None
    status: Optional[str] = None
    lock: threading.Lock = attrs.field(factory=threading.Lock, repr=False, eq=False)
    import_done: threading.Event = attrs.field(
        factory=threading.Event,
        repr=False,
        eq=False,
    )


@attrs.define(slots=True, repr=False)
class _Missing:
    _error: DependencyError

    def __bool__(self) -> bool:
        return False

    def __repr__(self) -> str:
        return f'<Missing: {self._error.message}>'

    def __getattr__(self, attr: str) -> object:
        raise self._error.with_context(attribute=attr)

    def __call__(self, *_args: object, **_kwargs: object) -> object:
        raise self._error


def _optional_require(state: _State, feature: str) -> DynamicValue:
    if state.available:
        return as_dynamic(state.module)
    error = state.error
    if error is None:
        message = f'Optional dependency {state.name} is unavailable'
        raise DependencyError(message, package=state.name)
    context = error.context.to_dict()
    if feature:
        context['feature'] = feature
    raise DependencyError(error.message, code=error.code, **context)


def _optional_repr(state: _State) -> str:
    if not state.resolved:
        status = 'lazy'
    else:
        status = state.status or ('available' if state.available else 'missing')
    spec = f' {state.spec}' if state.spec else ''
    ver = f' v{state.version}' if state.version else ''
    return f"<optional '{state.name}'{spec} [{status}]{ver}>"


def _make_proxy(factory: Callable[[], object], state: _State) -> OptionalDependency:
    """Build proxy."""

    class _P(Proxy):
        @property
        def available(self) -> bool:
            """Return True when the optional dependency is available."""
            _ = self.__wrapped__
            return state.available

        @property
        def version(self) -> Optional[str]:
            """Return resolved dependency version if available."""
            _ = self.__wrapped__
            return state.version

        def require(self, feature: str = '') -> DynamicValue:
            """Return the resolved module or raise when missing."""
            _ = self.__wrapped__
            if state.available:
                return as_dynamic(state.module)
            error = state.error
            if error is None:
                message = f'Optional dependency {state.name} is unavailable'
                raise DependencyError(message, package=state.name)
            context = error.context.to_dict()
            if feature:
                context['feature'] = feature
            raise DependencyError(error.message, code=error.code, **context)

        def __enter__(self) -> DynamicValue:
            return self.require()

        def __exit__(self, *_: object) -> None:
            return None

        def __repr__(self) -> str:
            return _optional_repr(state)

    return _P(factory)


def _err(name: str, msg: str, **ctx: object) -> DependencyError:
    """Return err."""
    err = DependencyError(msg).with_context(package=name, **ctx)
    return cast(DependencyError, err)


def _emit_on_resolve(
    callback: Callable[['OptionalResolveEvent'], None],
    event: OptionalResolveEvent,
) -> None:
    """Emit on resolve."""
    try:
        callback(event)
    except _ON_RESOLVE_EXCEPTIONS:
        return

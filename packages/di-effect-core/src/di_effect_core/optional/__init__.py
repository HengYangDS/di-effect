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
from typing import Any
from typing import Callable
from typing import Optional
from typing import cast

from typing_extensions import Final

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_compat.lazy_object_proxy import Proxy
from di_effect_compat.metadata import metadata
from di_effect_compat.packaging import SpecifierSet
from di_effect_compat.packaging import Version
from di_effect_core.exceptions.optional import DependencyError

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'optional',
    'optional_available',
    'require_callable',
    'require_optional',
]

# ============================================================================
# Types and Constants
# ============================================================================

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
# Public API
# ============================================================================


def optional_available(option: Any, override: Optional[bool] = None) -> bool:
    """Return availability for an optional dependency.

    Args:
        option (Any): Optional proxy object.
        override (Optional[bool]): Optional explicit availability override.

    Returns:
        bool: True when the dependency is available or overridden.
    """
    if override is not None:
        return bool(override)
    return bool(option.available)


def require_optional(
    option: Any,
    *,
    feature: str,
    label: str,
    module: Optional[Any] = None,
) -> Any:
    """Resolve an optional dependency with consistent error handling.

    Args:
        option (Any): Optional proxy object.
        feature (str): Feature label used for error context.
        label (str): Human-readable label for the dependency.
        module (Optional[Any]): Optional pre-resolved module to return.

    Returns:
        Any: Imported module when available.

    Raises:
        DependencyError: When the dependency is missing or broken.
    """
    if module is not None:
        return module
    try:
        return option.require(feature)
    except DependencyError:
        raise
    except _OPTIONAL_REQUIRE_EXCEPTIONS as exc:
        raise DependencyError(f'Failed to import {label}: {exc}') from exc


def require_callable(value: Any, *, message: str) -> Callable[..., Any]:
    """Return a callable value or raise AttributeError.

    AttributeError is intentional to align with optional interface probing.

    Args:
        value (Any): Input value.
        message (str): Input message.

    Returns:
        Callable[..., Any]: Computed result.

    Raises:
        AttributeError: If the value is not callable.
    """
    if not callable(value):
        raise AttributeError(message)  # noqa: TRY004
    return cast(Callable[..., Any], value)


def optional(  # noqa: C901 - option resolution is intentionally explicit
    name: str,
    spec: Optional[str] = None,
    *,
    import_path: Optional[str] = None,
    on_resolve: Optional[Callable[['_OptionalResolveEvent'], None]] = None,
) -> Any:
    """Create a lazy-loading proxy for an optional dependency.

    Args:
        name (str): Package name to resolve.
        spec (Optional[str]): Optional version specifier string.
        import_path (Optional[str]): Optional import path override.
        on_resolve (Optional[Callable[['_OptionalResolveEvent'], None]]): Optional callback invoked on first resolution attempt.

    Returns:
        Any: Proxy object that resolves the dependency on first access.
    """
    state = _State(name=name, import_path=import_path or name, spec=_parse_spec(spec))

    def _result() -> Any:
        error = state.error
        if error is None:
            error = DependencyError(
                f"Package '{state.name}' is unavailable",
                package=state.name,
            )
        return state.module if state.available else _Missing(error)

    def factory() -> Any:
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
                _OptionalResolveEvent(
                    name=state.name,
                    spec=str(state.spec) if state.spec else None,
                    status=state.status,
                    version=state.version,
                    error=state.error,
                ),
            )
        return _result()

    return _make_proxy(factory, state)


# ============================================================================
# Private Helpers
# ============================================================================


@functools.lru_cache(maxsize=_CACHE_SIZE)
def _get_version(name: str) -> Optional[Version]:
    """Return version.

    Args:
        name (str): Item name.

    Returns:
        Optional[Version]: Computed result.
    """
    try:
        return Version(metadata.version(name))
    except _OPTIONAL_VERSION_EXCEPTIONS:
        return None


def _parse_spec(spec: Optional[str]) -> Optional[SpecifierSet]:
    """Parse spec.

    Args:
        spec (Optional[str]): Input spec.

    Returns:
        Optional[SpecifierSet]: Computed result.
    """
    if not spec:
        return None
    try:
        return SpecifierSet(spec)
    except _OPTIONAL_SPEC_EXCEPTIONS:
        return None


@attrs.define
class _State:
    name: str
    import_path: str
    spec: Optional[SpecifierSet]
    resolved: bool = False
    importing: bool = False
    available: bool = False
    version: Optional[str] = None
    module: Optional[Any] = None
    error: Optional[DependencyError] = None
    status: Optional[str] = None
    lock: threading.Lock = attrs.field(factory=threading.Lock, repr=False, eq=False)
    import_done: threading.Event = attrs.field(
        factory=threading.Event,
        repr=False,
        eq=False,
    )


@attrs.frozen
class _OptionalResolveEvent:
    name: str
    spec: Optional[str]
    status: Optional[str]
    version: Optional[str]
    error: Optional[DependencyError]


@attrs.define(slots=True, repr=False)
class _Missing:
    _error: DependencyError

    def __bool__(self) -> bool:
        return False

    def __repr__(self) -> str:
        return f'<Missing: {self._error.message}>'

    def __getattr__(self, attr: str) -> Any:
        raise self._error.with_context(attribute=attr)

    def __call__(self, *_args: Any, **_kwargs: Any) -> Any:
        raise self._error


def _optional_require(state: _State, feature: str) -> Any:
    if state.available:
        return state.module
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


def _make_proxy(factory: Callable[[], Any], state: _State) -> Any:
    """Build proxy.

    Args:
        factory (Callable[[], Any]): Input factory.
        state (_State): Input state.

    Returns:
        Any: Computed result.
    """

    class _P(Proxy):
        @property
        def available(self) -> bool:
            """Return True when the optional dependency is available.

            Returns:
                bool: Computed result.
            """
            _ = self.__wrapped__
            return state.available

        @property
        def version(self) -> Optional[str]:
            """Return resolved dependency version if available.

            Returns:
                Optional[str]: Computed result.
            """
            _ = self.__wrapped__
            return state.version

        def require(self, feature: str = '') -> Any:
            """Return the resolved module or raise when missing.

            Args:
                feature (str): Optional feature name for error context.

            Returns:
                Any: Resolved optional module.

            Raises:
                DependencyError: When the dependency is unavailable.
            """
            _ = self.__wrapped__
            if state.available:
                return state.module
            error = state.error
            if error is None:
                message = f'Optional dependency {state.name} is unavailable'
                raise DependencyError(message, package=state.name)
            context = error.context.to_dict()
            if feature:
                context['feature'] = feature
            raise DependencyError(error.message, code=error.code, **context)

        def __enter__(self) -> Any:
            return self.require()

        def __exit__(self, *_: Any) -> None:
            return None

        def __repr__(self) -> str:
            return _optional_repr(state)

    return _P(factory)


def _err(name: str, msg: str, **ctx: Any) -> DependencyError:
    """Return err.

    Args:
        name (str): Item name.
        msg (str): Input msg.
        **ctx (Any): Input ctx.

    Returns:
        DependencyError: Computed result.
    """
    err = DependencyError(msg).with_context(package=name, **ctx)
    return cast(DependencyError, err)


def _emit_on_resolve(
    callback: Callable[['_OptionalResolveEvent'], None],
    event: _OptionalResolveEvent,
) -> None:
    """Emit on resolve.

    Args:
        callback (Callable[['_OptionalResolveEvent'], None]): Input callback.
        event (_OptionalResolveEvent): Input event.
    """
    try:
        callback(event)
    except _ON_RESOLVE_EXCEPTIONS:
        return

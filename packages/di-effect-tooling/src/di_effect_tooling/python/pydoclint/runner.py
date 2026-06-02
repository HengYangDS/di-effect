"""Pydoclint compatibility runner.

Responsibility: run pydoclint after applying repo-owned dependency compatibility adapters.
Usage: invoked as a repo-local subprocess by the pydoclint CLI wrapper.
Boundary: pydoclint process adaptation only; lint policy and target selection live in the CLI wrapper.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from collections.abc import Callable
from collections.abc import Sequence
from importlib import import_module
from importlib import machinery
from importlib import util
from types import ModuleType
from typing import Protocol
from typing import SupportsInt
from typing import cast

# ============================================================================
# Types and Constants
# ============================================================================


class _DocstringProbe(Protocol):
    """Minimal docstring shape needed to test parser yield compatibility."""

    meta: list[object]
    many_yields: Sequence[object]


ATTR_KEYWORDS = frozenset(('attr', 'attribute'))

# ============================================================================
# Public API
# ============================================================================


def install_docstring_parser_pydoclint_compat() -> None:
    """Provide the parser metadata API expected by pydoclint."""
    common = _load_docstring_parser_common()

    returns_type = common.DocstringReturns
    if not hasattr(common, 'ATTR_KEYWORDS'):
        setattr(common, 'ATTR_KEYWORDS', set(ATTR_KEYWORDS))  # noqa: B010
    if not hasattr(common, 'DocstringAttr'):
        setattr(common, 'DocstringAttr', _build_docstring_attr(common.DocstringParam))  # noqa: B010
    needs_yields_adapter = _needs_yields_adapter(common.Docstring, returns_type)
    if not hasattr(returns_type, 'yield_name'):
        setattr(returns_type, 'yield_name', property(lambda self: self.return_name))  # noqa: B010
    if not hasattr(common, 'DocstringYields'):
        setattr(common, 'DocstringYields', _build_docstring_yields(returns_type))  # noqa: B010
    if not hasattr(common.Docstring, 'attrs'):
        setattr(common.Docstring, 'attrs', property(_docstring_attrs))  # noqa: B010
    if not hasattr(common.Docstring, 'size'):
        setattr(common.Docstring, 'size', property(_docstring_size))  # noqa: B010
    if needs_yields_adapter:
        setattr(common.Docstring, 'many_yields', property(_many_yields))  # noqa: B010
    if needs_yields_adapter or not hasattr(common.Docstring, 'yields'):
        setattr(common.Docstring, 'yields', property(_first_yield))  # noqa: B010


def main(argv: Sequence[str] | None = None) -> int:
    """Run pydoclint with the repository compatibility adapter installed."""
    install_docstring_parser_pydoclint_compat()
    pydoclint_main = import_module('pydoclint.main').main

    try:
        result = pydoclint_main(
            args=list(sys.argv[1:] if argv is None else argv), standalone_mode=False
        )
    except SystemExit as exc:
        return _normalize_exit_code(exc.code)
    return _normalize_exit_code(result)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_docstring_attr(param_type: type[object]) -> type[object]:
    return type(
        'DocstringAttr',
        (param_type,),
        {'__doc__': 'Compatibility DocstringAttr metadata type.'},
    )


def _build_docstring_yields(returns_type: type[object]) -> type[object]:
    def _init_docstring_yields(
        self: object,
        args: list[str],
        description: str | None,
        type_name: str | None,
        is_generator: bool,
        yield_name: str | None = None,
    ) -> None:
        cast(Callable[..., None], returns_type.__init__)(
            self,
            args=args,
            description=description,
            type_name=type_name,
            is_generator=is_generator,
            return_name=yield_name,
        )

    return type(
        'DocstringYields',
        (returns_type,),
        {
            '__doc__': 'Compatibility DocstringYields metadata type.',
            '__init__': _init_docstring_yields,
        },
    )


def _load_docstring_parser_common() -> ModuleType:
    try:
        return import_module('docstring_parser.common')
    except ImportError as exc:
        if not _is_docstring_parser_bootstrap_error(exc):
            raise
    common = _load_common_without_package_init()
    _reset_failed_docstring_parser_import(common)
    return common


def _is_docstring_parser_bootstrap_error(exc: ImportError) -> bool:
    message = str(exc)
    return (
        exc.name == 'docstring_parser.common'
        or "from 'docstring_parser.common'" in message
        or 'docstring_parser.common' in message
    )


def _load_common_without_package_init() -> ModuleType:
    package_spec = machinery.PathFinder.find_spec('docstring_parser', sys.path)
    search_locations = tuple(package_spec.submodule_search_locations or ()) if package_spec else ()
    common_spec = machinery.PathFinder.find_spec('docstring_parser.common', search_locations)
    if common_spec is None or common_spec.loader is None:
        raise ModuleNotFoundError("No module named 'docstring_parser.common'")
    module = util.module_from_spec(common_spec)
    sys.modules['docstring_parser.common'] = module
    common_spec.loader.exec_module(module)
    return module


def _reset_failed_docstring_parser_import(common: ModuleType) -> None:
    for name in tuple(sys.modules):
        if name == 'docstring_parser' or (
            name.startswith('docstring_parser.') and name != 'docstring_parser.common'
        ):
            sys.modules.pop(name, None)
    sys.modules['docstring_parser.common'] = common


def _needs_yields_adapter(docstring_type: type[object], returns_type: type[object]) -> bool:
    if not hasattr(docstring_type, 'many_yields'):
        return True
    try:
        parsed = cast(_DocstringProbe, cast(Callable[[], object], docstring_type)())
        item = cast(Callable[..., object], returns_type)(
            args=['yields'],
            description='generated values',
            type_name='int',
            is_generator=True,
            return_name='value',
        )
        parsed.meta.append(item)
        return list(parsed.many_yields) != [item]
    except Exception:  # noqa: BLE001
        return True


def _many_yields(docstring: object) -> list[object]:
    meta = getattr(docstring, 'meta', ())
    return [item for item in meta if bool(getattr(item, 'is_generator', False))]


def _first_yield(docstring: object) -> object | None:
    for item in _many_yields(docstring):
        return item
    return None


def _docstring_attrs(docstring: object) -> list[object]:
    meta = getattr(docstring, 'meta', ())
    return [item for item in meta if _is_attr_meta(item)]


def _is_attr_meta(item: object) -> bool:
    args = getattr(item, 'args', ())
    first_arg = args[0] if args else None
    return first_arg in ATTR_KEYWORDS


def _docstring_size(docstring: object) -> int:
    meta = getattr(docstring, 'meta', ())
    return (
        int(getattr(docstring, 'short_description', None) is not None)
        + int(getattr(docstring, 'long_description', None) is not None)
        + len(meta) * 10
    )


def _normalize_exit_code(value: object) -> int:
    if value is None:
        return 0
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        return int(value.strip() or 0)
    return int(cast(SupportsInt, value))


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

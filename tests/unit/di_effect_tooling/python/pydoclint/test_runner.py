"""Tests for the pydoclint compatibility runner."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import sys
from typing import Any
from typing import cast

import pytest

from di_effect_tooling.python.pydoclint.runner import install_docstring_parser_pydoclint_compat

# ============================================================================
# Tests
# ============================================================================


def test_docstring_parser_pydoclint_compat_supports_pydoclint_import() -> None:
    install_docstring_parser_pydoclint_compat()

    doc_module = importlib.import_module('pydoclint.utils.doc')

    assert hasattr(doc_module, 'Doc')


def test_docstring_parser_pydoclint_compat_projects_attr_type() -> None:
    install_docstring_parser_pydoclint_compat()
    from docstring_parser.common import ATTR_KEYWORDS
    from docstring_parser.common import DocstringAttr

    attr = DocstringAttr(
        args=['attribute', 'name'],
        description='Attribute description.',
        arg_name='name',
        type_name='str',
        is_optional=False,
        default=None,
    )

    assert {'attr', 'attribute'} == ATTR_KEYWORDS
    assert attr.arg_name == 'name'
    assert attr.type_name == 'str'


def test_pydoclint_cli_import_has_no_docstring_parser_side_effect(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import docstring_parser.common as common

    monkeypatch.delattr(common, 'DocstringAttr', raising=False)
    monkeypatch.delattr(common, 'DocstringYields', raising=False)
    sys.modules.pop('di_effect_tooling.python.cli.pydoclint', None)

    importlib.import_module('di_effect_tooling.python.cli.pydoclint')

    assert not hasattr(common, 'DocstringAttr')
    assert not hasattr(common, 'DocstringYields')


def test_docstring_parser_pydoclint_compat_projects_generator_returns() -> None:
    install_docstring_parser_pydoclint_compat()
    from docstring_parser.common import Docstring
    from docstring_parser.common import DocstringAttr
    from docstring_parser.common import DocstringReturns
    from docstring_parser.common import DocstringYields

    parsed = Docstring()
    parsed.meta.append(
        DocstringReturns(
            args=['yields'],
            description='generated values',
            type_name='int',
            is_generator=True,
            return_name='value',
        )
    )
    parsed.meta.append(
        DocstringYields(
            args=['yields'],
            description='generated values',
            type_name='int',
            is_generator=True,
            yield_name='generated',
        )
    )
    parsed.meta.append(
        DocstringAttr(
            args=['attribute', 'name'],
            description='Attribute description.',
            arg_name='name',
            type_name='str',
            is_optional=False,
            default=None,
        )
    )

    patched = cast(Any, parsed)
    many_yields = patched.many_yields
    first_yield = patched.yields

    assert [item.arg_name for item in patched.attrs] == ['name']
    assert patched.size == 30
    assert first_yield is many_yields[0]
    assert first_yield.yield_name == 'value'
    assert many_yields[1].yield_name == 'generated'


def test_docstring_parser_pydoclint_compat_includes_existing_yields_type(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import docstring_parser.common as common

    class ExistingDocstringYields:
        def __init__(
            self,
            args: list[str],
            description: str | None,
            type_name: str | None,
            is_generator: bool,
            yield_name: str | None = None,
        ) -> None:
            self.args = args
            self.description = description
            self.type_name = type_name
            self.is_generator = is_generator
            self.yield_name = yield_name

    monkeypatch.setattr(common, 'DocstringYields', ExistingDocstringYields, raising=False)
    monkeypatch.setattr(common.Docstring, 'many_yields', property(lambda _self: []), raising=False)

    install_docstring_parser_pydoclint_compat()

    parsed = common.Docstring()
    parsed.meta.append(
        common.DocstringReturns(
            args=['yields'],
            description='generated values',
            type_name='int',
            is_generator=True,
            return_name='value',
        )
    )
    parsed.meta.append(
        common.DocstringYields(
            args=['yields'],
            description='generated values',
            type_name='int',
            is_generator=True,
            yield_name='generated',
        )
    )

    patched = cast(Any, parsed)

    assert [item.yield_name for item in patched.many_yields] == ['value', 'generated']


def test_docstring_parser_pydoclint_compat_replaces_incompatible_yields_property(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import docstring_parser.common as common

    monkeypatch.setattr(common.Docstring, 'many_yields', property(lambda _self: []), raising=False)

    install_docstring_parser_pydoclint_compat()

    parsed = common.Docstring()
    item = common.DocstringReturns(
        args=['yields'],
        description='generated values',
        type_name='int',
        is_generator=True,
        return_name='value',
    )
    parsed.meta.append(item)

    patched = cast(Any, parsed)

    assert patched.many_yields == [item]
    assert patched.yields is item

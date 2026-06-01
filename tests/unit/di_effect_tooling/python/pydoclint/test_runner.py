"""Tests for the pydoclint compatibility runner."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from typing import Any
from typing import cast

import pytest

from di_effect_tooling.python.pydoclint.runner import install_docstring_parser_yields_compat

# ============================================================================
# Tests
# ============================================================================


def test_docstring_parser_yields_compat_supports_pydoclint_import() -> None:
    install_docstring_parser_yields_compat()

    doc_module = importlib.import_module('pydoclint.utils.doc')

    assert hasattr(doc_module, 'Doc')


def test_docstring_parser_yields_compat_projects_generator_returns() -> None:
    install_docstring_parser_yields_compat()
    from docstring_parser.common import Docstring
    from docstring_parser.common import DocstringReturns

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

    patched = cast(Any, parsed)
    many_yields = patched.many_yields
    first_yield = patched.yields

    assert patched.attrs == []
    assert patched.size == 10
    assert first_yield is many_yields[0]
    assert first_yield.yield_name == 'value'


def test_docstring_parser_yields_compat_replaces_incompatible_yields_property(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import docstring_parser.common as common

    monkeypatch.setattr(common.Docstring, 'many_yields', property(lambda _self: []), raising=False)

    install_docstring_parser_yields_compat()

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

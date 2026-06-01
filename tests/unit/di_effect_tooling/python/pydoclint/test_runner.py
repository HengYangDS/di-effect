"""Tests for the pydoclint compatibility runner."""

# ============================================================================
# Imports
# ============================================================================

import importlib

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

    assert parsed.attrs == []
    assert parsed.size == 10
    assert parsed.yields is parsed.many_yields[0]
    assert parsed.yields.yield_name == 'value'

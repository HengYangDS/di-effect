"""Tests for di_effect_tooling.repo.python_ast.resolution."""

# ============================================================================
# Imports
# ============================================================================

import ast

from di_effect_tooling.repo.python_ast.resolution.calls import attribute_chain
from di_effect_tooling.repo.python_ast.resolution.calls import bind_call_argument_resolver
from di_effect_tooling.repo.python_ast.resolution.calls import bind_direct_call_matcher
from di_effect_tooling.repo.python_ast.resolution.calls import call_argument
from di_effect_tooling.repo.python_ast.resolution.calls import call_keyword_names
from di_effect_tooling.repo.python_ast.resolution.calls import is_direct_call
from di_effect_tooling.repo.python_ast.resolution.calls import (
    resolve_direct_or_attribute_call_issue_label,
)
from di_effect_tooling.repo.python_ast.resolution.imports import (
    bind_imported_symbol_alias_map_resolver,
)
from di_effect_tooling.repo.python_ast.resolution.imports import bind_imported_symbol_alias_resolver
from di_effect_tooling.repo.python_ast.resolution.imports import (
    bind_projected_module_alias_resolver,
)
from di_effect_tooling.repo.python_ast.resolution.imports import collect_imported_symbol_alias_map
from di_effect_tooling.repo.python_ast.resolution.imports import collect_imported_symbol_aliases
from di_effect_tooling.repo.python_ast.resolution.imports import collect_projected_module_aliases
from di_effect_tooling.repo.python_ast.resolution.imports import collect_relative_import_modules
from di_effect_tooling.repo.python_ast.resolution.sources import bind_recursive_source_matcher

# ============================================================================
# Private Helpers
# ============================================================================


def _legacy_ast_node(class_name: str, **attrs: object) -> ast.AST:
    node_type = type(class_name, (ast.AST,), {'_fields': tuple(attrs)})
    node = node_type()
    for key, value in attrs.items():
        setattr(node, key, value)
    return node


# ============================================================================
# Tests
# ============================================================================


def test_collect_projected_module_aliases_supports_direct_and_from_imports() -> None:
    tree = ast.parse(
        '\n'.join(
            [
                'import pkg.module as module_alias',
                'import pkg as pkg_alias',
                'from pkg import module as imported_module',
            ]
        )
        + '\n'
    )

    aliases = collect_projected_module_aliases(
        tree,
        canonical_aliases=('pkg.module',),
        import_projections={
            'pkg.module': '',
            'pkg': '.module',
        },
        from_import_projections={
            ('pkg', 'module'): '',
        },
    )

    assert aliases == {'pkg.module', 'module_alias', 'pkg_alias.module', 'imported_module'}


def test_collect_imported_symbol_alias_map_tracks_local_name_to_symbol() -> None:
    tree = ast.parse(
        '\n'.join(
            [
                'from pkg.module import loads as parse',
                'from pkg.module import dumps',
            ]
        )
        + '\n'
    )

    assert collect_imported_symbol_alias_map(
        tree,
        module='pkg.module',
        allowed_symbols={'loads', 'dumps'},
    ) == {'parse': 'loads', 'dumps': 'dumps'}
    assert collect_imported_symbol_aliases(
        tree,
        module='pkg.module',
        symbol='loads',
    ) == {'parse'}


def test_collect_relative_import_modules_returns_unique_modules_in_source_order() -> None:
    tree = ast.parse(
        '\n'.join(
            [
                'from .execution import run',
                'from .steps import build_steps',
                'from .execution import main',
                'from ..runtime import support',
                'from absolute.module import value',
            ]
        )
        + '\n'
    )

    assert collect_relative_import_modules(tree) == ('execution', 'steps')
    assert collect_relative_import_modules(tree, level=2) == ('runtime',)


def test_bind_projected_module_alias_resolver_prebinds_projection_tables() -> None:
    tree = ast.parse(
        '\n'.join(
            [
                'import pkg.module as module_alias',
                'import pkg as pkg_alias',
                'from pkg import module as imported_module',
            ]
        )
        + '\n'
    )

    resolver = bind_projected_module_alias_resolver(
        canonical_aliases=('pkg.module',),
        import_projections={
            'pkg.module': '',
            'pkg': '.module',
        },
        from_import_projections={
            ('pkg', 'module'): '',
        },
    )

    assert resolver(tree) == {'pkg.module', 'module_alias', 'pkg_alias.module', 'imported_module'}


def test_bind_imported_symbol_alias_resolver_prebinds_module_and_symbol() -> None:
    tree = ast.parse('from pkg.module import loads as parse\n')

    resolver = bind_imported_symbol_alias_resolver(
        module='pkg.module',
        symbol='loads',
    )

    assert resolver(tree) == {'parse'}


def test_bind_imported_symbol_alias_map_resolver_leaves_symbol_set_dynamic() -> None:
    tree = ast.parse(
        '\n'.join(
            [
                'from pkg.module import loads as parse',
                'from pkg.module import dumps',
            ]
        )
        + '\n'
    )

    resolver = bind_imported_symbol_alias_map_resolver(module='pkg.module')

    assert resolver(tree, allowed_symbols={'loads'}) == {'parse': 'loads'}
    assert resolver(tree, allowed_symbols={'loads', 'dumps'}) == {
        'parse': 'loads',
        'dumps': 'dumps',
    }


def test_attribute_chain_resolves_nested_attributes() -> None:
    tree = ast.parse('pkg_alias.module.loads(payload)\n')
    call = tree.body[0].value

    assert isinstance(call, ast.Call)
    assert attribute_chain(call.func.value) == 'pkg_alias.module'


def test_is_direct_call_matches_name_and_attribute_aliases() -> None:
    name_call = ast.parse('parse(payload)\n').body[0].value
    attr_call = ast.parse('pkg_alias.module.loads(payload)\n').body[0].value

    assert is_direct_call(
        name_call,
        function_aliases={'parse'},
        module_aliases=set(),
        attribute_name='loads',
    )
    assert is_direct_call(
        attr_call,
        function_aliases=set(),
        module_aliases={'pkg_alias.module'},
        attribute_name='loads',
    )
    assert not is_direct_call(
        attr_call,
        function_aliases=set(),
        module_aliases={'pkg_alias'},
        attribute_name='loads',
    )


def test_bind_direct_call_matcher_prebinds_attribute_name() -> None:
    matcher = bind_direct_call_matcher(attribute_name='loads')
    attr_call = ast.parse('pkg_alias.module.loads(payload)\n').body[0].value

    assert matcher(
        attr_call,
        function_aliases=set(),
        module_aliases={'pkg_alias.module'},
    )
    assert not matcher(
        attr_call,
        function_aliases=set(),
        module_aliases={'pkg_alias'},
    )


def test_bind_recursive_source_matcher_supports_taint_recursion_and_attribute_chains() -> None:
    matcher = bind_recursive_source_matcher(
        name_calls={'read_text'},
        direct_attribute_calls={'read_text', 'decode'},
        recursive_attribute_calls={'splitlines'},
        attribute_chains={'buffer.text'},
    )

    assert matcher(ast.parse('payload\n').body[0].value, tainted_names={'payload'})
    assert matcher(ast.parse('payload[0]\n').body[0].value, tainted_names={'payload'})
    assert matcher(ast.parse('read_text(path)\n').body[0].value, tainted_names=set())
    assert matcher(ast.parse('path.read_text()\n').body[0].value, tainted_names=set())
    assert matcher(ast.parse('raw.splitlines()\n').body[0].value, tainted_names={'raw'})
    assert matcher(ast.parse('buffer.text\n').body[0].value, tainted_names=set())
    assert not matcher(ast.parse('other.parse()\n').body[0].value, tainted_names=set())


def test_bind_recursive_source_matcher_supports_recursive_binop_add_and_call_matcher() -> None:
    matcher = bind_recursive_source_matcher(
        recursive_binop_add=True,
        call_matcher=lambda node: (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and str(node.func.value.id or '').strip() == 'json'
            and str(node.func.attr or '').strip() == 'dumps'
        ),
    )

    assert matcher(ast.parse('payload + "\\n"\n').body[0].value, tainted_names={'payload'})
    assert matcher(ast.parse('json.dumps(payload) + "\\n"\n').body[0].value, tainted_names=set())
    assert not matcher(
        ast.parse('json.loads(payload) + "\\n"\n').body[0].value, tainted_names=set()
    )


def test_bind_recursive_source_matcher_supports_descendant_string_literal_suffixes() -> None:
    matcher = bind_recursive_source_matcher(
        descendant_string_literal_suffixes={'.toml'},
    )

    assert matcher(ast.parse("Path('config.toml')\n").body[0].value, tainted_names=set())
    assert matcher(ast.parse("tmp_path / 'pyproject.toml'\n").body[0].value, tainted_names=set())
    assert not matcher(ast.parse("Path('config.json')\n").body[0].value, tainted_names=set())


def test_bind_recursive_source_matcher_supports_legacy_string_literal_nodes() -> None:
    matcher = bind_recursive_source_matcher(
        descendant_string_literal_suffixes={'.toml'},
    )
    node = ast.Call(
        func=ast.Name(id='Path', ctx=ast.Load()),
        args=[_legacy_ast_node('Str', s='config.toml')],
        keywords=[],
    )

    assert matcher(node, tainted_names=set())


def test_resolve_direct_or_attribute_call_issue_label_distinguishes_alias_and_path_calls() -> None:
    alias_call = ast.parse('read_text(path)\n').body[0].value
    module_call = ast.parse('text_io.read_text(path)\n').body[0].value
    path_call = ast.parse('path.read_text()\n').body[0].value

    assert (
        resolve_direct_or_attribute_call_issue_label(
            alias_call,
            function_aliases={'read_text'},
            module_aliases={'text_io'},
            attribute_name='read_text',
            alias_issue_label='alias issue',
            fallback_attribute_issue_label='path issue',
        )
        == 'alias issue'
    )
    assert (
        resolve_direct_or_attribute_call_issue_label(
            module_call,
            function_aliases={'read_text'},
            module_aliases={'text_io'},
            attribute_name='read_text',
            alias_issue_label='alias issue',
            fallback_attribute_issue_label='path issue',
        )
        == 'alias issue'
    )
    assert (
        resolve_direct_or_attribute_call_issue_label(
            path_call,
            function_aliases={'read_text'},
            module_aliases={'text_io'},
            attribute_name='read_text',
            alias_issue_label='alias issue',
            fallback_attribute_issue_label='path issue',
        )
        == 'path issue'
    )


def test_call_argument_reads_positional_and_keyword_values() -> None:
    positional_call = ast.parse('write_text(path, payload)\n').body[0].value
    keyword_call = ast.parse('write_text(path=target, content=payload)\n').body[0].value

    assert isinstance(positional_call, ast.Call)
    assert isinstance(keyword_call, ast.Call)
    assert call_argument(positional_call, position=1, keyword='content') is positional_call.args[1]
    assert (
        call_argument(keyword_call, position=1, keyword='content') is keyword_call.keywords[1].value
    )
    assert call_argument(keyword_call, position=0, keyword='path') is keyword_call.keywords[0].value


def test_bind_call_argument_resolver_prebinds_position_and_keyword() -> None:
    resolver = bind_call_argument_resolver(position=1, keyword='content')
    keyword_call = ast.parse('write_text(path=target, content=payload)\n').body[0].value

    assert isinstance(keyword_call, ast.Call)
    assert resolver(keyword_call) is keyword_call.keywords[1].value


def test_call_keyword_names_returns_explicit_keywords() -> None:
    call = ast.parse("open(path, encoding='utf-8', errors='strict')\n").body[0].value

    assert isinstance(call, ast.Call)
    assert call_keyword_names(call) == {'encoding', 'errors'}

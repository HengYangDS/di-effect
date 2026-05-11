"""Tests for di_effect_tooling.repo.python_ast.patterns."""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import Optional

from di_effect_tooling.repo.python_ast.patterns import AttributeCallIssueRule
from di_effect_tooling.repo.python_ast.patterns import ImportAttributeIssueSpec
from di_effect_tooling.repo.python_ast.patterns import ImportFromIssueRule
from di_effect_tooling.repo.python_ast.patterns import PrivateCallWrapperIssueRule
from di_effect_tooling.repo.python_ast.patterns import bind_direct_or_attribute_helper_name_resolver
from di_effect_tooling.repo.python_ast.patterns import build_import_attribute_issue_rules
from di_effect_tooling.repo.python_ast.patterns import collect_pattern_issues

# ============================================================================
# Tests
# ============================================================================


def test_collect_pattern_issues_respects_declared_rule_order() -> None:
    tree = ast.parse(
        '\n'.join(
            [
                'from pkg.loader import *',
                'import pkg.loader as loader_alias',
                '',
                'loader_alias.load_toml_file(path)',
            ]
        )
        + '\n'
    )

    issues = collect_pattern_issues(
        tree,
        'sample.py',
        rules=(
            AttributeCallIssueRule(
                attribute_name='load_toml_file',
                module_aliases={'loader_alias'},
                issue_label='call issue',
            ),
            ImportFromIssueRule(
                module='pkg.loader',
                symbol='*',
                issue_label='import issue',
            ),
        ),
    )

    assert issues == [
        'sample.py:4: call issue',
        'sample.py:1: import issue',
    ]


def test_build_import_attribute_issue_rules_expands_ordered_rule_pairs() -> None:
    assert build_import_attribute_issue_rules(
        module='pkg.loader',
        module_aliases={'loader_alias'},
        specs=(
            ImportAttributeIssueSpec(
                symbol='load_toml_file',
                import_issue_label='import issue',
                attribute_issue_label='call issue',
            ),
        ),
    ) == [
        ImportFromIssueRule(
            module='pkg.loader',
            symbol='load_toml_file',
            issue_label='import issue',
        ),
        AttributeCallIssueRule(
            attribute_name='load_toml_file',
            module_aliases={'loader_alias'},
            issue_label='call issue',
        ),
    ]


def test_bind_direct_or_attribute_helper_name_resolver_matches_bound_helpers() -> None:
    direct_call = ast.parse('write_json(path, payload)\n').body[0].value
    attribute_call = ast.parse('loader_alias.write_json_mapping(path, payload)\n').body[0].value
    foreign_call = ast.parse('loader_alias.other(path, payload)\n').body[0].value

    resolver = bind_direct_or_attribute_helper_name_resolver(
        function_aliases={'write_json': 'write_json_mapping'},
        module_aliases={'loader_alias'},
        allowed_attribute_names={'write_json_mapping'},
    )

    assert resolver(direct_call) == 'write_json_mapping'
    assert resolver(attribute_call) == 'write_json_mapping'
    assert resolver(foreign_call) is None


def test_collect_pattern_issues_flags_trivial_private_wrapper_after_docstring() -> None:
    tree = ast.parse(
        '\n'.join(
            [
                'def _write_json(path, payload):',
                '    """Write one payload."""',
                '    return write_json_mapping(path, payload)',
            ]
        )
        + '\n'
    )

    def _resolve_helper(node: ast.AST) -> Optional[str]:
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
            return None
        if node.func.id != 'write_json_mapping':
            return None
        return node.func.id

    def _issue_label(helper_name: str) -> str:
        return f'wrapper issue via {helper_name}'

    issues = collect_pattern_issues(
        tree,
        'sample.py',
        rules=(
            PrivateCallWrapperIssueRule(
                helper_name_resolver=_resolve_helper,
                issue_label_builder=_issue_label,
            ),
        ),
    )

    assert issues == ['sample.py:1: wrapper issue via write_json_mapping']


def test_collect_pattern_issues_ignores_non_trivial_private_wrapper() -> None:
    tree = ast.parse(
        '\n'.join(
            [
                'def _write_json(path, payload):',
                '    target = path.with_suffix(".json")',
                '    return write_json_mapping(target, payload)',
            ]
        )
        + '\n'
    )

    def _resolve_helper(node: ast.AST) -> Optional[str]:
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
            return None
        return node.func.id

    issues = collect_pattern_issues(
        tree,
        'sample.py',
        rules=(
            PrivateCallWrapperIssueRule(
                helper_name_resolver=_resolve_helper,
                issue_label_builder=lambda helper_name: helper_name,
            ),
        ),
    )

    assert issues == []

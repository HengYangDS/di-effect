"""Tests for di_effect_tooling.repo.python_ast.collectors."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import List
from typing import Set
from typing import Tuple

from di_effect_tooling.repo.python_ast.collectors import bind_governed_issue_collector
from di_effect_tooling.repo.python_ast.collectors import collect_boundary_parse_issues
from di_effect_tooling.repo.python_ast.collectors import collect_governed_python_issues
from di_effect_tooling.repo.python_ast.collectors import collect_pattern_rule_issues
from di_effect_tooling.repo.python_ast.collectors import collect_visitor_issues
from di_effect_tooling.repo.python_ast.patterns import ImportFromIssueRule
from tests._githooks import PRE_PUSH_ENTRYPOINT_TEXT

# ============================================================================
# Test Data
# ============================================================================

COMMAND_ROOT = Path('packages/di-effect-tooling/src/di_effect_tooling/repo/commands')
ALLOWED_COMMAND = COMMAND_ROOT / 'allowed.py'
DEMO_COMMAND = COMMAND_ROOT / 'demo.py'

# ============================================================================
# Private Helpers
# ============================================================================


def _write_python_file(root: Path, rel_path: str, content: str) -> None:
    """Write one Python module under the temporary repo root."""
    path = root / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_governed_python_issues_filters_allowlisted_and_extensionless_paths(
    tmp_path: Path,
) -> None:
    _write_python_file(tmp_path, DEMO_COMMAND.as_posix(), 'pass\n')
    _write_python_file(tmp_path, ALLOWED_COMMAND.as_posix(), 'pass\n')
    _write_python_file(tmp_path, PRE_PUSH_ENTRYPOINT_TEXT, '#!/usr/bin/env python\npass\n')

    issues = collect_governed_python_issues(
        tmp_path,
        rel_roots=(COMMAND_ROOT, Path('.githooks')),
        include_extensionless_roots=(Path('.githooks'),),
        allowed_paths=(ALLOWED_COMMAND,),
        collector=lambda module: [module.rel_path_text],
    )

    assert issues == [
        PRE_PUSH_ENTRYPOINT_TEXT,
        DEMO_COMMAND.as_posix(),
    ]


def test_bind_governed_issue_collector_prebinds_scan_arguments(tmp_path: Path) -> None:
    captured: List[Tuple[Path, Tuple[Path, ...], Tuple[Path, ...], Tuple[Path, ...], str]] = []

    def _collector(
        root: Path,
        *,
        rel_roots: Tuple[Path, ...],
        include_extensionless_roots: Tuple[Path, ...],
        allowed_paths: Tuple[Path, ...],
        marker: str,
    ) -> List[str]:
        captured.append(
            (
                root,
                rel_roots,
                include_extensionless_roots,
                allowed_paths,
                marker,
            )
        )
        return [marker]

    bound = bind_governed_issue_collector(
        _collector,
        rel_roots=(COMMAND_ROOT,),
        include_extensionless_roots=(Path('.githooks'),),
        allowed_paths=(ALLOWED_COMMAND,),
        marker='bound',
    )

    assert bound(tmp_path) == ['bound']
    assert captured == [
        (
            tmp_path,
            (COMMAND_ROOT,),
            (Path('.githooks'),),
            (ALLOWED_COMMAND,),
            'bound',
        )
    ]


def test_collect_visitor_issues_builds_one_visitor_per_governed_module(tmp_path: Path) -> None:
    _write_python_file(tmp_path, DEMO_COMMAND.as_posix(), 'value = 1\n')
    _write_python_file(tmp_path, ALLOWED_COMMAND.as_posix(), 'value = 2\n')
    _write_python_file(tmp_path, PRE_PUSH_ENTRYPOINT_TEXT, '#!/usr/bin/env python\nvalue = 3\n')

    built: List[str] = []

    class _EchoVisitor:
        def __init__(self, rel_path: str) -> None:
            self.issues: List[str] = []
            self._rel_path = rel_path

        def visit(self, _node: ast.AST) -> None:
            self.issues.append(self._rel_path)

    def _visitor_builder(module: object) -> _EchoVisitor:
        built.append(module.rel_path_text)
        return _EchoVisitor(module.rel_path_text)

    issues = collect_visitor_issues(
        tmp_path,
        rel_roots=(COMMAND_ROOT, Path('.githooks')),
        include_extensionless_roots=(Path('.githooks'),),
        allowed_paths=(ALLOWED_COMMAND,),
        visitor_builder=_visitor_builder,
    )

    assert built == [PRE_PUSH_ENTRYPOINT_TEXT, DEMO_COMMAND.as_posix()]
    assert issues == [PRE_PUSH_ENTRYPOINT_TEXT, DEMO_COMMAND.as_posix()]


def test_collect_pattern_rule_issues_builds_one_rule_set_per_governed_module(
    tmp_path: Path,
) -> None:
    _write_python_file(tmp_path, DEMO_COMMAND.as_posix(), 'from pkg.loader import load_toml_file\n')
    _write_python_file(
        tmp_path, ALLOWED_COMMAND.as_posix(), 'from pkg.loader import load_toml_file\n'
    )
    _write_python_file(
        tmp_path,
        PRE_PUSH_ENTRYPOINT_TEXT,
        '#!/usr/bin/env python\nfrom pkg.loader import load_toml_file\n',
    )

    built: List[str] = []

    def _rule_builder(module: object) -> Tuple[ImportFromIssueRule, ...]:
        built.append(module.rel_path_text)
        return (
            ImportFromIssueRule(
                module='pkg.loader',
                symbol='load_toml_file',
                issue_label='import issue',
            ),
        )

    issues = collect_pattern_rule_issues(
        tmp_path,
        rel_roots=(COMMAND_ROOT, Path('.githooks')),
        include_extensionless_roots=(Path('.githooks'),),
        allowed_paths=(ALLOWED_COMMAND,),
        rule_builder=_rule_builder,
    )

    assert built == [PRE_PUSH_ENTRYPOINT_TEXT, DEMO_COMMAND.as_posix()]
    assert issues == [
        f'{PRE_PUSH_ENTRYPOINT_TEXT}:2: import issue',
        f'{DEMO_COMMAND.as_posix()}:1: import issue',
    ]


def test_collect_boundary_parse_issues_tracks_tainted_boundary_reads(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        DEMO_COMMAND.as_posix(),
        '\n'.join(
            [
                'import json',
                '',
                'def load(path):',
                "    raw = path.read_text(encoding='utf-8')",
                '    return json.loads(raw)',
            ]
        )
        + '\n',
    )

    def _module_aliases(_tree: ast.AST) -> Set[str]:
        return {'json'}

    def _function_aliases(_tree: ast.AST) -> Set[str]:
        return set()

    def _call_matcher(
        node: ast.AST,
        *,
        module_aliases: Set[str],
        function_aliases: Set[str],
    ) -> bool:
        if not isinstance(node, ast.Call):
            return False
        if isinstance(node.func, ast.Name):
            return node.func.id in function_aliases
        return (
            isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id in module_aliases
            and node.func.attr == 'loads'
        )

    def _source_matcher(node: ast.AST, *, tainted_names: Set[str]) -> bool:
        if isinstance(node, ast.Name):
            return node.id in tainted_names
        return (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == 'path'
            and node.func.attr == 'read_text'
        )

    issues = collect_boundary_parse_issues(
        tmp_path,
        rel_roots=(COMMAND_ROOT,),
        module_aliases_resolver=_module_aliases,
        function_aliases_resolver=_function_aliases,
        issue_label='boundary parse',
        call_matcher=_call_matcher,
        source_matcher=_source_matcher,
    )

    assert issues == [f'{DEMO_COMMAND.as_posix()}:5: boundary parse']

"""Tests for di_effect_tooling.repo.python_ast.collectors."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from pathlib import Path

from di_effect_tooling.repo.python_ast.collectors import collect_governed_python_issues
from di_effect_tooling.repo.python_ast.files import ParsedPythonModule
from di_effect_tooling.repo.python_ast.files import ParsedPythonModuleCache

# ============================================================================
# Tests
# ============================================================================


def test_collect_governed_python_issues_applies_source_token_filters(
    tmp_path: Path,
) -> None:
    matching = tmp_path / 'pkg' / 'matching.py'
    ignored = tmp_path / 'pkg' / 'ignored.py'
    matching.parent.mkdir(parents=True, exist_ok=True)
    matching.write_text('value = read_text(path)\n', encoding='utf-8')
    ignored.write_text('value = 1\n', encoding='utf-8')
    cache = ParsedPythonModuleCache(tmp_path)

    def _collect(module: ParsedPythonModule) -> Iterable[str]:
        return (module.rel_path_text,)

    issues = collect_governed_python_issues(
        tmp_path,
        rel_roots=(Path('pkg'),),
        collector=_collect,
        module_cache=cache,
        source_contains_all=('read_text',),
    )

    assert issues == ['pkg/matching.py']

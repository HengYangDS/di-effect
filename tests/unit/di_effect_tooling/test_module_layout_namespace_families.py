"""Tests for di_effect_tooling.repo.module_layout.namespace_families."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.module_layout.namespace_families as module

# ============================================================================
# Helpers
# ============================================================================


def _policy() -> dict:
    """Return one minimal module-layout policy for namespace-family tests."""
    return {
        'targets': [
            {
                'paths': ['packages/**/*.py'],
                'context': 'library',
            },
            {
                'paths': ['tests/**/*.py'],
                'context': 'test',
            },
        ],
        'namespace_families': {
            'contexts': ['library'],
            'min_prefix_tokens': 2,
            'min_family_size': 4,
            'level': 'error',
            'targeted_only': True,
        },
    }


def _write(path: Path, text: str = 'VALUE = 1\n') -> Path:
    """Write one UTF-8 test file and return the path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return path.resolve()


# ============================================================================
# Tests
# ============================================================================


def test_expand_module_layout_namespace_family_targets_includes_base_module(tmp_path: Path) -> None:
    base_module = _write(tmp_path / 'packages' / 'demo' / 'governance_kernel.py')
    coverage_module = _write(tmp_path / 'packages' / 'demo' / 'governance_kernel_coverage.py')
    graph_module = _write(tmp_path / 'packages' / 'demo' / 'governance_kernel_graph.py')
    registry_module = _write(tmp_path / 'packages' / 'demo' / 'governance_kernel_registry.py')

    result = module.expand_module_layout_namespace_family_targets(
        tmp_path,
        [graph_module],
        _policy(),
    )

    assert result == [
        base_module,
        coverage_module,
        graph_module,
        registry_module,
    ]


def test_collect_module_layout_namespace_family_results_reports_longest_prefix(
    tmp_path: Path,
) -> None:
    common_module = _write(tmp_path / 'packages' / 'demo' / 'quality_tool_inventory_common.py')
    lint_module = _write(tmp_path / 'packages' / 'demo' / 'quality_tool_inventory_lint_configs.py')
    markdown_module = _write(tmp_path / 'packages' / 'demo' / 'quality_tool_inventory_markdown.py')
    sources_module = _write(tmp_path / 'packages' / 'demo' / 'quality_tool_inventory_sources.py')

    offenders, warnings = module.collect_module_layout_namespace_family_results(
        tmp_path,
        [common_module, lint_module, markdown_module, sources_module],
        _policy(),
        targeted=True,
    )

    assert warnings == []
    assert len(offenders) == 1
    path, messages = offenders[0]
    assert path == common_module
    assert messages == [
        (
            'Concept "quality_tool_inventory" spans 4 sibling modules in packages/demo '
            '(quality_tool_inventory_common, quality_tool_inventory_lint_configs, '
            'quality_tool_inventory_markdown, quality_tool_inventory_sources); multi-file '
            'concepts must own subpackage namespace "quality_tool_inventory/" with '
            'boundary-only "__init__.py" and concrete responsibility modules instead of '
            'prefix-family siblings'
        )
    ]


def test_collect_module_layout_namespace_family_results_ignores_test_mirror_names(
    tmp_path: Path,
) -> None:
    test_a = _write(tmp_path / 'tests' / 'test_check_doc_depth.py')
    _write(tmp_path / 'tests' / 'test_check_doc_imports.py')
    _write(tmp_path / 'tests' / 'test_check_doc_links.py')
    _write(tmp_path / 'tests' / 'test_check_doc_metrics.py')

    offenders, warnings = module.collect_module_layout_namespace_family_results(
        tmp_path,
        [test_a],
        _policy(),
        targeted=True,
    )

    assert offenders == []
    assert warnings == []

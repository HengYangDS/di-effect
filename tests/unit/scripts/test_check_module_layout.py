"""Tests for repo-wide module layout checking."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from scripts.checks import check_module_layout

# ============================================================================
# Helpers
# ============================================================================


def _schema() -> dict:
    """Load the canonical module-layout schema."""
    return check_module_layout._load_schema(check_module_layout.SCHEMA_PATH)  # noqa: SLF001


def _write(path: Path, text: str) -> Path:
    """Write one UTF-8 test file and return the path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return path


def _non_empty_lines(count: int) -> list:
    """Build a synthetic non-empty line list."""
    return ['value = 1'] * count


# ============================================================================
# Tests
# ============================================================================


def test_resolve_explicit_target_files_includes_repo_wide_special_cases(tmp_path):
    package_file = _write(tmp_path / 'packages' / 'demo.py', 'VALUE = 1\n')
    hook_file = _write(tmp_path / '.githooks' / 'pre-commit', '#!/usr/bin/env python\n')
    docs_file = _write(tmp_path / 'docs' / 'conf.py', '#!/usr/bin/env python\n')
    _write(tmp_path / 'README.md', '# demo\n')

    result = check_module_layout._resolve_explicit_target_files(  # noqa: SLF001
        tmp_path,
        [Path('packages'), Path('.githooks'), Path('docs')],
        _schema(),
    )

    assert result == [hook_file.resolve(), docs_file.resolve(), package_file.resolve()]


def test_resolve_target_files_expands_namespace_family_targets(monkeypatch, tmp_path):
    _write(tmp_path / 'packages' / 'demo' / 'governance_kernel.py', 'VALUE = 1\n')
    coverage_file = _write(
        tmp_path / 'packages' / 'demo' / 'governance_kernel_coverage.py',
        'VALUE = 1\n',
    )
    graph_file = _write(
        tmp_path / 'packages' / 'demo' / 'governance_kernel_graph.py',
        'VALUE = 1\n',
    )
    registry_file = _write(
        tmp_path / 'packages' / 'demo' / 'governance_kernel_registry.py',
        'VALUE = 1\n',
    )
    schema = {
        'targets': [{'paths': ['packages/**/*.py'], 'context': 'library'}],
        'namespace_families': {
            'contexts': ['library'],
            'min_prefix_tokens': 2,
            'min_family_size': 4,
            'level': 'error',
            'targeted_only': True,
        },
    }
    monkeypatch.setattr(
        check_module_layout,
        'git_changed_files',
        lambda root, base, head: ['packages/demo/governance_kernel_graph.py'],
    )

    result = check_module_layout._resolve_target_files(  # noqa: SLF001
        tmp_path,
        schema,
        base=None,
        head=None,
    )

    assert result == [
        (tmp_path / 'packages' / 'demo' / 'governance_kernel.py').resolve(),
        coverage_file.resolve(),
        graph_file.resolve(),
        registry_file.resolve(),
    ]


def test_section_order_normalizes_descriptive_test_sections():
    divider = check_module_layout.DIVIDER_LINE
    lines = [
        divider,
        '# Imports',
        divider,
        '',
        'import pytest',
        '',
        divider,
        '# _helper_under_test',
        divider,
        '',
        'def test_example():',
        '    assert True',
    ]

    result = check_module_layout._section_order_violations(  # noqa: SLF001
        lines,
        'test',
        _schema(),
    )

    assert result == []


def test_module_size_violations_harden_soft_limit_from_schema():
    schema = _schema()

    targeted_issues, targeted_warnings = check_module_layout._module_size_violations(  # noqa: SLF001
        _non_empty_lines(801),
        'entrypoint',
        schema,
        targeted=True,
    )
    full_issues, full_warnings = check_module_layout._module_size_violations(  # noqa: SLF001
        _non_empty_lines(801),
        'entrypoint',
        schema,
        targeted=False,
    )
    hard_issues, hard_warnings = check_module_layout._module_size_violations(  # noqa: SLF001
        _non_empty_lines(1201),
        'entrypoint',
        schema,
        targeted=False,
    )

    assert targeted_issues == [
        'Module exceeds soft size threshold for entrypoint: 801 > 800 non-empty lines'
    ]
    assert targeted_warnings == []
    assert full_issues == [
        'Module exceeds soft size threshold for entrypoint: 801 > 800 non-empty lines'
    ]
    assert full_warnings == []
    assert hard_issues == [
        'Module exceeds hard size threshold for entrypoint: 1201 > 1200 non-empty lines'
    ]
    assert hard_warnings == []


def test_module_surface_violations_harden_split_triggers():
    schema = _schema()
    source = '\n'.join(
        [
            '__all__ = [' + ', '.join("'name{0}'".format(index) for index in range(13)) + ']',
            '',
            'class Alpha:',
            '    pass',
            '',
            'class Beta:',
            '    pass',
            '',
            'class Gamma:',
            '    pass',
            '',
        ]
        + ['def func_{0}():'.format(index) + '\n    return {0}'.format(index) for index in range(9)]
    )

    issues, warnings = check_module_layout._module_surface_violations(  # noqa: SLF001
        ast.parse(source),
        'entrypoint',
        schema,
    )

    assert issues == [
        'Module exceeds export split trigger for entrypoint: len(__all__)=13 > 12',
        'Module exceeds public class split trigger for entrypoint: 3 > 2',
        'Module exceeds public function split trigger for entrypoint: 9 > 8',
    ]
    assert warnings == []


def test_all_entries_uses_literal_eval_for_py36_style_string_nodes(monkeypatch):
    class _SyntheticStr(ast.AST):
        _fields = ('s',)

        def __init__(self, value: str) -> None:
            self.s = value

    literal_eval = check_module_layout.ast.literal_eval

    def _literal_eval(node):  # noqa: ANN001
        if isinstance(node, _SyntheticStr):
            return node.s
        return literal_eval(node)

    monkeypatch.setattr(check_module_layout.ast, 'literal_eval', _literal_eval)

    tree = ast.Module(
        body=[
            ast.Assign(
                targets=[ast.Name(id='__all__', ctx=ast.Store())],
                value=ast.List(
                    elts=[_SyntheticStr('alpha'), _SyntheticStr('beta')],
                    ctx=ast.Load(),
                ),
            )
        ],
        type_ignores=[],
    )

    assert check_module_layout._all_entries(tree) == ['alpha', 'beta']  # noqa: SLF001


def test_side_effect_violations_respect_schema_path_exceptions(tmp_path):
    schema = _schema()
    docs_file = _write(tmp_path / 'docs' / 'conf.py', "warnings.filterwarnings('ignore')\n")
    sitecustomize_file = _write(tmp_path / 'sitecustomize.py', '_run_startup()\n')
    regular_file = _write(tmp_path / 'scripts' / 'demo.py', '_run_startup()\n')

    docs_issues = check_module_layout._side_effect_violations(  # noqa: SLF001
        ast.parse(docs_file.read_text(encoding='utf-8')),
        'entrypoint',
        root=tmp_path,
        path=docs_file,
        schema=schema,
    )
    sitecustomize_issues = check_module_layout._side_effect_violations(  # noqa: SLF001
        ast.parse(sitecustomize_file.read_text(encoding='utf-8')),
        'entrypoint',
        root=tmp_path,
        path=sitecustomize_file,
        schema=schema,
    )
    regular_issues = check_module_layout._side_effect_violations(  # noqa: SLF001
        ast.parse(regular_file.read_text(encoding='utf-8')),
        'script',
        root=tmp_path,
        path=regular_file,
        schema=schema,
    )

    assert docs_issues == []
    assert sitecustomize_issues == []
    assert regular_issues == ['Import-time expression (side effect) is not allowed']


def test_script_shared_context_allows_public_shared_helpers(tmp_path):
    source = "def shared_api():\n    '''Return shared result.'''\n    return 1\n"
    path = _write(tmp_path / 'scripts' / 'run' / 'doc_checks_plan.py', source)

    script_issues = check_module_layout._script_public_helper_violations(  # noqa: SLF001
        ast.parse(source),
        'script',
        path=path,
        root=tmp_path,
    )
    shared_issues = check_module_layout._script_public_helper_violations(  # noqa: SLF001
        ast.parse(source),
        'script_shared',
        path=path,
        root=tmp_path,
    )

    assert script_issues == ['Script helper "shared_api" must be private (prefix underscore)']
    assert shared_issues == []


def test_run_emits_failure_report(monkeypatch, tmp_path, capsys):
    offender = tmp_path / 'packages' / 'demo.py'
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_module_layout, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(check_module_layout, 'configure_pycache_prefix', lambda root: None)
    monkeypatch.setattr(check_module_layout, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_module_layout, '_load_schema', lambda path, root=None: {})
    monkeypatch.setattr(check_module_layout, '_full_scan_allowed', lambda: True)
    monkeypatch.setattr(
        check_module_layout,
        '_resolve_targets',
        lambda root, schema: [tmp_path / 'packages' / 'demo.py'],
    )
    monkeypatch.setattr(
        check_module_layout,
        '_collect_results',
        lambda root, schema, target_files, targets: (
            [(offender, ['Missing section dividers for module structure'])],
            [],
        ),
    )

    exit_code = check_module_layout.run(  # type: ignore[misc]
        None,
        changed_only=False,
        base=None,
        head=None,
        cache=False,
        cache_path=None,
        paths=[],
        config_path=None,
        config_section=None,
        log_json=False,
    )
    output = capsys.readouterr().out

    assert exit_code == 1
    assert 'Module Layout' in output
    assert 'Summary' in output
    assert 'Status' in output
    assert 'failed' in output
    assert 'Files' in output
    assert 'Issues' in output
    assert 'packages\\demo.py' in output or 'packages/demo.py' in output
    assert 'Missing section dividers for module structure' in output


def test_run_skips_when_no_explicit_governed_code_files(monkeypatch, tmp_path):
    messages = []
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_module_layout, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(check_module_layout, 'configure_pycache_prefix', lambda root: None)
    monkeypatch.setattr(check_module_layout, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_module_layout, '_load_schema', lambda path, root=None: {})
    monkeypatch.setattr(check_module_layout, '_full_scan_allowed', lambda: True)
    monkeypatch.setattr(
        check_module_layout,
        '_resolve_targets',
        lambda root, schema: [tmp_path / 'packages' / 'demo.py'],
    )
    monkeypatch.setattr(
        check_module_layout,
        '_resolve_explicit_target_files',
        lambda root, paths, schema: [],
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_module_layout.run(  # type: ignore[misc]
        None,
        changed_only=False,
        base=None,
        head=None,
        cache=False,
        cache_path=None,
        paths=[Path('docs')],
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert messages == ['Module layout skipped: no explicit governed code files.']


def test_run_changed_only_skips_full_target_resolution(monkeypatch, tmp_path):
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_module_layout, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(check_module_layout, 'configure_pycache_prefix', lambda root: None)
    monkeypatch.setattr(check_module_layout, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_module_layout, '_load_schema', lambda path, root=None: {})
    monkeypatch.setattr(check_module_layout, '_full_scan_allowed', lambda: True)
    monkeypatch.setattr(
        check_module_layout,
        '_resolve_target_files',
        lambda root, schema, base=None, head=None: [tmp_path / 'scripts' / 'demo.py'],
    )

    def _fail_resolve_targets(*_args, **_kwargs):
        raise AssertionError('full target resolution should not run for changed-only scope')

    monkeypatch.setattr(check_module_layout, '_resolve_targets', _fail_resolve_targets)
    monkeypatch.setattr(
        check_module_layout,
        '_collect_results',
        lambda root, schema, target_files, targets: ([], []),
    )
    monkeypatch.setattr(check_module_layout, '_resolve_baseline_items', lambda **kwargs: set())

    exit_code = check_module_layout.run(  # type: ignore[misc]
        None,
        changed_only=True,
        base=None,
        head=None,
        cache=False,
        cache_path=None,
        baseline_path=None,
        refresh_baseline=False,
        paths=[],
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0


def test_collect_results_reports_namespace_family_violation(monkeypatch, tmp_path):
    common_file = _write(
        tmp_path / 'packages' / 'demo' / 'quality_tool_inventory_common.py',
        'VALUE = 1\n',
    )
    lint_file = _write(
        tmp_path / 'packages' / 'demo' / 'quality_tool_inventory_lint_configs.py',
        'VALUE = 1\n',
    )
    markdown_file = _write(
        tmp_path / 'packages' / 'demo' / 'quality_tool_inventory_markdown.py',
        'VALUE = 1\n',
    )
    sources_file = _write(
        tmp_path / 'packages' / 'demo' / 'quality_tool_inventory_sources.py',
        'VALUE = 1\n',
    )
    schema = {
        'targets': [{'paths': ['packages/**/*.py'], 'context': 'library'}],
        'namespace_families': {
            'contexts': ['library'],
            'min_prefix_tokens': 2,
            'min_family_size': 4,
            'level': 'error',
            'targeted_only': True,
        },
    }
    monkeypatch.setattr(check_module_layout, '_check_file', lambda *args, **kwargs: ([], []))

    offenders, warnings = check_module_layout._collect_results(  # noqa: SLF001
        tmp_path,
        schema,
        [
            common_file.resolve(),
            lint_file.resolve(),
            markdown_file.resolve(),
            sources_file.resolve(),
        ],
        [],
    )

    assert warnings == []
    assert offenders == [
        (
            common_file.resolve(),
            [
                (
                    'Concept "quality_tool_inventory" spans 4 sibling modules in packages/demo '
                    '(quality_tool_inventory_common, quality_tool_inventory_lint_configs, '
                    'quality_tool_inventory_markdown, quality_tool_inventory_sources); '
                    'multi-file concepts must own subpackage namespace '
                    '"quality_tool_inventory/" with boundary-only "__init__.py" and concrete '
                    'responsibility modules instead of prefix-family siblings'
                )
            ],
        )
    ]


def test_collect_results_ignores_short_namespace_family(monkeypatch, tmp_path):
    alpha_file = _write(tmp_path / 'packages' / 'demo' / 'repo_slice_alpha.py', 'VALUE = 1\n')
    beta_file = _write(tmp_path / 'packages' / 'demo' / 'repo_slice_beta.py', 'VALUE = 1\n')
    gamma_file = _write(tmp_path / 'packages' / 'demo' / 'repo_slice_gamma.py', 'VALUE = 1\n')
    schema = {
        'targets': [{'paths': ['packages/**/*.py'], 'context': 'library'}],
        'namespace_families': {
            'contexts': ['library'],
            'min_prefix_tokens': 2,
            'min_family_size': 4,
            'level': 'error',
            'targeted_only': True,
        },
    }
    monkeypatch.setattr(check_module_layout, '_check_file', lambda *args, **kwargs: ([], []))

    offenders, warnings = check_module_layout._collect_results(  # noqa: SLF001
        tmp_path,
        schema,
        [alpha_file.resolve(), beta_file.resolve(), gamma_file.resolve()],
        [],
    )

    assert offenders == []
    assert warnings == []


def test_run_emits_error_when_schema_is_not_a_json_object(monkeypatch, tmp_path):
    messages = []
    schema_path = _write(tmp_path / 'rules' / 'lint' / 'module_layout.schema.json', '[]\n')

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_module_layout, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(check_module_layout, 'configure_pycache_prefix', lambda root: None)
    monkeypatch.setattr(check_module_layout, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_module_layout, 'SCHEMA_PATH', schema_path)
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    exit_code = check_module_layout.run(  # type: ignore[misc]
        None,
        changed_only=False,
        base=None,
        head=None,
        cache=False,
        cache_path=None,
        baseline_path=None,
        refresh_baseline=False,
        paths=[],
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 2
    assert messages == [
        'Module layout error: schema must be a JSON object: rules/lint/module_layout.schema.json.'
    ]


def test_load_baseline_emits_error_when_json_is_invalid(monkeypatch, tmp_path):
    messages = []
    baseline_path = _write(tmp_path / 'custom-baseline.json', '{not-json}\n')

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    result = check_module_layout._load_baseline(  # noqa: SLF001
        baseline_path,
        root=tmp_path,
    )

    assert result is None
    assert messages == ['Module layout error: baseline is not valid JSON: custom-baseline.json.']


def test_resolve_baseline_items_emits_error_when_explicit_baseline_missing(monkeypatch, tmp_path):
    messages = []
    missing_path = tmp_path / 'custom-baseline.json'

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    result = check_module_layout._resolve_baseline_items(  # noqa: SLF001
        path=missing_path,
        default_path=Path('rules/lint/baselines/module-layout-baseline.json'),
        root=tmp_path,
    )

    assert result is None
    assert messages == ['Module layout error: baseline not found: custom-baseline.json.']


def test_new_module_layout_items_ignore_lower_numeric_count_than_baseline():
    current = {
        'scripts/demo.py: Module exceeds soft size threshold for script: 810 > 800 non-empty lines'
    }
    baseline = {
        'scripts/demo.py: Module exceeds soft size threshold for script: 840 > 800 non-empty lines'
    }

    new_items = check_module_layout._new_module_layout_items(  # noqa: SLF001
        current_items=current,
        baseline_items=baseline,
    )

    assert new_items == set()


def test_run_passes_when_findings_match_module_layout_baseline(monkeypatch, tmp_path, capsys):
    baseline_path = tmp_path / 'rules' / 'lint' / 'baselines' / 'module-layout-baseline.json'
    messages = []
    check_module_layout._write_baseline(  # noqa: SLF001
        baseline_path,
        tool='module-layout',
        items={
            'scripts/demo.py: Module exceeds soft size threshold for script: 840 > 800 non-empty lines'
        },
    )
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_module_layout, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(check_module_layout, 'configure_pycache_prefix', lambda root: None)
    monkeypatch.setattr(check_module_layout, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(
        check_module_layout,
        '_load_schema',
        lambda path, root=None: {
            'baseline': {'path': 'rules/lint/baselines/module-layout-baseline.json'}
        },
    )
    monkeypatch.setattr(check_module_layout, '_full_scan_allowed', lambda: True)
    monkeypatch.setattr(
        check_module_layout,
        '_resolve_targets',
        lambda root, schema: [tmp_path / 'scripts' / 'demo.py'],
    )
    monkeypatch.setattr(
        check_module_layout,
        '_collect_results',
        lambda root, schema, target_files, targets: (
            [
                (
                    tmp_path / 'scripts' / 'demo.py',
                    ['Module exceeds soft size threshold for script: 810 > 800 non-empty lines'],
                )
            ],
            [],
        ),
    )

    exit_code = check_module_layout.run(  # type: ignore[misc]
        None,
        changed_only=False,
        base=None,
        head=None,
        cache=False,
        cache_path=None,
        baseline_path=None,
        refresh_baseline=False,
        paths=[],
        config_path=None,
        config_section=None,
        log_json=False,
    )
    _ = capsys.readouterr()

    assert exit_code == 0
    assert messages == [
        'Module layout notice: findings matched baseline; no new findings.',
        'Module layout passed.',
    ]


def test_run_refresh_baseline_emits_success_detail(monkeypatch, tmp_path):
    messages = []
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_module_layout, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(check_module_layout, 'configure_pycache_prefix', lambda root: None)
    monkeypatch.setattr(check_module_layout, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_module_layout, '_load_schema', lambda path, root=None: {})
    monkeypatch.setattr(check_module_layout, '_full_scan_allowed', lambda: True)
    monkeypatch.setattr(
        check_module_layout,
        '_resolve_targets',
        lambda root, schema: [tmp_path / 'scripts' / 'demo.py'],
    )
    monkeypatch.setattr(
        check_module_layout,
        '_collect_results',
        lambda root, schema, target_files, targets: (
            [
                (
                    tmp_path / 'scripts' / 'demo.py',
                    ['Module exceeds soft size threshold for script: 810 > 800 non-empty lines'],
                )
            ],
            [],
        ),
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_module_layout.run(  # type: ignore[misc]
        None,
        changed_only=False,
        base=None,
        head=None,
        cache=False,
        cache_path=None,
        baseline_path=None,
        refresh_baseline=True,
        paths=[],
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert messages == [
        'Module layout passed: baseline written to rules/lint/baselines/module-layout-baseline.json (1 entries).'
    ]

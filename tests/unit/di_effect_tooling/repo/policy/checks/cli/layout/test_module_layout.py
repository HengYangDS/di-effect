"""Tests for the module-layout check package."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_tooling.cli.reporting.output as output_module
import di_effect_tooling.repo.module_layout.topology.import_owners.collisions as import_owner_collisions
import di_effect_tooling.repo.policy.checks.cli.layout.module_layout as check_module_layout
from di_effect_tooling.repo.module_layout.normalization.scaffold.control import scaffold_sections
from di_effect_tooling.repo.module_layout.rules.constants import DIVIDER_LINE
from di_effect_tooling.repo.module_layout.rules.documentation.docstrings import (
    function_docstring_violations,
)
from di_effect_tooling.repo.module_layout.rules.documentation.docstrings import (
    private_docstring_reason_violations,
)
from di_effect_tooling.repo.module_layout.rules.execution.entrypoints.main import (
    main_section_violations,
)
from di_effect_tooling.repo.module_layout.rules.sections.dividers.structure import (
    divider_spacing_violations,
)
from di_effect_tooling.repo.module_layout.rules.surfaces.ordering import module_state_violations
from di_effect_tooling.repo.module_layout.rules.surfaces.ordering import public_private_violations
from di_effect_tooling.repo.module_layout.topology.import_owners.collisions import (
    module_package_collision_violations,
)
from di_effect_tooling.repo.module_layout.topology.targets.context import (
    resolve_module_layout_context,
)
from tests._factories import write_text_fixture
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_lines
from tests.unit.di_effect_tooling.support.command_kernel import assert_run_passes_explicit_runner

# ============================================================================
# Private Helpers
# ============================================================================


def _schema() -> dict:
    """Load the canonical module-layout schema."""
    return check_module_layout.runtime_load_schema(check_module_layout.SCHEMA_PATH)


def _prepare_cli_args(_ctx: object, **kwargs: object) -> object:
    return TestNamespace(**kwargs)


def _run_module_layout(**overrides: object) -> int:
    kwargs = {
        'changed_only': False,
        'base': None,
        'head': None,
        'cache': False,
        'cache_path': None,
        'paths': [],
        'config_path': None,
        'config_section': None,
        'log_json': False,
    }
    kwargs.update(overrides)
    return check_module_layout.run(None, **kwargs)  # type: ignore[misc]


# ============================================================================
# Tests
# ============================================================================


def test_module_layout_policy_cache_inputs_cover_normalization_rendering() -> None:
    policy_paths = {
        path.relative_to(check_module_layout._MODULE_LAYOUT_PACKAGE_ROOT).as_posix()
        for path in check_module_layout._POLICY_INPUT_PATHS
        if path.is_relative_to(check_module_layout._MODULE_LAYOUT_PACKAGE_ROOT)
    }

    assert 'normalization/sections/rendering.py' in policy_paths
    assert 'rules/sections/dividers/spacing_policy.py' in policy_paths


def test_resolve_explicit_target_files_includes_repo_wide_special_cases(tmp_path: Path) -> None:
    package_file = write_text_fixture(tmp_path / 'packages' / 'demo.py', 'VALUE = 1\n')
    hook_file = write_text_fixture(tmp_path / '.githooks' / 'pre-commit', '#!/usr/bin/env python\n')
    docs_file = write_text_fixture(tmp_path / 'docs' / 'conf.py', '#!/usr/bin/env python\n')
    write_text_fixture(tmp_path / 'README.md', '# demo\n')

    result = check_module_layout.module_layout_runtime.resolve_explicit_target_files(
        tmp_path,
        [Path('packages'), Path('.githooks'), Path('docs')],
        _schema(),
    )

    assert result == [hook_file.resolve(), docs_file.resolve(), package_file.resolve()]


def test_test_support_modules_have_dedicated_context(tmp_path: Path) -> None:
    support_file = write_text_fixture(tmp_path / 'tests' / '_helpers.py', '"""Helpers."""\n')
    nested_support_file = write_text_fixture(
        tmp_path / 'tests' / 'unit' / 'pkg' / '_support.py',
        '"""Nested helpers."""\n',
    )
    package_boundary_file = write_text_fixture(
        tmp_path / 'tests' / 'unit' / 'pkg' / '__init__.py',
        '"""Pkg tests."""\n',
    )
    test_file = write_text_fixture(tmp_path / 'tests' / 'unit' / 'test_demo.py', '"""Tests."""\n')
    schema = _schema()

    assert resolve_module_layout_context(tmp_path, support_file, schema) == 'test_support'
    assert resolve_module_layout_context(tmp_path, nested_support_file, schema) == 'test_support'
    assert resolve_module_layout_context(tmp_path, package_boundary_file, schema) == (
        'package_boundary'
    )
    assert resolve_module_layout_context(tmp_path, test_file, schema) == 'test'


def test_test_support_rejects_public_definitions_in_private_helpers(tmp_path: Path) -> None:
    target = write_text_fixture(
        tmp_path / 'tests' / '_helpers.py',
        '\n'.join(
            [
                '"""Shared test helpers."""',
                '',
                DIVIDER_LINE,
                '# Private Helpers',
                DIVIDER_LINE,
                '',
                '',
                'def public_helper() -> int:',
                '    return 1',
            ]
        )
        + '\n',
    )

    issues, warnings = check_module_layout.check_file(
        tmp_path,
        target,
        _schema(),
        targeted=True,
    )

    assert warnings == []
    assert 'Public symbol "public_helper" must not live in the Private Helpers section' in issues


def test_module_package_collision_violations_flag_flat_module_owner(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    module_path = write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'schema.py', '"""Schema."""\n'
    )
    package_init_path = write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'schema' / '__init__.py',
        '"""Schema package boundary."""\n',
    )

    assert module_package_collision_violations(tmp_path, module_path) == [
        (
            'Module/package import-owner collision is not allowed: packages/demo/schema.py '
            'and packages/demo/schema/__init__.py both claim the same module name; keep '
            'exactly one owner and move behavior into semantic submodules'
        )
    ]
    assert module_package_collision_violations(tmp_path, package_init_path) == [
        (
            'Module/package import-owner collision is not allowed: packages/demo/schema.py '
            'and packages/demo/schema/__init__.py both claim the same module name; keep '
            'exactly one owner and move behavior into semantic submodules'
        )
    ]
    monkeypatch.chdir(tmp_path)
    assert module_package_collision_violations(Path(), module_path) == [
        (
            'Module/package import-owner collision is not allowed: packages/demo/schema.py '
            'and packages/demo/schema/__init__.py both claim the same module name; keep '
            'exactly one owner and move behavior into semantic submodules'
        )
    ]


def test_import_owner_topology_uses_subpackage_boundary() -> None:
    collisions_path = Path(import_owner_collisions.__file__).resolve()

    assert collisions_path.name == 'collisions.py'
    assert collisions_path.parent.name == 'import_owners'
    assert not (collisions_path.parent.parent / 'import_owners.py').exists()


def test_scaffold_keeps_definition_time_private_binding_before_public_api() -> None:
    source = '\n'.join(
        [
            '"""Demo."""',
            'from collections.abc import Callable',
            'from typing import cast',
            'class _Protocol:',
            '    pass',
            '_FACTORY = cast(Callable[[], _Protocol], object)',
            'class Public:',
            '    def run(self, factory: Callable[[], _Protocol] = _FACTORY) -> None:',
            '        return None',
        ]
    )
    result = scaffold_sections(source.splitlines(), ast.parse(source), _schema(), 'library')

    assert result is not None
    _prefix, sections, _suffix = result
    assert sections[1][0] == 'Definition Support'
    assert sections[2][0] == 'Public API'
    assert '_FACTORY = cast(Callable[[], _Protocol], object)' in sections[1][1]


def test_entry_and_runtime_contexts_do_not_require_private_helper_docstrings() -> None:
    tree = ast.parse('def _helper():\n    return 1\n')
    schema = _schema()

    assert function_docstring_violations(tree, 'entrypoint', schema) == []
    assert function_docstring_violations(tree, 'script', schema) == []


def test_entry_context_still_requires_public_definition_docstrings() -> None:
    tree = ast.parse('def run():\n    return 0\n')

    assert function_docstring_violations(tree, 'entrypoint', _schema()) == [
        'Missing docstring for public function "run"'
    ]


def test_ordering_allows_private_protocols_before_public_api() -> None:
    tree = ast.parse(
        '\n'.join(
            [
                'from typing_extensions import Protocol',
                '',
                'class _Runtime(Protocol):',
                '    value: object',
                '',
                '_runtime = object()',
                '',
                'def run():',
                '    return _runtime',
            ]
        )
    )

    assert public_private_violations(tree) == []
    assert module_state_violations(tree) == []


def test_ordering_still_rejects_private_helpers_before_public_api() -> None:
    tree = ast.parse('def _helper():\n    return 1\n\n\ndef run():\n    return _helper()\n')

    assert public_private_violations(tree) == ['Public definitions appear after private helpers']


def test_private_multiline_docstrings_still_need_rationale_sections() -> None:
    tree = ast.parse(
        'def _helper():\n    """Coordinate a non-obvious protocol.\n\n    Details.\n    """\n    return 1\n'
    )

    assert private_docstring_reason_violations(tree, 'entrypoint', schema=_schema()) == [
        (
            'Private multi-line docstring for function "_helper" must include '
            '"Notes:" or "Raises:"; otherwise collapse it to one line'
        )
    ]


def test_main_section_accepts_canonical_typer_main_declaration() -> None:
    text = '\n'.join(
        [
            '"""CLI module."""',
            '',
            DIVIDER_LINE,
            '# Imports',
            DIVIDER_LINE,
            '',
            'import sys',
            '',
            'from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main',
            '',
            DIVIDER_LINE,
            '# CLI',
            DIVIDER_LINE,
            '',
            'app = object()',
            '',
            DIVIDER_LINE,
            '# Main',
            DIVIDER_LINE,
            '',
            'main = typer_app_main(app)',
            '',
            DIVIDER_LINE,
            '# Entrypoint',
            DIVIDER_LINE,
            '',
            "if __name__ == '__main__':",
            '    raise SystemExit(main(sys.argv[1:]))',
        ]
    )
    lines = text.splitlines()
    tree = ast.parse(text)

    assert main_section_violations(tree, lines, 'package_cli') == []
    assert divider_spacing_violations(lines, tree) == []


def test_main_section_accepts_canonical_parsed_check_main_declaration() -> None:
    text = '\n'.join(
        [
            '"""Parsed check module."""',
            '',
            DIVIDER_LINE,
            '# Main',
            DIVIDER_LINE,
            '',
            'main = parsed_check_main("Check", usage="check", description="check", parse_args=parse, run_check=run)',
        ]
    )
    lines = text.splitlines()
    tree = ast.parse(text)

    assert main_section_violations(tree, lines, 'package_cli') == []


def test_command_main_surface_promotes_library_target_to_package_cli(tmp_path: Path) -> None:
    module_path = write_text_fixture(
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'demo_command.py',
        '\n'.join(
            [
                '"""Demo command surface.',
                '',
                'Responsibility: prove command-main layout promotion.',
                'Usage: invoked through the package command plane.',
                'Boundary: test fixture only.',
                '"""',
                '',
                DIVIDER_LINE,
                '# Imports',
                DIVIDER_LINE,
                '',
                'from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck',
                '',
                DIVIDER_LINE,
                '# Types and Constants',
                DIVIDER_LINE,
                '',
                'CLI_CHECK = RootIssueCheck("Demo", collect_issues=lambda _root: [])',
                '',
                DIVIDER_LINE,
                '# Main',
                DIVIDER_LINE,
                '',
                'main = CLI_CHECK',
                '',
            ]
        ),
    )

    issues, warnings = check_module_layout.check_file(
        tmp_path,
        module_path,
        _schema(),
        targeted=True,
    )

    assert issues == []
    assert warnings == []


def test_resolve_target_files_expands_namespace_family_targets(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    write_text_fixture(tmp_path / 'packages' / 'demo' / 'policy_kernel.py', 'VALUE = 1\n')
    coverage_file = write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'policy_kernel_coverage.py',
        'VALUE = 1\n',
    )
    graph_file = write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'policy_kernel_graph.py',
        'VALUE = 1\n',
    )
    registry_file = write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'policy_kernel_registry.py',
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
    result = check_module_layout.module_layout_runtime.resolve_target_files(
        tmp_path,
        schema,
        base=None,
        head=None,
        git_changed_files_fn=lambda root, base, head: ['packages/demo/policy_kernel_graph.py'],
    )

    assert result == [
        (tmp_path / 'packages' / 'demo' / 'policy_kernel.py').resolve(),
        coverage_file.resolve(),
        graph_file.resolve(),
        registry_file.resolve(),
    ]


def test_run_emits_failure_report(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    offender = tmp_path / 'packages' / 'demo.py'
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_module_layout, 'prepare_cli_args', _prepare_cli_args, raising=False)
    monkeypatch.setattr(check_module_layout, 'configure_pycache_prefix', lambda root: None)
    monkeypatch.setattr(check_module_layout, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_module_layout, 'runtime_load_schema', lambda path, root=None: {})
    monkeypatch.setattr(
        check_module_layout.module_layout_runtime, 'full_scan_allowed', lambda: True
    )
    monkeypatch.setattr(
        check_module_layout.module_layout_runtime,
        'resolve_targets',
        lambda root, schema: [tmp_path / 'packages' / 'demo.py'],
    )
    monkeypatch.setattr(
        check_module_layout.module_layout_runtime,
        'collect_results',
        lambda root, schema, target_files, targets, check_file_fn=None: (
            [(offender, ['Missing section dividers for module structure'])],
            [],
        ),
    )

    exit_code = _run_module_layout()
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


def test_run_passes_explicit_module_layout_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        check_module_layout,
        run_kwargs={
            'changed_only': False,
            'base': None,
            'head': None,
            'cache': False,
            'cache_path': None,
            'paths': [],
        },
        expected_fields={
            'changed_only': False,
            'base': None,
            'head': None,
            'cache': False,
            'cache_path': None,
            'paths': [],
        },
        runner_attr='_run_module_layout_check',
    )


def test_run_skips_when_no_explicit_governed_code_files(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_module_layout, 'prepare_cli_args', _prepare_cli_args, raising=False)
    monkeypatch.setattr(check_module_layout, 'configure_pycache_prefix', lambda root: None)
    monkeypatch.setattr(check_module_layout, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_module_layout, 'runtime_load_schema', lambda path, root=None: {})
    monkeypatch.setattr(
        check_module_layout.module_layout_runtime, 'full_scan_allowed', lambda: True
    )
    monkeypatch.setattr(
        check_module_layout.module_layout_runtime,
        'resolve_targets',
        lambda root, schema: [tmp_path / 'packages' / 'demo.py'],
    )
    monkeypatch.setattr(
        check_module_layout.module_layout_runtime,
        'resolve_explicit_target_files',
        lambda root, paths, schema: [],
    )
    exit_code = _run_module_layout(paths=[Path('docs')])

    assert exit_code == 0
    assert messages == ['Module layout skipped: no explicit governed code files.']


def test_run_changed_only_skips_full_target_resolution(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_module_layout, 'prepare_cli_args', _prepare_cli_args, raising=False)
    monkeypatch.setattr(check_module_layout, 'configure_pycache_prefix', lambda root: None)
    monkeypatch.setattr(check_module_layout, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_module_layout, 'runtime_load_schema', lambda path, root=None: {})
    monkeypatch.setattr(
        check_module_layout.module_layout_runtime, 'full_scan_allowed', lambda: True
    )
    monkeypatch.setattr(
        check_module_layout.module_layout_runtime,
        'resolve_target_files',
        lambda root, schema, base=None, head=None, git_changed_files_fn=None: [
            tmp_path
            / 'packages'
            / 'di-effect-tooling'
            / 'src'
            / 'di_effect_tooling'
            / 'repo'
            / 'policy'
            / 'checks'
            / 'command_surfaces'
            / 'demo.py'
        ],
    )

    def _fail_resolve_targets(*_args: object, **_kwargs: object) -> NoReturn:
        raise AssertionError('full target resolution should not run for changed-only scope')

    monkeypatch.setattr(
        check_module_layout.module_layout_runtime,
        'resolve_targets',
        _fail_resolve_targets,
    )
    monkeypatch.setattr(
        check_module_layout.module_layout_runtime,
        'collect_results',
        lambda root, schema, target_files, targets, check_file_fn=None: ([], []),
    )

    exit_code = _run_module_layout(changed_only=True)

    assert exit_code == 0


def test_run_full_scan_uses_cache(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    target = write_text_fixture(tmp_path / 'packages' / 'demo.py', 'VALUE = 1\n')
    calls = []
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_module_layout, 'prepare_cli_args', _prepare_cli_args, raising=False)
    monkeypatch.setattr(check_module_layout, 'configure_pycache_prefix', lambda root: None)
    monkeypatch.setattr(check_module_layout, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_module_layout, 'runtime_load_schema', lambda path, root=None: {})
    monkeypatch.setattr(
        check_module_layout.module_layout_runtime, 'full_scan_allowed', lambda: True
    )
    monkeypatch.setattr(
        check_module_layout.module_layout_runtime,
        'resolve_explicit_target_files',
        lambda root, paths, schema: None,
    )
    monkeypatch.setattr(
        check_module_layout.module_layout_runtime,
        'resolve_targets',
        lambda root, schema: [target],
    )

    def _collect_results(
        root: Path,
        schema: dict,
        target_files: object,
        targets: list,
        check_file_fn: object = None,
    ) -> tuple:
        calls.append((target_files, list(targets)))
        return [], []

    monkeypatch.setattr(
        check_module_layout.module_layout_runtime,
        'collect_results',
        _collect_results,
    )

    first_exit = _run_module_layout(cache=True)

    assert first_exit == 0
    assert calls == [(None, [target])]

    monkeypatch.setattr(
        check_module_layout.module_layout_runtime,
        'collect_results',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('cached full scan should not collect results')
        ),
    )

    second_exit = _run_module_layout(cache=True)

    assert second_exit == 0


def test_collect_results_reports_normalizer_fixed_point_drift(tmp_path: Path) -> None:
    boundary = write_text_fixture(
        tmp_path / 'packages' / 'demo' / '__init__.py',
        '"""Legacy demo namespace."""\n',
    )
    schema = {'targets': [{'paths': ['packages/**/__init__.py'], 'context': 'package_boundary'}]}

    offenders, warnings = check_module_layout.module_layout_runtime.collect_results(
        tmp_path,
        schema,
        [boundary.resolve()],
        [],
        check_file_fn=lambda *args, **kwargs: ([], []),
    )

    assert warnings == []
    assert offenders == [
        (
            boundary.resolve(),
            ['Module layout canonical text drift; run the module-layout normalizer with --apply'],
        )
    ]


def test_collect_results_reports_namespace_family_violation(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    common_file = write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'quality_tool_inventory_common.py',
        'VALUE = 1\n',
    )
    lint_file = write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'quality_tool_inventory_lint_configs.py',
        'VALUE = 1\n',
    )
    markdown_file = write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'quality_tool_inventory_markdown.py',
        'VALUE = 1\n',
    )
    sources_file = write_text_fixture(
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
    offenders, warnings = check_module_layout.module_layout_runtime.collect_results(
        tmp_path,
        schema,
        [
            common_file.resolve(),
            lint_file.resolve(),
            markdown_file.resolve(),
            sources_file.resolve(),
        ],
        [],
        check_file_fn=lambda *args, **kwargs: ([], []),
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
                    'responsibility modules instead of prefix-family siblings; target layout: '
                    'quality_tool_inventory/common.py, quality_tool_inventory/lint_configs.py, '
                    'quality_tool_inventory/markdown.py, quality_tool_inventory/sources.py'
                )
            ],
        )
    ]


def test_collect_results_ignores_short_namespace_family(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    alpha_file = write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'repo_slice_alpha.py', 'VALUE = 1\n'
    )
    beta_file = write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'repo_slice_beta.py', 'VALUE = 1\n'
    )
    gamma_file = write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'repo_slice_gamma.py', 'VALUE = 1\n'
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
    offenders, warnings = check_module_layout.module_layout_runtime.collect_results(
        tmp_path,
        schema,
        [alpha_file.resolve(), beta_file.resolve(), gamma_file.resolve()],
        [],
        check_file_fn=lambda *args, **kwargs: ([], []),
    )

    assert offenders == []
    assert warnings == []


def test_collect_results_reports_flat_directory_violation(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    alpha_file = write_text_fixture(tmp_path / 'packages' / 'demo' / 'alpha.py', 'VALUE = 1\n')
    write_text_fixture(tmp_path / 'packages' / 'demo' / 'beta.py', 'VALUE = 1\n')
    write_text_fixture(tmp_path / 'packages' / 'demo' / 'gamma.py', 'VALUE = 1\n')
    schema = {
        'targets': [{'paths': ['packages/**/*.py'], 'context': 'library'}],
        'namespace_families': {
            'contexts': ['library'],
            'targeted_only': True,
            'flat_directories': {
                'contexts': ['library'],
                'min_module_count': 3,
                'level': 'error',
                'public_only': True,
                'targeted_only': True,
            },
        },
    }

    offenders, warnings = check_module_layout.module_layout_runtime.collect_results(
        tmp_path,
        schema,
        [alpha_file.resolve()],
        [],
        check_file_fn=lambda *args, **kwargs: ([], []),
    )

    assert warnings == []
    assert offenders == [
        (
            (tmp_path / 'packages' / 'demo').resolve(),
            [
                (
                    'Directory "packages/demo" exposes 3 public sibling modules at one level '
                    '(alpha, beta, gamma); compress the flat surface by moving cohesive concepts '
                    'into semantic subpackages/subdirectories and keep this layer thin'
                )
            ],
        )
    ]


def test_collect_results_reports_closed_directory_boundary_violation(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    alpha_file = write_text_fixture(tmp_path / 'packages' / 'demo' / 'alpha.py', 'VALUE = 1\n')
    write_text_fixture(tmp_path / 'packages' / 'demo' / '__init__.py', '"""Boundary."""\n')
    schema = {
        'targets': [
            {'paths': ['packages/**/__init__.py'], 'context': 'package_boundary'},
            {'paths': ['packages/**/*.py'], 'context': 'library'},
        ],
        'namespace_families': {
            'contexts': ['library'],
            'targeted_only': True,
            'flat_directories': {
                'contexts': ['library'],
                'min_module_count': 8,
                'level': 'error',
                'public_only': True,
                'targeted_only': True,
                'closed_directories': [{'path_suffix': 'packages/demo'}],
            },
        },
    }

    offenders, warnings = check_module_layout.module_layout_runtime.collect_results(
        tmp_path,
        schema,
        [alpha_file.resolve()],
        [],
        check_file_fn=lambda *args, **kwargs: ([], []),
    )

    assert warnings == []
    assert offenders == [
        (
            (tmp_path / 'packages' / 'demo').resolve(),
            [
                (
                    'Package root "packages/demo" is governed as a boundary-only namespace and '
                    'cannot expose 1 public sibling modules at one level (alpha); move '
                    'implementation into semantic subpackages/subdirectories and keep this layer '
                    'declarative'
                )
            ],
        )
    ]


def test_run_emits_error_when_schema_is_not_a_json_object(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)
    schema_path = write_text_fixture(
        tmp_path / 'rules' / 'lint' / 'module_layout.schema.json', '[]\n'
    )

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_module_layout, 'prepare_cli_args', _prepare_cli_args, raising=False)
    monkeypatch.setattr(check_module_layout, 'configure_pycache_prefix', lambda root: None)
    monkeypatch.setattr(check_module_layout, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_module_layout, 'SCHEMA_PATH', schema_path)

    exit_code = _run_module_layout()

    assert exit_code == 2
    assert messages == [
        'Module layout error: schema must be a JSON object: rules/lint/module_layout.schema.json.'
    ]


def test_run_fails_when_module_layout_findings_exist(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    messages = capture_lines(monkeypatch)
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_module_layout, 'prepare_cli_args', _prepare_cli_args, raising=False)
    monkeypatch.setattr(check_module_layout, 'configure_pycache_prefix', lambda root: None)
    monkeypatch.setattr(check_module_layout, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_module_layout, 'runtime_load_schema', lambda path, root=None: {})
    monkeypatch.setattr(
        check_module_layout.module_layout_runtime, 'full_scan_allowed', lambda: True
    )
    monkeypatch.setattr(
        check_module_layout.module_layout_runtime,
        'resolve_targets',
        lambda root, schema: [
            tmp_path
            / 'packages'
            / 'di-effect-tooling'
            / 'src'
            / 'di_effect_tooling'
            / 'repo'
            / 'policy'
            / 'checks'
            / 'command_surfaces'
            / 'demo.py'
        ],
    )
    monkeypatch.setattr(
        check_module_layout.module_layout_runtime,
        'collect_results',
        lambda root, schema, target_files, targets, check_file_fn=None: (
            [
                (
                    tmp_path
                    / 'packages'
                    / 'di-effect-tooling'
                    / 'src'
                    / 'di_effect_tooling'
                    / 'repo'
                    / 'policy'
                    / 'checks'
                    / 'command_surfaces'
                    / 'demo.py',
                    ['Module exceeds soft size threshold for script: 810 > 800 non-empty lines'],
                )
            ],
            [],
        ),
    )

    exit_code = _run_module_layout()
    output = capsys.readouterr().out

    assert exit_code == 1
    assert 'Module Layout' in output
    assert 'failed' in output
    assert 'Module exceeds soft size threshold' in output

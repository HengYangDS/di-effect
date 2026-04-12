"""Tests for remaining check command-kernel wrappers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.checks import check_adr_metadata
from scripts.checks import check_cli_completions
from scripts.checks import check_cli_config
from scripts.checks import check_cli_framework
from scripts.checks import check_cli_smoke
from scripts.checks import check_commit_messages
from scripts.checks import check_diff_coverage
from scripts.checks import check_doc_anchors
from scripts.checks import check_doc_contracts
from scripts.checks import check_doc_depth
from scripts.checks import check_doc_filename_casing
from scripts.checks import check_doc_heading_numbering
from scripts.checks import check_doc_naming
from scripts.checks import check_doc_orphan
from scripts.checks import check_doc_path_guidance
from scripts.checks import check_doc_registry
from scripts.checks import check_doc_registry_completeness
from scripts.checks import check_doc_sidecars
from scripts.checks import check_doc_uniqueness
from scripts.checks import check_format_selection
from scripts.checks import check_guidelines_links
from scripts.checks import check_machine_doc_schema
from scripts.checks import check_markdown_format_idempotence
from scripts.checks import check_mermaid_label_len
from scripts.checks import check_no_cjk
from scripts.checks import check_no_shims_or_deprecated
from scripts.checks import check_optional_dependencies
from scripts.checks import check_optional_extras
from scripts.checks import check_py36_compat
from scripts.checks import check_pyproject_layout
from scripts.checks import check_quality_tooling_inventory
from scripts.checks import check_ssot_metadata
from scripts.checks import check_stable_path_integrity
from scripts.checks import check_superseded_adr_refs
from scripts.checks import check_typevar_imports
from scripts.checks import check_version_history
from scripts.checks import validate_policy_registry

# ============================================================================
# Test Data
# ============================================================================

CHECK_CASES = (
    (
        check_adr_metadata,
        {'paths': [Path('docs/adr')]},
        {'paths': [Path('docs/adr')]},
        True,
        (),
    ),
    (
        check_cli_config,
        {},
        {},
        False,
        (),
    ),
    (
        check_cli_completions,
        {
            'output_dir': 'dist/completions',
            'shells': ['bash'],
            'paths': [Path('scripts/run')],
            'cache': True,
            'cache_path': '.cache/cli-completions.json',
        },
        {
            'output_dir': 'dist/completions',
            'shells': ['bash'],
            'paths': [Path('scripts/run')],
            'cache': True,
            'cache_path': '.cache/cli-completions.json',
        },
        True,
        (),
    ),
    (
        check_cli_framework,
        {'root': '.', 'paths': ['scripts', 'packages']},
        {'root': '.', 'paths': ['scripts', 'packages']},
        True,
        (),
    ),
    (
        check_cli_smoke,
        {
            'verbose': True,
            'jobs': 4,
            'timeout': 12.5,
            'check_version': False,
            'cache': True,
            'cache_path': '.cache/cli-smoke.json',
            'paths': [Path('scripts/run')],
        },
        {
            'verbose': True,
            'jobs': 4,
            'timeout': 12.5,
            'check_version': False,
            'cache': True,
            'cache_path': '.cache/cli-smoke.json',
            'paths': [Path('scripts/run')],
        },
        True,
        (),
    ),
    (
        check_commit_messages,
        {'range_value': 'HEAD~3..HEAD'},
        {'range_value': 'HEAD~3..HEAD'},
        False,
        ('HEAD~3..HEAD',),
    ),
    (
        check_diff_coverage,
        {
            'coverage_json': 'reports/coverage.json',
            'base': 'origin/dev',
            'head': 'HEAD',
            'fail_under': 90.0,
            'show_missing': True,
        },
        {
            'coverage_json': 'reports/coverage.json',
            'base': 'origin/dev',
            'head': 'HEAD',
            'fail_under': 90.0,
            'show_missing': True,
        },
        True,
        (),
    ),
    (
        check_doc_anchors,
        {
            'root': 'docs',
            'include_archives': True,
            'include_translation_backup': True,
            'exclude_dirs': 'archives,tmp',
            'only_readmes': True,
            'redirects': 'docs/_meta/redirects.toml',
            'paths': [Path('docs/guide.md')],
        },
        {
            'root': 'docs',
            'include_archives': True,
            'include_translation_backup': True,
            'exclude_dirs': 'archives,tmp',
            'only_readmes': True,
            'redirects': 'docs/_meta/redirects.toml',
            'paths': [Path('docs/guide.md')],
        },
        True,
        (),
    ),
    (
        check_doc_contracts,
        {
            'root': '.',
            'contracts': 'docs/_meta/contracts.toml',
            'warn_only': True,
            'paths': [Path('docs/guide.md')],
        },
        {
            'root': '.',
            'contracts': 'docs/_meta/contracts.toml',
            'warn_only': True,
            'paths': [Path('docs/guide.md')],
        },
        True,
        (),
    ),
    (
        check_doc_filename_casing,
        {'root': '.', 'paths': [Path('docs/MyDoc.md')]},
        {'root': '.', 'paths': [Path('docs/MyDoc.md')]},
        True,
        (),
    ),
    (
        check_doc_depth,
        {'root': 'docs', 'max_depth': 4},
        {'root': 'docs', 'max_depth': 4},
        True,
        (),
    ),
    (
        check_doc_heading_numbering,
        {'root': '.'},
        {'root': '.'},
        True,
        (),
    ),
    (
        check_doc_naming,
        {'root': 'docs', 'paths': [Path('docs/guide.md')]},
        {'root': 'docs', 'paths': [Path('docs/guide.md')]},
        True,
        (),
    ),
    (
        check_doc_orphan,
        {'registry': 'docs/_meta/registry.toml', 'zones': ['docs', 'rules']},
        {'registry': 'docs/_meta/registry.toml', 'zones': ['docs', 'rules']},
        True,
        (),
    ),
    (
        check_doc_path_guidance,
        {'paths': [Path('docs/guide.md')]},
        {'paths': [Path('docs/guide.md')]},
        True,
        (),
    ),
    (
        check_doc_registry,
        {
            'root': 'docs',
            'registry': 'docs/_meta/registry.toml',
            'paths': [Path('docs/guide.md')],
        },
        {
            'root': 'docs',
            'registry': 'docs/_meta/registry.toml',
            'paths': [Path('docs/guide.md')],
        },
        True,
        (),
    ),
    (
        check_doc_registry_completeness,
        {'registry': 'docs/_meta/registry.toml'},
        {'registry': 'docs/_meta/registry.toml'},
        True,
        (),
    ),
    (
        check_doc_sidecars,
        {'registry': 'docs/_meta/registry.toml'},
        {'registry': 'docs/_meta/registry.toml'},
        True,
        (),
    ),
    (
        check_doc_uniqueness,
        {
            'root': 'docs',
            'threshold': 0.9,
            'warn_only': True,
            'max_pairs': 10,
            'paths': [Path('docs/guide.md')],
        },
        {
            'root': 'docs',
            'threshold': 0.9,
            'warn_only': True,
            'max_pairs': 10,
            'paths': [Path('docs/guide.md')],
        },
        True,
        (),
    ),
    (
        check_format_selection,
        {'changed_only': True, 'base': 'origin/dev', 'head': 'HEAD'},
        {'changed_only': True, 'base': 'origin/dev', 'head': 'HEAD'},
        True,
        (),
    ),
    (
        check_guidelines_links,
        {'paths': [Path('README.md')], 'root': '.', 'include_var': False},
        {'paths': [Path('README.md')], 'root': '.', 'include_var': False},
        True,
        (),
    ),
    (
        check_machine_doc_schema,
        {
            'registry': 'docs/_meta/registry.toml',
            'schema_dir': 'resources/schema/docos',
        },
        {
            'registry': 'docs/_meta/registry.toml',
            'schema_dir': 'resources/schema/docos',
        },
        True,
        (),
    ),
    (
        check_markdown_format_idempotence,
        {'paths': [Path('docs/guide.md')]},
        {'paths': [Path('docs/guide.md')]},
        True,
        (),
    ),
    (
        check_mermaid_label_len,
        {'root': '.', 'max_len': 18, 'paths': [Path('docs/guide.md')]},
        {'root': '.', 'max_len': 18, 'paths': [Path('docs/guide.md')]},
        True,
        (),
    ),
    (
        check_no_cjk,
        {'paths': [Path('docs/guide.md')]},
        {'paths': [Path('docs/guide.md')]},
        True,
        (),
    ),
    (
        check_no_shims_or_deprecated,
        {
            'changed_only': False,
            'base': 'origin/dev',
            'head': 'HEAD',
            'include_tests': True,
        },
        {
            'changed_only': False,
            'base': 'origin/dev',
            'head': 'HEAD',
            'include_tests': True,
        },
        True,
        (),
    ),
    (
        check_optional_dependencies,
        {'verbose': True},
        {'verbose': True},
        True,
        (),
    ),
    (
        check_optional_extras,
        {'root': '.'},
        {'root': '.'},
        True,
        (),
    ),
    (
        check_py36_compat,
        {
            'paths': [Path('packages/demo/module.py')],
            'changed_only': True,
            'base': 'origin/dev',
            'head': 'HEAD',
        },
        {
            'paths': [Path('packages/demo/module.py')],
            'changed_only': True,
            'base': 'origin/dev',
            'head': 'HEAD',
        },
        True,
        (),
    ),
    (
        check_pyproject_layout,
        {'package': ['di-effect-core']},
        {'package': ['di-effect-core']},
        True,
        (),
    ),
    (
        check_quality_tooling_inventory,
        {
            'inventory': 'docs/_meta/quality_inventory.json',
            'max_uncovered_checks': 2,
            'max_uncovered_runs': 1,
            'warn_only': True,
        },
        {
            'inventory': 'docs/_meta/quality_inventory.json',
            'max_uncovered_checks': 2,
            'max_uncovered_runs': 1,
            'warn_only': True,
        },
        True,
        (),
    ),
    (
        check_stable_path_integrity,
        {'stable_paths': 'docs/_meta/stable_paths.toml'},
        {'stable_paths': 'docs/_meta/stable_paths.toml'},
        True,
        (),
    ),
    (
        check_ssot_metadata,
        {
            'paths': [Path('docs/guide.md')],
            'base': 'origin/dev',
            'head': 'HEAD',
            'scan_all': True,
            'warn_only': True,
        },
        {
            'paths': [Path('docs/guide.md')],
            'base': 'origin/dev',
            'head': 'HEAD',
            'scan_all': True,
            'warn_only': True,
        },
        True,
        (),
    ),
    (
        check_superseded_adr_refs,
        {
            'root': 'docs',
            'index': 'docs/adr/adr-index.md',
            'paths': [Path('docs/guide.md')],
        },
        {
            'root': 'docs',
            'index': 'docs/adr/adr-index.md',
            'paths': [Path('docs/guide.md')],
        },
        True,
        (),
    ),
    (
        check_typevar_imports,
        {'paths': ['packages/demo']},
        {'paths': ['packages/demo']},
        False,
        (['packages/demo'],),
    ),
    (
        check_version_history,
        {'paths': [Path('docs/guide.md')]},
        {'paths': [Path('docs/guide.md')]},
        True,
        (),
    ),
    (
        validate_policy_registry,
        {'path': 'docs/_meta/policy_registry.toml'},
        {'path': 'docs/_meta/policy_registry.toml'},
        False,
        ('docs/_meta/policy_registry.toml',),
    ),
)


def _retired_entrypoint_token() -> str:
    return ''.join(('apply_', 'cli_', 'options('))


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(
    ('module', 'run_kwargs', 'expected_fields', 'dispatch_namespace', 'expected_run_args'),
    CHECK_CASES,
)
def test_run_prepares_cli_args_before_dispatch_residual(
    monkeypatch,
    module,
    run_kwargs: dict,
    expected_fields: dict,
    dispatch_namespace: bool,
    expected_run_args: tuple,
) -> None:
    calls = {}
    ctx = SimpleNamespace()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        payload = {
            key: value
            for key, value in kwargs.items()
            if key
            not in {'config_path', 'config_section', 'log_json', 'script_path', 'applied_attr'}
        }
        return SimpleNamespace(**payload)

    def _fake_run(*args, **kwargs):
        calls['run_call_args'] = args
        calls['run_call_kwargs'] = kwargs
        return 23

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(module, '_run', _fake_run)

    code = module.run(
        ctx=ctx,
        config_path='config.toml',
        config_section='tools.checks',
        log_json=True,
        **run_kwargs,
    )

    assert code == 23
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs']['config_path'] == 'config.toml'
    assert calls['prepare_kwargs']['config_section'] == 'tools.checks'
    assert calls['prepare_kwargs']['log_json'] is True
    assert calls['prepare_kwargs']['script_path'] == Path(module.__file__)
    for field, value in expected_fields.items():
        assert calls['prepare_kwargs'][field] == value
    if dispatch_namespace:
        args = calls['run_call_args'][0]
        for field, value in expected_fields.items():
            assert getattr(args, field) == value
        assert calls['run_call_args'][1:] == expected_run_args
    else:
        assert calls['run_call_args'] == expected_run_args
    assert calls['run_call_kwargs'] == {}


@pytest.mark.parametrize('module', tuple(case[0] for case in CHECK_CASES))
def test_main_delegates_to_run_app_residual(monkeypatch, module) -> None:
    monkeypatch.setattr(module, 'run_app', lambda *_args, **_kwargs: 9)

    assert module.main() == 9


def test_scripts_checks_do_not_use_retired_entrypoint_residual() -> None:
    root = Path(__file__).resolve().parents[3]
    offenders = []
    token = _retired_entrypoint_token()

    for path in sorted((root / 'scripts' / 'checks').rglob('*.py')):
        if token in path.read_text(encoding='utf-8'):
            offenders.append(path.relative_to(root).as_posix())

    assert offenders == []

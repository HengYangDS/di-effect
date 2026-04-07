"""Tests for module-layout policy helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.module_layout.context as module_layout_context
import di_effect_tooling.repo.module_layout.docstrings as module_layout_docstrings
import di_effect_tooling.repo.module_layout.targets as module_layout_targets

# ============================================================================
# Helpers
# ============================================================================


def _policy() -> dict:
    """Build a compact module-layout policy for unit tests."""
    return {
        'contexts': {
            'library': {
                'helper_section': 'Private Helpers',
                'helpers_private_only': True,
                'definition_docstrings': 'public-only',
                'size_limits': {
                    'soft': 600,
                    'hard': 900,
                    'soft_level': 'error',
                    'hard_level': 'error',
                },
                'split_triggers': {
                    'max_exports': 12,
                    'max_public_classes': 2,
                    'max_public_functions': 8,
                    'level': 'error',
                },
                'allowed_top_level_calls': [],
                'promote_to_context_on_main_guard': 'entrypoint',
            },
            'entrypoint': {
                'helper_section': 'Helpers',
                'helpers_private_only': True,
                'definition_docstrings': 'all',
                'size_limits': {
                    'soft': 800,
                    'hard': 1200,
                    'soft_level': 'error',
                    'hard_level': 'error',
                },
                'split_triggers': {
                    'max_exports': 12,
                    'max_public_classes': 2,
                    'max_public_functions': 8,
                    'level': 'error',
                },
                'allowed_top_level_calls': ['configure_pycache_prefix'],
            },
            'cli_aggregator': {
                'helper_section': 'Helpers',
                'helpers_private_only': True,
                'definition_docstrings': 'all',
                'size_limits': {
                    'soft': 2600,
                    'hard': 3200,
                    'soft_level': 'error',
                    'hard_level': 'error',
                },
                'split_triggers': {
                    'max_exports': 12,
                    'max_public_classes': 2,
                    'max_public_functions': 12,
                    'level': 'error',
                },
                'allowed_top_level_calls': ['configure_pycache_prefix'],
            },
            'checker_engine': {
                'helper_section': 'Helpers',
                'helpers_private_only': True,
                'definition_docstrings': 'all',
                'size_limits': {
                    'soft': 1800,
                    'hard': 2200,
                    'soft_level': 'error',
                    'hard_level': 'error',
                },
                'split_triggers': {
                    'max_exports': 12,
                    'max_public_classes': 2,
                    'max_public_functions': 8,
                    'level': 'error',
                },
                'allowed_top_level_calls': ['configure_pycache_prefix'],
            },
            'script': {
                'helper_section': 'Helpers',
                'helpers_private_only': True,
                'definition_docstrings': 'all',
                'size_limits': {
                    'soft': 800,
                    'hard': 1200,
                    'soft_level': 'error',
                    'hard_level': 'error',
                },
                'split_triggers': {
                    'max_exports': 12,
                    'max_public_classes': 2,
                    'max_public_functions': 8,
                    'level': 'error',
                },
                'allowed_top_level_calls': ['configure_pycache_prefix'],
            },
            'script_shared': {
                'helper_section': 'Helpers',
                'helpers_private_only': True,
                'definition_docstrings': 'all',
                'size_limits': {
                    'soft': 800,
                    'hard': 1200,
                    'soft_level': 'error',
                    'hard_level': 'error',
                },
                'split_triggers': {
                    'max_exports': 12,
                    'max_public_classes': 2,
                    'max_public_functions': 8,
                    'level': 'error',
                },
                'allowed_top_level_calls': ['configure_pycache_prefix'],
            },
            'test': {
                'helper_section': 'Helpers',
                'helpers_private_only': False,
                'definition_docstrings': 'none',
                'size_limits': {
                    'soft': 800,
                    'hard': 1200,
                    'soft_level': 'error',
                    'hard_level': 'error',
                },
                'allowed_top_level_calls': [],
            },
            'scenario_suite': {
                'helper_section': 'Helpers',
                'helpers_private_only': False,
                'definition_docstrings': 'none',
                'size_limits': {
                    'soft': 1500,
                    'hard': 1800,
                    'soft_level': 'error',
                    'hard_level': 'error',
                },
                'allowed_top_level_calls': [],
            },
        },
        'targets': [
            {
                'paths': ['packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py'],
                'context': 'cli_aggregator',
            },
            {'paths': ['packages/**/*.py'], 'context': 'library'},
            {'paths': ['scripts/checks/check_module_layout.py'], 'context': 'checker_engine'},
            {
                'paths': ['scripts/run/doc_checks_plan.py'],
                'context': 'script_shared',
            },
            {'paths': ['scripts/**/*.py'], 'context': 'script'},
            {
                'paths': ['conftest.py', 'sitecustomize.py', 'docs/conf.py'],
                'context': 'entrypoint',
            },
            {
                'paths': [
                    '.githooks/pre-commit',
                ],
                'context': 'entrypoint',
                'require_python_shebang': True,
            },
            {
                'paths': ['tests/unit/di_effect_tooling/test_mcp_cli.py'],
                'context': 'scenario_suite',
            },
            {'paths': ['tests/**/*.py'], 'context': 'test'},
            {'paths': ['.githooks/*.py'], 'context': 'library'},
        ],
        'top_level_call_exceptions': [
            {'paths': ['sitecustomize.py'], 'calls': ['_run_startup']},
            {'paths': ['docs/conf.py'], 'calls': ['warnings.filterwarnings']},
        ],
    }


def _write(path: Path, text: str) -> Path:
    """Write one UTF-8 text file and return the path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return path


# ============================================================================
# Tests
# ============================================================================


def test_resolve_module_layout_context_supports_repo_wide_special_cases(tmp_path):
    root = tmp_path
    package_file = _write(root / 'packages' / 'demo' / 'api.py', 'VALUE = 1\n')
    script_file = _write(root / 'scripts' / 'demo.py', 'VALUE = 1\n')
    shared_script_file = _write(root / 'scripts' / 'run' / 'doc_checks_plan.py', 'VALUE = 1\n')
    hook_file = _write(root / '.githooks' / 'pre-commit', '#!/usr/bin/env python\n')
    helper_file = _write(root / '.githooks' / '_repo_env.py', 'VALUE = 1\n')
    conftest_file = _write(root / 'conftest.py', '#!/usr/bin/env python\n')
    docs_file = _write(root / 'docs' / 'conf.py', '#!/usr/bin/env python\n')
    test_file = _write(
        root / 'tests' / 'unit' / 'scripts' / 'test_demo.py',
        'def test_ok():\n    assert True\n',
    )
    policy = _policy()

    assert (
        module_layout_targets.resolve_module_layout_context(root, package_file, policy) == 'library'
    )
    assert (
        module_layout_targets.resolve_module_layout_context(root, script_file, policy) == 'script'
    )
    assert (
        module_layout_targets.resolve_module_layout_context(root, shared_script_file, policy)
        == 'script_shared'
    )
    assert (
        module_layout_targets.resolve_module_layout_context(root, hook_file, policy) == 'entrypoint'
    )
    assert (
        module_layout_targets.resolve_module_layout_context(root, helper_file, policy) == 'library'
    )
    assert (
        module_layout_targets.resolve_module_layout_context(root, conftest_file, policy)
        == 'entrypoint'
    )
    assert (
        module_layout_targets.resolve_module_layout_context(root, docs_file, policy) == 'entrypoint'
    )
    assert module_layout_targets.resolve_module_layout_context(root, test_file, policy) == 'test'


def test_iter_module_layout_target_files_includes_no_extension_hooks(tmp_path):
    root = tmp_path
    package_file = _write(root / 'packages' / 'demo.py', 'VALUE = 1\n')
    hook_file = _write(root / '.githooks' / 'pre-commit', '#!/usr/bin/env python\n')
    docs_file = _write(root / 'docs' / 'conf.py', '#!/usr/bin/env python\n')
    _write(root / 'README.md', '# demo\n')

    targets = module_layout_targets.iter_module_layout_target_files(root, _policy())

    assert targets == [hook_file.resolve(), docs_file.resolve(), package_file.resolve()]


def test_glob_pattern_to_regex_accepts_py36_style_escaped_slashes(monkeypatch):
    escape = module_layout_targets.re.escape

    def _py36_escape(value: str) -> str:
        if value == 'packages/**/*.py':
            return r'packages\/\*\*\/\*\.py'
        return escape(value)

    monkeypatch.setattr(module_layout_targets.re, 'escape', _py36_escape)

    assert module_layout_targets._matches_any_pattern(  # noqa: SLF001
        'packages/demo.py',
        ('packages/**/*.py',),
    )


def test_explicit_target_rules_override_generic_package_and_test_contexts(tmp_path):
    root = tmp_path
    cli_file = _write(
        root / 'packages' / 'di-effect-tooling' / 'src' / 'di_effect_tooling' / 'mcp' / 'cli.py',
        'VALUE = 1\n',
    )
    checker_file = _write(
        root / 'scripts' / 'checks' / 'check_module_layout.py',
        'VALUE = 1\n',
    )
    shared_script_file = _write(
        root / 'scripts' / 'run' / 'doc_checks_plan.py',
        'VALUE = 1\n',
    )
    scenario_file = _write(
        root / 'tests' / 'unit' / 'di_effect_tooling' / 'test_mcp_cli.py',
        'VALUE = 1\n',
    )
    policy = _policy()

    assert module_layout_targets.resolve_module_layout_context(root, cli_file, policy) == (
        'cli_aggregator'
    )
    assert module_layout_targets.resolve_module_layout_context(root, checker_file, policy) == (
        'checker_engine'
    )
    assert module_layout_targets.resolve_module_layout_context(
        root, shared_script_file, policy
    ) == ('script_shared')
    assert module_layout_targets.resolve_module_layout_context(root, scenario_file, policy) == (
        'scenario_suite'
    )


def test_policy_helpers_return_limits_and_path_specific_exceptions():
    policy = _policy()
    root = Path('C:/repo').resolve()
    docs_file = (root / 'docs' / 'conf.py').resolve()
    sitecustomize_file = (root / 'sitecustomize.py').resolve()

    assert module_layout_context.helper_section_for_context(policy, 'library') == 'Private Helpers'
    assert module_layout_docstrings.context_definition_docstrings(policy, 'library') == (
        'public-only'
    )
    assert module_layout_docstrings.context_definition_docstrings(policy, 'scenario_suite') == (
        'none'
    )
    assert module_layout_context.helper_section_for_context(policy, 'script_shared') == 'Helpers'
    assert module_layout_context.context_helpers_private_only(policy, 'test') is False
    assert module_layout_context.context_size_limits(policy, 'entrypoint') == (800, 1200)
    assert module_layout_context.context_size_levels(policy, 'entrypoint') == ('error', 'error')
    assert module_layout_context.context_split_trigger_limits(policy, 'entrypoint') == (12, 2, 8)
    assert module_layout_context.context_split_trigger_level(policy, 'entrypoint') == 'error'
    assert module_layout_context.context_allowed_top_level_calls(policy, 'entrypoint') == (
        'configure_pycache_prefix',
    )
    assert module_layout_targets.path_allowed_top_level_calls(root, docs_file, policy) == (
        'warnings.filterwarnings',
    )
    assert module_layout_targets.path_allowed_top_level_calls(root, sitecustomize_file, policy) == (
        '_run_startup',
    )

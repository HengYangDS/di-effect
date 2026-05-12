"""Tests for the docs-governance family command wrapper."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from typer.testing import CliRunner

import di_effect_tooling.docs.checks.commands.governance as module
from tests._cli_output import invoke_with_stable_terminal
from tests._cli_output import unwrapped_plain_output
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app
from tests.unit.di_effect_tooling.support.command_kernel import assert_run_passes_explicit_runner
from tests.unit.di_effect_tooling.support.command_kernel import (
    assert_run_prepares_cli_args_before_dispatch,
)

# ============================================================================
# Test Data
# ============================================================================

CASES = (
    (
        '_filename_casing',
        {
            'root': '.',
            'paths': [Path('docs/MyDoc.md')],
        },
        {
            'root': '.',
            'paths': [Path('docs/MyDoc.md')],
        },
        'governance_filename_casing.run',
    ),
    (
        '_naming',
        {
            'root': 'docs',
            'paths': [Path('docs/guide.md')],
        },
        {
            'root': 'docs',
            'paths': [Path('docs/guide.md')],
        },
        'governance_naming.run',
    ),
    (
        '_path_guidance',
        {
            'paths': [Path('README.md')],
        },
        {
            'paths': [Path('README.md')],
        },
        'governance_path_guidance.run',
    ),
    (
        '_contracts',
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
        'governance_contracts.run',
    ),
    (
        '_guidelines_links',
        {
            'paths': [Path('README.md')],
            'root': '.',
            'include_var': False,
        },
        {
            'paths': [Path('README.md')],
            'root': '.',
            'include_var': False,
        },
        'governance_guidelines_links.run',
    ),
    (
        '_redirect_mapping_duplication',
        {
            'changed_only': True,
            'base': 'origin/dev',
            'head': 'HEAD',
            'redirects': 'docs/_meta/redirects.toml',
            'paths': ['docs/demo.md'],
        },
        {
            'changed_only': True,
            'base': 'origin/dev',
            'head': 'HEAD',
            'redirects': 'docs/_meta/redirects.toml',
            'paths': ['docs/demo.md'],
        },
        'governance_redirect_mapping_duplication.run',
    ),
    (
        '_registry_completeness',
        {
            'registry': 'docs/_meta/registry.toml',
        },
        {
            'registry': 'docs/_meta/registry.toml',
        },
        'governance_registry_completeness.run',
    ),
    (
        '_registry_orphans',
        {
            'registry': 'docs/_meta/registry.toml',
            'zones': ['docs', 'rules'],
        },
        {
            'registry': 'docs/_meta/registry.toml',
            'zones': ['docs', 'rules'],
        },
        'governance_registry_orphans.run',
    ),
    (
        '_registry_validation',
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
        'governance_registry_validation.run',
    ),
    (
        '_machine_doc_schema',
        {
            'registry': 'docs/_meta/registry.toml',
            'schema_dir': 'resources/schema/docos',
        },
        {
            'registry': 'docs/_meta/registry.toml',
            'schema_dir': 'resources/schema/docos',
        },
        'governance_machine_doc_schema.run',
    ),
    (
        '_active_doc_links',
        {
            'paths': [Path('docs/guides/reference/spec-workflow.md')],
        },
        {
            'paths': [Path('docs/guides/reference/spec-workflow.md')],
        },
        'governance_active_doc_links.run',
    ),
)

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(
    ('command_attr', 'run_kwargs', 'expected_fields', 'dispatch_attr'),
    CASES,
)
def test_run_prepares_cli_args_before_dispatch(
    monkeypatch: pytest.MonkeyPatch,
    command_attr: str,
    run_kwargs: dict,
    expected_fields: dict,
    dispatch_attr: str,
) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        command_attr=command_attr,
        run_kwargs=run_kwargs,
        expected_fields=expected_fields,
        dispatch_attr=dispatch_attr,
    )


@pytest.mark.parametrize(
    ('command_attr', 'run_kwargs', 'expected_fields', 'runner_attr'),
    CASES,
)
def test_run_passes_explicit_runtime_runner(
    monkeypatch: pytest.MonkeyPatch,
    command_attr: str,
    run_kwargs: dict,
    expected_fields: dict,
    runner_attr: str,
) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        command_attr=command_attr,
        run_kwargs=run_kwargs,
        expected_fields=expected_fields,
        runner_attr=runner_attr,
    )


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)


def test_redirect_mapping_duplication_help_uses_family_cli() -> None:
    result = invoke_with_stable_terminal(
        CliRunner(),
        module.app,
        ['redirect-mapping-duplication', '--help'],
    )

    assert result.exit_code == 0
    output = unwrapped_plain_output(result.output)
    assert 'Usage: root redirect-mapping-duplication' in output
    assert 'Run the redirect-mapping duplication check.' in output


def test_redirect_mapping_duplication_requires_base_value() -> None:
    result = invoke_with_stable_terminal(
        CliRunner(),
        module.app,
        ['redirect-mapping-duplication', '--base'],
    )

    assert result.exit_code == 2
    assert "Option '--base' requires an argument." in unwrapped_plain_output(result.output)

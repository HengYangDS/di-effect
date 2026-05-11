"""Tests for docs-check entrypoint command-kernel wiring."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.checks.cli.fast as run_doc_checks_fast
import di_effect_tooling.docs.checks.cli.run as docs_checks_main
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app
from tests.unit.di_effect_tooling.support.command_kernel import assert_run_passes_explicit_runner
from tests.unit.di_effect_tooling.support.command_kernel import (
    assert_run_prepares_cli_args_before_dispatch,
)

# ============================================================================
# Test Data
# ============================================================================

RUN_CASES = (
    (
        docs_checks_main,
        {
            'markdown_root': 'docs',
            'mermaid_jobs': 4,
            'mermaid_cache': True,
            'mermaid_config': '.config/lint/markdown/mermaid.json',
            'doc_jobs': 2,
            'skip_ssot': True,
            'skip_docs_linkcheck': False,
            'docs_linkcheck_output': 'var/artifacts/docs/linkcheck',
            'verbose_output': True,
            'paths': [Path('docs/readme.md')],
            'evidence_dir': 'var/evidence/doc-checks',
            'evidence_tag': 'smoke',
        },
        {
            'markdown_root': 'docs',
            'mermaid_jobs': 4,
            'mermaid_cache': True,
            'mermaid_config': '.config/lint/markdown/mermaid.json',
            'doc_jobs': 2,
            'skip_ssot': True,
            'skip_docs_linkcheck': False,
            'docs_linkcheck_output': 'var/artifacts/docs/linkcheck',
            'verbose_output': True,
            'paths': [Path('docs/readme.md')],
            'evidence_dir': 'var/evidence/doc-checks',
            'evidence_tag': 'smoke',
        },
        'run_doc_checks',
    ),
    (
        run_doc_checks_fast,
        {
            'paths': [Path('docs/readme.md')],
            'base': 'origin/dev',
            'head': 'HEAD',
            'doc_jobs': 2,
            'jobs': 4,
            'mermaid_jobs': 3,
            'mermaid_cache': True,
            'mermaid_config': '.config/lint/markdown/mermaid.json',
            'auto_optimize': True,
        },
        {
            'paths': [Path('docs/readme.md')],
            'base': 'origin/dev',
            'head': 'HEAD',
            'doc_jobs': 2,
            'jobs': 4,
            'mermaid_jobs': 3,
            'mermaid_cache': True,
            'mermaid_config': '.config/lint/markdown/mermaid.json',
            'auto_optimize': True,
        },
        'run_fast_doc_checks',
    ),
)

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(('module', 'run_kwargs', 'expected_fields', 'dispatch_attr'), RUN_CASES)
def test_run_prepares_cli_args_before_dispatch(
    monkeypatch: pytest.MonkeyPatch,
    module: object,
    run_kwargs: dict,
    expected_fields: dict,
    dispatch_attr: str,
) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        run_kwargs=run_kwargs,
        expected_fields=expected_fields,
        dispatch_attr=dispatch_attr,
    )


@pytest.mark.parametrize(('module', 'run_kwargs', 'expected_fields', 'dispatch_attr'), RUN_CASES)
def test_run_passes_explicit_runtime_runner(
    monkeypatch: pytest.MonkeyPatch,
    module: object,
    run_kwargs: dict,
    expected_fields: dict,
    dispatch_attr: str,
) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        run_kwargs=run_kwargs,
        expected_fields=expected_fields,
        runner_attr=dispatch_attr,
    )


@pytest.mark.parametrize('module', tuple(case[0] for case in RUN_CASES))
def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch, module: object) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)

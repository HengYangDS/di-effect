"""Tests for docs-build command-kernel wiring."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.cli.build as docs_build_main
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app
from tests.unit.di_effect_tooling.support.command_kernel import assert_run_passes_explicit_runner
from tests.unit.di_effect_tooling.support.command_kernel import (
    assert_run_prepares_cli_args_before_dispatch,
)

# ============================================================================
# Tests
# ============================================================================


def test_run_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        docs_build_main,
        run_kwargs={
            'builder': 'dirhtml',
            'source_dir': 'docs',
            'output_dir': 'var/docs/html',
            'doctree_dir': 'var/docs/doctrees',
            'copy_source': True,
            'no_ssot_counts': True,
            'verbose_output': True,
            'evidence_dir': 'var/evidence/docs',
            'evidence_tag': 'smoke',
        },
        expected_fields={
            'builder': 'dirhtml',
            'source_dir': 'docs',
            'output_dir': 'var/docs/html',
            'doctree_dir': 'var/docs/doctrees',
            'copy_source': True,
            'copy_source_is_default': True,
            'no_ssot_counts': True,
            'verbose_output': True,
            'evidence_dir': 'var/evidence/docs',
            'evidence_tag': 'smoke',
        },
        dispatch_attr='run_docs_build',
    )


def test_run_marks_config_copy_source_as_non_default(monkeypatch: pytest.MonkeyPatch) -> None:
    root = Path('/repo')
    monkeypatch.setattr(docs_build_main, 'repo_root', lambda: root)
    calls = assert_run_passes_explicit_runner(
        monkeypatch,
        docs_build_main,
        run_kwargs={
            'builder': 'html',
            'source_dir': 'docs',
            'output_dir': 'var/docs/html',
            'doctree_dir': 'var/docs/doctrees',
            'copy_source': True,
            'no_ssot_counts': False,
            'verbose_output': False,
            'evidence_dir': None,
            'evidence_tag': None,
        },
        expected_fields={
            'builder': 'html',
            'source_dir': 'docs',
            'output_dir': 'var/docs/html',
            'doctree_dir': 'var/docs/doctrees',
            'copy_source': True,
            'copy_source_is_default': True,
            'no_ssot_counts': False,
            'verbose_output': False,
            'evidence_dir': None,
            'evidence_tag': None,
        },
        runner_attr='run_docs_build',
        expected_runner_kwargs={'root': root},
    )
    prepared = calls['kwargs']['post_prepare'](
        TestNamespace(
            copy_source=True,
            copy_source_is_default=True,
            applied_sources={'copy_source': 'file'},
        )
    )

    assert prepared.copy_source_is_default is False


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, docs_build_main)

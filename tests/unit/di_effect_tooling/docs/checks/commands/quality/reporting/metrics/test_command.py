"""Tests for the documentation-metrics command-kernel wrapper."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.checks.commands.quality as module

# ============================================================================
# Tests
# ============================================================================


def test_main_passes_paths_and_json_flag_to_metrics_module(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    monkeypatch.setattr(
        module.doc_metrics_runtime,
        'run_doc_metrics',
        lambda *, paths, json_output: (
            captured.update(
                {
                    'paths': paths,
                    'json_output': json_output,
                }
            )
            or 23
        ),
    )

    exit_code = module.main(['doc-metrics', 'docs/guide.md', '--json', 'docs/other.md'])

    assert exit_code == 23
    assert captured == {
        'paths': [Path('docs/guide.md'), Path('docs/other.md')],
        'json_output': True,
    }

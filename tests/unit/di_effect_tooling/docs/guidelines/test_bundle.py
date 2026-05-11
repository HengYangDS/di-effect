"""Tests for di_effect_tooling.docs.guidelines.bundle."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.guidelines.bundle as module
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_run_syncs_bundle_projection(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    captured = {}
    output_path = tmp_path / 'var' / 'artifacts' / 'docs' / 'guidelines_bundle.md'

    monkeypatch.setattr(module, '_validate_sources', lambda _paths: None)
    monkeypatch.setattr(module, '_resolve_output_path', lambda _raw: output_path)
    monkeypatch.setattr(module, '_build_bundle', lambda _paths: '# Bundle\n')

    def _fake_projection(root: object, path: object, content: object, label: object = None) -> str:
        captured['root'] = root
        captured['path'] = path
        captured['content'] = content
        captured['label'] = label
        return 'projection'

    def _fake_run_artifact_sync(projections: object, **kwargs: object) -> int:
        captured['projections'] = projections
        captured['sync_kwargs'] = kwargs
        return 0

    monkeypatch.setattr(module, 'text_artifact_projection', _fake_projection)
    monkeypatch.setattr(module, 'run_artifact_sync', _fake_run_artifact_sync)

    code = module._run(TestNamespace(output_path=None, check=False))  # noqa: SLF001

    assert code == 0
    assert captured['root'] == module.REPO_ROOT
    assert captured['path'] == output_path
    assert captured['content'] == '# Bundle\n'
    assert captured['label'] == '15 sections'
    assert captured['projections'] == ['projection']
    assert captured['sync_kwargs']['check'] is False
    assert captured['sync_kwargs']['write_message'] == 'Generated {path} with {label}'


def test_shift_headings_ignores_fenced_code_blocks() -> None:
    source = '\n'.join(
        [
            '# Title',
            '',
            '```python',
            '# Section Header',
            '## Nested Header',
            '```',
            '',
            '## Prose Section',
        ]
    )

    shifted = module._shift_headings(source)  # noqa: SLF001

    assert shifted == '\n'.join(
        [
            '## Title',
            '',
            '```python',
            '# Section Header',
            '## Nested Header',
            '```',
            '',
            '### Prose Section',
        ]
    )

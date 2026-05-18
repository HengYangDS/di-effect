"""Tests for documentation uniqueness runtime policy handling."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_tooling.docs.quality.corpus.uniqueness as uniqueness_runtime
from tests._factories import write_text_fixture

# ============================================================================
# Tests
# ============================================================================


def test_run_applies_policy_path_filters(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    first = write_text_fixture(tmp_path / 'docs' / 'guide.md', '# Same\n\nBody\n')
    skipped = write_text_fixture(
        tmp_path / 'docs' / 'studies' / 'vendors' / 'dolphindb' / 'templates' / 'ddl-a.md',
        '# Same\n\nBody\n',
    )
    captured = {}

    monkeypatch.setattr(
        uniqueness_runtime,
        'selected_markdown_paths',
        lambda *_args, **_kwargs: [first, skipped],
    )
    monkeypatch.setattr(
        uniqueness_runtime.uniqueness_policy,
        'DOC_UNIQUENESS_SKIP_FILENAMES',
        (),
    )
    monkeypatch.setattr(
        uniqueness_runtime.uniqueness_policy,
        'DOC_UNIQUENESS_SKIP_PATH_SUBSTRINGS',
        ('studies/vendors/dolphindb/templates/ddl-',),
    )

    def _capture_success(title: str, findings: object, **kwargs: object) -> int:
        captured['findings'] = list(findings)
        return 0

    monkeypatch.setattr(uniqueness_runtime, 'emit_findings', _capture_success)

    assert uniqueness_runtime.run(SimpleNamespace(paths=[], root='docs', warn_only=False)) == 0
    assert captured['findings'] == []


def test_run_reports_near_duplicates_after_policy_normalization(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    first = write_text_fixture(
        tmp_path / 'docs' / 'a.md',
        '# Title\n\nSee [Alpha](https://example.test/a).\n\n```python\nprint(1)\n```\n',
    )
    second = write_text_fixture(tmp_path / 'docs' / 'b.md', '# Title\n\nSee Alpha nearby.\n')
    captured = {}

    monkeypatch.setattr(
        uniqueness_runtime,
        'selected_markdown_paths',
        lambda *_args, **_kwargs: [first, second],
    )
    monkeypatch.setattr(
        uniqueness_runtime.uniqueness_policy,
        'DOC_UNIQUENESS_SKIP_FILENAMES',
        (),
    )
    monkeypatch.setattr(
        uniqueness_runtime.uniqueness_policy,
        'DOC_UNIQUENESS_SKIP_PATH_SUBSTRINGS',
        (),
    )
    monkeypatch.setattr(
        uniqueness_runtime.uniqueness_policy,
        'DOC_UNIQUENESS_MIN_LENGTH_RATIO',
        0.5,
    )

    def _capture_failure(title: str, findings: object, **kwargs: object) -> int:
        captured['findings'] = list(findings)
        return 1

    monkeypatch.setattr(uniqueness_runtime, 'emit_findings', _capture_failure)

    result = uniqueness_runtime.run(
        SimpleNamespace(paths=[], root='docs', threshold=0.7, max_pairs=10, warn_only=False)
    )

    assert result == 1
    assert captured['findings']
    assert captured['findings'][0].startswith('near duplicate:')


def test_run_respects_min_length_ratio(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    first = write_text_fixture(tmp_path / 'docs' / 'short.md', 'Alpha\n')
    second = write_text_fixture(tmp_path / 'docs' / 'long.md', 'Alpha ' * 200)
    captured = {}

    monkeypatch.setattr(
        uniqueness_runtime,
        'selected_markdown_paths',
        lambda *_args, **_kwargs: [first, second],
    )
    monkeypatch.setattr(
        uniqueness_runtime.uniqueness_policy,
        'DOC_UNIQUENESS_SKIP_FILENAMES',
        (),
    )
    monkeypatch.setattr(
        uniqueness_runtime.uniqueness_policy,
        'DOC_UNIQUENESS_SKIP_PATH_SUBSTRINGS',
        (),
    )
    monkeypatch.setattr(
        uniqueness_runtime.uniqueness_policy,
        'DOC_UNIQUENESS_MIN_LENGTH_RATIO',
        0.85,
    )

    def _capture_success(title: str, findings: object, **kwargs: object) -> int:
        captured['findings'] = list(findings)
        return 0

    monkeypatch.setattr(uniqueness_runtime, 'emit_findings', _capture_success)

    assert (
        uniqueness_runtime.run(
            SimpleNamespace(paths=[], root='docs', threshold=0.5, max_pairs=10, warn_only=False)
        )
        == 0
    )
    assert captured['findings'] == []

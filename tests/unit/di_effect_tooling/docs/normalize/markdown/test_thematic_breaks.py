"""Tests for di_effect_tooling.docs.normalize.markdown.thematic_breaks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.normalize.markdown.thematic_breaks as module
from tests._factories import capture_write_text_path
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import silence_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_normalize_inserts_separated_break_before_later_h2() -> None:
    original = '# Guide\n\n## Alpha\n\n## Beta\n'
    expected = '# Guide\n\n## Alpha\n\n---\n\n## Beta\n'

    assert module._normalize(original) == (expected, True)  # noqa: SLF001


def test_normalize_separates_existing_break_before_later_h2() -> None:
    original = '# Guide\n\n## Alpha\n\n---\n## Beta\n'
    expected = '# Guide\n\n## Alpha\n\n---\n\n## Beta\n'

    assert module._normalize(original) == (expected, True)  # noqa: SLF001


def test_run_writes_normalized_thematic_breaks_via_shared_text_helper(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = tmp_path / 'docs' / 'guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    original = '# Guide\n\n## Alpha\n\n## Beta\n'
    target.write_text(original, encoding='utf-8')
    expected, changed = module._normalize(original)  # noqa: SLF001
    captured = {}

    assert changed is True
    monkeypatch.setattr(module, 'ROOT', tmp_path)
    monkeypatch.setattr(module, '_iter_markdown_files', lambda _paths: [target])  # noqa: SLF001

    monkeypatch.setattr(module, 'write_text_path', capture_write_text_path(captured))
    silence_emit_lines(monkeypatch, module)

    code = module._run(TestNamespace(check=False, paths=[target]))  # noqa: SLF001

    assert code == 0
    assert captured == {
        'path': target,
        'content': expected,
        'kwargs': {'encoding': 'utf-8', 'newline': '\n'},
    }

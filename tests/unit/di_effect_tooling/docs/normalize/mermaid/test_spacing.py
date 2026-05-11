"""Tests for di_effect_tooling.docs.normalize.mermaid.spacing."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.normalize.mermaid.spacing as module
from tests._factories import capture_write_text_path
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import silence_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_normalize_init_line_upgrades_compact_spacing() -> None:
    line = (
        '%%{init: {"flowchart":{"nodeSpacing":24,"rankSpacing":28,"padding":4},"theme":"base"}}%%'
    )
    updated, changed = module._normalize_init_line(  # noqa: SLF001
        line,
        baseline={'nodeSpacing': 36.0, 'rankSpacing': 44.0, 'padding': 8.0},
    )
    assert changed is True
    assert '"nodeSpacing": 36' in updated
    assert '"rankSpacing": 44' in updated
    assert '"padding": 8' in updated


def test_normalize_init_line_keeps_large_spacing() -> None:
    line = '%%{init: {"flowchart":{"nodeSpacing":50,"rankSpacing":60,"padding":10}}}%%'
    updated, changed = module._normalize_init_line(  # noqa: SLF001
        line,
        baseline={'nodeSpacing': 36.0, 'rankSpacing': 44.0, 'padding': 8.0},
    )
    assert changed is False
    assert updated == line


def test_normalize_lines_only_updates_inside_mermaid_blocks() -> None:
    lines = [
        '%%{init: {"flowchart":{"nodeSpacing":24,"rankSpacing":28,"padding":4}}}%%',
        '```mermaid',
        '%%{init: {"flowchart":{"nodeSpacing":24,"rankSpacing":28,"padding":4}}}%%',
        'flowchart LR',
        'A --> B',
        '```',
    ]
    normalized, changed, updated_blocks = module._normalize_lines(  # noqa: SLF001
        lines,
        baseline={'nodeSpacing': 36.0, 'rankSpacing': 44.0, 'padding': 8.0},
    )
    assert changed is True
    assert updated_blocks == 1
    assert normalized[0] == lines[0]
    assert '"nodeSpacing": 36' in normalized[2]


def test_run_writes_normalized_mermaid_spacing_via_shared_text_helper(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    target = tmp_path / 'docs' / 'guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        '```mermaid',
        '%%{init: {"flowchart":{"nodeSpacing":24,"rankSpacing":28,"padding":4}}}%%',
        'flowchart LR',
        '```',
    ]
    target.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    baseline = {'nodeSpacing': 36.0, 'rankSpacing': 44.0, 'padding': 8.0}
    expected_lines, _, _ = module._normalize_lines(lines, baseline=baseline)  # noqa: SLF001
    captured = {}

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda _root, **_kwargs: [target])
    monkeypatch.setattr(module, '_resolve_spacing_baseline', lambda **_kwargs: baseline)

    monkeypatch.setattr(module, 'write_text_path', capture_write_text_path(captured))
    silence_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            check=False,
            mermaid_config=module.DEFAULT_MERMAID_CONFIG,
            paths=[target],
        )
    )

    assert code == 0
    assert captured == {
        'path': target,
        'content': '\n'.join(expected_lines) + '\n',
        'kwargs': {'encoding': 'utf-8', 'newline': '\n'},
    }

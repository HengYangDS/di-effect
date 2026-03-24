"""Tests for scripts.maintenance.update_doc_auto_blocks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.maintenance import update_doc_auto_blocks as mod

# ============================================================================
# Tests
# ============================================================================


def test_process_auto_blocks_check_ignores_false_positive(monkeypatch, tmp_path: Path) -> None:
    doc = Path('docs/architecture/framework-overview.md')
    monkeypatch.setattr(mod, '_update_doc_block', lambda *args, **kwargs: doc.as_posix())
    monkeypatch.setattr(mod, '_doc_has_auto_block_drift', lambda *args, **kwargs: False)

    result = mod._process_auto_blocks(
        tmp_path,
        {},
        [('status_metrics', doc)],
        check=True,
    )

    assert result == 0


def test_process_auto_blocks_check_reports_verified_drift(monkeypatch, tmp_path: Path) -> None:
    doc = Path('docs/architecture/framework-overview.md')
    monkeypatch.setattr(mod, '_update_doc_block', lambda *args, **kwargs: doc.as_posix())
    monkeypatch.setattr(mod, '_doc_has_auto_block_drift', lambda *args, **kwargs: True)

    result = mod._process_auto_blocks(
        tmp_path,
        {},
        [('status_metrics', doc)],
        check=True,
    )

    assert result == 1


def test_render_freshness_table_uses_fixed_width_columns() -> None:
    lines = mod._render_freshness_table(
        [
            {
                'path': 'docs/research/legacy-control-plane-operating-model-v1.md',
                'class': 'core',
                'last_updated': 'missing',
                'age': None,
                'issue': 'missing metadata',
            }
        ]
    )

    assert lines == [
        '',
        '| Path                                                     | Class | Last Updated | Age (days) | Issue            |',
        '| -------------------------------------------------------- | ----- | ------------ | ---------- | ---------------- |',
        '| docs/research/legacy-control-plane-operating-model-v1.md | core  | missing      |            | missing metadata |',
    ]

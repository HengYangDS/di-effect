"""Tests for docs auto-block control runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.automation.auto_blocks.control as auto_blocks_control

# ============================================================================
# Tests
# ============================================================================


def test_resolve_governance_path_raises_for_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match='Governance config not found'):
        auto_blocks_control.resolve_governance_path(tmp_path, 'missing.toml')


def test_select_auto_blocks_filters_requested_block() -> None:
    payload = {
        'auto_blocks': {
            'status_metrics': {'doc_path': 'docs/status.md'},
            'package_inventory': {'doc_path': 'docs/packages.md'},
            'broken': 'skip',
        }
    }

    assert auto_blocks_control.select_auto_blocks(payload, 'package_inventory') == [
        ('package_inventory', Path('docs/packages.md'))
    ]


def test_process_auto_blocks_updates_start_suffix_marker(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    doc = Path('examples/index.md')
    target = tmp_path / doc
    target.parent.mkdir(parents=True)
    target.write_text(
        '# Examples\n'
        '\n'
        '<!-- DOC-AUTO: examples_public_catalog:start -->\n'
        '\n'
        'stale\n'
        '\n'
        '<!-- /DOC-AUTO -->\n'
        '\n'
        'after\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(
        auto_blocks_control,
        'render_block',
        lambda *_args, **_kwargs: '| Subject |\n| ------- |',
    )

    result = auto_blocks_control.process_auto_blocks(
        tmp_path,
        {},
        [('examples_public_catalog', doc)],
        check=False,
    )

    assert result == {
        'drift': [],
        'exit_code': 0,
        'messages': ['Auto blocks updated.'],
        'updated': [doc.as_posix()],
    }
    assert target.read_text(encoding='utf-8') == (
        '# Examples\n'
        '\n'
        '<!-- DOC-AUTO: examples_public_catalog:start -->\n'
        '\n'
        '| Subject |\n'
        '| ------- |\n'
        '\n'
        '<!-- /DOC-AUTO -->\n'
        '\n'
        'after\n'
    )


def test_process_auto_blocks_check_ignores_false_positive(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    doc = Path('docs/architecture/framework-overview.md')
    monkeypatch.setattr(
        auto_blocks_control,
        '_update_doc_block',
        lambda *args, **kwargs: {'messages': [], 'updated_path': doc.as_posix()},
    )
    monkeypatch.setattr(
        auto_blocks_control, '_doc_has_auto_block_drift', lambda *args, **kwargs: False
    )

    result = auto_blocks_control.process_auto_blocks(
        tmp_path,
        {},
        [('status_metrics', doc)],
        check=True,
    )

    assert result == {
        'drift': [],
        'exit_code': 0,
        'messages': ['Auto blocks up to date.'],
        'updated': [doc.as_posix()],
    }


def test_process_auto_blocks_check_reports_verified_drift(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    doc = Path('docs/architecture/framework-overview.md')
    monkeypatch.setattr(
        auto_blocks_control,
        '_update_doc_block',
        lambda *args, **kwargs: {'messages': [], 'updated_path': doc.as_posix()},
    )
    monkeypatch.setattr(
        auto_blocks_control, '_doc_has_auto_block_drift', lambda *args, **kwargs: True
    )

    result = auto_blocks_control.process_auto_blocks(
        tmp_path,
        {},
        [('status_metrics', doc)],
        check=True,
    )

    assert result == {
        'drift': [doc.as_posix()],
        'exit_code': 1,
        'messages': ['Auto blocks out of date:', f'- {doc.as_posix()}'],
        'updated': [doc.as_posix()],
    }

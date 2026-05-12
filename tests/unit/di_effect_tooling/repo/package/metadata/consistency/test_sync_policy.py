"""Tests for package metadata policy sync."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.package.metadata.consistency.sync_policy as module

# ============================================================================
# Test Data
# ============================================================================

_CANONICAL_BODY = """# Package Metadata Policy

<!-- extras-shared:start -->

| Extra | Packages | Notes |
| ----- | -------- | ----- |
| none  | none     | none  |

<!-- extras-shared:end -->

<!-- extras-per-package:start -->

| Package        | Shared extras | Unique extras |
| -------------- | ------------- | ------------- |
| di-effect-demo | none          | none          |

<!-- extras-per-package:end -->
"""
_OUTSIDE_BLOCK_FORMATTING_DRIFT_BODY = _CANONICAL_BODY.replace(
    '# Package Metadata Policy\n\n',
    '# Package Metadata Policy\n\n\n',
)
_CANONICAL_SHARED_TABLE = """| Extra | Packages | Notes |
| ----- | -------- | ----- |
| none  | none     | none  |
"""
_CANONICAL_PACKAGE_TABLE = """| Package        | Shared extras | Unique extras |
| -------------- | ------------- | ------------- |
| di-effect-demo | none          | none          |
"""

# ============================================================================
# Private Helpers
# ============================================================================


def _patch_owned_table_formatter(monkeypatch: pytest.MonkeyPatch) -> None:
    def _format_strict_markdown(
        path: object,
        content: str,
        *,
        config_dir: object,
    ) -> str:
        del path, config_dir
        if content.startswith('| Extra |'):
            return _CANONICAL_SHARED_TABLE
        if content.startswith('| Package |'):
            return _CANONICAL_PACKAGE_TABLE
        return content

    monkeypatch.setattr(module, 'format_strict_markdown', _format_strict_markdown)


# ============================================================================
# Tests
# ============================================================================


def test_sync_doc_check_ignores_outside_block_formatting_drift(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Check mode only owns generated package metadata policy table blocks."""
    doc_path = tmp_path / module.DOC_PATH
    doc_path.parent.mkdir(parents=True)
    doc_path.write_text(_OUTSIDE_BLOCK_FORMATTING_DRIFT_BODY, encoding='utf-8')

    monkeypatch.setattr(module, '_collect_extras', lambda root: {'di-effect-demo': []})
    _patch_owned_table_formatter(monkeypatch)

    result = module._sync_doc(tmp_path, check=True)  # noqa: SLF001

    assert result == 0


def test_sync_doc_writes_owned_blocks_only(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Write mode must preserve unrelated package metadata policy content."""
    doc_path = tmp_path / module.DOC_PATH
    doc_path.parent.mkdir(parents=True)
    doc_path.write_text(
        _CANONICAL_BODY.replace('| none  | none     | none  |', '| stale | stale | stale |'),
        encoding='utf-8',
    )
    writes = []

    monkeypatch.setattr(module, '_collect_extras', lambda root: {'di-effect-demo': []})
    _patch_owned_table_formatter(monkeypatch)

    def _write_text_path(path: object, content: object, **kwargs: object) -> None:  # noqa: ANN001
        writes.append((path, content, kwargs))

    monkeypatch.setattr(module, 'write_text_path', _write_text_path)

    result = module._sync_doc(tmp_path, check=False)  # noqa: SLF001

    assert result == 0
    assert writes == [
        (
            doc_path.resolve(),
            _CANONICAL_BODY,
            {'encoding': 'utf-8', 'newline': '\n'},
        )
    ]

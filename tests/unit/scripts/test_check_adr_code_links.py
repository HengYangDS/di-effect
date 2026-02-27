"""Tests for ADR/code bidirectional link checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_adr_code_links as links_check

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_validate_registry_passes_for_symmetric_mapping(tmp_path):
    adr_root = tmp_path / 'docs' / 'ssot' / 'adr'
    registry = adr_root / 'ADR_CODE_LINKS.md'
    code_path = tmp_path / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core'
    code_path.mkdir(parents=True)
    _write(adr_root / 'ADR-002-EFFECT_FIVE_LAYER.md', '# ADR-002\n')
    _write(
        registry,
        '\n'.join(
            [
                '## ADR to Code Mapping',
                '',
                '| ADR | Code Paths |',
                '| --- | ---------- |',
                '| ADR-002 | `packages/di-effect-core/src/di_effect_core` |',
                '',
                '## Code to ADR Mapping',
                '',
                '| Code Path | ADRs |',
                '| --------- | ---- |',
                '| `packages/di-effect-core/src/di_effect_core` | ADR-002 |',
            ]
        ),
    )

    errors = links_check._validate_registry(tmp_path, registry, adr_root)
    assert errors == []


def test_validate_registry_reports_missing_reverse_mapping(tmp_path):
    adr_root = tmp_path / 'docs' / 'ssot' / 'adr'
    registry = adr_root / 'ADR_CODE_LINKS.md'
    code_path = tmp_path / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core' / 'injector'
    code_path.mkdir(parents=True)
    _write(adr_root / 'ADR-010-ASYNC_PROCESSING.md', '# ADR-010\n')
    _write(
        registry,
        '\n'.join(
            [
                '## ADR to Code Mapping',
                '',
                '| ADR | Code Paths |',
                '| --- | ---------- |',
                '| ADR-010 | `packages/di-effect-core/src/di_effect_core/injector` |',
                '',
                '## Code to ADR Mapping',
                '',
                '| Code Path | ADRs |',
                '| --------- | ---- |',
                '| `packages/di-effect-core/src/di_effect_core/injector` | ADR-014 |',
            ]
        ),
    )

    errors = links_check._validate_registry(tmp_path, registry, adr_root)
    assert any('missing reverse mapping' in err for err in errors)
    assert any('missing forward mapping' in err for err in errors)

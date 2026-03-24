"""Tests for scripts.generate.generate_policy_appendix."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.generate import generate_policy_appendix as module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_policy_appendix_path_prefers_current_layout(tmp_path: Path):
    current = tmp_path / 'docs' / 'guides' / 'data-platform' / 'appendix.md'
    legacy = (
        tmp_path
        / 'docs'
        / 'ssot'
        / 'guides'
        / 'data-platform'
        / '90_APPENDIX'
        / '02_POLICY_DSL_METADATA_KEYS.md'
    )
    current.parent.mkdir(parents=True, exist_ok=True)
    legacy.parent.mkdir(parents=True, exist_ok=True)
    current.write_text('<!-- REGISTRY:BEGIN -->\n<!-- REGISTRY:END -->\n', encoding='utf-8')
    legacy.write_text('<!-- REGISTRY:BEGIN -->\n<!-- REGISTRY:END -->\n', encoding='utf-8')

    resolved = module._resolve_policy_appendix_path(tmp_path)  # noqa: SLF001

    assert resolved == current


def test_resolve_policy_appendix_path_falls_back_to_legacy_layout(tmp_path: Path):
    legacy = (
        tmp_path
        / 'docs'
        / 'ssot'
        / 'guides'
        / 'data-platform'
        / '90_APPENDIX'
        / '02_POLICY_DSL_METADATA_KEYS.md'
    )
    legacy.parent.mkdir(parents=True, exist_ok=True)
    legacy.write_text('<!-- REGISTRY:BEGIN -->\n<!-- REGISTRY:END -->\n', encoding='utf-8')

    resolved = module._resolve_policy_appendix_path(tmp_path)  # noqa: SLF001

    assert resolved == legacy


def test_resolve_policy_appendix_path_raises_when_missing(tmp_path: Path):
    try:
        module._resolve_policy_appendix_path(tmp_path)  # noqa: SLF001
    except FileNotFoundError as exc:
        message = str(exc).replace('\\', '/')
    else:
        raise AssertionError('expected FileNotFoundError')

    assert 'docs/guides/data-platform/appendix.md' in message
    assert '02_POLICY_DSL_METADATA_KEYS.md' in message

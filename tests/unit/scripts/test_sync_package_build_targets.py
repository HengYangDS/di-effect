"""Tests for scripts.sync.sync_package_build_targets."""

# ============================================================================
# Imports
# ============================================================================

from scripts.sync import sync_package_build_targets as sync

# ============================================================================
# Tests
# ============================================================================


def test_render_target_blocks_include_legal_files():
    block = sync._render_target_blocks('di_effect_pkg_a')  # noqa: SLF001
    assert '[tool.hatch.build.targets.wheel]' in block
    assert '[tool.hatch.build.targets.wheel.force-include]' in block
    assert '"../../LICENSE" = "LICENSE"' in block
    assert '[tool.hatch.build.targets.sdist.force-include]' in block
    assert '"../../NOTICE" = "NOTICE"' in block


def test_replace_or_append_sections_replaces_existing_force_include():
    lines = [
        '[tool.hatch.build.targets.wheel]',
        'include = ["/src/old_module"]',
        'sources = ["src"]',
        '',
        '[tool.hatch.build.targets.wheel.force-include]',
        '"../../OLD_LICENSE" = "LICENSE"',
        '',
        '[tool.hatch.build.targets.sdist.force-include]',
        '"../../OLD_NOTICE" = "NOTICE"',
    ]
    block = sync._render_target_blocks('di_effect_pkg_a')  # noqa: SLF001
    updated = sync._replace_or_append_sections(lines, block)  # noqa: SLF001
    assert updated == block

"""Tests for scripts.maintenance.scaffold_creative_mode."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import scaffold_creative_mode as module

# ============================================================================
# Tests
# ============================================================================


def test_scaffold_writes_creative_brief_by_default(tmp_path):
    result = module._scaffold(tmp_path, options=2, overwrite=False)  # noqa: SLF001

    assert result == 0
    assert (
        (tmp_path / 'creative_brief.md')
        .read_text(encoding='utf-8')
        .startswith('# Creative Brief\n')
    )
    assert (tmp_path / 'responsibility_lattice.md').exists()
    assert (tmp_path / 'options' / 'option_01.md').exists()
    assert (tmp_path / 'options' / 'option_02.md').exists()

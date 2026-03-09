"""Tests for scripts.run.run_markdown_format math-block protection."""

# ============================================================================
# Imports
# ============================================================================

from scripts.run import run_markdown_format

# ============================================================================
# Tests
# ============================================================================


def test_protect_math_blocks_collects_each_block():
    source = (
        "before\n"
        "$$\\mathrm{ROI}=\\frac{a}{b}$$\n"
        "middle\n"
        "$$x_{t+1}=x_t+u_t$$\n"
        "after\n"
    )

    protected, blocks = run_markdown_format._protect_math_blocks(source)  # noqa: SLF001

    assert len(blocks) == 2
    assert blocks[0] == "$$\\mathrm{ROI}=\\frac{a}{b}$$"
    assert blocks[1] == "$$x_{t+1}=x_t+u_t$$"
    assert "@@DI_EFFECT_MATH_BLOCK_0@@" in protected
    assert "@@DI_EFFECT_MATH_BLOCK_1@@" in protected


def test_restore_math_blocks_roundtrip_preserves_formula_bytes():
    source = (
        "prefix\n"
        "$$J_t(u_t)=\\mu_t^\\top u_t-\\frac{\\lambda}{2}u_t^\\top\\Sigma_tu_t$$\n"
        "suffix\n"
    )

    protected, blocks = run_markdown_format._protect_math_blocks(source)  # noqa: SLF001
    restored = run_markdown_format._restore_math_blocks(protected, blocks)  # noqa: SLF001

    assert restored == source


def test_restore_math_blocks_after_external_rewrite_keeps_math_unchanged():
    source = (
        "line A\n"
        "$$T_{\\mathrm{T2O}}=T_{\\mathrm{md}}+T_{\\mathrm{gw}}$$\n"
        "line B\n"
    )

    protected, blocks = run_markdown_format._protect_math_blocks(source)  # noqa: SLF001
    rewritten = protected.replace("line A", "line A updated")
    restored = run_markdown_format._restore_math_blocks(rewritten, blocks)  # noqa: SLF001

    assert "$$T_{\\mathrm{T2O}}=T_{\\mathrm{md}}+T_{\\mathrm{gw}}$$" in restored
    assert "line A updated" in restored

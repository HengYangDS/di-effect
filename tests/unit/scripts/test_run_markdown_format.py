"""Tests for scripts.run.run_markdown_format math-block protection."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.docs.mdformat as mdformat_utils  # noqa: PLR0402

# ============================================================================
# Tests
# ============================================================================


def test_protect_math_blocks_collects_each_block():
    source = 'before\n$$\\mathrm{ROI}=\\frac{a}{b}$$\nmiddle\n$$x_{t+1}=x_t+u_t$$\nafter\n'

    protected, blocks = mdformat_utils._protect_math_blocks(source)  # noqa: SLF001

    assert len(blocks) == 2
    assert blocks[0] == '$$\\mathrm{ROI}=\\frac{a}{b}$$'
    assert blocks[1] == '$$x_{t+1}=x_t+u_t$$'
    assert '@@DI_EFFECT_MATH_BLOCK_0@@' in protected
    assert '@@DI_EFFECT_MATH_BLOCK_1@@' in protected


def test_restore_math_blocks_roundtrip_preserves_formula_bytes():
    source = (
        'prefix\n$$J_t(u_t)=\\mu_t^\\top u_t-\\frac{\\lambda}{2}u_t^\\top\\Sigma_tu_t$$\nsuffix\n'
    )

    protected, blocks = mdformat_utils._protect_math_blocks(source)  # noqa: SLF001
    restored = mdformat_utils._restore_math_blocks(protected, blocks)  # noqa: SLF001

    assert restored == source


def test_restore_math_blocks_after_external_rewrite_keeps_math_unchanged():
    source = 'line A\n$$T_{\\mathrm{T2O}}=T_{\\mathrm{md}}+T_{\\mathrm{gw}}$$\nline B\n'

    protected, blocks = mdformat_utils._protect_math_blocks(source)  # noqa: SLF001
    rewritten = protected.replace('line A', 'line A updated')
    restored = mdformat_utils._restore_math_blocks(rewritten, blocks)  # noqa: SLF001

    assert '$$T_{\\mathrm{T2O}}=T_{\\mathrm{md}}+T_{\\mathrm{gw}}$$' in restored
    assert 'line A updated' in restored


def test_protect_frontmatter_roundtrip_preserves_bytes():
    source = '---\nStatus: stable\nDate: 2026-04-14\n---\n\n# Title\n'

    protected, blocks = mdformat_utils._protect_frontmatter(source)  # noqa: SLF001
    restored = mdformat_utils._restore_frontmatter(protected, blocks)  # noqa: SLF001

    assert blocks == ['---\nStatus: stable\nDate: 2026-04-14\n---\n']
    assert protected == '@@DI_EFFECT_FRONTMATTER_BLOCK_0@@\n# Title\n'
    assert restored == source


def test_protect_frontmatter_ignores_missing_closing_marker():
    source = '---\n# Title\n'

    protected, blocks = mdformat_utils._protect_frontmatter(source)  # noqa: SLF001

    assert protected == source
    assert blocks == []


def test_format_markdown_restores_frontmatter_after_mdformat_rewrite(monkeypatch):
    calls = []

    def _fake_text(markdown, **_kwargs):
        calls.append(markdown)
        if markdown.startswith('---'):
            return '---\n\n## Status: stable Date: 2026-04-14\n\n# Title\n'
        return markdown.replace('Body line.', 'Body line formatted.')

    class _InvalidConfError(Exception):
        pass

    def _fake_import_module(name):
        if name == 'mdformat.plugins':
            return SimpleNamespace(PARSER_EXTENSIONS=(), CODEFORMATTERS=())
        if name == 'mdformat._api':
            return SimpleNamespace(text=_fake_text)
        if name == 'mdformat._conf':
            return SimpleNamespace(
                DEFAULT_OPTS={
                    'extensions': None,
                    'codeformatters': None,
                    'end_of_line': 'lf',
                },
                InvalidConfError=_InvalidConfError,
                read_toml_opts=lambda _path: ({}, None),
            )
        if name == 'mdformat._util':
            return SimpleNamespace(detect_newline_type=lambda _content, _mode: '\n')
        if name == 'mdformat.renderer':
            return SimpleNamespace(DEFAULT_RENDERERS={})
        raise ModuleNotFoundError(name)

    monkeypatch.setattr(mdformat_utils.importlib, 'import_module', _fake_import_module)

    result = mdformat_utils.format_markdown(
        Path('docs/guide.md'),
        '---\nStatus: stable\nDate: 2026-04-14\n---\n\n# Title\n\nBody line.\n',
        config_dir=None,
    )

    assert calls == ['@@DI_EFFECT_FRONTMATTER_BLOCK_0@@\n# Title\n\nBody line.\n']
    assert (
        result == '---\nStatus: stable\nDate: 2026-04-14\n---\n\n# Title\n\nBody line formatted.\n'
    )


def test_collapse_extra_blank_lines_removes_redundant_body_spacing():
    source = '# Title\n\nParagraph A.\n\n\nParagraph B.\n'

    result = mdformat_utils._collapse_extra_blank_lines(source)  # noqa: SLF001

    assert result == '# Title\n\nParagraph A.\n\nParagraph B.\n'


def test_collapse_extra_blank_lines_keeps_fenced_code_spacing():
    source = '```python\nimport builtins\n\n\nvalue = builtins.open\n```\n'

    result = mdformat_utils._collapse_extra_blank_lines(source)  # noqa: SLF001

    assert result == source


def test_collapse_extra_blank_lines_tightens_adjacent_list_items_with_builtins_text():
    source = '- Uses `builtins.open` for monkeypatch compatibility.\n\n- Keeps docs copyable.\n'

    result = mdformat_utils._collapse_extra_blank_lines(source)  # noqa: SLF001

    assert (
        result == '- Uses `builtins.open` for monkeypatch compatibility.\n- Keeps docs copyable.\n'
    )


def test_collapse_extra_blank_lines_tightens_wrapped_list_items():
    source = (
        '- Database helpers (sessions + Postgres/MySQL/MSSQL/DolphinDB/Redis\n'
        '  (protocol-compatible, e.g., Dragonfly)/DuckDB connectors).\n'
        '\n'
        '- Cloud environment helpers (credentials and regions).\n'
    )

    result = mdformat_utils._collapse_extra_blank_lines(source)  # noqa: SLF001

    assert (
        result == '- Database helpers (sessions + Postgres/MySQL/MSSQL/DolphinDB/Redis\n'
        '  (protocol-compatible, e.g., Dragonfly)/DuckDB connectors).\n'
        '- Cloud environment helpers (credentials and regions).\n'
    )


def test_restore_required_blank_lines_separates_mixed_list_blocks():
    source = '- Metadata entry\n1. Ordered follow-up\n'

    result = mdformat_utils._restore_required_blank_lines(source)  # noqa: SLF001

    assert result == '- Metadata entry\n\n1. Ordered follow-up\n'


def test_restore_required_blank_lines_keeps_wrapped_sibling_list_items_tight():
    source = (
        '- Database helpers (sessions + Postgres/MySQL/MSSQL/DolphinDB/Redis\n'
        '  (protocol-compatible, e.g., Dragonfly)/DuckDB connectors).\n'
        '- Cloud environment helpers (credentials and regions).\n'
    )

    result = mdformat_utils._restore_required_blank_lines(source)  # noqa: SLF001

    assert result == source


def test_restore_required_blank_lines_separates_nested_list_sequences():
    source = '1. Parent item\n- Nested note\n1. Next parent item\n'

    result = mdformat_utils._restore_required_blank_lines(source)  # noqa: SLF001

    assert result == '1. Parent item\n\n- Nested note\n\n1. Next parent item\n'


def test_restore_required_blank_lines_keeps_fence_boundaries_inside_lists():
    source = '- Emulator command:\n```bash\njust act\n```\n- Next item\n'

    result = mdformat_utils._restore_required_blank_lines(source)  # noqa: SLF001

    assert result == '- Emulator command:\n\n```bash\njust act\n```\n\n- Next item\n'

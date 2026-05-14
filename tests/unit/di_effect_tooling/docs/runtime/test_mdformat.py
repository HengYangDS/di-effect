"""Tests for Markdown-format runtime helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_tooling.docs.runtime.mdformat as mdformat_utils
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_protect_math_blocks_collects_each_block() -> None:
    source = 'before\n$$\\mathrm{ROI}=\\frac{a}{b}$$\nmiddle\n$$x_{t+1}=x_t+u_t$$\nafter\n'

    protected, blocks = mdformat_utils._protect_math_blocks(source)  # noqa: SLF001

    assert len(blocks) == 2
    assert blocks[0] == '$$\\mathrm{ROI}=\\frac{a}{b}$$'
    assert blocks[1] == '$$x_{t+1}=x_t+u_t$$'
    assert '@@DI_EFFECT_MATH_BLOCK_0@@' in protected
    assert '@@DI_EFFECT_MATH_BLOCK_1@@' in protected


def test_restore_math_blocks_roundtrip_preserves_formula_bytes() -> None:
    source = (
        'prefix\n$$J_t(u_t)=\\mu_t^\\top u_t-\\frac{\\lambda}{2}u_t^\\top\\Sigma_tu_t$$\nsuffix\n'
    )

    protected, blocks = mdformat_utils._protect_math_blocks(source)  # noqa: SLF001
    restored = mdformat_utils._restore_math_blocks(protected, blocks)  # noqa: SLF001

    assert restored == source


def test_restore_math_blocks_after_external_rewrite_keeps_math_unchanged() -> None:
    source = 'line A\n$$T_{\\mathrm{T2O}}=T_{\\mathrm{md}}+T_{\\mathrm{gw}}$$\nline B\n'

    protected, blocks = mdformat_utils._protect_math_blocks(source)  # noqa: SLF001
    rewritten = protected.replace('line A', 'line A updated')
    restored = mdformat_utils._restore_math_blocks(rewritten, blocks)  # noqa: SLF001

    assert '$$T_{\\mathrm{T2O}}=T_{\\mathrm{md}}+T_{\\mathrm{gw}}$$' in restored
    assert 'line A updated' in restored


def test_collapse_extra_blank_lines_removes_redundant_body_spacing() -> None:
    source = '# Title\n\nParagraph A.\n\n\nParagraph B.\n'

    result = mdformat_utils._collapse_extra_blank_lines(source)  # noqa: SLF001

    assert result == '# Title\n\nParagraph A.\n\nParagraph B.\n'


def test_collapse_extra_blank_lines_keeps_fenced_code_spacing() -> None:
    source = '```python\nimport builtins\n\n\nvalue = builtins.open\n```\n'

    result = mdformat_utils._collapse_extra_blank_lines(source)  # noqa: SLF001

    assert result == source


def test_collapse_extra_blank_lines_tightens_adjacent_list_items_with_builtins_text() -> None:
    source = '- Uses `builtins.open` for monkeypatch compatibility.\n\n- Keeps docs copyable.\n'

    result = mdformat_utils._collapse_extra_blank_lines(source)  # noqa: SLF001

    assert (
        result == '- Uses `builtins.open` for monkeypatch compatibility.\n- Keeps docs copyable.\n'
    )


def test_collapse_extra_blank_lines_tightens_wrapped_list_items() -> None:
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


def test_restore_required_blank_lines_separates_mixed_list_blocks() -> None:
    source = '- Metadata entry\n1. Ordered follow-up\n'

    result = mdformat_utils._restore_required_blank_lines(source)  # noqa: SLF001

    assert result == '- Metadata entry\n\n1. Ordered follow-up\n'


def test_restore_required_blank_lines_keeps_wrapped_sibling_list_items_tight() -> None:
    source = (
        '- Database helpers (sessions + Postgres/MySQL/MSSQL/DolphinDB/Redis\n'
        '  (protocol-compatible, e.g., Dragonfly)/DuckDB connectors).\n'
        '- Cloud environment helpers (credentials and regions).\n'
    )

    result = mdformat_utils._restore_required_blank_lines(source)  # noqa: SLF001

    assert result == source


def test_restore_required_blank_lines_separates_nested_list_sequences() -> None:
    source = '1. Parent item\n- Nested note\n1. Next parent item\n'

    result = mdformat_utils._restore_required_blank_lines(source)  # noqa: SLF001

    assert result == '1. Parent item\n\n- Nested note\n\n1. Next parent item\n'


def test_restore_required_blank_lines_keeps_fence_boundaries_inside_lists() -> None:
    source = '- Emulator command:\n```bash\njust act\n```\n- Next item\n'

    result = mdformat_utils._restore_required_blank_lines(source)  # noqa: SLF001

    assert result == '- Emulator command:\n\n```bash\njust act\n```\n\n- Next item\n'


def test_resolve_mdformat_config_path_supports_tracked_mdformat_toml(tmp_path: Path) -> None:
    config_path = tmp_path / '.config' / 'lint' / 'markdown' / 'mdformat.toml'
    config_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(config_path, '[tool.mdformat]\n')

    assert mdformat_utils.resolve_mdformat_config_path(tmp_path) == config_path
    assert mdformat_utils.resolve_mdformat_config_dir(tmp_path) == config_path.parent


def test_ensure_mdformat_runtime_uses_effective_probe_path_and_config_dir(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}
    config_dir = tmp_path / '.config' / 'lint' / 'markdown'

    monkeypatch.setattr(
        mdformat_utils,
        'format_markdown',
        lambda path, content, *, config_dir, config_path=None: (
            captured.update(
                {
                    'path': path,
                    'content': content,
                    'config_dir': config_dir,
                    'config_path': config_path,
                }
            )
            or content
        ),
    )

    mdformat_utils.ensure_mdformat_runtime(
        tmp_path,
        probe_path=tmp_path / 'docs' / '_toolchain_probe.md',
        content='# Toolchain Probe\n',
        config_dir=config_dir,
    )

    assert captured == {
        'path': tmp_path / 'docs' / '_toolchain_probe.md',
        'content': '# Toolchain Probe\n',
        'config_dir': config_dir,
        'config_path': None,
    }


def test_format_markdown_reports_missing_mdformat_plugin(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    class _Renderer:
        DEFAULT_RENDERERS = {}

    class _Plugins:
        PARSER_EXTENSIONS = {'frontmatter': object()}
        CODEFORMATTERS = {}

    class _Api:
        @staticmethod
        def text(*_args: object, **_kwargs: object) -> NoReturn:
            raise KeyError('frontmatter')

    class _Conf:
        DEFAULT_OPTS = {'end_of_line': 'lf'}

        class InvalidConfError(Exception):
            pass

    class _Util:
        @staticmethod
        def detect_newline_type(_content: object, _end_of_line: object) -> str:
            return '\n'

    modules = {
        'mdformat.renderer': _Renderer,
        'mdformat.plugins': _Plugins,
        'mdformat._api': _Api,
        'mdformat._conf': _Conf,
        'mdformat._util': _Util,
    }

    monkeypatch.setattr(mdformat_utils.importlib, 'import_module', lambda name: modules[name])

    with pytest.raises(RuntimeError) as exc_info:
        mdformat_utils.format_markdown(tmp_path / 'demo.md', '# Demo\n', config_dir=tmp_path)

    assert str(exc_info.value) == (
        'mdformat runtime is unavailable in the current interpreter '
        '(missing plugin: frontmatter). Refresh the canonical host env with '
        '"di-effect env apply" and rerun the command with the '
        'interpreter from "di-effect env python --ensure".'
    )


def test_format_strict_markdown_with_runtime_fallback_preserves_text_when_mdformat_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def _missing_mdformat(_name: str) -> NoReturn:
        raise ModuleNotFoundError("No module named 'mdformat'")

    mdformat_utils._load_mdformat_runtime_keyed.cache_clear()  # noqa: SLF001
    monkeypatch.setattr(mdformat_utils.importlib, 'import_module', _missing_mdformat)

    result = mdformat_utils.format_strict_markdown_with_runtime_fallback(
        tmp_path / 'demo.md',
        '# Demo',
        config_dir=tmp_path,
    )

    assert result == '# Demo\n'
    mdformat_utils._load_mdformat_runtime_keyed.cache_clear()  # noqa: SLF001


def test_read_explicit_toml_opts_supports_named_config_file(tmp_path: Path) -> None:
    config_path = tmp_path / 'mdformat-strict.toml'
    write_toml_text_file(config_path, 'number = true\n')

    class _Conf:
        class InvalidConfError(Exception):
            pass

        @staticmethod
        def _validate_keys(_payload: object, _path: object) -> None:
            return None

        @staticmethod
        def _validate_values(_payload: object, _path: object) -> None:
            return None

    payload, resolved = mdformat_utils._read_explicit_toml_opts(_Conf, config_path)  # noqa: SLF001

    assert payload == {'number': True}
    assert resolved == config_path


def test_read_explicit_toml_opts_fails_for_missing_config_path(tmp_path: Path) -> None:
    missing = tmp_path / 'missing.toml'

    class _Conf:
        class InvalidConfError(Exception):
            pass

    try:
        mdformat_utils._read_explicit_toml_opts(_Conf, missing)  # noqa: SLF001
    except RuntimeError as exc:
        assert str(exc) == f'mdformat config not found: {missing}'
    else:
        raise AssertionError('expected RuntimeError for missing explicit config path')

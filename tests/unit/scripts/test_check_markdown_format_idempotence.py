"""Tests for scripts.checks.check_markdown_format_idempotence."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.docs.mdformat as mdformat_utils  # noqa: PLR0402
from scripts.checks import check_markdown_format_idempotence

# ============================================================================
# Tests
# ============================================================================


def test_protect_restore_math_blocks_roundtrip():
    text = 'A\n\n$$\na = b + c\n$$\n\nB\n'
    protected, blocks = mdformat_utils._protect_math_blocks(text)  # noqa: SLF001
    restored = mdformat_utils._restore_math_blocks(protected, blocks)  # noqa: SLF001
    assert restored == text


def test_is_idempotent_for_basic_markdown(tmp_path: Path):
    path = tmp_path / 'sample.md'
    path.write_text(
        '# Header\n\n```python\nfrom typing import Any\n\n\nclass X:\n    pass\n```\n',
        encoding='utf-8',
    )

    assert check_markdown_format_idempotence._is_idempotent(path=path, config_dir=None)  # noqa: SLF001


def test_format_once_returns_input_when_mdformat_opts_missing(tmp_path: Path, monkeypatch):
    path = tmp_path / 'sample.md'
    content = '# Header\n\nBody\n'
    path.write_text(content, encoding='utf-8')

    def _raise_missing_opts(*_args, **_kwargs):
        raise ModuleNotFoundError("No module named 'mdformat'")

    monkeypatch.setattr(check_markdown_format_idempotence, 'format_markdown', _raise_missing_opts)
    assert (
        check_markdown_format_idempotence._format_once(  # noqa: SLF001
            path=path,
            content=content,
            config_dir=None,
        )
        == content
    )


def test_run_skips_when_no_markdown_files(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(check_markdown_format_idempotence, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_markdown_format_idempotence,
        'resolve_doc_paths',
        lambda *args, **kwargs: [],
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_markdown_format_idempotence._run(  # noqa: SLF001
        check_markdown_format_idempotence.SimpleNamespace(paths=[Path('docs')])
    )

    assert exit_code == 0
    assert messages == ['Markdown format idempotence skipped: no markdown files to check.']

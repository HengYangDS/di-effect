"""Tests for scripts.checks.check_py36_compat."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_py36_compat as module

# ============================================================================
# Tests
# ============================================================================


def _write(tmp_path: Path, name: str, content: str) -> Path:
    path = tmp_path / name
    path.write_text(content, encoding='utf-8')
    return path


def test_check_syntax_py36_flags_future_annotations(tmp_path: Path):
    path = _write(
        tmp_path,
        'future_annotations.py',
        'from __future__ import annotations\nx: int = 1\n',
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'from __future__ import annotations' in issue


def test_check_syntax_py36_flags_pep604_union_annotations(tmp_path: Path):
    path = _write(
        tmp_path,
        'pep604.py',
        'from typing import Sequence\n\ndef f(x: Sequence[str] | None) -> None:\n    return None\n',
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'PEP 604 union annotations' in issue


def test_check_syntax_py36_flags_pep585_builtin_generics(tmp_path: Path):
    path = _write(
        tmp_path,
        'pep585.py',
        'def f(x: list[str]) -> dict[str, int]:\n    return {"k": 1}\n',
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'PEP 585 built-in generic annotation' in issue


def test_check_syntax_py36_accepts_typing_based_annotations(tmp_path: Path):
    path = _write(
        tmp_path,
        'typing_ok.py',
        (
            'from typing import Dict\n'
            'from typing import List\n'
            'from typing import Optional\n'
            '\n'
            'def f(x: Optional[List[str]]) -> Dict[str, int]:\n'
            '    return {"k": 1}\n'
        ),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is None

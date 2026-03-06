"""Tests for scripts.checks.check_typevar_imports."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_typevar_imports as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')
    return path


# ============================================================================
# Tests
# ============================================================================


def test_extract_typevar_names_reads_assignments_and_annotations(tmp_path: Path):
    types_path = _write(
        tmp_path / 'types.py',
        '\n'.join(
            [
                'from typing import TypeVar',
                "T = TypeVar('T')",
                "U: object = TypeVar('U')",
            ]
        )
        + '\n',
    )

    names = module._extract_typevar_names(types_path)  # noqa: SLF001

    assert names == {'T', 'U'}


def test_find_local_typevars_flags_canonical_redefinitions(tmp_path: Path):
    types_path = _write(
        tmp_path / 'types.py',
        "from typing import TypeVar\nT = TypeVar('T')\n",
    )
    file_path = _write(
        tmp_path / 'service.py',
        '\n'.join(
            [
                'from typing import TypeVar',
                "T = TypeVar('T')",
                "Local = TypeVar('Local')",
            ]
        )
        + '\n',
    )

    violations = list(
        module._find_local_typevars(  # noqa: SLF001
            file_path=file_path,
            canonical={'T'},
            types_path=types_path,
        )
    )

    assert len(violations) == 1
    assert violations[0].name == 'T'
    assert violations[0].line == 2


def test_check_files_requires_types_module(tmp_path: Path):
    _write(
        tmp_path / 'service.py',
        "from typing import TypeVar\nT = TypeVar('T')\n",
    )

    try:
        module._check_files([str(tmp_path)])  # noqa: SLF001
    except FileNotFoundError as exc:
        assert 'types.py not found' in str(exc)
    else:
        raise AssertionError('Expected FileNotFoundError when types.py is missing')

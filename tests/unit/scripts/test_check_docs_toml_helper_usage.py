"""Tests for scripts.checks.check_docs_toml_helper_usage."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_docs_toml_helper_usage as module

# ============================================================================
# Helpers
# ============================================================================


def _write_python_file(root: Path, rel_path: str, content: str) -> None:
    """Write one Python module under the temporary repo root."""
    path = root / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_stdlib_tomllib_import(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/docs/sample.py',
        'import tomllib\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == ['scripts/docs/sample.py:1: direct TOML parser import via tomllib']


def test_collect_issues_flags_compat_tomllib_import_alias(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/docs/sample.py',
        'from di_effect_compat.toml import tomllib as compat_tomllib\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/docs/sample.py:1: '
        'direct TOML parser import from di_effect_compat.toml: tomllib'
    ]


def test_collect_issues_flags_direct_tomllib_loads_call(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/docs/sample.py',
        '\n'.join(
            [
                'def load(payload: str):',
                '    return tomllib.loads(payload)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == ['scripts/docs/sample.py:2: direct TOML parser call via tomllib.loads']


def test_collect_issues_deduplicates_import_and_call(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/docs/sample.py',
        '\n'.join(
            [
                'import tomllib',
                '',
                'def load(payload: str):',
                '    return tomllib.loads(payload)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == ['scripts/docs/sample.py:1: direct TOML parser import via tomllib']


def test_collect_issues_allows_canonical_toml_mapping_kernel(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/files.py',
        '\n'.join(
            [
                'from di_effect_compat.toml import tomllib',
                '',
                'def load(payload: str):',
                '    return tomllib.loads(payload)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_allows_docs_toml_helper_usage(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/docs/sample.py',
        '\n'.join(
            [
                'from di_effect_stdlib.config.loaders.files import load_toml_mapping',
                '',
                'def load(path):',
                '    return load_toml_mapping(path)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_flags_doc_check_script_usage(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/checks/check_doc_registry_completeness.py',
        'import tomllib\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/checks/check_doc_registry_completeness.py:1: direct TOML parser import via tomllib'
    ]


def test_collect_issues_ignores_non_target_check_scripts(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/checks/check_package_data_layout.py',
        'import tomllib\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_flags_targeted_maintenance_script_usage(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/maintenance/update_doc_auto_blocks.py',
        'import tomllib\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/maintenance/update_doc_auto_blocks.py:1: direct TOML parser import via tomllib'
    ]

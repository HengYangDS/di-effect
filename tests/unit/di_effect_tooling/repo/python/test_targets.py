"""Tests for Python target collection helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.python.targets as python_targets

# ============================================================================
# Tests
# ============================================================================


def test_cacheable_python_suffixes_include_extensionless_githook_targets() -> None:
    assert python_targets.PYTHON_CACHEABLE_TARGET_SUFFIXES == ('.py', '.pyi', '')


def test_collectable_python_target_accepts_real_shared_githook_module(tmp_path: Path) -> None:
    target = tmp_path / '.githooks' / '_hook' / 'repo' / 'loading.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('VALUE = 1\n', encoding='utf-8')

    assert (
        python_targets._is_collectable_python_target(tmp_path, '.githooks/_hook/repo/loading.py')  # noqa: SLF001
        is True
    )


def test_collectable_python_target_does_not_fall_back_to_retired_helper_alias(
    tmp_path: Path,
) -> None:
    target = tmp_path / '.githooks' / '_hook' / 'repo' / 'loading.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('VALUE = 1\n', encoding='utf-8')

    assert (
        python_targets._is_collectable_python_target(tmp_path, '.githooks/_repo_loading.py')  # noqa: SLF001
        is False
    )


def test_resolve_python_targets_skips_missing_explicit_files(tmp_path: Path) -> None:
    existing = tmp_path / 'packages' / 'demo' / 'src' / 'di_effect_demo' / 'api.py'
    existing.parent.mkdir(parents=True, exist_ok=True)
    existing.write_text('VALUE = 1\n', encoding='utf-8')

    targets = python_targets.resolve_python_targets(
        tmp_path,
        [
            Path('packages/demo/src/di_effect_demo/api.py'),
            Path('packages/demo/src/di_effect_demo/missing.py'),
        ],
    )

    assert targets == ['packages/demo/src/di_effect_demo/api.py']


def test_collect_changed_python_targets_matches_exact_file_roots(tmp_path: Path) -> None:
    target = tmp_path / 'conftest.py'
    target.write_text('VALUE = 1\n', encoding='utf-8')

    targets = python_targets.collect_changed_python_targets(
        tmp_path,
        ['conftest.py', 'docs/conf.py'],
        roots=['conftest.py'],
    )

    assert targets == ['conftest.py']


def test_batch_python_targets_by_package_is_order_stable() -> None:
    targets = [
        'packages/zeta/src/zeta/b.py',
        'tests/unit/test_b.py',
        'packages/demo/src/demo/z.py',
        'packages/zeta/src/zeta/a.py',
        'packages/demo/src/demo/a.py',
        'tests/unit/test_a.py',
    ]

    batches = python_targets.batch_python_targets_by_package(targets)

    assert batches == [
        ['packages/demo/src/demo/a.py', 'packages/demo/src/demo/z.py'],
        ['packages/zeta/src/zeta/a.py', 'packages/zeta/src/zeta/b.py'],
        ['tests/unit/test_a.py', 'tests/unit/test_b.py'],
    ]

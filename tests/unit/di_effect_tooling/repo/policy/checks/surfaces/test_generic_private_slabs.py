"""Tests for generic private-slab issue collection."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.surfaces.boundaries.generic_private_slabs as module
from tests._factories import write_text_fixture

# ============================================================================
# Tests
# ============================================================================


def test_collect_generic_private_slab_issues_flags_single_consumer_placeholder_module(
    tmp_path: Path,
) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'pkg-demo' / 'src' / 'pkg_demo' / '_support.py',
        'def helper() -> str:\n    return "ok"\n',
    )
    write_text_fixture(
        tmp_path / 'packages' / 'pkg-demo' / 'src' / 'pkg_demo' / 'tasks.py',
        'from ._support import helper\n\n\ndef run() -> str:\n    return helper()\n',
    )

    issues = module.collect_generic_private_slab_issues(tmp_path)

    assert issues == [
        'packages/pkg-demo/src/pkg_demo/_support.py: generic private slab `_support.py` has 1 '
        'production consumer (`packages/pkg-demo/src/pkg_demo/tasks.py`); merge it into that '
        'owner or promote a real shared kernel under a semantic domain name'
    ]


def test_collect_generic_private_slab_issues_rejects_generic_name_even_when_shared(
    tmp_path: Path,
) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'pkg-demo' / 'src' / 'pkg_demo' / '_shared.py',
        'def helper() -> str:\n    return "ok"\n',
    )
    write_text_fixture(
        tmp_path / 'packages' / 'pkg-demo' / 'src' / 'pkg_demo' / 'alpha.py',
        'from ._shared import helper\n\n\ndef run() -> str:\n    return helper()\n',
    )
    write_text_fixture(
        tmp_path / 'packages' / 'pkg-demo' / 'src' / 'pkg_demo' / 'beta.py',
        'from ._shared import helper\n\n\ndef run() -> str:\n    return helper()\n',
    )

    issues = module.collect_generic_private_slab_issues(tmp_path)

    assert issues == [
        'packages/pkg-demo/src/pkg_demo/_shared.py: generic private slab `_shared.py` has 2 '
        'production consumers (`packages/pkg-demo/src/pkg_demo/alpha.py`, '
        '`packages/pkg-demo/src/pkg_demo/beta.py`); rename it to a semantic shared owner or '
        'split helpers into concrete owners'
    ]


def test_collect_generic_private_slab_issues_flags_orphan_placeholder_module(
    tmp_path: Path,
) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'pkg-demo' / 'src' / 'pkg_demo' / '_runtime.py',
        'def helper() -> str:\n    return "ok"\n',
    )
    write_text_fixture(
        tmp_path / 'tests' / 'unit' / 'pkg_demo' / 'test_runtime.py',
        'from pkg_demo._runtime import helper\n\n\ndef test_helper() -> None:\n    assert helper() == "ok"\n',
    )

    issues = module.collect_generic_private_slab_issues(tmp_path)

    assert issues == [
        'packages/pkg-demo/src/pkg_demo/_runtime.py: generic private slab `_runtime.py` has no '
        'production consumers; delete it or merge it into the semantic owner module'
    ]

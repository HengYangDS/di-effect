"""Tests for di_effect_tooling.repo.policy.checks.cli.boundaries.callables.requirements."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.cli.boundaries.callables.requirements as module
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_scan_file_detects_builtin_callable_usage(tmp_path: Path) -> None:
    path = tmp_path / 'plugins.py'
    path.write_text('if callable(handler):\n    pass\n', encoding='utf-8')

    hits = module._scan_file(path)  # noqa: SLF001

    assert hits == [(1, 'if callable(handler):')]


def test_iter_targets_filters_folded_packages_from_topology(tmp_path: Path) -> None:
    keep_path = tmp_path / 'packages' / 'di-effect-demo' / 'plugins.py'
    keep_path.parent.mkdir(parents=True, exist_ok=True)
    keep_path.write_text('', encoding='utf-8')
    retired_path = tmp_path / 'packages' / 'di-effect-retired' / 'plugins.py'
    retired_path.parent.mkdir(parents=True, exist_ok=True)
    retired_path.write_text('', encoding='utf-8')
    write_toml_text_file(
        tmp_path / '.config' / 'tooling' / 'repo' / 'package_metadata.toml',
        """
[defaults]
canonical_package = "di-effect-demo"

[[package]]
name = "di-effect-demo"
track = "shared"
role = "kernel"
disposition = "keep"
reason = "active package"

[[package]]
name = "di-effect-retired"
track = "shared"
role = "adapter"
disposition = "fold"
target = "di-effect-demo"
reason = "retired package"
""".strip()
        + '\n',
        ensure_parent=True,
    )

    result = list(module._iter_targets(tmp_path))  # noqa: SLF001

    assert result == [keep_path]

"""Tests for scripts.checks.check_doc_depth."""

from pathlib import Path
from types import SimpleNamespace
from typing import List
from unittest.mock import ANY

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks.check_doc_depth import _find_deep_directories as find_deep_directories
from scripts.checks.check_doc_depth import _run
from scripts.checks.check_doc_depth import main

# ============================================================================
# find_deep_directories
# ============================================================================


def _make_tree(tmp_path: Path, dirs: List[str]) -> None:
    for d in dirs:
        (tmp_path / d).mkdir(parents=True, exist_ok=True)


def test_empty_directory(tmp_path: Path) -> None:
    assert find_deep_directories(tmp_path) == []


def test_within_limit(tmp_path: Path) -> None:
    _make_tree(tmp_path, ['a/b/c'])  # depth 3 == limit
    assert find_deep_directories(tmp_path, max_depth=3) == []


def test_exceeds_limit(tmp_path: Path) -> None:
    _make_tree(tmp_path, ['a/b/c/d'])  # depth 4
    violations = find_deep_directories(tmp_path, max_depth=3)
    assert len(violations) == 1
    rel, depth = violations[0]
    assert depth == 4
    assert str(rel) == str(Path('a/b/c/d'))


def test_exempt_dirs_skipped(tmp_path: Path) -> None:
    _make_tree(tmp_path, ['_build/a/b/c/d/e'])
    assert find_deep_directories(tmp_path, max_depth=1) == []


def test_custom_exempt(tmp_path: Path) -> None:
    _make_tree(tmp_path, ['vendor/a/b/c/d'])
    assert find_deep_directories(tmp_path, max_depth=1, exempt=('vendor',)) == []


def test_nonexistent_root(tmp_path: Path) -> None:
    assert find_deep_directories(tmp_path / 'nope') == []


# ============================================================================
# main (CLI)
# ============================================================================


def test_main_ok(tmp_path: Path) -> None:
    _make_tree(tmp_path, ['a/b'])
    assert main(['--root', str(tmp_path), '--max-depth', '3']) == 0


def test_main_fail(tmp_path: Path) -> None:
    _make_tree(tmp_path, ['a/b/c/d'])
    assert main(['--root', str(tmp_path), '--max-depth', '3']) == 1


def test_main_missing_root(tmp_path: Path) -> None:
    assert main(['--root', str(tmp_path / 'nope')]) == 1


def test_run_emits_failure_report_for_deep_directories(monkeypatch, tmp_path: Path) -> None:
    reports = []
    _make_tree(tmp_path, ['a/b/c/d'])
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = _run(SimpleNamespace(root=str(tmp_path), max_depth=3))

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Doc depth',
                rows=[('Root', tmp_path.as_posix()), ('Max depth', 3)],
                issues=['depth=4 a/b/c/d'],
                hint='flatten deep documentation directories or adjust exempt roots deliberately',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': ANY,
                'report_sections': ANY,
            },
        )
    ]


def test_run_emits_success_when_depth_is_within_limit(monkeypatch, tmp_path: Path) -> None:
    messages = []
    _make_tree(tmp_path, ['a/b'])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = _run(SimpleNamespace(root=str(tmp_path), max_depth=3))

    assert exit_code == 0
    assert messages == [
        'Doc depth passed: all directories under {0} are within depth 3.'.format(
            tmp_path.as_posix()
        )
    ]

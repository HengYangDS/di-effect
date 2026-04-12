"""Tests for di_effect_tooling.repo.paths.strings."""

import os

from di_effect_tooling.repo.paths.strings import normalize_pythonpath
from di_effect_tooling.repo.paths.strings import normalize_rel_path
from di_effect_tooling.repo.paths.strings import normalize_repo_path
from di_effect_tooling.repo.paths.strings import normalize_slash_path


def test_normalize_slash_path_rewrites_backslashes() -> None:
    assert normalize_slash_path(r'C:\repo\packages\demo\src') == 'C:/repo/packages/demo/src'


def test_normalize_rel_path_rewrites_backslashes_and_dot_prefix() -> None:
    assert normalize_rel_path(r'.\config\repo\policy.toml') == 'config/repo/policy.toml'


def test_normalize_repo_path_drops_blank_and_dot() -> None:
    assert normalize_repo_path(' . ') == ''
    assert normalize_repo_path('./docs/README.md') == 'docs/README.md'


def test_normalize_pythonpath_rewrites_each_entry() -> None:
    value = os.pathsep.join((r'C:\repo', r'D:\repo\packages\demo\src'))

    assert normalize_pythonpath(value) == 'C:/repo{0}D:/repo/packages/demo/src'.format(os.pathsep)

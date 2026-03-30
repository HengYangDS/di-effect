"""Tests for di_effect_tooling.repo.pythonpath."""

import os
import sys
from pathlib import Path
from unittest.mock import patch

from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.pythonpath import apply_sys_path
from di_effect_tooling.repo.pythonpath import build_mapped_pythonpath
from di_effect_tooling.repo.pythonpath import build_pythonpath

# ============================================================================
# build_pythonpath
# ============================================================================


class TestBuildPythonpath:
    def test_includes_root(self, tmp_path: Path) -> None:
        (tmp_path / 'packages').mkdir()
        result = build_pythonpath(tmp_path, include_root=True)
        assert str(tmp_path) in result

    def test_excludes_root(self, tmp_path: Path) -> None:
        (tmp_path / 'packages').mkdir()
        result = build_pythonpath(tmp_path, include_root=False)
        parts = result.split(os.pathsep)
        assert str(tmp_path) not in parts or all(p != str(tmp_path) for p in parts)


# ============================================================================
# apply_sys_path
# ============================================================================


class TestApplySysPath:
    def test_adds_entries_to_sys_path(self, tmp_path: Path) -> None:
        (tmp_path / 'packages').mkdir()
        original = sys.path[:]
        try:
            apply_sys_path(tmp_path, include_root=True)
            assert str(tmp_path) in sys.path
        finally:
            sys.path[:] = original

    def test_no_duplicate_entries(self, tmp_path: Path) -> None:
        (tmp_path / 'packages').mkdir()
        original = sys.path[:]
        try:
            apply_sys_path(tmp_path, include_root=True)
            apply_sys_path(tmp_path, include_root=True)
            count = sys.path.count(str(tmp_path))
            assert count == 1
        finally:
            sys.path[:] = original


# ============================================================================
# build_mapped_pythonpath
# ============================================================================


class TestBuildMappedPythonpath:
    def test_projects_root_and_package_srcs_onto_target_root(self, tmp_path: Path) -> None:
        (tmp_path / 'packages' / 'demo-a' / 'src').mkdir(parents=True)
        (tmp_path / 'packages' / 'demo-b' / 'src').mkdir(parents=True)

        result = build_mapped_pythonpath(tmp_path, '/shadow/repo', pathsep=':')

        assert result == (
            '/shadow/repo'
            ':/shadow/repo/packages/demo-a/src'
            ':/shadow/repo/packages/demo-b/src'
        )

    def test_can_exclude_projected_root(self, tmp_path: Path) -> None:
        (tmp_path / 'packages' / 'demo-a' / 'src').mkdir(parents=True)

        result = build_mapped_pythonpath(
            tmp_path,
            '/shadow/repo',
            include_root=False,
            pathsep=':',
        )

        assert result == '/shadow/repo/packages/demo-a/src'


# ============================================================================
# apply_pythonpath
# ============================================================================


class TestApplyPythonpath:
    def test_sets_pythonpath(self, tmp_path: Path) -> None:
        (tmp_path / 'packages').mkdir()
        (tmp_path / 'var' / 'cache' / 'pycache').mkdir(parents=True)
        env = apply_pythonpath(env={}, root=tmp_path)
        assert 'PYTHONPATH' in env
        assert str(tmp_path) in env['PYTHONPATH']

    def test_sets_pycache_prefix(self, tmp_path: Path) -> None:
        (tmp_path / 'packages').mkdir()
        env = apply_pythonpath(env={}, root=tmp_path)
        assert 'PYTHONPYCACHEPREFIX' in env

    def test_sets_hypothesis_dir(self, tmp_path: Path) -> None:
        (tmp_path / 'packages').mkdir()
        env = apply_pythonpath(env={}, root=tmp_path)
        assert 'HYPOTHESIS_STORAGE_DIRECTORY' in env

    def test_preserves_existing_env(self, tmp_path: Path) -> None:
        (tmp_path / 'packages').mkdir()
        env = apply_pythonpath(env={'MY_VAR': 'hello'}, root=tmp_path)
        assert env['MY_VAR'] == 'hello'

    def test_does_not_override_existing_dontwritebytecode(self, tmp_path: Path) -> None:
        (tmp_path / 'packages').mkdir()
        env = apply_pythonpath(
            env={'PYTHONDONTWRITEBYTECODE': '0'},
            root=tmp_path,
        )
        assert env['PYTHONDONTWRITEBYTECODE'] == '0'

    def test_hypothesis_override_when_default_location(self, tmp_path: Path) -> None:
        (tmp_path / 'packages').mkdir()
        env = apply_pythonpath(
            env={'HYPOTHESIS_STORAGE_DIRECTORY': '/var/lib/.hypothesis'},
            root=tmp_path,
        )
        # Should override because path ends with .hypothesis
        assert not env['HYPOTHESIS_STORAGE_DIRECTORY'].endswith('.hypothesis')

    def test_hypothesis_not_overridden_for_custom_path(self, tmp_path: Path) -> None:
        (tmp_path / 'packages').mkdir()
        custom = str(tmp_path / 'my_hypothesis')
        env = apply_pythonpath(
            env={'HYPOTHESIS_STORAGE_DIRECTORY': custom},
            root=tmp_path,
        )
        assert env['HYPOTHESIS_STORAGE_DIRECTORY'] == custom


# ============================================================================
# _needs_hypothesis_override (tested via apply_pythonpath)
# ============================================================================


class TestNeedsHypothesisOverride:
    def test_dotdir_needs_override(self) -> None:
        from di_effect_tooling.repo.pythonpath import _needs_hypothesis_override

        assert _needs_hypothesis_override('/var/lib/.hypothesis')

    def test_nested_dotdir_needs_override(self) -> None:
        from di_effect_tooling.repo.pythonpath import _needs_hypothesis_override

        assert _needs_hypothesis_override('D:\\cache\\.hypothesis\\db')

    def test_custom_path_no_override(self) -> None:
        from di_effect_tooling.repo.pythonpath import _needs_hypothesis_override

        assert not _needs_hypothesis_override('/tmp/my_hypo_storage')


# ============================================================================
# _add_warning_filter
# ============================================================================


class TestAddWarningFilter:
    def test_no_op_below_314(self) -> None:
        from di_effect_tooling.repo.pythonpath import _add_warning_filter

        env: dict = {}
        with patch(
            'di_effect_tooling.repo.pythonpath.is_python_at_least',
            return_value=False,
        ):
            _add_warning_filter(env)
        assert 'PYTHONWARNINGS' not in env

    def test_adds_filter_on_314(self) -> None:
        from di_effect_tooling.repo.pythonpath import _add_warning_filter

        env: dict = {}
        with patch(
            'di_effect_tooling.repo.pythonpath.is_python_at_least',
            return_value=True,
        ):
            _add_warning_filter(env)
        assert 'ignore::SyntaxWarning' in env.get('PYTHONWARNINGS', '')

    def test_appends_to_existing(self) -> None:
        from di_effect_tooling.repo.pythonpath import _add_warning_filter

        env = {'PYTHONWARNINGS': 'default::DeprecationWarning'}
        with patch(
            'di_effect_tooling.repo.pythonpath.is_python_at_least',
            return_value=True,
        ):
            _add_warning_filter(env)
        assert 'ignore::SyntaxWarning' in env['PYTHONWARNINGS']
        assert 'default::DeprecationWarning' in env['PYTHONWARNINGS']

    def test_no_duplicate_if_already_present(self) -> None:
        from di_effect_tooling.repo.pythonpath import _add_warning_filter

        env = {'PYTHONWARNINGS': 'ignore::SyntaxWarning'}
        with patch(
            'di_effect_tooling.repo.pythonpath.is_python_at_least',
            return_value=True,
        ):
            _add_warning_filter(env)
        assert env['PYTHONWARNINGS'].count('ignore::SyntaxWarning') == 1

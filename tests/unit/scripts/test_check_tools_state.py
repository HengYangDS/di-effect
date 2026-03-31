"""Tests for scripts.checks.check_tools_state."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import ANY

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_tools_state as module

# ============================================================================
# Tests
# ============================================================================


def test_main_emits_failure_report_for_state_and_cache_entries(monkeypatch, tmp_path: Path):
    reports = []
    state_late = tmp_path / 'tools' / 'zeta' / 'state.db'
    state_early = tmp_path / 'tools' / 'alpha' / 'state.db'
    cache_late = tmp_path / 'tools' / 'zeta' / '__pycache__'
    cache_early = tmp_path / 'tools' / 'alpha' / '__pycache__'

    def _iter_paths(root: Path, patterns, **_kwargs):
        if tuple(patterns) == tuple(module.TOOLS_STATE_PATTERNS):
            return [state_late, state_early]
        if tuple(patterns) == tuple(module.TOOLS_CACHE_PATTERNS):
            return [cache_late, cache_early]
        raise AssertionError('unexpected pattern set')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'iter_paths_by_root_glob', _iter_paths)  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Tools state',
                issues=[
                    'tool state: tools/alpha/state.db',
                    'tool state: tools/zeta/state.db',
                    'tool cache: tools/alpha/__pycache__',
                    'tool cache: tools/zeta/__pycache__',
                ],
                hint='move tool state under var/tools and remove tool cache directories from tools/',
                issue_title='Unexpected entries',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': ANY,
                'report_sections': ANY,
            },
        )
    ]


def test_main_emits_success_when_tools_tree_is_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'iter_paths_by_root_glob',
        lambda _root, _patterns, **_kwargs: [],
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Tools state passed.']

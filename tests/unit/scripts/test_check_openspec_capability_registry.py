"""Tests for scripts.checks.check_openspec_capability_registry."""

# ============================================================================
# Imports
# ============================================================================

import runpy
import sys
from pathlib import Path

from scripts.checks import check_openspec_capability_registry as module

# ============================================================================
# Tests
# ============================================================================


def test_main_passes_when_registry_matches_live_specs(monkeypatch) -> None:
    emitted = []
    monkeypatch.setitem(
        module.main.__globals__,
        'read_live_capability_catalog',
        lambda root: {'change-lifecycle': 'change lifecycle'},
    )
    monkeypatch.setitem(
        module.main.__globals__,
        'load_openspec_capability_profiles',
        lambda root: {'change-lifecycle': object()},
    )
    monkeypatch.setitem(
        module.main.__globals__,
        'validate_capability_profiles',
        lambda profiles, *, live_capabilities, root: [],
    )
    monkeypatch.setitem(module.main.__globals__, 'repo_root', lambda: None)
    monkeypatch.setitem(
        module.main.__globals__,
        'emit_check_success',
        lambda title, *, detail=None: emitted.append((title, detail)),
    )

    assert module.main() == 0
    assert emitted == [
        (
            'OpenSpec capability profiles',
            'all tracked profiles align with the live capability catalog',
        )
    ]


def test_main_fails_when_registry_does_not_cover_live_specs(monkeypatch) -> None:
    emitted = []
    monkeypatch.setitem(
        module.main.__globals__,
        'read_live_capability_catalog',
        lambda root: {'change-lifecycle': 'change lifecycle'},
    )
    monkeypatch.setitem(
        module.main.__globals__,
        'load_openspec_capability_profiles',
        lambda root: {},
    )
    monkeypatch.setitem(
        module.main.__globals__,
        'validate_capability_profiles',
        lambda profiles, *, live_capabilities, root: [
            'live capability `change-lifecycle` is missing sibling `capability.toml`'
        ],
    )
    monkeypatch.setitem(module.main.__globals__, 'repo_root', lambda: None)
    monkeypatch.setitem(
        module.main.__globals__,
        'emit_check_failure_report',
        lambda title, **kwargs: emitted.append((title, kwargs)),
    )

    assert module.main() == 1
    assert emitted == [
        (
            'OpenSpec capability profiles',
            {
                'rows': [('Profiles', 0), ('Live capabilities', 1)],
                'issues': [
                    'live capability `change-lifecycle` is missing sibling `capability.toml`'
                ],
                'hint': (
                    'update capability.toml files and family metadata so tracked profiles align '
                    'with the live capability catalog'
                ),
                'issue_title': 'Alignment issues',
            },
        )
    ]


def test_direct_script_loading_bootstraps_repo_root(monkeypatch) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    script_path = repo_root / 'scripts' / 'checks' / 'check_openspec_capability_registry.py'
    original_sys_path = list(sys.path)
    filtered_sys_path = [str(script_path.parent)]
    for entry in original_sys_path:
        if not entry:
            continue
        try:
            if Path(entry).resolve() == repo_root:
                continue
        except OSError:
            pass
        filtered_sys_path.append(entry)
    monkeypatch.setattr(sys, 'path', filtered_sys_path)

    for module_name in (
        'scripts',
        'scripts.checks',
        'scripts.checks.check_openspec_capability_profiles',
        'scripts.checks.check_openspec_capability_registry',
    ):
        monkeypatch.delitem(sys.modules, module_name, raising=False)

    namespace = runpy.run_path(str(script_path), run_name='__not_main__')

    assert callable(namespace['main'])

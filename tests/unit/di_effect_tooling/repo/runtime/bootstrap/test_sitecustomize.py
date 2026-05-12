"""Tests for repo startup hook failure boundaries."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import sitecustomize as module

# ============================================================================
# Tests
# ============================================================================


def test_optional_startup_hook_swallows_missing_dependency() -> None:
    called = []

    def failing_hook() -> None:
        called.append('hook')
        raise ModuleNotFoundError("No module named 'typing_extensions'")

    module._run_optional_startup_hook(failing_hook)  # noqa: SLF001

    assert called == ['hook']


def test_run_startup_keeps_python_startup_clean_when_repo_deps_are_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events = []

    def missing_dependency_hook() -> None:
        events.append('emit')
        raise ModuleNotFoundError("No module named 'lazy_object_proxy'")

    monkeypatch.setattr(module, 'bootstrap_repo_paths', lambda _root: events.append('bootstrap'))
    monkeypatch.setattr(module, '_configure_emit_line', missing_dependency_hook)
    monkeypatch.setattr(
        module, '_configure_hypothesis_storage', lambda: events.append('hypothesis')
    )
    monkeypatch.setattr(module, '_suppress_third_party_warnings', lambda: events.append('warnings'))
    monkeypatch.setattr(module, '_cleanup_self_pycache', lambda: events.append('cleanup'))
    monkeypatch.setattr(module, '_register_pycache_cleanup', lambda: events.append('register'))
    monkeypatch.setattr(module, '_start_coverage', lambda: events.append('coverage'))

    module._run_startup()  # noqa: SLF001

    assert events == [
        'bootstrap',
        'emit',
        'hypothesis',
        'warnings',
        'cleanup',
        'register',
        'coverage',
    ]

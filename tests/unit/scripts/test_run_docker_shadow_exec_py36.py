"""Python 3.6 compatibility tests for docker shadow execution helpers."""

# ============================================================================
# Imports
# ============================================================================

from scripts.run import docker_shadow_exec_shared as shadow_shared

# ============================================================================
# Tests
# ============================================================================


def test_resolve_shadow_root_falls_back_when_time_ns_is_unavailable(monkeypatch):
    monkeypatch.delattr(shadow_shared.time, 'time_ns', raising=False)  # noqa: SLF001
    monkeypatch.setattr(shadow_shared.time, 'time', lambda: 12.3456789)  # noqa: SLF001
    monkeypatch.setattr(shadow_shared.os, 'getpid', lambda: 321)  # noqa: SLF001

    resolved, ephemeral = shadow_shared._resolve_shadow_root(  # noqa: SLF001
        shadow_shared._DEFAULT_SHADOW_ROOT  # noqa: SLF001
    )

    assert (resolved, ephemeral) == ('/tmp/di-effect-shadow/repo-321-12345678900', True)


def test_shadow_pycache_prefix_falls_back_when_time_ns_is_unavailable(monkeypatch):
    monkeypatch.delattr(shadow_shared.time, 'time_ns', raising=False)  # noqa: SLF001
    monkeypatch.setattr(shadow_shared.time, 'time', lambda: 12.3456789)  # noqa: SLF001
    monkeypatch.setattr(shadow_shared.os, 'getpid', lambda: 321)  # noqa: SLF001

    prefix = shadow_shared._shadow_pycache_prefix('/tmp/shadow-root')  # noqa: SLF001

    assert prefix == '/tmp/shadow-root/var/cache/pycache/321-12345678900'

"""Tests for scripts.generate.generate_completions."""

# ============================================================================
# Imports
# ============================================================================

from scripts.generate import generate_completions

# ============================================================================
# Tests
# ============================================================================


def test_render_completion_executes_shell_complete_under_lock(monkeypatch):
    class _TrackingLock:
        def __init__(self):
            self.entered = False

        def __enter__(self):
            self.entered = True
            return self

        def __exit__(self, exc_type, exc, tb):  # noqa: ANN001
            self.entered = False
            return False

    lock = _TrackingLock()
    observed = {'inside_lock': False}

    def _fake_shell_complete(command, ctx_args, prog_name, complete_var, instruction):  # noqa: ANN001
        observed['inside_lock'] = lock.entered
        print(f'{prog_name}:{instruction}')  # noqa: T201

    monkeypatch.setattr(generate_completions, 'COMPLETION_RENDER_LOCK', lock)
    monkeypatch.setattr(generate_completions, 'get_command', lambda app: 'cmd')
    monkeypatch.setattr(
        generate_completions.click.shell_completion,
        'shell_complete',
        _fake_shell_complete,
    )

    rendered = generate_completions._render_completion(object(), 'bash', 'demo')  # noqa: SLF001
    assert observed['inside_lock'] is True
    assert rendered == 'demo:bash_source\n'

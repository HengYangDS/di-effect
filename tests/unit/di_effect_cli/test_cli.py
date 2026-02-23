"""Tests for di-effect-cli helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_cli.cli as cli_module

# ============================================================================
# Helpers
# ============================================================================


class FakeOptional:
    def __init__(self, available, module=None):
        self.available = available
        self._module = module

    def require(self, _feature=''):
        if not self.available:
            raise RuntimeError('missing dependency')
        return self._module


# ============================================================================
# Tests
# ============================================================================


def test_rich_print_fallback(monkeypatch, capsys):
    monkeypatch.setattr(cli_module, '_RICH', FakeOptional(False))
    cli_module.rich_print('hello')
    captured = capsys.readouterr().out
    assert 'hello' in captured


def test_progress_fallback(monkeypatch):
    monkeypatch.setattr(cli_module, '_TQDM', FakeOptional(False))
    items = [1, 2, 3]
    assert list(cli_module.progress(items)) == items


def test_rich_print_available(monkeypatch):
    calls = []

    class DummyRich:
        def render(self, *args, **kwargs):
            calls.append((args, kwargs))

        def __getattr__(self, name):
            if name == 'print':
                return self.render
            raise AttributeError(name)

    monkeypatch.setattr(cli_module, '_RICH', FakeOptional(True, DummyRich()))
    cli_module.rich_print('ok')
    assert calls


def test_progress_available(monkeypatch):
    class DummyTqdm:
        def tqdm(self, iterable, **kwargs):
            return ['wrapped', *list(iterable)]

    monkeypatch.setattr(cli_module, '_TQDM', FakeOptional(True, DummyTqdm()))
    assert list(cli_module.progress([1])) == ['wrapped', 1]


def test_require_typer(monkeypatch):
    sentinel = object()
    monkeypatch.setattr(cli_module, '_typer', sentinel)
    assert cli_module.require_typer('cli') is sentinel

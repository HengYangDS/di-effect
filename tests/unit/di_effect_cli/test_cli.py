"""Tests for di-effect-cli helpers."""

# ============================================================================
# Imports
# ============================================================================

import sys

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


def test_rich_print_fallback_when_print_missing(monkeypatch):
    captured = {}

    class DummyRich:
        pass

    def fake_echo(message, nl=False, err=False, **kwargs):
        captured['message'] = message
        captured['err'] = err

    monkeypatch.setattr(cli_module, '_RICH', FakeOptional(True, DummyRich()))
    monkeypatch.setattr(cli_module._typer, 'echo', fake_echo)
    cli_module.rich_print('hello')
    assert 'hello' in captured['message']
    assert captured['err'] is False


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


def test_echo_writes_to_stderr(monkeypatch):
    captured = {}

    def fake_echo(message, nl=False, err=False, **kwargs):
        captured['message'] = message
        captured['err'] = err

    monkeypatch.setattr(cli_module._typer, 'echo', fake_echo)
    cli_module._echo('boom', file=sys.stderr)
    assert captured['err'] is True
    assert 'boom' in captured['message']


def test_echo_writes_to_file():
    class DummyFile:
        def __init__(self):
            self.data = ''

        def write(self, message):
            self.data += message

    dummy = DummyFile()
    cli_module._echo('hi', file=dummy, end='!')
    assert dummy.data == 'hi!'

"""Tests for di-effect-cli helpers."""

# ============================================================================
# Imports
# ============================================================================

import sys

import pytest

import di_effect_cli.console as console_module

# ============================================================================
# Fakes
# ============================================================================


class FakeOptional:
    def __init__(self, available: object, module: object = None) -> None:
        self.available = available
        self._module = module

    def require(self, _feature: object = '') -> object:
        if not self.available:
            raise RuntimeError('missing dependency')
        return self._module


# ============================================================================
# Tests
# ============================================================================


def test_rich_print_fallback(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(console_module, '_RICH', FakeOptional(False))
    console_module.rich_print('hello')
    captured = capsys.readouterr().out
    assert 'hello' in captured


def test_progress_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(console_module, '_TQDM', FakeOptional(False))
    items = [1, 2, 3]
    assert list(console_module.progress(items)) == items


def test_rich_print_available(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    class DummyRich:
        def render(self, *args: object, **kwargs: object) -> None:
            calls.append((args, kwargs))

        def __getattr__(self, name: object) -> object:
            if name == 'print':
                return self.render
            raise AttributeError(name)

    monkeypatch.setattr(console_module, '_RICH', FakeOptional(True, DummyRich()))
    console_module.rich_print('ok')
    assert calls


def test_rich_print_fallback_when_print_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    class DummyRich:
        pass

    def fake_echo(
        message: object, nl: object = False, err: object = False, **kwargs: object
    ) -> None:
        captured['message'] = message
        captured['err'] = err

    monkeypatch.setattr(console_module, '_RICH', FakeOptional(True, DummyRich()))
    monkeypatch.setattr(console_module.typer, 'echo', fake_echo)
    console_module.rich_print('hello')
    assert 'hello' in captured['message']
    assert captured['err'] is False


def test_progress_available(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyTqdm:
        def tqdm(self, iterable: object, **kwargs: object) -> object:
            return ['wrapped', *list(iterable)]

    monkeypatch.setattr(console_module, '_TQDM', FakeOptional(True, DummyTqdm()))
    assert list(console_module.progress([1])) == ['wrapped', 1]


def test_require_typer(monkeypatch: pytest.MonkeyPatch) -> None:
    sentinel = object()
    monkeypatch.setattr(console_module, 'typer', sentinel)
    assert console_module.require_typer('cli') is sentinel


def test_echo_writes_to_stderr(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def fake_echo(
        message: object, nl: object = False, err: object = False, **kwargs: object
    ) -> None:
        captured['message'] = message
        captured['err'] = err

    monkeypatch.setattr(console_module.typer, 'echo', fake_echo)
    console_module._echo('boom', file=sys.stderr)
    assert captured['err'] is True
    assert 'boom' in captured['message']


def test_echo_writes_to_file() -> None:
    class DummyFile:
        def __init__(self) -> None:
            self.data = ''

        def write(self, message: object) -> None:
            self.data += message

    dummy = DummyFile()
    console_module._echo('hi', file=dummy, end='!')
    assert dummy.data == 'hi!'

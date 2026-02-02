"""Allure helpers for tests (no-op when allure is unavailable)."""

import json
from contextlib import contextmanager
from typing import Any
from typing import Callable
from typing import Iterator

try:
    import allure as _allure  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    _allure = None


def _decorator(value: Callable[[Callable[..., Any]], Callable[..., Any]]) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    if _allure is None:
        def no_op(func: Callable[..., Any]) -> Callable[..., Any]:
            return func
        return no_op
    return value


def feature(name: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    return _decorator(_allure.feature(name)) if _allure else _decorator(lambda func: func)


def story(name: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    return _decorator(_allure.story(name)) if _allure else _decorator(lambda func: func)


def severity(level: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    return _decorator(_allure.severity(level)) if _allure else _decorator(lambda func: func)


@contextmanager
def step(title: str) -> Iterator[None]:
    if _allure is None:
        yield
        return
    with _allure.step(title):
        yield


def attach_json(name: str, payload: Any) -> None:
    if _allure is None:
        return
    _allure.attach(
        json.dumps(payload, indent=2, sort_keys=True, default=str),
        name,
        _allure.attachment_type.JSON,
    )


def attach_text(name: str, text: str) -> None:
    if _allure is None:
        return
    _allure.attach(text, name, _allure.attachment_type.TEXT)


__all__ = [
    'attach_json',
    'attach_text',
    'feature',
    'severity',
    'step',
    'story',
]

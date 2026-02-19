"""Allure helpers for tests (no-op when allure is unavailable)."""

# ============================================================================
# Imports
# ============================================================================

import json
from contextlib import contextmanager
from typing import Any
from typing import Callable
from typing import Iterator
from typing import Mapping
from typing import Optional
from typing import Sequence

# ============================================================================
# Helpers
# ============================================================================

try:
    import allure as _allure  # type: ignore
except ImportError:  # pragma: no cover - optional dependency
    _allure = None

__all__ = [
    'attach_csv',
    'attach_csv_rows',
    'attach_json',
    'attach_markdown',
    'attach_text',
    'dynamic_epic',
    'dynamic_feature',
    'dynamic_label',
    'dynamic_parent_suite',
    'dynamic_story',
    'dynamic_sub_suite',
    'dynamic_suite',
    'dynamic_tag',
    'epic',
    'feature',
    'label',
    'link',
    'parent_suite',
    'severity',
    'step',
    'story',
    'sub_suite',
    'suite',
    'tag',
]


def _decorator(
    value: Callable[[Callable[..., Any]], Callable[..., Any]],
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Internal helper for decorator."""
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


def epic(name: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    return _decorator(_allure.epic(name)) if _allure else _decorator(lambda func: func)


def suite(name: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    return _decorator(_allure.suite(name)) if _allure else _decorator(lambda func: func)


def parent_suite(name: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    return _decorator(_allure.parent_suite(name)) if _allure else _decorator(lambda func: func)


def sub_suite(name: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    return _decorator(_allure.sub_suite(name)) if _allure else _decorator(lambda func: func)


def tag(name: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    return _decorator(_allure.tag(name)) if _allure else _decorator(lambda func: func)


def label(name: str, value: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    if _allure is None:
        return _decorator(lambda func: func)
    return _decorator(_allure.label(name, value))


def link(
    url: str, name: Optional[str] = None, link_type: Optional[str] = None
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    if _allure is None:
        return _decorator(lambda func: func)
    return _decorator(_allure.link(url, name=name, link_type=link_type))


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


def attach_markdown(name: str, text: str) -> None:
    if _allure is None:
        return
    attachment_type = getattr(_allure.attachment_type, 'MARKDOWN', None)
    if attachment_type is None:
        attachment_type = _allure.attachment_type.TEXT
    _allure.attach(text, name, attachment_type)


def attach_csv(name: str, text: str) -> None:
    if _allure is None:
        return
    attachment_type = getattr(_allure.attachment_type, 'CSV', None)
    if attachment_type is None:
        attachment_type = _allure.attachment_type.TEXT
    _allure.attach(text, name, attachment_type)


def _format_csv_rows(rows: Sequence[Mapping[str, Any]]) -> str:
    """Internal helper for format csv rows."""
    if not rows:
        return ''
    columns = list(rows[0].keys())
    lines = [','.join(columns)]
    for row in rows:
        values = [str(row.get(column, '')) for column in columns]
        lines.append(','.join(values))
    return '\n'.join(lines)


def attach_csv_rows(name: str, rows: Sequence[Mapping[str, Any]]) -> None:
    text = _format_csv_rows(rows)
    if not text:
        return
    attach_csv(name, text)


def dynamic_epic(name: str) -> None:
    if _allure is None:
        return
    _allure.dynamic.epic(name)


def dynamic_feature(name: str) -> None:
    if _allure is None:
        return
    _allure.dynamic.feature(name)


def dynamic_story(name: str) -> None:
    if _allure is None:
        return
    _allure.dynamic.story(name)


def dynamic_parent_suite(name: str) -> None:
    if _allure is None:
        return
    _allure.dynamic.parent_suite(name)


def dynamic_suite(name: str) -> None:
    if _allure is None:
        return
    _allure.dynamic.suite(name)


def dynamic_sub_suite(name: str) -> None:
    if _allure is None:
        return
    _allure.dynamic.sub_suite(name)


def dynamic_label(name: str, value: str) -> None:
    if _allure is None:
        return
    _allure.dynamic.label(name, value)


def dynamic_tag(name: str) -> None:
    if _allure is None:
        return
    _allure.dynamic.tag(name)

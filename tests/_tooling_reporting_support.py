"""Shared reporting-output capture helpers for unit tests.

Boundary: test-only helpers for monkeypatching modules that expose ``emit_line``.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

import pytest

from di_effect_tooling.cli.reporting.presentation import render_report_payload

# ============================================================================
# Public API
# ============================================================================

EmitCall = Tuple[Tuple[object, ...], Dict[str, object]]
IssueCheckCall = Tuple[str, object, Dict[str, object]]
MessageSink = Callable[[str], None]
MessageFileSink = Callable[..., None]


def capture_message_sink() -> Tuple[List[str], MessageSink]:
    """Return a message list plus append sink for injected emit callbacks."""
    messages: List[str] = []
    return messages, messages.append


def capture_message_file_sink() -> Tuple[List[Tuple[object, object]], MessageFileSink]:
    """Return emitted ``(message, file)`` pairs plus a matching sink."""
    messages: List[Tuple[object, object]] = []

    def _emit(message: object, *, file: object = None) -> None:
        messages.append((message, file))

    return messages, _emit


def capture_emit_lines(
    monkeypatch: pytest.MonkeyPatch,
    target: object,
    *,
    attr: str = 'emit_line',
) -> List[str]:
    """Capture messages emitted through one line-emitter attribute."""
    messages: List[str] = []
    monkeypatch.setattr(
        target,
        attr,
        lambda message, *_args, **_kwargs: messages.append(message),
    )
    return messages


def capture_emit_calls(
    monkeypatch: pytest.MonkeyPatch,
    target: object,
    *,
    attr: str = 'emit_line',
) -> List[EmitCall]:
    """Capture full calls emitted through one output attribute."""
    calls: List[EmitCall] = []
    monkeypatch.setattr(target, attr, lambda *values, **kwargs: calls.append((values, kwargs)))
    return calls


def capture_structured_reports(
    monkeypatch: pytest.MonkeyPatch,
    target: object,
    *,
    attr: str = 'emit_structured_report',
) -> List[str]:
    """Capture rendered reports emitted through one structured report attribute."""
    messages: List[str] = []
    monkeypatch.setattr(
        target,
        attr,
        lambda title, sections, **_kwargs: messages.append(render_report_payload(title, sections)),
    )
    return messages


def capture_issue_check_calls(
    monkeypatch: pytest.MonkeyPatch,
    target: object,
    *,
    attr: str = 'emit_issue_check',
    exit_code: Optional[int] = None,
) -> List[IssueCheckCall]:
    """Capture direct calls to the shared issue-check emitter."""
    calls: List[IssueCheckCall] = []

    def _emit(title: str, subject: object, **kwargs: object) -> int:
        calls.append((title, subject, kwargs))
        if exit_code is not None:
            return exit_code
        collect_issues = kwargs['collect_issues']
        return 1 if tuple(collect_issues(subject)) else 0

    monkeypatch.setattr(target, attr, _emit)
    return calls


def capture_check_skips(
    monkeypatch: pytest.MonkeyPatch,
    target: object,
    *,
    messages: Optional[List[str]] = None,
) -> List[str]:
    """Capture standard ``emit_check_skip`` messages."""
    captured = messages if messages is not None else []
    monkeypatch.setattr(
        target,
        'emit_check_skip',
        lambda label, *, reason: captured.append(f'{label} skipped: {reason}.'),
    )
    return captured


def silence_emit_lines(monkeypatch: pytest.MonkeyPatch, target: object) -> None:
    """Silence messages emitted through ``target.emit_line``."""
    monkeypatch.setattr(target, 'emit_line', lambda *_args, **_kwargs: None)

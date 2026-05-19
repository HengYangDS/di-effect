"""Shared reporting-output capture helpers for unit tests.

Boundary: test-only helpers for monkeypatching modules that expose ``emit_line``.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable

import pytest

from di_effect_tooling.cli.reporting.presentation import render_report_payload

# ============================================================================
# Test Data
# ============================================================================

EmitCall = tuple[tuple[object, ...], dict[str, object]]
IssueCheckCall = tuple[str, object, dict[str, object]]
MessageSink = Callable[[str], None]
MessageFileSink = Callable[..., None]

# ============================================================================
# Public API
# ============================================================================


def capture_message_sink() -> tuple[list[str], MessageSink]:
    """Return a message list plus append sink for injected emit callbacks."""
    messages: list[str] = []
    return messages, messages.append


def capture_message_file_sink() -> tuple[list[tuple[object, object]], MessageFileSink]:
    """Return emitted ``(message, file)`` pairs plus a matching sink."""
    messages: list[tuple[object, object]] = []

    def _emit(message: object, *, file: object = None) -> None:
        messages.append((message, file))

    return messages, _emit


def capture_emit_lines(
    monkeypatch: pytest.MonkeyPatch,
    target: object,
    *,
    attr: str = 'emit_line',
) -> list[str]:
    """Capture messages emitted through one line-emitter attribute."""
    messages: list[str] = []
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
) -> list[EmitCall]:
    """Capture full calls emitted through one output attribute."""
    calls: list[EmitCall] = []
    monkeypatch.setattr(target, attr, lambda *values, **kwargs: calls.append((values, kwargs)))
    return calls


def capture_structured_reports(
    monkeypatch: pytest.MonkeyPatch,
    target: object,
    *,
    attr: str = 'emit_structured_report',
) -> list[str]:
    """Capture rendered reports emitted through one structured report attribute."""
    messages: list[str] = []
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
    exit_code: int | None = None,
) -> list[IssueCheckCall]:
    """Capture direct calls to the shared issue-check emitter."""
    calls: list[IssueCheckCall] = []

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
    messages: list[str] | None = None,
) -> list[str]:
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

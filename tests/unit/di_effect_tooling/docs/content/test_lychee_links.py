"""Tests for lychee-backed documentation link probes."""

# ============================================================================
# Imports
# ============================================================================

import json
from types import SimpleNamespace

import pytest

import di_effect_tooling.docs.content.lychee_links as lychee_links

# ============================================================================
# Tests
# ============================================================================


def test_lychee_link_probe_emits_labeled_summary(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = {}
    emitted: list[str] = []
    payload = {
        'total': 12,
        'unique': 7,
        'successful': 5,
        'unknown': 0,
        'unsupported': 0,
        'timeouts': 0,
        'errors': 0,
        'excludes': 7,
    }

    monkeypatch.setattr(lychee_links, 'find_executable', lambda name: '/usr/bin/lychee')
    monkeypatch.setattr(lychee_links, 'emit_line', lambda message: emitted.append(str(message)))
    monkeypatch.setattr(
        lychee_links,
        'run_command',
        lambda command, **kwargs: (
            captured.update({'command': command, 'kwargs': kwargs})
            or SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr='')
        ),
    )

    exit_code = lychee_links.run(
        SimpleNamespace(
            probe='external-links',
            lychee_config='.config/tooling/docs/lychee.toml',
            paths=['README.md'],
        )
    )

    assert exit_code == 0
    assert captured['command'][:11] == [
        '/usr/bin/lychee',
        '--config',
        '.config/tooling/docs/lychee.toml',
        '--format',
        'json',
        '--no-progress',
        '--scheme',
        'http',
        '--scheme',
        'https',
        '--scheme',
    ]
    assert 'mailto' in captured['command']
    assert captured['command'][-1] == 'README.md'
    assert captured['kwargs']['capture_output'] is True
    assert (
        'Lychee external links passed: checked=5 total=12 unique=7 ok=5 errors=0 excluded=7'
        in emitted
    )


def test_lychee_link_probe_local_anchors_include_fragments(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = {}
    payload = {
        'total': 3,
        'unique': 2,
        'successful': 3,
        'unknown': 0,
        'unsupported': 0,
        'timeouts': 0,
        'errors': 0,
        'excludes': 0,
    }

    monkeypatch.setattr(lychee_links, 'find_executable', lambda name: '/usr/bin/lychee')
    monkeypatch.setattr(
        lychee_links,
        'run_command',
        lambda command, **_kwargs: (
            captured.update({'command': command})
            or SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr='')
        ),
    )

    exit_code = lychee_links.run(
        SimpleNamespace(
            probe='local-anchors',
            lychee_config='.config/tooling/docs/lychee.toml',
            paths=['README.md'],
        )
    )

    assert exit_code == 0
    assert captured['command'][6:8] == ['--scheme', 'file']
    assert '--include-fragments' in captured['command']


def test_lychee_link_probe_missing_tool_is_quiet(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    emitted: list[str] = []

    monkeypatch.setattr(lychee_links, 'find_executable', lambda name: None)
    monkeypatch.setattr(lychee_links, 'emit_line', lambda message: emitted.append(str(message)))

    exit_code = lychee_links.run(
        SimpleNamespace(
            probe='local-anchors',
            lychee_config='.config/tooling/docs/lychee.toml',
            paths=['README.md'],
        )
    )

    assert exit_code == 0
    assert emitted == ['lychee is not available; skipping local anchors link check for this run']

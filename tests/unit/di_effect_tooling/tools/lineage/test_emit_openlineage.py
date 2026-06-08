"""Tests for di_effect_tooling.tools.lineage.emit_openlineage."""

# ============================================================================
# Imports
# ============================================================================

from typing import Self
from urllib.request import Request

import pytest

import di_effect_tooling.tools.lineage.emit_openlineage as emit_openlineage
from di_effect_core.runtime.clock.frozen import FrozenClock
from tests._json import parse_json_mapping_text

# ============================================================================
# Fakes
# ============================================================================


class _FakeResponse:
    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return b''


# ============================================================================
# Tests
# ============================================================================


def test_main_supplies_openlineage_event_time_from_clock(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    def fake_urlopen(request: Request) -> _FakeResponse:
        captured['request'] = request
        return _FakeResponse()

    monkeypatch.setattr(
        emit_openlineage,
        '_resolve_openlineage_endpoint',
        lambda: 'http://lineage.example.test/api/v1/lineage',
    )
    monkeypatch.setattr(emit_openlineage, 'urlopen', fake_urlopen)

    status = emit_openlineage.main(
        (),
        clock=FrozenClock(wall_time=1_700_000_000.5, monotonic_time=7.0),
    )

    assert status == 0
    request = captured['request']
    assert isinstance(request, Request)
    request_data = request.data
    assert isinstance(request_data, bytes)
    payload = parse_json_mapping_text(request_data.decode('utf-8'))
    assert payload['eventTime'] == '2023-11-14T22:13:20.500000+00:00'
    assert payload['eventType'] == 'COMPLETE'

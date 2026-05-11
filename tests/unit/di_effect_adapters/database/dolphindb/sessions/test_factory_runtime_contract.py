"""Tests for DolphinDB runtime package contracts used by session creation."""

# ============================================================================
# Imports
# ============================================================================

import inspect

import pytest

# ============================================================================
# Tests
# ============================================================================


def test_dolphindb_optional_module_contract_matches_runtime_shape() -> None:
    ddb = pytest.importorskip('dolphindb')

    params = list(inspect.signature(ddb.Session.connect).parameters.keys())
    if params == [
        'self',
        'host',
        'port',
        'userid',
        'password',
        'startup',
        'highAvailability',
        'highAvailabilitySites',
        'keepAliveTime',
        'reconnect',
        'tryReconnectNums',
        'readTimeout',
        'writeTimeout',
    ]:
        source = inspect.getsource(ddb.Session)
        for token in (
            'enableSSL',
            'enableASYNC',
            'keepAliveTime',
            'enableChunkGranularityConfig',
            'enablePickle',
            'protocol',
            'show_output',
            'sqlStd',
            'parser',
        ):
            assert token in source
        return
    assert params == ['self', '_args', '_kwargs']
    assert callable(ddb.session)

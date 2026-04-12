"""Extra coverage tests for di_effect_tooling.workflow.jsonio."""

from di_effect_tooling.workflow.jsonio import utc_now_timestamp


class TestUtcNowTimestamp:
    def test_format(self) -> None:
        ts = utc_now_timestamp()
        assert ts.endswith('Z')
        assert 'T' in ts

"""Tests for di_effect_tooling.repo.openspec_artifact_defaults."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_ARTIFACTS_ROOT
from di_effect_tooling.repo.openspec_artifact_defaults import (
    OPENSPEC_ROUTING_SIGNALS_REPORT_JSON,
)
from di_effect_tooling.repo.openspec_artifact_defaults import (
    OPENSPEC_ROUTING_SIGNALS_REPORT_MD,
)
from di_effect_tooling.repo.openspec_artifact_defaults import (
    OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX,
)
from di_effect_tooling.repo.openspec_artifact_defaults import (
    OPENSPEC_TOOLCHAIN_PROBE_LIVE_REPORT_JSON,
)
from di_effect_tooling.repo.openspec_artifact_defaults import (
    OPENSPEC_TOOLCHAIN_PROBE_MCP_REPORT_JSON,
)
from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_TOOLCHAIN_PROBE_REPORT_JSON
from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX
from di_effect_tooling.repo.openspec_artifact_defaults import (
    openspec_routing_signals_named_report_json,
)
from di_effect_tooling.repo.openspec_artifact_defaults import (
    openspec_toolchain_probe_named_report_json,
)

# ============================================================================
# Tests
# ============================================================================


def test_openspec_artifact_root_is_canonical():
    assert OPENSPEC_ARTIFACTS_ROOT == 'var/artifacts/openspec'


def test_probe_paths_share_the_same_prefix():
    assert OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX.startswith(OPENSPEC_ARTIFACTS_ROOT + '/')
    assert OPENSPEC_ROUTING_SIGNALS_REPORT_JSON.startswith(OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX)
    assert OPENSPEC_ROUTING_SIGNALS_REPORT_MD.startswith(OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX)
    assert OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX.startswith(OPENSPEC_ARTIFACTS_ROOT + '/')
    assert OPENSPEC_TOOLCHAIN_PROBE_REPORT_JSON.startswith(OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX)
    assert OPENSPEC_TOOLCHAIN_PROBE_LIVE_REPORT_JSON.startswith(
        OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX
    )
    assert OPENSPEC_TOOLCHAIN_PROBE_MCP_REPORT_JSON.startswith(
        OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX
    )


def test_named_probe_report_defaults_to_canonical_report():
    assert openspec_toolchain_probe_named_report_json('') == OPENSPEC_TOOLCHAIN_PROBE_REPORT_JSON


def test_named_routing_signals_report_defaults_to_canonical_report():
    assert openspec_routing_signals_named_report_json('') == OPENSPEC_ROUTING_SIGNALS_REPORT_JSON


def test_named_routing_signals_report_builds_variant_report_path():
    assert (
        openspec_routing_signals_named_report_json('live')
        == OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX + '.live.json'
    )


def test_named_probe_report_builds_variant_report_path():
    assert (
        openspec_toolchain_probe_named_report_json('live')
        == OPENSPEC_TOOLCHAIN_PROBE_LIVE_REPORT_JSON
    )

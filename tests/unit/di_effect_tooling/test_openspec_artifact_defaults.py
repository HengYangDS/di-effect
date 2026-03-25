"""Tests for di_effect_tooling.repo.openspec_artifact_defaults."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_ARTIFACTS_ROOT
from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_FULL_CHAIN_DRILL_REPORT_JSON
from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_FULL_CHAIN_DRILL_REPORT_MD
from di_effect_tooling.repo.openspec_artifact_defaults import (
    OPENSPEC_FULL_CHAIN_DRILL_REPORT_PREFIX,
)
from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_MCP_SMOKE_REPORT_JSON
from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_MCP_SMOKE_REPORT_PREFIX
from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_ROUTING_SIGNALS_REPORT_JSON
from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_ROUTING_SIGNALS_REPORT_MD
from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX
from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_RUNTIME_CONTRACT_REPORT_JSON
from di_effect_tooling.repo.openspec_artifact_defaults import (
    OPENSPEC_RUNTIME_CONTRACT_REPORT_PREFIX,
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
    openspec_full_chain_drill_named_report_json,
)
from di_effect_tooling.repo.openspec_artifact_defaults import openspec_mcp_smoke_named_report_json
from di_effect_tooling.repo.openspec_artifact_defaults import (
    openspec_routing_signals_named_report_json,
)
from di_effect_tooling.repo.openspec_artifact_defaults import (
    openspec_runtime_contract_named_report_json,
)
from di_effect_tooling.repo.openspec_artifact_defaults import (
    openspec_toolchain_probe_named_report_json,
)

# ============================================================================
# Tests
# ============================================================================


def test_openspec_artifact_root_is_canonical() -> None:
    assert OPENSPEC_ARTIFACTS_ROOT == 'var/artifacts/openspec'


def test_probe_paths_share_the_same_prefix() -> None:
    assert OPENSPEC_FULL_CHAIN_DRILL_REPORT_PREFIX.startswith(OPENSPEC_ARTIFACTS_ROOT + '/')
    assert OPENSPEC_FULL_CHAIN_DRILL_REPORT_JSON.startswith(OPENSPEC_FULL_CHAIN_DRILL_REPORT_PREFIX)
    assert OPENSPEC_FULL_CHAIN_DRILL_REPORT_MD.startswith(OPENSPEC_FULL_CHAIN_DRILL_REPORT_PREFIX)
    assert OPENSPEC_MCP_SMOKE_REPORT_PREFIX.startswith(OPENSPEC_ARTIFACTS_ROOT + '/')
    assert OPENSPEC_MCP_SMOKE_REPORT_JSON.startswith(OPENSPEC_MCP_SMOKE_REPORT_PREFIX)
    assert OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX.startswith(OPENSPEC_ARTIFACTS_ROOT + '/')
    assert OPENSPEC_ROUTING_SIGNALS_REPORT_JSON.startswith(OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX)
    assert OPENSPEC_ROUTING_SIGNALS_REPORT_MD.startswith(OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX)
    assert OPENSPEC_RUNTIME_CONTRACT_REPORT_PREFIX.startswith(OPENSPEC_ARTIFACTS_ROOT + '/')
    assert OPENSPEC_RUNTIME_CONTRACT_REPORT_JSON.startswith(OPENSPEC_RUNTIME_CONTRACT_REPORT_PREFIX)
    assert OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX.startswith(OPENSPEC_ARTIFACTS_ROOT + '/')
    assert OPENSPEC_TOOLCHAIN_PROBE_REPORT_JSON.startswith(OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX)
    assert OPENSPEC_TOOLCHAIN_PROBE_LIVE_REPORT_JSON.startswith(
        OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX
    )
    assert OPENSPEC_TOOLCHAIN_PROBE_MCP_REPORT_JSON.startswith(
        OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX
    )


def test_named_probe_report_defaults_to_canonical_report() -> None:
    assert openspec_toolchain_probe_named_report_json('') == OPENSPEC_TOOLCHAIN_PROBE_REPORT_JSON


def test_named_routing_signals_report_defaults_to_canonical_report() -> None:
    assert openspec_routing_signals_named_report_json('') == OPENSPEC_ROUTING_SIGNALS_REPORT_JSON


def test_named_full_chain_report_defaults_to_canonical_report() -> None:
    assert openspec_full_chain_drill_named_report_json('') == OPENSPEC_FULL_CHAIN_DRILL_REPORT_JSON


def test_named_mcp_smoke_report_defaults_to_canonical_report() -> None:
    assert openspec_mcp_smoke_named_report_json('') == OPENSPEC_MCP_SMOKE_REPORT_JSON


def test_named_runtime_contract_report_defaults_to_canonical_report() -> None:
    assert openspec_runtime_contract_named_report_json('') == OPENSPEC_RUNTIME_CONTRACT_REPORT_JSON


def test_named_routing_signals_report_builds_variant_report_path() -> None:
    assert openspec_routing_signals_named_report_json('live') == (
        OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX + '.live.json'
    )


def test_named_probe_report_builds_variant_report_path() -> None:
    assert (
        openspec_toolchain_probe_named_report_json('live')
        == OPENSPEC_TOOLCHAIN_PROBE_LIVE_REPORT_JSON
    )


def test_named_full_chain_report_builds_variant_report_path() -> None:
    assert openspec_full_chain_drill_named_report_json('live') == (
        OPENSPEC_FULL_CHAIN_DRILL_REPORT_PREFIX + '.live.json'
    )


def test_named_mcp_smoke_report_builds_variant_report_path() -> None:
    assert (
        openspec_mcp_smoke_named_report_json('live')
        == OPENSPEC_MCP_SMOKE_REPORT_PREFIX + '.live.json'
    )


def test_named_runtime_contract_report_builds_variant_report_path() -> None:
    assert openspec_runtime_contract_named_report_json('live') == (
        OPENSPEC_RUNTIME_CONTRACT_REPORT_PREFIX + '.live.json'
    )

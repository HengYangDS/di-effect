"""Tests for di_effect_tooling.repo.artifact_defaults."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.artifact_defaults import OPENSPEC_ARTIFACTS

# ============================================================================
# Tests
# ============================================================================


def test_openspec_artifact_root_is_canonical() -> None:
    assert OPENSPEC_ARTIFACTS.root == 'var/artifacts/openspec'


def test_probe_paths_share_the_same_prefix() -> None:
    assert OPENSPEC_ARTIFACTS.full_chain_drill.prefix.startswith(OPENSPEC_ARTIFACTS.root + '/')
    assert OPENSPEC_ARTIFACTS.full_chain_drill.report_json.startswith(
        OPENSPEC_ARTIFACTS.full_chain_drill.prefix
    )
    assert OPENSPEC_ARTIFACTS.full_chain_drill.report_markdown.startswith(
        OPENSPEC_ARTIFACTS.full_chain_drill.prefix
    )
    assert OPENSPEC_ARTIFACTS.mcp_smoke.prefix.startswith(OPENSPEC_ARTIFACTS.root + '/')
    assert OPENSPEC_ARTIFACTS.mcp_smoke.report_json.startswith(OPENSPEC_ARTIFACTS.mcp_smoke.prefix)
    assert OPENSPEC_ARTIFACTS.profile_repair_plan.prefix.startswith(OPENSPEC_ARTIFACTS.root + '/')
    assert OPENSPEC_ARTIFACTS.profile_repair_plan.report_json.startswith(
        OPENSPEC_ARTIFACTS.profile_repair_plan.prefix
    )
    assert OPENSPEC_ARTIFACTS.profile_repair_plan.report_markdown.startswith(
        OPENSPEC_ARTIFACTS.profile_repair_plan.prefix
    )
    assert OPENSPEC_ARTIFACTS.routing_signals.prefix.startswith(OPENSPEC_ARTIFACTS.root + '/')
    assert OPENSPEC_ARTIFACTS.routing_signals.report_json.startswith(
        OPENSPEC_ARTIFACTS.routing_signals.prefix
    )
    assert OPENSPEC_ARTIFACTS.routing_signals.report_markdown.startswith(
        OPENSPEC_ARTIFACTS.routing_signals.prefix
    )
    assert OPENSPEC_ARTIFACTS.runtime_contract.prefix.startswith(OPENSPEC_ARTIFACTS.root + '/')
    assert OPENSPEC_ARTIFACTS.runtime_contract.report_json.startswith(
        OPENSPEC_ARTIFACTS.runtime_contract.prefix
    )
    assert OPENSPEC_ARTIFACTS.toolchain_probe.prefix.startswith(OPENSPEC_ARTIFACTS.root + '/')
    assert OPENSPEC_ARTIFACTS.toolchain_probe.report_json.startswith(
        OPENSPEC_ARTIFACTS.toolchain_probe.prefix
    )
    assert OPENSPEC_ARTIFACTS.toolchain_probe.live_report_json.startswith(
        OPENSPEC_ARTIFACTS.toolchain_probe.prefix
    )
    assert OPENSPEC_ARTIFACTS.toolchain_probe.mcp_report_json.startswith(
        OPENSPEC_ARTIFACTS.toolchain_probe.prefix
    )


def test_named_probe_report_defaults_to_canonical_report() -> None:
    assert (
        OPENSPEC_ARTIFACTS.toolchain_probe.named_report_json('')
        == OPENSPEC_ARTIFACTS.toolchain_probe.report_json
    )


def test_named_routing_signals_report_defaults_to_canonical_report() -> None:
    assert (
        OPENSPEC_ARTIFACTS.routing_signals.named_report_json('')
        == OPENSPEC_ARTIFACTS.routing_signals.report_json
    )


def test_named_profile_repair_plan_report_defaults_to_canonical_report() -> None:
    assert (
        OPENSPEC_ARTIFACTS.profile_repair_plan.named_report_json('')
        == OPENSPEC_ARTIFACTS.profile_repair_plan.report_json
    )


def test_named_full_chain_report_defaults_to_canonical_report() -> None:
    assert (
        OPENSPEC_ARTIFACTS.full_chain_drill.named_report_json('')
        == OPENSPEC_ARTIFACTS.full_chain_drill.report_json
    )


def test_named_mcp_smoke_report_defaults_to_canonical_report() -> None:
    assert (
        OPENSPEC_ARTIFACTS.mcp_smoke.named_report_json('')
        == OPENSPEC_ARTIFACTS.mcp_smoke.report_json
    )


def test_named_runtime_contract_report_defaults_to_canonical_report() -> None:
    assert (
        OPENSPEC_ARTIFACTS.runtime_contract.named_report_json('')
        == OPENSPEC_ARTIFACTS.runtime_contract.report_json
    )


def test_named_routing_signals_report_builds_variant_report_path() -> None:
    assert OPENSPEC_ARTIFACTS.routing_signals.named_report_json('live') == (
        OPENSPEC_ARTIFACTS.routing_signals.prefix + '.live.json'
    )


def test_named_profile_repair_plan_report_builds_variant_report_path() -> None:
    assert OPENSPEC_ARTIFACTS.profile_repair_plan.named_report_json('live') == (
        OPENSPEC_ARTIFACTS.profile_repair_plan.prefix + '.live.json'
    )


def test_named_probe_report_builds_variant_report_path() -> None:
    assert (
        OPENSPEC_ARTIFACTS.toolchain_probe.named_report_json('live')
        == OPENSPEC_ARTIFACTS.toolchain_probe.live_report_json
    )


def test_named_full_chain_report_builds_variant_report_path() -> None:
    assert OPENSPEC_ARTIFACTS.full_chain_drill.named_report_json('live') == (
        OPENSPEC_ARTIFACTS.full_chain_drill.prefix + '.live.json'
    )


def test_named_mcp_smoke_report_builds_variant_report_path() -> None:
    assert (
        OPENSPEC_ARTIFACTS.mcp_smoke.named_report_json('live')
        == OPENSPEC_ARTIFACTS.mcp_smoke.prefix + '.live.json'
    )


def test_named_runtime_contract_report_builds_variant_report_path() -> None:
    assert OPENSPEC_ARTIFACTS.runtime_contract.named_report_json('live') == (
        OPENSPEC_ARTIFACTS.runtime_contract.prefix + '.live.json'
    )

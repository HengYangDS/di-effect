"""Tests for the minimal agent read gateway and the controlled writer."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_governance.identity.principals import Principal
from di_effect_governance.identity.principals import agent_principal
from di_effect_governance.policy.declaration import PolicyList
from di_effect_governance.policy.declaration import PolicyRule
from di_effect_governance.policy.gateway import AccessDeniedError
from di_effect_governance.policy.gateway import AgentReadGateway
from di_effect_governance.policy.gateway import ControlledWriter
from di_effect_governance.policy.gateway import refuse_direct_bucket_read


def _policy() -> PolicyList:
    return PolicyList(
        version="2026-12-22.1",
        rules=(
            PolicyRule(
                rule_id="research-reads-bars",
                subject="agent:research",
                actions=("discover", "read"),
                resource="curated.bars",
                conditions={"purpose": "research"},
            ),
            PolicyRule(
                rule_id="research-reads-notes",
                subject="agent:research",
                actions=("read",),
                resource="research.notes",
            ),
            PolicyRule(
                rule_id="writer-prefix",
                subject="service_account:lake-writer",
                actions=("write",),
                resource="curated",
            ),
        ),
    )


def test_a_reader_sees_only_allowed_tables() -> None:
    gateway = AgentReadGateway(_policy())
    agent = agent_principal("agent:research", "person:alice")
    tables = gateway.visible_tables(
        agent,
        purpose="research",
        candidates=("curated.bars", "research.notes", "curated.secret"),
    )
    assert tables == ("curated.bars", "research.notes")
    assert gateway.visible_tables(
        agent, purpose="trading", candidates=("curated.bars", "research.notes")
    ) == ("research.notes",)
    stranger = Principal(kind="person", subject="person:bob")
    assert gateway.visible_tables(stranger, purpose="research", candidates=("curated.bars",)) == ()


def test_a_gateway_read_admits_allowed_tables_and_refuses_others() -> None:
    gateway = AgentReadGateway(_policy())
    agent = agent_principal("agent:research", "person:alice")
    admitted = gateway.read(agent, table="curated.bars", purpose="research", read_mode="pinned")
    assert admitted.table == "curated.bars"
    assert admitted.read_mode == "pinned"
    assert admitted.policy_version == "2026-12-22.1"
    with pytest.raises(AccessDeniedError):
        gateway.read(agent, table="curated.secret", purpose="research")
    with pytest.raises(AccessDeniedError):
        gateway.read(agent, table="curated.bars", purpose="trading")
    with pytest.raises(ValueError):
        gateway.read(agent, table="research.notes", purpose="research", read_mode="magic")


def test_a_direct_bucket_read_is_refused() -> None:
    gateway = AgentReadGateway(_policy())
    agent = agent_principal("agent:research", "person:alice")
    with pytest.raises(AccessDeniedError, match="direct bucket"):
        gateway.read(
            agent,
            table="curated.bars",
            purpose="research",
            direct_bucket_uri="s3://lake/curated/bars/dt=2026-01-02.parquet",
        )
    with pytest.raises(AccessDeniedError, match="direct bucket"):
        refuse_direct_bucket_read("gs://bucket/key")
    with pytest.raises(AccessDeniedError):
        refuse_direct_bucket_read("/var/data/file.parquet")


def test_an_over_reaching_write_is_refused_and_the_writer_is_prefix_only() -> None:
    writer = ControlledWriter(
        catalog="lake_core", prefix="curated/bars", service_account="service_account:lake-writer"
    )
    principal = Principal(kind="service_account", subject="service_account:lake-writer")
    assert writer.admit_write(principal, "curated/bars/dt=2026-01-02/part.parquet") == (
        "curated/bars/dt=2026-01-02/part.parquet"
    )
    with pytest.raises(AccessDeniedError, match="outside the prefix"):
        writer.admit_write(principal, "raw/other/part.parquet")
    with pytest.raises(AccessDeniedError, match="outside the prefix"):
        writer.admit_write(principal, "curated/bars_v2/part.parquet")
    agent = agent_principal("agent:research", "person:alice")
    with pytest.raises(AccessDeniedError, match="controlled writer"):
        writer.admit_write(agent, "curated/bars/dt=2026-01-02/part.parquet")

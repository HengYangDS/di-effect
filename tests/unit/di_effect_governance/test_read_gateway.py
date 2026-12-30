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
                team="quant",
                actions=("discover", "read"),
                resource="curated.bars",
                conditions={"purpose": "research"},
            ),
            PolicyRule(
                rule_id="research-reads-notes",
                subject="agent:research",
                team="quant",
                actions=("read",),
                resource="research.notes",
            ),
            PolicyRule(
                rule_id="writer-prefix",
                subject="service_account:lake-writer",
                team="platform",
                actions=("write",),
                resource="curated",
            ),
        ),
    )


def test_a_reader_sees_only_allowed_tables() -> None:
    gateway = AgentReadGateway(_policy())
    agent = agent_principal("agent:research", "person:alice", team="quant")
    tables = gateway.visible_tables(
        agent,
        purpose="research",
        candidates=("curated.bars", "research.notes", "curated.secret"),
    )
    assert tables == ("curated.bars", "research.notes")
    assert gateway.visible_tables(
        agent, purpose="trading", candidates=("curated.bars", "research.notes")
    ) == ("research.notes",)
    stranger = Principal(kind="person", subject="person:bob", team="quant")
    assert gateway.visible_tables(stranger, purpose="research", candidates=("curated.bars",)) == ()


def test_a_gateway_read_admits_allowed_tables_and_refuses_others() -> None:
    gateway = AgentReadGateway(_policy())
    agent = agent_principal("agent:research", "person:alice", team="quant")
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
    agent = agent_principal("agent:research", "person:alice", team="quant")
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
        catalog="lake_core",
        prefix="curated/bars",
        service_account="service_account:lake-writer",
        purpose="catalog_publication",
        policy_version="2026-12-22.1",
    )
    principal = Principal(
        kind="service_account", subject="service_account:lake-writer", team="platform"
    )
    assert writer.admit_write(principal, "curated/bars/dt=2026-01-02/part.parquet") == (
        "curated/bars/dt=2026-01-02/part.parquet"
    )
    with pytest.raises(AccessDeniedError, match="outside the prefix"):
        writer.admit_write(principal, "raw/other/part.parquet")
    with pytest.raises(AccessDeniedError, match="outside the prefix"):
        writer.admit_write(principal, "curated/bars_v2/part.parquet")
    agent = agent_principal("agent:research", "person:alice", team="quant")
    with pytest.raises(AccessDeniedError, match="controlled writer"):
        writer.admit_write(agent, "curated/bars/dt=2026-01-02/part.parquet")
    with pytest.raises(ValueError):
        writer.admit_write(principal, "curated/bars/../raw/part.parquet")
    with pytest.raises(ValueError):
        writer.admit_write(principal, "curated/bars//part.parquet")
    trailing = ControlledWriter(
        catalog="lake_core",
        prefix="curated/bars/",
        service_account="service_account:lake-writer",
        purpose="catalog_publication",
        policy_version="2026-12-22.1",
    )
    assert trailing.admit_write(principal, "curated/bars/dt=2026-01-02/part.parquet") == (
        "curated/bars/dt=2026-01-02/part.parquet"
    )


def test_discover_alone_does_not_admit_a_read_and_expired_rules_do_not_admit() -> None:
    from datetime import UTC
    from datetime import datetime

    from di_effect_governance.policy.declaration import PolicyList
    from di_effect_governance.policy.declaration import PolicyRule

    policy = PolicyList(
        version="v1",
        rules=(
            PolicyRule(
                rule_id="discover-only",
                subject="agent:research",
                team="quant",
                actions=("discover",),
                resource="curated.meta",
            ),
            PolicyRule(
                rule_id="expired-read",
                subject="agent:research",
                team="quant",
                actions=("read",),
                resource="curated.old",
                conditions={"expires_at": "2026-01-01T00:00:00+00:00"},
            ),
        ),
    )
    gateway = AgentReadGateway(policy, at=datetime(2026, 6, 1, tzinfo=UTC))
    agent = agent_principal("agent:research", "person:alice", team="quant")
    assert gateway.visible_tables(
        agent, purpose="research", candidates=("curated.meta", "curated.old")
    ) == ("curated.meta",)
    with pytest.raises(AccessDeniedError):
        gateway.read(agent, table="curated.meta", purpose="research")
    with pytest.raises(AccessDeniedError):
        gateway.read(agent, table="curated.old", purpose="research")
    early = AgentReadGateway(policy, at=datetime(2025, 6, 1, tzinfo=UTC))
    assert early.read(agent, table="curated.old", purpose="research").table == "curated.old"


def test_a_principal_never_sees_another_teams_table() -> None:
    policy = PolicyList(
        version="v1",
        rules=(
            PolicyRule(
                rule_id="quant-reads-own",
                subject="agent:research",
                team="quant",
                actions=("discover", "read"),
                resource="quant.bars",
            ),
            PolicyRule(
                rule_id="research-reads-other",
                subject="agent:research",
                team="research",
                actions=("discover", "read"),
                resource="research.bars",
            ),
            PolicyRule(
                rule_id="anyone-in-research",
                subject="*",
                team="research",
                actions=("read",),
                resource="research.notes",
            ),
        ),
    )
    gateway = AgentReadGateway(policy)
    quant_agent = agent_principal("agent:research", "person:alice", team="quant")
    assert gateway.visible_tables(
        quant_agent,
        purpose="research",
        candidates=("quant.bars", "research.bars", "research.notes"),
    ) == ("quant.bars",)
    assert gateway.read(quant_agent, table="quant.bars", purpose="research").table == "quant.bars"
    for table in ("research.bars", "research.notes"):
        with pytest.raises(AccessDeniedError):
            gateway.read(quant_agent, table=table, purpose="research")
    research_agent = agent_principal("agent:research", "person:alice", team="research")
    assert gateway.visible_tables(
        research_agent, purpose="research", candidates=("quant.bars", "research.bars")
    ) == ("research.bars",)
    assert gateway.read(research_agent, table="research.notes", purpose="research").table == (
        "research.notes"
    )

# Cross-Scenario Convergence (Dao -> Fa -> Shu -> Yong)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_OVERVIEW.md](../02_OVERVIEW.md)

> **Goal**: Expand the Dao -> Fa -> Shu -> Yong map across data platform, ML, research, BI, and AI.

Key takeaways:

- Each scenario is a different "Yong" surface anchored to the same Dao/Fa/Shu substrate.
- Data platform remains the reference because it touches every boundary (PIT/CDC, governance, and
  orchestration).
- ML, strategy research, BI, and AI are additive layers, not divergent runtimes.

### Scenario Map (Condensed)

**Data platform (reference)**:

- Dao: deterministic spec -> plan; PIT correctness; explicit policy metadata.
- Fa: PipelineSpec + MetadataPolicy + AdapterContext.
- Shu: connectors, PIT/CDC adapters, plan runner, orchestration export.
- Yong: ingestion, backfill, serving exports, governance audit.

**ML platform**:

- Dao: reproducibility, dataset identity, feature lineage, model governance.
- Fa: dataset/feature metadata keys (`feature.*`, `training.*`, `model.*`).
- Shu: feature store adapters, training runners, evaluation exporters.
- Yong: training pipelines, model registry, online/offline feature sync.

**Strategy research (quant)**:

- Dao: point-in-time correctness, deterministic backtests, explicit data scopes.
- Fa: universe/signal/policy metadata (`universe.*`, `signal.*`, `backtest.*`).
- Shu: PIT/CDC pipelines + backtest runners + dataset snapshots.
- Yong: daily research runs, portfolio simulations, strategy promotion gates.

**BI/analytics**:

- Dao: semantic layer decoupled from runtime; dataset contracts are stable.
- Fa: dataset + metric definitions (`dataset.*`, `bi.*`, `metric.*`).
- Shu: BI adapters, dataset exports, caching and semantic models.
- Yong: dashboards, self-serve analysis, controlled data sharing.

**AI integration**:

- Dao: auditable prompts and data access; policy-enforced retrieval.
- Fa: retrieval metadata (`rag.*`, `prompt.*`, `guardrail.*`, `audit.*`).
- Shu: vector store adapters, LLM clients, MCP integrations.
- Yong: RAG workflows, policy-gated copilots, audit-ready traces.

---

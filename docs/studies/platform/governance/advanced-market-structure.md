---
Status: stable
Date: 2026-04-14
---

# Metadata and Runbooks: Market Structure and Fusion

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-03.04 Order Book and Microstructure Strategy

Goal: preserve L2/L3 depth while stabilizing L1.

- `book_update` append-only for replay.
- `book_state` (PKEY/in-memory) for current state and risk queries.
- `book_snapshot` every N seconds or M updates for fast rebuilds.
- Use `seq`/`exchange_ts` for order and disorder checks; late data goes to patch.
- L1 publishes top-of-book or top-N; full depth reserved for research.

Example fields:

- `date`, `ts`, `sym`, `side`, `price`, `size`, `level`, `action`, `seq`, `src`.

Notes:

- Isolate resources for high-frequency books.
- Normalize `action` to `add/update/delete` for replay consistency.

---

## GOV-03.05 Multi-Source Market Data Fusion

Goal: improve availability and traceability while avoiding single-source bias.

- Preserve `src`, `ingest_time`, `latency_ms`, `quality_rank` per record.
- Define primary/secondary strategy by trading hours.
- Build `best_quote`/`best_trade` as the gold source.
- Divergence above threshold triggers `quality.pass=false` and anomaly reports.

Key metrics:

- coverage, divergence, latency_delta.

Notes:

- Divergence thresholds align with quality gates per GOV-02.03 in
  [`quality-quality-gates.md`](quality-quality-gates.md) and drift policies per GOV-07.01 in
  [`quality-quality-drift.md`](quality-quality-drift.md).
# Proposal: Data Platform Stage 2

---

## Why

After completing Stage 1 (baseline platform IO), Stage 2 (Multi-Source Fusion) is needed to prove that the platform can handle real-world complexity:

- Fusion: Combining data from multiple sources with disparate schemas.
- CDC/PIT: Capturing data changes and providing Point-In-Time (PIT) consistency.

---

## What Changes

In scope:
- Implement multi-source fusion examples in `examples/solutions/data_platform`.
- Implement CDC (Change Data Capture) and PIT (Point-In-Time) logic in `di_effect_adapters.db`.
- Deliver PoC evidence for multi-source fusion and CDC/PIT using smoke tests.

Out of scope:
- Production-scale CDC/PIT implementation in this slice (keep as PoC).

---

## Capabilities

### New Capabilities

- `data-platform`: change=implement multi-source fusion and CDC/PIT primitives; subject=multi-source-fusion; reuse=extend; facet:lifecycle=runtime; facet:surface=schema; facet:consumer=agent,human; facet:authority=repo-local; primary invariant=data modeling and fusion consistency; reason=Enables multi-source data integration and PIT consistency.

### Modified Capabilities

None.

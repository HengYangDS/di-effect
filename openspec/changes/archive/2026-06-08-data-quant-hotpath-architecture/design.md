# Design: Data Quant Hot-Path Architecture

---

## Context

BP-034 and BP-035 already establish these terminal facts:

1. the repository has two rails and one DI-Effect kernel;
1. capability work lowers through repo-owned contracts, IR, effects, evidence, and Chronicle facts;
1. IR is broader than query IR;
1. frameworks enter by role membrane;
1. native hot paths stay behind `NativeHotPathIR`; and
1. data-platform target roles remain target design until separately promoted.

Existing data-platform specs also already separate current local capability-pack support from target
backend support. The missing artifact is a narrow capability-rail activation document that answers
how the target can support quant data, lakehouse, hybrid cloud, ML, DL, backtest, trading, batch,
stream, and same-host alpha consumption without either hand-rolling generic mechanisms or giving
semantic ownership to external frameworks.

---

## Decision

Add BP-038 and a data-platform spec delta.

The blueprint states:

1. capability meaning is repo-owned;
1. mature frameworks own mechanisms only through role membranes;
1. QueryIR is one IR band rather than the repo-wide IR center;
1. hot carriers are selected by publication boundary;
1. Zarr is a higher-level chunked tensor artifact mechanism but not a strict `numpy.memmap`
   replacement;
1. the upper replacement for naked memmap is `HotMatrixPublication` with manifest, fence, proof,
   evidence, and Chronicle boundaries;
1. Rust is a hot-path provider rail behind parity and benchmark proof; and
1. target systems remain non-current until implementation and proof promote them.

---

## Evidence Read

The change used four evidence classes:

1. active BP-034/BP-035 terminal architecture text;
1. active `data-platform` OpenSpec requirements;
1. retained local PoC summaries under `/tmp/di-effect-framework-poc/results/*`; and
1. local private-repository inspection showing real `np.memmap` and `np.load(..., mmap_mode="r")`
   consumption patterns for dense matrix comparison and correlation.

The PoC observations are used only as local relative evidence. They do not create production support
or SLA claims.

---

## Alternatives Considered

### Make Zarr The Memmap Replacement

Rejected. Zarr is better for governed chunked N-D artifacts, metadata, resizing, and downstream
object-store evolution. It is not a strict replacement for same-host dense contiguous mmap fanout
where OS page-cache sharing and direct ndarray access dominate.

### Keep Raw Memmap As The Target

Rejected. Raw memmap is fast for the tested hot path but semantically weak. Shape, dtype, symbol
universe, calendar, feature version, epoch, freshness, and evidence must move into a governed
publication contract.

### Make Ibis Or Substrait The Whole IR

Rejected. They belong to `QueryIR` and relational exchange. The repository also needs subject,
policy, transition, evidence, native hot-path, model, backtest, service, and Chronicle IR.

### Make The Lakehouse The Primary Architecture

Rejected. The selected path is warehouse-first for hot quant workloads, with Parquet/Iceberg as cold
exit and hybrid-cloud bridge when table semantics require it. Object storage and table formats must
not own PIT or dataset semantics.

# Design: Converge Docs, IR, and Autopilot

- **ID**: `converge-docs-ir-autopilot`
- **Owner**: architecture-committee
- **Status**: active

## Problem Statement

The repository is transitioning to a more decentralized, topic-owned documentation model (BP-026 Phase 5). At the same time, the IR Execution Plan (ADR-037) requires stable cross-language hashing and logical adapters to ensure bit-identical audit trails. Finally, the coordination plane must evolve toward unattended autopilot maturity.

---

## Documentation Convergence

Documentation is moved from a central `docs/guides/` directory into individual packages under `packages/*/docs/`. The DocOS registry (`registry.toml`) is updated to reflect these new truth sources. This ensures that documentation stays close to the implementation it describes.

---

## IR Canonicalization

We use a Rust-backed canonicalizer (`di-effect-ir-canonicalizer`) to ensure that JSON plans are stringified in a deterministic way (recursively sorted keys) before hashing. This allows different runtimes (Python, Rust, Java) to produce the same SHA-256 digest for the same logical plan.

---

## Multi-Agent Autopilot Phases 7-9

We extend the coordination roadmap to include:

- **Phase 7**: Semantic routing based on capability match and file overlaps.
- **Phase 8**: Autonomous repair loop integration (Meta-Thinking).
- **Phase 9**: Fully unattended cross-worktree integration flows.

---

## Meta-Thinking Integration

The Meta-Thinking cycle is integrated as a mandatory policy gate. It scans the repository for "compaction opportunities" and architectural boundary violations, emitting a health score that can block unsafe pushes.

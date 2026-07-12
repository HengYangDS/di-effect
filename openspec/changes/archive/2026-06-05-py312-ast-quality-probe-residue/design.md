# Design: py312-ast-quality-probe-residue

---

## Boundary

Python AST policy helpers run under the active Python 3.12+ runtime. They should model the parser
shape produced by that runtime instead of preserving fabricated compatibility nodes from retired
runtime floor parser eras. Callers that need synthetic ASTs in tests should use `ast.Constant` and
the current `ast.Subscript.slice` field directly.

Data-quality docs keep a separate boundary: external engines can remain optional resolver and smoke
probes, but repo-owned quality IR, registries, and contracts own the semantic meaning. The change
therefore updates guidance only; it does not delete optional extras or runtime probe adapters.

---

## Non-Goals

- Do not remove Great Expectations, Soda, or Pandera optional dependency declarations.
- Do not change data-quality execution behavior.
- Do not rewrite archived OpenSpec history that records old parser or framework decisions.

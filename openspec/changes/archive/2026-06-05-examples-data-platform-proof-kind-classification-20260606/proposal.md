# Proposal: examples-data-platform-proof-kind-classification-20260606

## Why

The examples catalog already separates default sweeps, data-platform runnable examples, opt-in e2e
examples, and spec sources. That separation was still too coarse for data-platform leaves: payload
examples, service-style smoke examples, opt-in e2e payloads, and spec-only sources were all easy to
misread as the same proof shape.

The public Python entrypoints also hid this distinction behind `main() -> object`. That makes the
examples less useful as current repository patterns because the code does not expose whether a user
should assert a deterministic payload, an exit code, or a spec-builder boundary.

---

## What Changes

- Split data-platform public paths into payload runners, exit-code runners, opt-in e2e, and
  spec-source categories in the examples catalog.
- Tighten data-platform public `main()` annotations so payload and e2e runners return
  `dict[str, object]`, while service-style smoke runners return `int`.
- Add integration tests that keep the proof-kind categories disjoint and aligned with public
  entrypoint contracts.
- Update examples navigation and leaf READMEs so humans see the same proof-kind distinction as the
  executable catalog.
- Correct the hot-path README to present `pipeline.py` as a spec source rather than a narrative
  runner.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-data-platform-proof-kind-classification;
  reuse=extend; change=data-platform examples catalog distinguishes payload runners, exit-code
  runners, opt-in e2e, and spec sources, and public data-platform entrypoint contracts match those
  proof kinds; facet:lifecycle=implementation,validation; facet:surface=docs,schema;
  facet:authority=repo-local; facet:support_status=current-lts; facet:consumer=agent,human

---

## Non-Goals

- Moving examples into a different topology.
- Promoting private `_...` implementation modules to public navigation.
- Making hot-path `pipeline.py` a narrative runner.
- Adding provider execution, provider persistence, target engines, schedulers, metadata portals,
  lineage systems, or model registries to current support.

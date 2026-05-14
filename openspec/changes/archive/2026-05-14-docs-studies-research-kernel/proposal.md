# Proposal: Docs Studies Research Kernel

---

## Why

`docs/studies` had grown into a large exploratory corpus with mixed mechanisms, forms, and content
authority. That made it hard to tell which material was evidence, which material was a reusable
template, and which material was merely historical thinking.

The repository needs the studies surface to stay compatible with the Tao posture: compact evidence,
clear boundaries, and no false authority. Exploratory work should be useful because it is judged and
promotable, not because it impersonates SSOT.

---

## What Changes

In scope:

- Replace the sprawling studies tree with a compact non-normative research kernel.
- Keep live study material as dossier-shaped evidence with explicit lifecycle and promotion gates.
- Retire old vendor and platform-governance study trees without forwarding shells.
- Regenerate DocOS registry, catalog, toctree, and registry-guide artifacts.
- Update the Sphinx root index to point at the compact studies kernel.
- Keep the Sphinx theme dependency in repo dev requirements, where docs build tooling belongs.
- Move Markdown links out of headings that feed Sphinx/MyST page TOCs.
- Align the decision graph helper with the canonical text-line reader used by policy gates.
- Constrain design-doc count synchronization to the intended document-count table.

Out of scope:

- Promoting any study conclusion into normative architecture, ADR, OpenSpec, or package runtime
  behavior.
- Preserving old study paths as compatibility or redirect shells.
- Changing core package optional dependency semantics for documentation tooling.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docs-studies-research-lifecycle; reuse=extend; change=exploratory
  studies content must live as a compact non-normative research kernel with explicit evidence,
  archive, and promotion boundaries; facet:surface=docs

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `docs/studies/`
  - `docs/_meta/registry.toml`
  - `docs/_meta/catalog.json`
  - `docs/_generated/all_docs.rst`
  - `docs/operations/registry-guide.md`
  - `docs/index.rst`
  - `pyproject.toml`
  - `.config/requirements/requirements-dev.txt`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/docs/quality/decisions/decision_automation/graph.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/sync/design_doc_counts.py
    ```

- Interfaces, migrations, or operational risks:

  - Existing study links under retired vendor and platform-governance paths are intentionally not
    preserved.
  - Studies remain non-normative; promotion to SSOT still requires a separate governed change.
  - The Sphinx heading-link fix changes heading prose but preserves target links in body text where
    the link remains semantically useful.

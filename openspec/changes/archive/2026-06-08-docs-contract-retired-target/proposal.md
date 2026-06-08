# Proposal: Docs Contract Retired Target Sync

---

## Why

The maintained docs root contract expects a `Kernel-First Entry` section, while `docs/README.md`
still used the older `Start Here` heading for that entry surface. The retired-term active-scope
policy also referenced `docs/planning/cutover/README.md` after the planning cutover authority moved
to the planning archive.

## What Changes

In scope:

- Rename the docs root entry section to `Kernel-First Entry` and update its self-reference.
- Update the retired-term active-scope target from the removed planning cutover README to the
  current tracked planning archive index.
- Add OpenSpec coverage for the root docs contract and moved active-scope vocabulary target.

Out of scope:

- Restoring the removed `docs/planning/cutover/` directory.
- Changing retired-term matching semantics.
- Rewriting unrelated docs navigation.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docs-root-readme-contract; reuse=extend; change=The docs root README
  must expose the declared `Kernel-First Entry` section instead of a retired entry heading;
  facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local
- `repo-ontology-governance`: subject=active-scope-vocabulary-targets; reuse=extend; change=Retired
  term active-scope targets must follow moved current tracked files instead of preserving removed
  planning paths; facet:lifecycle=validation; facet:surface=schema; facet:authority=repo-local

## Impact

- `docs/README.md`
- `.config/tooling/repo/meta/vocabulary.toml`
- `openspec/specs/document-lifecycle/spec.md`
- `openspec/specs/repo-ontology-governance/spec.md`

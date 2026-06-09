# Proposal: runtime-surface-authority-convergence

---

## Why

Superseded command surfaces had been removed from active code, but some live guidance still
preserved removed names or described inactive mechanisms as current facts. That creates a second
semantic path for agents and humans: they must remember inactive package, runtime, Pydantic, and
extraction mechanisms even though current work should route through Python 3.12+, canonical
package owners, post-LTS topology, and proof artifacts.

---

## What Changes

In scope:

- Remove inactive command surfaces, policy files, generated docs references, and tests.
- Remove runtime-floor and Pydantic optional-family split identity from active policy surfaces.
- Remove the package-specific portability command surface and its registry/help entries.
- Collapse Temporal schedule naming and invocation-trigger handling onto canonical job tokens,
  `job_name` templates, and trigger tokens.
- Remove planning-archive flat-path fallback behavior from semantic link normalization.
- Reword live architecture and OpenSpec guidance toward current runtime windows, canonical package
  owners, and archived extraction evidence.
- Regenerate CLI help locks and DocOS catalog/fact-ledger/toctree artifacts from current sources.

Out of scope:

- Reintroducing compatibility wrappers or command aliases.
- Publishing a `submit/*` branch or remote refs.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `layer-direction`: subject=removed-compatibility-namespaces; reuse=extend; change=active layer
  direction guidance routes to removed compatibility namespaces as a class, not named inactive
  packages; facet:lifecycle=authoring,validation; facet:surface=docs,schema;
  facet:authority=repo-local.
- `provider-boundaries`: subject=current-pydantic-family; reuse=extend; change=provider admission
  guidance names the current Pydantic family instead of version-suffixed split identities;
  facet:lifecycle=authoring,validation; facet:surface=docs,schema; facet:authority=repo-local.
- `schedule-maintenance`: subject=temporal-schedule-identity-canonicalization; reuse=extend;
  change=Temporal schedule names and invocation triggers use canonical tokens without alternate
  spellings or removed template sentinels; facet:lifecycle=runtime,validation;
  facet:surface=code,schema; facet:authority=repo-local.

---

## Impact

- Agents see one current runtime and command-plane model.
- Human docs stop teaching removed entities as active mental load.
- Generated docs and CLI locks no longer list removed task-branch commands or deleted closeout docs.
- Temporal schedule inputs and docs semantic-link normalization reject old spelling and flat-path
  detours instead of converting them.

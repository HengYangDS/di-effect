# Proposal: Align compat README authority

---

## Why

The architecture audit found that `docs/architecture` cited `di_effect_foundation.typing.dynamic` as
an approved compatibility boundary while `packages/di-effect-foundation/README.md` did not list
every canonical module already registered in
`.config/tooling/repo/python_portability_authority.toml`. That made the human package surface lag
behind the tracked machine authority.

The fix is documentation-only, but it touches a package owner surface. The change should therefore
record the authority invariant explicitly instead of treating the README edit as an untracked
package-surface adjustment.

---

## What Changes

In scope:

- Clarify architecture docs so compatibility module approval comes from the tracked portability
  authority policy and package README mirror.
- Update `di-effect-foundation` README canonical modules to mirror the current tracked portability
  authority policy.
- Add an OpenSpec delta stating that the compat README mirror must stay synchronized with the
  tracked portability authority policy.

Out of scope:

- Adding or removing compatibility modules from the tracked authority policy.
- Changing import behavior, package roots, compatibility wrappers, or runtime code.
- Reintroducing compatibility aliases or package-root forwarding imports.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `layer-direction`: subject=compat-readme-authority-mirror; reuse=extend; change=the human-readable
  `di-effect-foundation` canonical module list must mirror the tracked python-portability authority
  policy instead of becoming a second authority; facet:surface=docs; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `docs/architecture/README.md`
  - `docs/architecture/architecture-layers.md`
  - `docs/architecture/implementation-reference.md`
  - `docs/architecture/lifecycle-and-diagnostics.md`
  - `packages/di-effect-foundation/README.md`
  - `docs/_meta/catalog.json`

- Interfaces, migrations, or operational risks:

  - No runtime interface changes.
  - The package README remains a human-readable mirror; the tracked portability policy remains the
    canonical compatibility-authority source.

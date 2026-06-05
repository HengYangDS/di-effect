# Design: repair-openspec-profile-high-history-facets

---

## Context

The established OpenSpec topology model separates ownership from routing evidence:

- `openspec/specs/<capability>/spec.md` owns normative capability behavior.
- `openspec/specs/<capability>/capability.toml` owns capability-local routing metadata.
- `.config/tooling/repo/openspec_dynamic_facets.toml` owns valid facet vocabulary.
- routing signals and profile-repair plans are derived review projections.

The first profile-repair baseline shows two kinds of repair pressure:

- high-history recommended facet gaps, where repeated historical proposal metadata shows stable
  capability-local facet usage;
- registry-retention warnings for axes with no scanned proposal usage.

The second kind needs one refinement. `backend_boundary` and `support_status` have no broad proposal
usage, but live capability profiles reference them as valid capability-local decision axes. They are
therefore retained routing vocabulary, not unused registry residue.

---

## Decisions

- Repair high-history recommendation gaps by editing only the affected `capability.toml` files. This
  keeps the profile SSOT local to each capability.
- Extend facet-pressure derivation with profile-axis usage. Registry-retention candidates are
  emitted only for axes with no proposal usage and no live profile usage.
- Keep proposal history immutable. The repair acknowledges repeated evidence without rewriting the
  authored archived proposals.
- Keep warnings advisory. The goal is to reduce false pressure and known gaps, not to turn
  historical pressure into a hard gate.

---

## Risks / Trade-offs

- Risk: adding recommended facets could make a capability profile look broader than its normative
  owner. Mitigation: only add values already supported by repeated resolved proposal history, and
  leave ownership anchored to the capability spec path.
- Risk: excluding profile-used axes from unused-axis warnings could hide stale profile axes.
  Mitigation: profile validation still requires axes to resolve through the registry, and future
  profile-specific stale-axis checks can be added when live profiles retain axes with no capability
  purpose.

---

## Migration Plan

- Add the confirmed high-history facet values to the six capability profiles.
- Add profile-axis usage to routing-signal snapshot derivation.
- Update focused tests for profile-axis retention and high-history reduction.
- Regenerate routing and profile-repair artifacts.
- Archive the OpenSpec change and close out the task worktree locally.

---

## Open Questions

- None.

# Design: Skill System Phase Closure

---

## Context

The existing design already has the right authority split:

- activation contracts own skill subjects, path coverage, and relations;
- proof suites own behavioral evidence;
- scanner artifacts expose posture and backlog projections.

The missing piece is not a new ontology. It is a sharper projection that distinguishes required
relation proof from recommended high-risk coactivation proof.

---

## Decisions

- Keep relation proof rows derived only from `.config/tooling/repo/skill_activation_contracts.toml`.
- Treat `supports` and `excludes` as mandatory proof surfaces because they encode parent/action or
  conflict behavior.
- Treat `may_coactivate` as optional by default. Promote it to recommended only when both endpoints
  share all current high-risk signals: coordination or guard broadcast, high validation blast
  radius, and governance path scope.
- Keep recommended relation gaps warning-only. They should create local backlog rows without causing
  `skill-proof --fail-on-findings` to fail.
- Put OpenSpec action composition proof cases under `di-effect-openspec-governance`, the primary
  owner. The shared action skill remains a helper and does not become the parent authority.
- Map routing correction and skill decay wording into the existing meta-skill taxonomy instead of
  adding new categories.

---

## Validation

- Unit tests cover required support relation coverage, recommended high-risk `may_coactivate`
  findings, task projection fields, and evidence mining for routing/decay phrases.
- `skill-proof` proves required relation gaps are zero and reports recommended relation backlog.
- `skill-proof-sync` verifies backlog projection.
- OpenSpec, docs, activation, backend, layout, and changed-test gates cover integrated behavior.

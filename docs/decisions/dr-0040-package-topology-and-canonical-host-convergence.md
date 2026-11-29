---
subject: di-effect:decision:dr-0040
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/README.md
    - ../../.config/checks/import-linter/import-linter.toml
decision_id: DR-0040
decision_status: accepted
owner: architecture-committee
date: 2026-04-11
decision_changed: 2026-11-14
record_reviewed: 2026-11-29
---

# DR-0040: Package Topology and Canonical Host Convergence

## Context

The repository once accumulated thin top-level packages and staging shells that owned no distinct
semantic subject. That cost repeated implementation, repeated documentation, checks that sat at
the front and caught too little, and ambiguous package ownership. The repository narrowed its
package set, and this record rules that the narrower set stays: package sprawl must not return
through publishability, temporary staging names, or compatibility aliases.

The record rests on a core question: which package topology keeps full capability coverage while
minimizing top-level semantic entities, maximizing reuse, and making convergence enforceable?

Six invariants shaped the answer. Five rule today; the sixth, on machine-readable topology,
lost its object on 2026-11-14 and Evidence and Revisit says what it left with.

- Ontology: a top-level package exists only when it owns a distinct semantic subject or a shared
  shell role.
- Owner: one semantic subject has one canonical top-level host.
- Compaction: thin top-level shells fold into canonical hosts or disappear.
- Track: package metadata distinguishes shared substrate, repository self-hosting system packages,
  and di-effect capability packages.
- Projection: publishability is not sufficient justification for a package root.
- Machine: topology decisions live in machine-readable policy, not only in prose.

The ecosystem backdrop is [DR-0020](dr-0020-enterprise-architecture.md), which stays valid at the
ecosystem level; this record narrows its package panorama. Convergence may reduce package count and
surface area, but it must not reduce functional coverage or expressive power.

## Decision

Keep only active canonical package hosts in the topology. Retired thin packages, staging adapter
shells, and dissolved residue packages are not hosts.

Each host has a track and a role. The track is `shared` for the substrate and boundary shells
used by both rails, `system` for the self-hosting system, or `capability` for a di-effect
capability. The role says what kind of thing the package owns.

Nine packages are the active top-level hosts. The track and role columns are the record's ruling.
The last column is dated 2026-11-15 and describes what each package holds; it does not add a
ruling:

| Track        | Role      | Package                   | Meaning                                                            |
| ------------ | --------- | ------------------------- | ------------------------------------------------------------------ |
| `shared`     | `kernel`  | `di-effect-core`          | semantic kernel and canonical shared primitives                    |
| `shared`     | `utility` | `di-effect-stdlib`        | shared utility substrate                                           |
| `shared`     | `adapter` | `di-effect-adapters`      | provider-specific backend bindings and optional integration shells |
| `shared`     | `proof`   | `di-effect-test`          | shared verification helpers and fixtures                           |
| `system`     | `subject` | `di-effect-governance`    | catalog, lineage, and access, audit and redaction policy views     |
| `system`     | `surface` | `di-effect-cli`           | the `di-effect` console script and its plugin discovery            |
| `capability` | `subject` | `di-effect-data`          | data modeling, dataframe IO, lakehouse adapters, and quality       |
| `capability` | `subject` | `di-effect-observability` | metrics, tracing, and runtime observation                          |
| `capability` | `subject` | `di-effect-orchestration` | event replay, workflow execution, and orchestration                |

Six rules keep the set converged:

- The canonical package remains `di-effect-core`, with the track `shared` and the role `kernel`.
- New reusable primitives default to existing active hosts.
- A new top-level package requires proof that no current host owns the subject.
- A removed package name must not come back as an alias package, a forwarding shell or a shield
  that preserves old callers. No `retired_` or `deprecated_` wrapper is added. Imports, docs, tests,
  examples and generated projections that keep a retired name as active authority are removed.
- Provider-specific code is routed through `di-effect-adapters`.
- Declarative contract types live beside the substrate that consumes them in `di-effect-core`,
  after the contracts host left on 2026-11-14.

The historical names below are not topology entities:

- thin utility and functional shells: `di-effect-async`, `di-effect-collections`, `di-effect-fp`,
  `di-effect-serialization`, `di-effect-system`, `di-effect-text` and `di-effect-validators`;
- data execution projections: `di-effect-dataeng`, `di-effect-dataframe` and
  `di-effect-distributed`;
- orchestration projections: `di-effect-events`, `di-effect-reactive`, `di-effect-saga` and
  `di-effect-stream`;
- staging adapter or surface shells: `di-effect-db`, `di-effect-cloud`, `di-effect-api` and
  `di-effect-web`;
- the dissolved performance residue package `di-effect-perf`.

Their retained substance belongs inside the active hosts.
[DR-0041](dr-0041-mece-package-ontology-and-extension-modes.md) refines the target ontology.

The record gives three reasons that still apply:

- Packaging cost is not semantic legitimacy. Thin packages raise the cost of local reasoning, the
  volume of documentation and the drift of dependencies, and they isolate little.
- Provider churn is a real shared shell. An explicit adapter host keeps capability packages from
  absorbing vendor clients as incidental code.
- A retired name that returned as a compatibility shell would recreate the ambiguity this record
  removed. Compatibility belongs only inside the approved portability boundary; the record did
  not name the record that rules it, and [DR-0032](dr-0032-python-portability-boundary.md) holds
  that boundary today.

## Alternatives Rejected

The record weighed four alternatives and adopted none:

| Option                                      | Assessment in the record                              |
| ------------------------------------------- | ----------------------------------------------------- |
| Keep the package panorama of the time       | preserves fragmentation and duplicated semantics      |
| Add more package categories without folding | more taxonomy, same sprawl                            |
| Keep a single flat package-axis label       | hides the track and role of each package              |
| Collapse everything into one package        | destroys important capability and delivery boundaries |

## Consequences and Boundary

The record names four advantages that hold without the removed machinery:

- Stronger single-source and DRY enforcement at the package boundary, in the original's words:
  one subject, one host.
- Package ownership is explicit, and reuse decisions during planning get easier.
- Less duplicated prose across docs, READMEs and examples.
- A smaller long-term maintenance surface without reduced capability coverage.

It names two risks that still apply:

| Risk                                | Impact                     | Level  | Mitigation                                                                 |
| ----------------------------------- | -------------------------- | ------ | -------------------------------------------------------------------------- |
| teams code against retired names    | repeated wheel reinvention | Medium | front-load import-boundary checks                                          |
| active hosts become dumping grounds | degraded cohesion          | Medium | keep host boundaries tied to semantic subjects and to the DR-0041 ontology |

The boundary of the record:

- Its scope is the package topology of the whole repository: which top-level packages exist under
  `packages/` and what each one hosts.
- [DR-0041](dr-0041-mece-package-ontology-and-extension-modes.md) defines the deeper target
  ontology and the extension modes.
- [DR-0020](dr-0020-enterprise-architecture.md) stays the ecosystem backdrop. It remains valid at
  the ecosystem level, and this record narrows its package panorama.
- Convergence may reduce the package count and the surface area. It must not reduce functional
  coverage or expressive power.

## Evidence and Revisit

The kept owners of these facts are:

- The packages themselves: the nine directories under `packages/`, each with its manifest.
- What each package owns, in words: [`packages/README.md`](../../packages/README.md).
- The allowed imports between the packages, and the ban on the removed distributions:
  [`.config/checks/import-linter/import-linter.toml`](../../.config/checks/import-linter/import-linter.toml),
  which [DR-0044](dr-0044-architecture-checks-python.md) rules.
- The same layering as a rule for contributors: [CONTRIBUTING.md](../../CONTRIBUTING.md).

The ruling lost a part on 2026-11-14, and the table below holds the change:

- The record listed fourteen hosts. Five left the repository that day: `di-effect-contracts`,
  `di-effect-surface`, `di-effect-ai` and `di-effect-security`, and `di-effect-tooling`. With them
  left the roles `contracts` and `operations`, the shared `surface` role, and the two routing
  rules that named the surface and contracts hosts.
- The record required a machine-readable topology: a policy file with one row per package that
  declared track, role, disposition and reason, with checks that every package has exactly one
  row and that no row names a missing package. The file and its checks left with the repository
  tooling that day. With them left the record's sixth invariant, its advantage of machine-readable
  package meaning, and its risk of package metadata that drifts from reality.
- The record tied package ownership to the repository kernel. That kernel left the repository, and
  the constraint left the ruling.
- The active-host table's last column was the ruling's "Current meaning". It is dated description
  now, because five of its rows are gone and two kept rows changed scope.

Checked on 2026-11-15, the code stands against the decision as follows:

- No tracked file assigns a track or a role to a package. The classification above exists in this
  record and in [DR-0041](dr-0041-mece-package-ontology-and-extension-modes.md).
  The guide `docs/guides/reference/package-metadata-policy.md` defined the tracks and the roles,
  named the deleted `.config/tooling/repo/package_metadata.toml` as its machine authority and
  cited this record as the rationale. It left on 2026-11-15: nothing in it went beyond the
  packaging convention in `CONTRIBUTING.md` and the nine package manifests.
- The record places `di-effect-governance` and `di-effect-cli` on the `system` track, the
  repository self-hosting system. Since 2026-11-14 neither package holds self-hosting semantics:
  the governance kernel left `di-effect-governance`, and the repository control-plane commands
  left `di-effect-cli`, which keeps the resource commands added on 2026-11-14 at `aee689d4e`.
  The record has not ruled on their track again.
- Provider-specific code is not only in `di-effect-adapters`. The orchestrator projections are in
  `di_effect_orchestration.platforms`, the DataHub and OpenMetadata clients in the modules
  `datahub` and `openmetadata` of `di_effect_governance.catalog`, and the OpenTelemetry plugin
  in `di_effect_observability.plugins`. `packages/README.md` states the orchestration and
  observability placements; it names no catalog client.
- The import contract `no-removed-distribution` refuses an import of the five distributions removed
  on 2026-11-14 and, since 2026-11-29, of the two forwarding packages removed in May and of the
  nineteen historical names listed in the decision, in module form; none of them exists under
  `packages/`.

Revisit if a live package row no longer has a unique declared role and ownership rationale, or a
retired shell must be restored to provide a capability absent from all current hosts.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P0. The record
changed as follows:

| Version | Date       | Class     | Change                                                                             |
| ------- | ---------- | --------- | ---------------------------------------------------------------------------------- |
| 1.5     | 2026-11-14 | Amended   | Keep nine hosts; withdraw the topology policy file and the kernel alignment        |
| 1.4     | 2026-05-12 | Amended   | Replace obsolete package-axis wording with track, role and disposition terms       |
| 1.3     | 2026-05-12 | Clarified | Restore full ADR text and align active hosts with package metadata policy v3       |
| 1.2     | 2026-04-11 | Amended   | Add `di-effect-contracts` as an active shared contracts host                       |
| 1.1     | 2026-04-11 | Amended   | Replace flat position labels with track and role; mark perf as dissolution residue |
| 1.0     | 2026-04-11 | Accepted  | Initial package topology and canonical host convergence decision                   |

---
Status: Active
Date: 2026-05-12
---

# Decision Record System Audit

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Scope**: ADR/DEC content, mechanism, generated surfaces, and policy gates
- **Owner**: Architecture Committee
- **Reference map**: [Docs Index](../README.md)

This audit records the 2026-05-12 through 2026-05-14 ADR/DEC repair batches. It is an evidence
document: the normative rules live in the
[Decision Record Operating Model](../guides/reference/decision-record-operating-model.md), the
primary decisions live in [`docs/decisions/adr/`](../decisions/adr/README.md) and
[`docs/decisions/dec/`](../decisions/dec/README.md), and generated inventory lives in
[`docs/_meta/registry.toml`](../_meta/registry.toml).

---

## Audit Frame

| Question                                  | Result                                                                         |
| ----------------------------------------- | ------------------------------------------------------------------------------ |
| Are ADR and DEC boundaries explicit?      | Yes; the operating model now separates architecture from process authority.    |
| Are versions machine-checkable?           | Yes; semantic bumps, dates, impact, and latest ledger row are aligned.         |
| Are superseded DECs active?               | No; DEC-002, DEC-005, DEC-006, and DEC-007 are archived.                       |
| Are implementation links bidirectional?   | Yes; ADR and DEC link registries now validate forward and reverse tables.      |
| Are generated surfaces current?           | Yes; registry, catalog, and toctree are regenerated from current paths.        |
| Is closeout inspectable by command?       | Yes; read models expose terminal and JSON reports.                             |
| Is the family contract machine-readable?  | Yes; `decision_families.toml` owns family roots, fields, terms, and roles.     |
| Are evidence and impact typed?            | Yes; ledger evidence types and impact categories are generated and checked.    |
| Are structural conflicts blocked?         | Yes; `decision-conflicts` checks status, ledger, path, and supersession drift. |
| Does tooling fail closed on family shape? | Yes; no static ADR/DEC fallback contract remains for missing registry state.   |

---

## Record Inventory

| Family | Accepted | Superseded | Primary Records | Navigation                                    |
| ------ | -------: | ---------: | --------------: | --------------------------------------------- |
| ADR    |       40 |          1 |              41 | README, ADR index, dependency map, code links |
| DEC    |        7 |          4 |              11 | README, DEC index, dependency map, code links |

---

## Findings Closed

| Finding                         | Repair                                                                              |
| ------------------------------- | ----------------------------------------------------------------------------------- |
| DEC active/archive drift        | Moved superseded DEC-002, DEC-006, and DEC-007 to `docs/decisions/dec/archive/`.    |
| Missing DEC navigation          | Added complete DEC README index, dependency map, and implementation link registry.  |
| Implicit version semantics      | Replaced ambiguous history rows with semantic bump and ledger-impact validation.    |
| Redundant version fields        | Removed primary-record `Latest Version`, body `Updated`, and body `Last Updated`.   |
| Frontmatter date ambiguity      | Replaced DEC `updated` with `decision_changed` and `record_reviewed`.               |
| DEC frontmatter under-specified | Added `kind` and `decision_version` to DEC frontmatter.                             |
| Registry role drift             | DocOS now classifies ADR/DEC primary records as decisions by domain.                |
| Generated path drift            | Regenerated catalog and toctree after DEC archive moves.                            |
| Outdated quick ADR count        | Updated the quick reference to 41 ADRs: 40 accepted and 1 superseded.               |
| Supersession hidden in prose    | Added body metadata for current supersession edges.                                 |
| Primary metadata order drift    | Normalized ADR/DEC primary body metadata order and made metadata checks enforce it. |
| Closeout document contradiction | Replaced stale residual-watch wording with a factual post-closeout state.           |
| Static family fallback          | Removed private ADR/DEC fallback rows; tools now project from the tracked registry. |
| Split supersede/archive writes  | Moved archive and supersession writes onto the shared transaction planner.          |
| Report scraping pressure        | Added schema-versioned JSON reports for decision read-model commands.               |
| Evidence output ambiguity       | Constrained evidence bundles to repository-local `var/evidence/` paths.             |
| Fixed spot-check sample         | Derived the default sample from accepted records and graph edge impact.             |
| Policy/catalog skew             | Aligned decision conflict and drift gates with changed-scope docs policy.           |

---

## Authority Boundary Review

| Surface | Current Ruling                                                |
| ------- | ------------------------------------------------------------- |
| ADR-038 | Repo ontology and projection control-plane architecture.      |
| ADR-039 | Subject-transition kernel and Docker-first local persistence. |
| ADR-040 | Current package topology and package metadata SSOT.           |
| ADR-041 | Target package ontology and extension modes.                  |
| DEC-009 | Worktree-first local collaboration and GitLab projection.     |
| DEC-010 | Whole-repo structural compression and reuse-first execution.  |
| DEC-011 | Single command plane and directive-driven convergence.        |

ADR-040 and ADR-041 own package architecture. DEC-009 through DEC-011 own collaboration,
compression, and command-plane process. OpenSpec specs own live behavior requirements. This keeps
decision records from absorbing runbook or spec authority.

---

## Supersession Graph

| Superseded | Replaced By | Status |
| ---------- | ----------- | ------ |
| ADR-019    | ADR-018     | Closed |
| DEC-002    | DEC-003     | Closed |
| DEC-005    | DEC-008     | Closed |
| DEC-006    | DEC-009     | Closed |
| DEC-007    | DEC-009     | Closed |

No active primary decision points to a missing supersession target.

---

## Mechanism Coverage

| Gate                          | Coverage                                                                          |
| ----------------------------- | --------------------------------------------------------------------------------- |
| `adr-metadata`                | ADR filename, H1, metadata order, dates, status, change ledger, maps              |
| `dec-metadata`                | DEC filename, H1, metadata order, frontmatter, dates, change ledger, maps         |
| `adr-code-links`              | ADR/code forward coverage and derived reverse link consistency                    |
| `dec-code-links`              | DEC/implementation forward coverage and derived reverse link consistency          |
| `decision-integrity`          | Cross-family version, supersession, registry role, and status integrity           |
| `decision-conflicts`          | Duplicate IDs, status/path conflicts, latest-ledger conflicts, supersession drift |
| `decision-family-symmetry`    | ADR/DEC surface symmetry and governance closeout-document consistency             |
| registry and artifact checks  | DocOS registry, catalog, decision graph, changelog, index, map, and toctree drift |
| `docs decision report`        | Closeout readiness across records, conflicts, generated-artifact drift, and gates |
| `docs decision trace`         | Filtered graph inspection by record, package, process surface, and edge type      |
| read-model JSON reports       | Schema-versioned machine evidence for report, trace, staleness, drift, and sample |
| family registry and manifest  | Fail-closed family contract plus generated primary-record projection              |
| machine schemas               | JSON schema artifacts for registry and manifest review surfaces                   |
| supersede/archive transaction | Planned writes, deletes, derived artifacts, and rollback state                    |
| evidence bundle boundary      | Local evidence output restricted to `var/evidence/`                               |
| coverage matrix and changelog | Generated typed evidence, impact category, ledger, and graph coverage             |

---

## Post-Closeout State

No known correctness backlog remains on the governed ADR/DEC closeout surface after the current
validation batch. The earlier watch items are closed by mechanism or reclassified as non-blocking
product improvements:

| Former Watch Item               | Current State                                                                   |
| ------------------------------- | ------------------------------------------------------------------------------- |
| README table drift              | README summaries are generated; record tables live in generated index files.    |
| ADR frontmatter asymmetry       | ADR and DEC now share the canonical decision frontmatter schema.                |
| Ledger changelog ambiguity      | Ledger rows carry impact, and the generated changelog projects all events.      |
| Implementation-link impact text | ADR/DEC link checks reject generic or missing impact text.                      |
| Content audit depth             | High-authority ADR/DEC records are sampled below and gates cover record shape.  |
| Manual graph inspection         | `di-effect docs decision trace` now exposes filtered graph evidence.            |
| Manual closeout summary         | `di-effect docs decision report` now emits a closeout readiness report.         |
| Static family constants         | `docs/_meta/decision_families.toml` now owns the tracked family contract.       |
| No machine record projection    | `docs/_meta/decision_record_manifest.json` now projects families/records.       |
| Untyped ledger review           | Changelog and coverage matrix project evidence types and impact categories.     |
| Structural conflict review      | `decision-conflicts` blocks status, ledger, path, and supersession conflicts.   |
| Static family fallback          | Missing registry state now fails closed instead of using private fallback rows. |
| Split lifecycle write path      | Supersede/archive now use the same transaction and rollback planner.            |
| Terminal-only read reports      | Decision reports can emit schema-versioned JSON payloads.                       |
| Evidence bundle path drift      | Evidence output is confined to `var/evidence/`.                                 |
| Hard-coded spot-check records   | Default sampling is derived from accepted records and graph impact.             |
| Policy closeout skew            | Family-symmetry checks that decision quality gates stay in docs policy.         |

Historical audit reports remain evidence, not active planning authority. Future improvements should
enter a new OpenSpec change instead of reviving this audit as a backlog.

---

## Semantic Spot Check

The 2026-05-14 post-closeout pass sampled the high-authority records that most directly affect
future work:

| Record  | Semantic Check                            | Result                                                                                |
| ------- | ----------------------------------------- | ------------------------------------------------------------------------------------- |
| ADR-038 | Repo ontology vs DocOS/RepoOS boundary    | Clear: planes, ownership, and projection boundaries remain explicit.                  |
| ADR-039 | Kernel, worktree, projection, runtime     | Clear: one kernel, worktree parallelism, GitLab projection, and Docker-first runtime. |
| ADR-040 | Current package topology                  | Clear: package metadata SSOT and retired-package policy are explicit.                 |
| ADR-041 | Target package ontology                   | Clear: kernel skeleton, IR strata, and replaceable shell boundaries are explicit.     |
| DEC-009 | Collaboration and single-writer mechanism | Clear: lease-based, non-destructive coordination is now the durable process ruling.   |
| DEC-010 | Structural compression policy             | Clear: reuse-first reduction is process guidance, not architecture authority.         |
| DEC-011 | Command-plane convergence                 | Clear: `di-effect` is the single public command surface.                              |

The sample found one mechanism defect: existing primary-record body metadata order was not fully
aligned with the operating model. This batch normalized the primary records and made the metadata
checks enforce the order going forward.

The post-closeout command surface now removes the remaining manual read step: reviewers can run
`di-effect docs decision report` for decision-surface readiness and `di-effect docs decision trace`
for the exact graph edges behind a record, package, process surface, or implementation target.
Review automation can request `--report-json` from report, trace, staleness, drift, spot-check, and
evidence-bundle commands. Tools can read `docs/_meta/decision_record_manifest.json` when they need a
machine projection instead of scraping README, graph, changelog, or index Markdown.

The hardening passes added the generated coverage matrix, structural conflict detector, fail-closed
family registry projection, manifest/registry schema artifacts, transactional supersede/archive
authoring, dynamic spot-check selection, JSON report output, evidence-bundle confinement, and policy
catalog alignment. These mechanisms keep accepted/archive placement, latest ledger class, duplicate
primary IDs, supersession state, family shape, generated artifacts, and closeout policy wiring from
silently diverging after future ADR/DEC edits.

---

## Version History

| Version | Date       | Change                                                   |
| ------- | ---------- | -------------------------------------------------------- |
| 2.4     | 2026-05-14 | Record fail-closed registry and report hardening         |
| 2.3     | 2026-05-14 | Add typed coverage matrix and structural conflict gate   |
| 2.2     | 2026-05-14 | Add family registry, manifest, closeout, and trace audit |
| 2.1     | 2026-05-14 | Record post-closeout semantic audit and consistency pass |
| 2.0     | 2026-05-13 | Record decision change ledger schema migration           |
| 1.0     | 2026-05-12 | Record ADR/DEC system repair audit                       |

# Research Lifecycle

- **Last Updated**: 2026-05-14
- **Status**: Exploratory mechanism
- **Purpose**: define how `docs/studies` moves from question to evidence, promotion, or retirement.

This page governs the local shape of research dossiers. It does not define repository behavior.

---

## States

| State     | Meaning                                                         | Allowed next states               |
| --------- | --------------------------------------------------------------- | --------------------------------- |
| Proposed  | a question is named, but evidence is not yet collected          | Active, Retired                   |
| Active    | evidence collection or synthesis is in progress                 | Candidate, Retired                |
| Candidate | the study has a judgment and promotion target                   | Promoted, Retired, Active         |
| Promoted  | the finding moved into a normative or evidentiary owner surface | Retired                           |
| Retired   | the study no longer carries current research value              | Active only through a new dossier |

The state belongs to the dossier, not to the repository truth. A `Candidate` study is still
non-normative.

---

## Mechanism

1. **Resolve**: name the subject and owner surface that would eventually receive truth.
1. **Frame**: write the research question, non-goals, and evidence classes.
1. **Observe**: collect dated facts, prior documents, benchmarks, or external findings.
1. **Compress**: merge repeated explanations into findings, risks, and open questions.
1. **Judge**: state confidence and the next transition path.
1. **Promote or Retire**: move durable truth through OpenSpec, ADR, DEC, guides, or chronicle;
   remove unsupported study topology.
1. **Review**: revisit only when a dated trigger fires.

This lifecycle is intentionally small. If research needs a larger mechanism, that mechanism should
be proposed as a governed documentation or workflow change first.

---

## Dossier Contract

Every dossier uses these sections:

| Section            | Required content                                                                       |
| ------------------ | -------------------------------------------------------------------------------------- |
| Metadata           | last updated date, status, research class, source corpus, normative status, confidence |
| Question           | the concrete investigation question                                                    |
| Non-goals          | decisions the study refuses to make                                                    |
| Evidence Inventory | dated sources, artifacts, or prior corpus areas                                        |
| Findings           | compressed facts and inferences, separated from recommendations                        |
| Risks              | known failure modes, gaps, and counter-evidence                                        |
| Promotion Map      | target owner surfaces and proof requirements                                           |
| Open Questions     | unresolved questions that block promotion                                              |
| Review Triggers    | events that justify reopening the dossier                                              |

The [template](templates/research-dossier.md) is the starting point for new dossiers.

---

## Assertion Labels

Use explicit labels when a claim could otherwise look stronger than it is:

| Label              | Meaning                                                                         |
| ------------------ | ------------------------------------------------------------------------------- |
| Fact               | directly supported by dated evidence or prior corpus text                       |
| Inference          | reasoned interpretation of facts                                                |
| Recommendation     | proposed next action, still non-binding                                         |
| Decision Candidate | possible normative decision that requires a governed transition before adoption |

Do not write a study as if its recommendation is already accepted.

---

## Promotion Gate

A dossier can promote only a specific finding, not the whole research tree. The receiving surface
must restate the finding in its own contract:

- OpenSpec owns live behavior and acceptance semantics.
- ADR owns durable architecture and ontology choices.
- DEC owns execution policy when architecture is already settled.
- Guides own repeated method and use.
- Chronicle and evidence artifacts own execution facts.

When promotion happens, update the dossier with the promoted target and retire the superseded
research claim.

---

## Retirement Rule

Retire material when it is stale, duplicated, over-broad, unsupported, or promoted elsewhere. Do not
leave forwarding shells for retired research. Forwarding shells make obsolete studies look active
and create split authority.

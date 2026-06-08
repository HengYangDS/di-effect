# Studies

- **Last Updated**: 2026-06-08
- **Status**: Exploratory research kernel
- **Purpose**: hold candidate evidence, hypotheses, and evaluation dossiers before promotion into
  governed repository truth.
- **Scope**: non-normative research under `docs/studies`.

Studies answer: what have we investigated, what did the evidence suggest, and where could that
finding move next? They do not answer: what must the repository do?

---

## Boundary

Read this area after the [Tao source text](../../system/tao.md) and the
[documentation hub](../README.md). The governing chain is:

`tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve`

`docs/studies` sits before durable transition. It may produce candidate evidence for governed
contracts, specs, ADRs, DECs, guides, or chronicles, but it is not a substitute for those surfaces.

If a study conflicts with a normative source, the normative source wins about intent. If a study
conflicts with chronicle or proof evidence, chronicle and proof win about facts. The conflict itself
is a defect to resolve through a governed transition.

---

## Research Contract

Every active study must state:

1. the subject under investigation;
1. the question being asked;
1. the evidence class and source date;
1. the current judgment and confidence;
1. the risks and counter-evidence;
1. the next promotion target or retirement condition.

No study should create a deep page tree before the dossier has proven durable reuse value. The
default form is one compact dossier with tables, ledgers, and links to evidence.

---

## Research Ledger

| Dossier                                                                  | Subject                                       | State                  | Current judgment                                                                                                 | Next transition                                                                            |
| ------------------------------------------------------------------------ | --------------------------------------------- | ---------------------- | ---------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| [Agent Harness Surface Map](dossiers/agent-harness-surface-map.md)       | agent harness surface topology                | candidate map          | harness is a Tao-chain composition, not a single execution wrapper                                               | maintain the checked harness map, residue ledger, and derived status report                |
| [DocOS Semantic Audit](dossiers/docos-semantic-audit-20260608.md)        | documentation semantic health                 | evidence snapshot      | current automated evidence shows 0 archive candidates, 0 duplicate canonical subjects, and 0 uniqueness findings | promote repeatable summary generation only if the audit remains useful                     |
| [DolphinDB Evaluation](dossiers/dolphindb-evaluation.md)                 | specialized time-series and analytics backend | candidate POC research | previous research suggests strong fit for quant time-series workloads, but adoption is not decided               | run a proofed POC; promote architecture impact through OpenSpec or ADR only after evidence |
| [Platform Governance Patterns](dossiers/platform-governance-patterns.md) | data platform operating patterns              | pattern inventory      | useful source patterns exist, but they are not repository standards                                              | extract one pattern at a time into specs or guides with owner and proof closure            |
| [Retired Studies Corpus](archive/README.md)                              | previous March 2026 deep tree                 | retired                | useful findings were extracted; topology was removed                                                             | recover through git history only when new evidence justifies it                            |

---

## Promotion Map

| Study output                                 | Promotion surface                       | Required proof                                            |
| -------------------------------------------- | --------------------------------------- | --------------------------------------------------------- |
| observed execution fact                      | chronicle, report, or evidence artifact | dated run, log, benchmark, or replayable artifact         |
| live behavior or acceptance semantics        | OpenSpec spec/change                    | subject contract and acceptance proof                     |
| durable architecture or ontology choice      | ADR                                     | explicit invariant, owner boundary, and trade-off closure |
| collaboration, tooling, or projection policy | DEC                                     | existing architecture fit and operational proof           |
| repeated operational method                  | Guide or runbook registry               | executable procedure and maintenance owner                |
| stale or unsupported claim                   | archive                                 | retirement note and replacement pointer                   |

Promotion is extraction, not copy-forwarding. The promoted surface must own the final wording.

---

## Form Rules

- Keep one subject per dossier.
- Keep assertions labeled as fact, inference, recommendation, or decision candidate.
- Avoid manual file-count claims; generated registries own counts.
- Avoid role-persona navigation and marketing language.
- Avoid compatibility forwarding pages for retired research.
- Prefer dated evidence and review triggers over broad "best practice" claims.

---

## Directory

- [Research Lifecycle](research-lifecycle.md)
- [Dossier Index](dossiers/README.md)
- [Research Dossier Template](templates/research-dossier.md)
- [Archive](archive/README.md)

---
subject: di-effect:research
role: index
state: canonical
relations:
  part_of: ../README.md
---

# Research

This directory holds the studies of di-effect: the evidence gathered before a decision. A study
answers one question from sources it names, compares the options and recommends one. A study decides
nothing, whatever its status: the decision is a record under
[`docs/decisions/`](../decisions/README.md) or an OpenSpec Change, and it cites the study it rests
on.

One study is one page in this directory and answers one question. Start it from the
[template](template.md). A page holds at most 500 nonblank lines. A longer study keeps its question,
its options and its recommendation on that page and moves its evidence to pages under a directory of
the same name, each part of the study; with two or more such pages the directory has an index.

## What every study holds

A decision of weight rests on six elements. A study holds each one, or says which it lacks.

- **Sources**: each source with its address, the version or date it states and the day it was read;
  a source that was not opened is marked so.
- **Analysis**: the findings, each labelled fact, inference or recommendation, and each naming the
  sources it rests on.
- **Comparison**: the alternatives considered, the ones that lost included.
- **Trade-off**: what the recommended option costs.
- **Reason**: why the recommended option is preferred to the alternatives.
- **Scope**: where the recommendation does not apply.

When a finding rests on a run, the study names the run: what it tested, its date and the commit it
ran at. The finding states the lasting fact that the run showed. The commands, the output, the
timings and the readings of the host stay out of the study, in local evidence or, for a proof, in
the Attestation that ETHOS issues for it; the study says where they are kept, or that they were not
kept. A study also holds the open questions that stand between it and a decision, and its review
triggers, the events or the date that reopen it.

Many runs of 2026-10-11 to 2026-11-28 ran at commits of a work branch that the published history
does not hold, and such a commit, where a study names it, cannot be opened from the published
history. That work reached `dev` as the one commit `6726a0f6a`, whose tree none of those runs
tested; each study keeps the commit its run ran at.

## How a study is written

- A fact says what a source states or what a run showed. An inference is the author's reasoning from
  facts. A recommendation proposes; it is never written as if it were accepted.
- A finding rests on dated evidence, not on a general claim of best practice.
- A study names what it does not decide.
- A study is reopened when one of its review triggers fires.

## How a study is promoted

A recommendation is promoted when a decision record under `docs/decisions/`, or the proposal of an
OpenSpec Change, takes it up and cites the study. Promotion takes one recommendation at a time, and
the record or the proposal states it in its own words: the study keeps the evidence, the record
keeps the decision. The study then names what promoted it in its status line.

## Status

| Status     | Meaning                                                                                 |
| ---------- | --------------------------------------------------------------------------------------- |
| Candidate  | The study has findings and a recommendation; nothing has promoted it yet.               |
| Promoted   | A decision record or an OpenSpec Change took up its recommendation; the study names it. |
| Superseded | A newer study answers the same question; the study names it and stays in place.         |
| Retired    | The study informs no decision any more. Its file leaves; one line below keeps its name. |

A study whose recommendations were taken up only in part is "Promoted in part" and names the ones
that still wait. A study that leaves gets no forwarding page: Git keeps the file, and its line below
names the commit.

A study's front matter `state` is the ETHOS document lifecycle, not its Status: `canonical` marks
the page that is the current carrier of its subject, and `archived` a page kept for history that
states nothing current. A study that is this directory's current carrier carries `state: canonical`
whatever its Status line and index row say.

## Studies

| Study                                                                   | Question                                                             | Status           | Date       | Promoted or superseded by                                                                                                                                                                                                                                                                                                               |
| ----------------------------------------------------------------------- | -------------------------------------------------------------------- | ---------------- | ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [Check and Suite Time](check-and-suite-time.md)                         | How long the repository's own checks take and where the time goes    | Candidate        | 2026-11-19 | None                                                                                                                                                                                                                                                                                                                                    |
| [Data Platform Companion Services](data-platform-companion-services.md) | Which companion services the data-platform kit proves itself against | Promoted in part | 2026-11-15 | [DR-0050](../decisions/dr-0050-data-platform-companion-services.md) promoted its selections except R2; the optional `otel-otlp` extra of R7 still waits; R2 rejected by [DR-0051](../decisions/dr-0051-the-kit-describes-data-and-does-not-enforce-access.md) and `data_map.py` removed by the Change `governance-access-model-removal` |
| [DolphinDB Ecosystem on 3.00 and Later](dolphindb-ecosystem.md)         | What the kit supports and proves on DolphinDB 3.00 and later         | Promoted in part | 2026-11-16 | Task 7.1 of the Change `tooling-core-runtime-convergence` (R2, 2026-11-16; its tasks do not name the study); the Change `dolphindb-adapter-repairs` (R3, 2026-11-30); R1 holds in the lock without a citing record; R4 and R5 wait                                                                                                      |
| [DolphinDB Evaluation](dolphindb-evaluation.md)                         | Whether to keep evaluating DolphinDB as a time-series backend        | Candidate        | 2026-10-09 | None; [DolphinDB Ecosystem](dolphindb-ecosystem.md) holds the versioned facts                                                                                                                                                                                                                                                           |
| [Role and Access Model](role-and-access-model.md)                       | Which role and access model the data-platform kit carries            | Promoted         | 2026-11-15 | [DR-0051](../decisions/dr-0051-the-kit-describes-data-and-does-not-enforce-access.md)                                                                                                                                                                                                                                                   |
| [Platform Governance Patterns](platform-governance-patterns.md)         | Which data-platform governance patterns are worth extracting         | Candidate        | 2026-10-09 | None                                                                                                                                                                                                                                                                                                                                    |
| [Ruling and Code Differences](ruling-and-code-differences.md)           | Where the rulings in force and the code disagree, and of what kind   | Promoted         | 2026-12-03 | Changes `governance-access-model-removal`, `data-platform-companion-services`, `dolphindb-adapter-repairs`, `decision-record-amendments`, `ruling-and-code-repairs` with its group Changes, `connector-client-placement` and `tooling-core-runtime-convergence`; U56 and O8 need no work                                                |

Studies that left:

- Agent Harness Surface Map: retired. It mapped this repository's own agent tooling, which has been
  removed, and stated no finding about the product. Last published version:
  `docs/studies/dossiers/agent-harness-surface-map.md` at commit `734b96492`.
- DocOS Semantic Audit: retired. It counted the pages of a documentation system this repository has
  removed, and stated no finding about the product. Last published version:
  `docs/studies/dossiers/docos-semantic-audit-20260608.md` at commit `2e683159b`.

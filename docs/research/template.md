---
subject: di-effect:research:template
role: template
state: canonical
relations:
  part_of: README.md
---

# Study Template

Copy this file to `docs/research/<slug>.md`, set its front matter to
`subject: di-effect:research:<slug>`, `role: research` and `state: canonical`, replace this
paragraph and every placeholder, and add a row to the [index](README.md).

- **Last Updated**: YYYY-MM-DD
- **Status**: Candidate | Promoted | Promoted in part | Superseded | Retired, with what promoted, superseded or retired the study
- **Research class**: vendor evaluation | architecture exploration | other
- **Source corpus**: the kinds of source read, the runs made and the code read, with dates
- **Normative status**: none; name the record or the Change that holds a promoted recommendation
- **Confidence**: low | medium | high, and for which parts

## Question

State the one question the study answers.

## Non-Goals

- Name each decision the study does not make.

## Evidence Inventory

One row per source; write "snippet only" and give no address for a source that was not opened.

| #   | Publisher     | URL                                         | Stated version/date         | Read       | Class |
| --- | ------------- | ------------------------------------------- | --------------------------- | ---------- | ----- |
| S1  | Who publishes | The address of the page                     | What the page itself states | YYYY-MM-DD | Fact  |
| S2  | Run           | not a web source: run E1, listed under Runs | YYYY-MM-DD                  | YYYY-MM-DD | Run   |
| S3  | Repository    | not a web source: code at commit `<hash>`   | YYYY-MM-DD                  | YYYY-MM-DD | Fact  |

## Findings

A fact says what a source states or what a run showed; an inference is the author's reasoning.

| Label     | Finding                                  | Notes  |
| --------- | ---------------------------------------- | ------ |
| Fact      | What the source states or the run showed | S1     |
| Inference | What follows from the facts              | S1, S2 |

## Options and Recommendation

One row per recommendation; add a table of options under its own heading when a row is too small.

| #   | Recommendation         | Alternatives compared | Cost                     | Reason                        | Does not apply when       |
| --- | ---------------------- | --------------------- | ------------------------ | ----------------------------- | ------------------------- |
| R1  | The option recommended | The options that lost | What the option gives up | Why it wins over each of them | The cases outside its use |

## Risks

| Risk                | Impact              | Required closure                             |
| ------------------- | ------------------- | -------------------------------------------- |
| What could go wrong | low, medium or high | The evidence or the decision that settles it |

## Promotion Map

Name the decision record or the OpenSpec Change that would take up each recommendation.

| Finding to promote | Target surface                          | Required proof                     |
| ------------------ | --------------------------------------- | ---------------------------------- |
| R1                 | A decision record or an OpenSpec Change | What must be shown before it lands |

## Open Questions

1. A question that stands between the study and a decision.

## Review Triggers

- An event or a date that reopens the study.

## Runs

One line per run that a finding rests on: what it tested, its date, the commit it ran at, and where
its commands and output are kept. The finding states what the run showed; the commands, the output,
the timings and the readings of the host stay out of the study.

- **E1**, YYYY-MM-DD, commit `<hash>`: what the run tested. Kept in local evidence, in the
  Attestation of the proof, or not kept.

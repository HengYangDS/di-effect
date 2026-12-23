# Design: Replay a Compare Under the Rules Known at Its Cutoff

## Context

`compare_sources` compares two sources' corrected views at `as_of`. Claims, corrections and
published verdicts are all filtered by their `known_from`; the arbitration rule is not, because
`_verdicts` takes `arbitration[0]`. DR-0059's drafting default lets rule versions form a second
knowledge axis that follows k. The archived design of `2026-12-18-dolphindb-ducklake-fusion-record`
names that axis `rules_as_of`: a rule change gives a new `known_from`, and an old k reads old
rules. Its answer to the owner question O2, used until the owner answers, is that `rules_as_of`
follows k.

## Goals / Non-Goals

**Goals:** choose the arbitration rule by knowledge time, so a rerun at an earlier cutoff gives
the earlier rule and verdict, with falsifiable tests and a spec delta.

**Non-Goals:** rules per field or field group; versions of comparators, coverage or gate
thresholds; the approval record of a rule change; any storage or publication step.

## Decisions

### 1. The rule in force is the latest one known

A rule may carry `known_from` in the contract's timestamp form; a rule without one is known from
the start, so a contract with one undated rule behaves as before. The rule in force at
`rules_as_of` is the one with the latest `known_from` at or before it, whatever the order of the
list. Two rules sharing a `known_from`, or two undated rules, have no order, and two rules sharing
a `rule_version` would give two verdicts one id, because the id is built from it. The contract
validation and the compare both refuse these.

### 2. `rules_as_of` never runs ahead of `as_of`

`rules_as_of` defaults to `as_of`. An earlier value reproduces a run whose manifest recorded
older rules. A later value raises `ValueError`: its verdict would carry `known_from` at `as_of`
while resting on a rule that was not known then. To apply a new rule, run the compare at the new
cutoff; the flip guard then judges the changed winners and a named release lets them publish.

A replay under an earlier `rules_as_of` is for reproducing a run. Its verdicts are not added to
the published log: they carry the same `known_from` as the verdicts published at that cutoff, so
the log could no longer tell which of the two is the last one.

### 3. No known rule is an unknown, not an error

A cutoff before the first rule is a valid question without an answer, so the gate is unknown with
reason `no_rule` and no verdict is written. A block still outranks it. An arbitration list that is
missing, empty or without an order is a wrong input and raises. The rules are read before the
comparison, so it now raises also where a difference used to block first.

### 4. Evidence names the rule

The compare evidence row's detail gains `rules_as_of` and `rule_version` (null when no rule is
known). Its reference gains the `rules_as_of` suffix only when that differs from `as_of`, so two
replays of one cutoff do not share a reference and existing references keep their form.

### 5. A rule change is a flip whatever the data did

Under one rule and one pair of sources the winner does not depend on the data, so a changed winner
means a changed rule or a changed pair. The flip guard excused any changed winner whose vendor row
arrived after the last verdict, so a rule change went through unseen when the vendors delivered
the same rows again. The exemption now needs the rule version of the last published verdict; a
verdict that names no version keeps it.

### 6. One owner for reading rules

`contract/arbitration.py` reads a rule's `known_from`, reports the rules that have no order, picks
the rule in force and picks the winning source; the validation and the compare both call it. `tool-survey` was run on 2026-12-23
for "versioned arbitration rule selection" and listed nothing that covers it.

Alternative rejected: keeping the rule order in the list as the version order, because an old
cutoff could not tell which rule it knew.

## Risks / Trade-offs

- A contract with several undated rules is now refused. No contract in the repository has more
  than one rule.
- The contract itself is not versioned in time here: a caller that drops an old rule from the
  list cannot replay it. Rules are kept, as claims are.

## Migration Plan

None for a contract with one rule. A contract with several gives each later rule a `known_from`.

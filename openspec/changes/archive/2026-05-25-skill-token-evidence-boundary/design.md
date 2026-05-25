# Design: Skill Token Evidence Boundary

---

## Context

Evidence files can contain both agent skill invocations and ordinary shell/template variables. The
old scanner treated all lowercase `$token` values as skill names. That created an avoidable false
positive channel because syntax alone is not enough to prove skill intent.

The repo's tracked skill names already use stable namespaces: `di-effect-*` for repo skills and
`openspec-*` for shared OpenSpec action skills. Explicit `missing skill: <name>` markers remain the
escape hatch for non-namespaced candidate names because those markers carry direct skill intent.

---

## Goals / Non-Goals

**Goals:**

- Preserve direct detection for `$di-effect-*` and `$openspec-*` skill tokens.
- Preserve explicit missing-skill marker extraction.
- Suppress generic shell/template variables such as `$path`, `$provider`, and `$branch`.

**Non-Goals:**

- Do not infer candidate names from arbitrary prose.
- Do not introduce a denylist of variable names.
- Do not change tracked skill naming rules.

---

## Decision

Split evidence skill-name extraction into two sources:

1. Namespaced `$token` invocations.
1. Explicit skill-gap markers.

Bare `$token` values without a tracked skill namespace are ignored as ordinary variable syntax. This
keeps the scanner conservative while still allowing explicit marker text to name a candidate such as
`release-orchestration`.

---

## Validation

- Add focused tests for ignored shell/template tokens.
- Add focused tests for namespaced unknown skill tokens.
- Run skill-scan/proof, OpenSpec, docs, activation routing, and changed-scope policy.

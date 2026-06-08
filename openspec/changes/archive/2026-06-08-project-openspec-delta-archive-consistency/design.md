# Design: OpenSpec Delta Archive Consistency

---

## Context

`live-spec-diff` already owns local checks that compare changed live specs with changed delta specs.
It also runs after official archive operations, where archive files are changed before the closeout
commit lands.

---

## Decisions

### Extend the existing guard

The archived delta consistency rule belongs in `live-spec-diff` because it is a relationship check
between live specs and delta specs. It does not replace official OpenSpec validation or archive
layout checks.

### Bound checks to changed archive files

The guard only reads archived delta spec paths present in the current changed path set. It does not
scan all archive history, which avoids retroactively failing old records whose semantics may have
changed after separate accepted changes.

### Compare requirement headings by delta section

For changed archived delta specs:

- `ADDED Requirements` and `MODIFIED Requirements` titles must exist in the live spec.
- `REMOVED Requirements` titles must not exist in the live spec.
- `RENAMED Requirements` `- TO:` targets must exist in the live spec.

---

## Consequences

- Archive closeout catches missing live spec synchronization when `--skip-specs` is used
  incorrectly.
- Manual edits to archived delta specs must remain consistent with live requirement headings.
- Historical archives remain preserved unless they are part of the current changed path set.

# Design: State That The Quality Engines Are Optional

## Context

The archived `data-platform-acceptance` Change binds the quality-engine scenario to
`test_quality_engines_are_described_as_optional`. Its review answer added the guide sentence and the
test in the same working tree; a mutation pass then restored the guide to HEAD to undo the mutation,
which also discarded the not-yet-committed sentence, while the test edit survived. The archive
commit and the proof therefore disagree with the guide.

`ethos lane prewrite` refuses a write to the guide under the archived Change with
`openspec_material_path_uncovered`: a material path needs an active Change. This note-change
supplies it.

## Goals / Non-Goals

Goals:

- The guide states that both engines are optional for the built-in checks.
- The archived test passes against the guide, and the combined head proves.

Non-Goals:

- Editing the archived Change, its spec delta, the test or any product code.
- Re-running the archived Change's review; the sentence was its reviewed content.

## Decisions

### D1 Documentation only, no delta

The capability already states the documentation obligation; this Change makes the guide say it. No
requirement or scenario changes, so the Change carries no spec delta and archives as a note.

### D2 The note-change supplies the write admission

The write is admitted under this active Change's name; the archived Change keeps its own record.

## Risks / Trade-offs

- Between the archive commit and this note the repository holds a failing test; the full proof runs
  on the combined head, which is the acceptance that matters.
- The archived mutation — rewrite the sentence to call the engines required — still turns the test
  red once the sentence is back.

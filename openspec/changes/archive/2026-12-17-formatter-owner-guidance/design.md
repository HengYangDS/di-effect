# Design: Correct the Formatter Ownership Guidance in CONTRIBUTING

## Context

ETHOS 0.2.0-beta.16's shipped format-selection policy gives the `official-openspec` row only
`openspec/config.yaml`, `openspec/specs/**` and `openspec/changes/*/.openspec.yaml`, with
`format_check` `ethos prove --gate openspec --json`. The `.md` row maps to `prettier` and the
`.toml` row to `taplo`, both with `mutation_policy` `native-formatter` and `format_check`
`ethos lane format --check`. The repository's own ownership audit of an active Change path confirms
it: `proposal.md` and `tasks.md` go to Prettier, `rebuild.toml` to taplo, `.openspec.yaml` to
`official-openspec`. `CONTRIBUTING.md` lines 76-84 and 216-220 still describe the earlier refusal
for the whole Change directory.

## Goals / Non-Goals

- Goal: the formatter paragraph and the pre-archive check list state beta.16 behaviour.
- Non-goal: rewriting other ETHOS guidance in `CONTRIBUTING.md` or other documents.

## Decisions

### D1. State the rule, drop the workaround

The paragraph says `ethos lane format --check <path>` reports drift in the files a formatter owns,
including a Change's own files, and that a path whose carrier owner does not format answers
`source_format_other_owner` and names that owner's check: for an active Change's `.openspec.yaml`,
`official-openspec` with `ethos prove --gate openspec --json`. The manual Prettier command is
removed because the ETHOS command now checks those files with the repository's configuration.

### D2. The check list names the Change's own files

The pre-archive check list asks for `ethos lane format --check` on every file the Change touches
that Ruff does not format, the Change's own Markdown and TOML files included, and names the
Change's `.openspec.yaml` as the path that still answers `source_format_other_owner`.

## Risks / Trade-offs

- The paragraph states the shipped policy of the bound ETHOS release. A later release that changes
  the policy can make it stale again.

## Verification

`ethos lane format --check` on `CONTRIBUTING.md` passes; `openspec validate --strict` passes; the
full proof of the archive head passes under beta.16.

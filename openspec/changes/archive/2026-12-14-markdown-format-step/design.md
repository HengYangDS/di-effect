# Design

## Context

`ethos lane format --check` passes for `CONTRIBUTING.md`, for `.config/checks/pip-audit/policy.toml` and
for a test module, and refuses any path under `openspec/changes/<name>/` with
`source_format_other_owner`. The repository's Prettier configuration — `prettier.toml` and
`prettierignore` beside it in `.config/checks/prettier/` — checks those files, and its `--check` form
reports the drift that `ethos lane format` cannot see.

## Goals / Non-Goals

**Goals:**

- The pre-archive step names a command that runs, and says which files it does not cover.

**Non-Goals:**

- Changing the formatter, its configuration or the ignore list.
- Recording why ETHOS treats a Change's files as another formatter's; that answer belongs to ETHOS.

## Decisions

### D1 — Name the command that runs

The step names the Prettier invocation with the repository's own configuration file and ignore file, so
the reader gets the same result the repository gets. Naming `ethos lane format` there and leaving the
refusal unexplained is what this Change corrects.

### D2 — Keep `ethos lane format` as the repository-file check

The command does check a tracked Markdown, TOML, YAML or JSON file, and the sentence that says so stays.
What is added is its boundary: a Change's own directory is the one place where its answer is a refusal
rather than a report.

## Risks / Trade-offs

- **Two commands, two versions of one formatter.** The Prettier invocation uses the version mise pins;
  ETHOS checks with whatever it ships. If they ever disagree, the Change's own check is the one the
  reader ran and can see, and the wider disagreement is a fact about the repository's formatter
  ownership rather than about a Change.

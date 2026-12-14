# Design

## Context

See `proposal.md` — Why. What shapes the approach:

- The repository declares its TOML formatter in `.config/checks/taplo/taplo.toml`, with
  `trailing_newline = true` and one allowed blank line between entries.
- `source-format` compares each file with its formatter's output, so a hand-trimmed file is the
  thing that drifts; a run of the declared formatter is what that gate reads.

## Goals / Non-Goals

**Goals:**

- Both format gates pass on `.config/checks/pip-audit/policy.toml` without changing what the policy
  records.

**Non-Goals:**

- Reformatting any other file.
- Changing a record, a judge or the audit session.

## Decisions

### D1 — Run the declared formatter on this one file

`taplo fmt` with the repository's settings removes the blank line and nothing else: on a copy, its
whole diff against the file is that one line. A hand trim would produce the same bytes today and
leave the file to drift from the formatter on the next settings change.

## Risks / Trade-offs

- **The formatter could rewrite more than whitespace.** Checked on a copy first: the diff is the
  trailing blank line alone, and the git diff of the commit repeats that. The audit session is run
  again afterwards, so a record that had changed would fail it.

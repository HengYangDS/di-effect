# Design: Read the Session Width from the Pytest Settings

## Context

- The archived Change `stable-test-terminal-width` (2026-12-15) set `COLUMNS=240` in the pytest
  settings and added `tests/unit/repository/test_terminal_width.py`. Its design D5 says the test
  "reads the `env` list the settings give pytest, so that a shell which exports `COLUMNS=240` of its
  own cannot hide the entry's removal".
- The test as written reads the file as text: `assert f"COLUMNS={SESSION_WIDTH}" in
  PYTEST_SETTINGS.read_text(encoding="utf-8")`. A commented-out entry, or a comment that repeats the
  string, satisfies it.
- The module's other two tests observe the effect: one reads the width Rich's console reports, one
  prints a line longer than 80 columns. Only this one states the cause.

## Goals / Non-Goals

Goal: the test fails when the entry is not in the list pytest reads, whatever the text of the file.

Non-goals: the width itself, the other two tests, and the settings' content.

## Decisions

**D1. Parse the settings with `tomllib`, the standard library's TOML reader, and assert membership.**
The parsed document is what pytest reads; a comment cannot add an entry, and a commented-out entry
reads as absent. One line becomes two.

**D2. Keep the test.** The console-width test passes on a machine whose shell exports `COLUMNS=240`
even with the entry removed — the case D5 names. Dropping the test would reopen that gap.

**D3. No specification delta.** No accepted requirement covers the test harness.

## Risks / Trade-offs

- A settings file that stops parsing fails this test with a TOML error rather than an assertion. That
  is a truer failure: every session would have failed too.

## Verification

- With the entry removed from `env`, the test fails; with it present only in a comment, it fails;
  as written, it passes.

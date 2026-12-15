# Tasks: Render CLI Output at One Width in Tests

## 1. Settings and helpers

- [x] 1.1 Set `COLUMNS=240` in the pytest settings and require pytest-env; done when a test
      session's Rich console reports 240 columns.
- [x] 1.2 Remove the unused runner protocol, stable-terminal invoker, width constant and soft-wrap
      helper from `tests/_cli_output.py`; done when nothing in the tree names them.

## 2. Tests and documentation

- [x] 2.1 Add the test that pins the session width; done when it fails with the `COLUMNS` entry
      removed and passes as written.
- [x] 2.2 State the width in `tests/README.md`; done when its placement rules name it.

## 3. Verification

- [x] 3.1 Run the CLI tests with a temporary root longer than 60 characters, and the unit tree; done
      when they pass.
- [x] 3.2 Get the independent review of the whole change and answer every finding.

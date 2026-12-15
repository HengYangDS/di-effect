# Proposal: Read the Session Width from the Pytest Settings

## Why

`test_pytest_settings_set_the_session_width` reads the settings file as text and asserts that the
string `COLUMNS=240` appears in it. A commented-out entry, or a comment that repeats the string,
satisfies that assertion, so the test can pass while a session renders at 80 columns again — the
very gap the setting was added to close.

## What Changes

- The test parses `.config/checks/pytest/pytest.toml` with `tomllib` and asserts that
  `COLUMNS=240` is a member of the `env` list that the settings give pytest.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- One test file. The settings, the rendered width and the proof's gates are unchanged.

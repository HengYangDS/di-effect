# Retire Flake8 Config Surface

## Summary

Make the Ruff-only Python lint owner contract explicit by rejecting retired Flake8 configuration
files in the governed `.config/lint/python` layout.

## Why

The repository already uses Ruff check and Ruff format as the blocking Python lint and format
owners. Leaving Flake8 configuration names acceptable in policy fixtures or layout contracts makes
the retired tool surface look available even though it has no execution lane.

## What Changes

- Add `.config/lint/python/flake8.ini` to config-layout forbidden paths.
- Remove `flake8.ini` from config-layout test fixtures.
- Add a proof-lane scenario requiring Ruff to remain the sole blocking Python lint and format owner.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=retire-flake8-config; reuse=extend; change=config layout rejects
  retired Flake8 Python lint configuration; facet:lifecycle=runtime,validation;
  facet:surface=python,policy

## Impact

- Future Flake8 configuration reintroduction under `.config/lint/python` fails config-layout policy.
- Ruff remains the single Python lint and format authority for blocking proof lanes.

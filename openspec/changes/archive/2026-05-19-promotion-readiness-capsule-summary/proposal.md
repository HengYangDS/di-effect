# Change: promotion-readiness-capsule-summary

## Why

The promotion-readiness payload is already present in the capsule JSON, but the compact summary still
listed only the older deep refs. That leaves a human or agent reading summary output one step away
from the command that closes strict-promotion evidence.

## What Changes

- Update the capsule summary deep-ref line.
- Add focused test coverage for the summary string.
- Do not change readiness gate semantics or execute proof commands from the capsule.

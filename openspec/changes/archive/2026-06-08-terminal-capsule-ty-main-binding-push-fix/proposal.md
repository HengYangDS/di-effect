# Proposal: Terminal Capsule Ty Main Binding Push Fix

## Why

The maintainer push full policy gate reached the broad `ty` package batch and found that the
terminal architecture capsule CLI wrapped `typer_app_main(app)` incorrectly:

- the wrapper returned the `TyperMain` callable instead of an integer exit code
- it passed an unsupported `argv=` keyword to `typer_app_main`

The command-plane entrypoint helper already provides the canonical `main(argv=None)` callable, so
the local wrapper creates a typed boundary mismatch without adding behavior.

## What Changes

- Bind `main` directly to `typer_app_main(app)` in the terminal capsule CLI.
- Preserve the existing app, command implementation, and runtime behavior.
- Keep the fix focused on the push-gate `ty` failure.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=terminal-capsule-main-binding; reuse=extend; change=Typer CLI
  entrypoint bindings used by proof-owned architecture commands must call the canonical
  `typer_app_main(app)` factory directly when no custom entrypoint behavior is needed;
  facet:surface=cli; facet:lifecycle=validation; facet:authority=repo-local

## Non-Goals

- No change to terminal capsule payload generation or validation.
- No change to Typer runtime helper signatures.
- No migration of unrelated architecture CLI entrypoints.

## Impact

- The broad `ty` proof lane can validate the terminal capsule command without entrypoint wrapper
  return-type or argument-shape errors.

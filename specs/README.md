# Specs

Specs are repository-first design contracts for non-trivial behavior changes.

## When To Write A Spec

- New public APIs or material behavior changes.
- Cross-module refactors that change ownership or dependencies.
- Any change that would be hard to infer from code review alone.

## Structure

- Use `specs/template.md` as the baseline.
- Keep scope tight and list explicit non-goals.
- Record constraints, risks, and validation steps.

## Review Expectations

- Specs are the source of truth for intent.
- Changes should include a spec delta in `changes/`.

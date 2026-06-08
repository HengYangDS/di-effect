# Design: Pre-push Policy Drift Fix

---

## Context

The failed maintainer push did not reach the remote. The host pre-push gate completed changed tests
successfully, then failed during full policy because repository-owned checkers found formatter,
import-style, and generated-inventory drift.

## Decision

Use the same repo-owned repair commands and styles that the failing gates name:

- `di-effect docs format markdown` owns live OpenSpec spec formatting;
- direct full-module imports own module namespace bindings in strict import-style governance;
- `di-effect repo quality-inventory generate` owns the quality tooling inventory projection.

The task remains a local closeout repair. Remote publication stays on the maintainer route only
after the same full pre-push gate passes locally.

## Alternatives Rejected

- Bypassing full policy for the maintainer push: rejected because the user asked for complete remote
  CI, and local full policy is the publication precondition.
- Raw `mdformat` or hand-wrapping markdown: rejected because the repository formatter wrapper is the
  policy authority.
- Reintroducing parent-package submodule imports with allowlists: rejected because the existing
  import-style contract already defines the direct full-module import form.
- Hand-editing generated inventory tables: rejected because the generator is the source of truth.

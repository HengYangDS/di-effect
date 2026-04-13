# Design: Eliminate public/private alias shims

______________________________________________________________________

## Decision

Use direct canonical names at definition sites and enforce the rule with one repo-local AST proof gate wired into pre-commit and policy execution.

______________________________________________________________________

## Rationale

The anti-pattern is structural, not cosmetic.

1. one semantic role should have one canonical spelling at the definition site
1. a leading underscore communicates a boundary claim, so using it for shared/public semantics is misleading
1. alias shells make review, grep, blame, and stack-trace interpretation less trustworthy because the visible public name is no longer the authoritative definition name

That makes `public = _public`, `public = _impl`, `_private = PUBLIC`, `import _private as public`,
and `import public as _private` all invalid for canonical shared naming. They are different syntax
forms of the same governance failure.

______________________________________________________________________

## Design Choices

### Canonical Names Live Where Symbols Are Defined

- when a helper is genuinely shared or public, rename the definition itself to the canonical public name
- remove the trailing alias shell instead of preserving two names for the same role
- where compatibility must survive, use explicit compatibility routing such as bounded `__getattr__` maps or legacy-name registries rather than silent alias assignments

### Detect Semantics, Not Text Shapes

- replace line-oriented regex scanning with AST analysis
- fail top-level assignment and annotated-assignment shims such as `helper = _helper`, `helper = _impl`, and `_helper = HELPER`
- fail top-level private-import alias variants such as `from pkg import _helper as helper` and `import pkg._shared as shared`
- fail top-level public-import alias variants such as `from pkg import helper as _helper` and `import pkg.shared as _shared`
- exempt dunder names such as `__main__` because they are Python special-form modules, not private-boundary spellings

### Drain Stock Before Tightening The Gate

- policy orchestration files had a large secondary stock of locals such as `_make_step = policy_shared._make_step` and `_POLICY_FOO = policy_constants.POLICY_FOO`
- these names are misleading for the same reason as direct alias shims: the underscore spelling suggests privacy where the symbol is actually a shared public namespace member
- this batch removes that stock in high-churn policy modules and updates tests to patch or assert against the real namespace owners
- once the remaining stock reached zero, the same AST proof gate was extended to fail `private_local = public_namespace.symbol` repo-wide so the tracked spec and the live enforcement point stay aligned

### Keep Enforcement Local-First

- the authoritative enforcement point is the repository itself: task worktree, pre-commit, and `run_policy`
- remote GitLab or other PR systems are downstream coordination surfaces, not the primary source of governance truth
- this keeps violation detection front-loaded and cheap, and avoids letting remote review become the first place structural naming drift is noticed

______________________________________________________________________

## Validation Plan

- run targeted Ruff checks on the new AST-backed checker and the touched tests

- run targeted pytest coverage for:

  - the new alias-shim checker
  - policy-step wiring
  - touched cleanup regressions in `policy_loader`, CLI/tooling, policy orchestration modules, and affected tests

- run the repo-local alias-shim checker directly against the workspace

- run `python -m scripts.checks.check_spec_deltas`

- run `openspec validate --changes`

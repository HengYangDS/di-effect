# Design: Align compat README authority

---

## Context

`.config/tooling/repo/python_portability_authority.toml` already owns the canonical compatibility
module set. The package README is useful for humans, but it must not drift into a second source of
truth. During the architecture audit, the README omitted modules that the policy and repository
imports already treat as canonical, including dynamic typing, SDK boundary, graphlib, and shlex
helpers.

---

## Decisions

- Treat the portability authority policy as the canonical compatibility module source.
- Treat `packages/di-effect-foundation/README.md` as a mirror of that source, not as an independent
  approval list.
- Keep the architecture docs derived: they point to the policy and package README instead of
  maintaining another exhaustive module list.
- Do not add compatibility wrappers, package-root exports, aliases, or runtime code changes.

---

## Validation

- `./di-effect docs check fast docs/architecture`
- `./di-effect docs check governance registry-validation`
- `./di-effect docs check governance registry-completeness`
- `./di-effect docs check governance registry-orphans`
- `./di-effect docs check governance machine-doc-schema`
- `./di-effect repo check portability capability-authority`
- `./di-effect repo check governance agent-directives`

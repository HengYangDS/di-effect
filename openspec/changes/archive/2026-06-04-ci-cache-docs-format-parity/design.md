# Design: CI Cache Docs Format Parity

---

## Decision

Use the documentation markdown runtime as the owner of the default governed Markdown scope. When a
formatting/check command asks for `--include-ssot` and does not pass explicit paths, the default
scope is `docs/` plus live `openspec/specs/`.

Policy preflight cache probes reuse that same scope decision and expand `--targets-file` before
computing cache fingerprints. This keeps cache-hit decisions semantically equivalent to the command
that would run on a cache miss.

## Rationale

The defect was not a hosted runner issue. GitLab was correct because it passed changed live spec
paths to the docs job. The local full policy command was also syntactically correct, but its
implicit default target set was narrower than the hosted changed-docs target set.

Changing CI YAML would only patch one projection. Changing the shared markdown runtime and preflight
scope makes local pre-push, policy profiles, docs checks, and hosted jobs converge on one executable
target interpretation.

## Boundaries

- Do not scan archived OpenSpec changes by default; archive records are historical evidence, not
  live spec truth.
- Do not disable markdown caches globally; cache remains valid when its fingerprint covers the real
  selected paths and formatter inputs.
- Do not add an OpenSpec-specific wrapper checker; the default scope is expressed in the existing
  markdown scan runtime.

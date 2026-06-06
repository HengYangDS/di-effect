# Design: tox-command-literal-residue-gate

---

## Context

`tox.ini` is not removed because the Docker-backed tox-matrix runtime still consumes tox env names
and executes tox inside matrix containers. The residue is the public command surface: bare tox
command rows should not appear in active guidance, root config, OpenSpec material, or skills as
operator entrypoints.

---

## Goals / Non-Goals

**Goals:**

- Block public bare tox command invocations through the existing command-literals proof lane.
- Preserve the internal package-owned tox runtime command used inside Docker cells.

**Non-Goals:**

- Remove tox as a dev dependency.
- Remove or rewrite `tox.ini`.
- Change supported Python matrix versions.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official validate --changes`

- Repo-local extensions retained:

  - `di-effect repo check policy command-literals`
  - `di-effect repo openspec archive-layout --check`
  - `di-effect repo openspec check live-spec-diff`

- Rejected parallel workflow:

  - A second tox-specific scanner is unnecessary because command-literals already owns noncanonical
    command-plane entrypoint checks.

---

## Decisions

- Add the tox rule to command-literals policy instead of a bespoke CI checker so root config,
  guidance, OpenSpec material, and skills share one command-surface gate.
- Scope the rule to command invocation forms with flags so descriptive uses of tox terminology and
  the `tox.ini` projection are not treated as command rows.

---

## Risks / Trade-offs

- The rule intentionally does not flag the package-owned tox-matrix runtime because that
  implementation is the command-plane surface behind `di-effect test tox-matrix`.

---

## Migration Plan

- Add the policy row and focused tests.
- Remove the archived bare command literal.
- Validate command-literals and OpenSpec lifecycle checks.

---

## Open Questions

None.

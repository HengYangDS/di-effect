# Design: Fix pydoclint docstrings

---

## Context

Full policy is blocked by private helper docstrings that no longer satisfy repository pydoclint rules. The underlying functions are correct, but the documentation contract has drifted from what the quality lane enforces.

---

## Goals / Non-Goals

**Goals:**

- Bring the targeted helper docstrings into compliance with current pydoclint rules.
- Keep the change documentation-only with no signature or runtime changes.
- Lock the fix to the reported files instead of broad refactors.

**Non-Goals:**

- Change runtime behavior.
- Rework public APIs or naming.
- Expand the change into unrelated docstring cleanup.

---

## Decisions

- Update only the helper docstrings called out in the proposal and keep code logic unchanged.
- Add the missing `Args` and `Returns` sections in the repository's expected format instead of weakening lint rules.
- Validate with pydoclint and the existing runtime test surface to prove the change is documentation-only.

---

## Risks / Trade-offs

- [Risk] Manual docstring edits can accidentally drift from signatures. -> Mitigation: keep the edits local and validate against the live code signatures.
- [Risk] Narrow fixes can miss another nearby violation. -> Mitigation: rerun pydoclint for the affected files after the edits.

---

## Migration Plan

1. Update helper docstrings in the targeted files.
1. Run pydoclint on the touched modules.
1. Confirm no runtime behavior changes via the existing tests.

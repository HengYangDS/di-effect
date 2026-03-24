# Design: Optimize pre-commit file-scoped execution

---

## Context

The repository pre-commit hook currently pays the full staged-index execution cost even when the staged target set could be expressed directly as file arguments. That keeps correctness, but it adds avoidable wall-clock time for common staged-only edits.

---

## Goals / Non-Goals

**Goals:**

- Prefer file-scoped hook execution when staged files do not overlap unstaged edits.
- Preserve staged-index correctness when overlap exists or file-scoped argv payloads exceed platform limits.
- Keep the changed-files manifest and autofix restaging behavior correct.

**Non-Goals:**

- Redesign pre-push or CI scheduling.
- Relax repository quality gates.
- Remove git-critical serialization from the hook.

---

## Decisions

- Introduce a safe fast path that passes explicit staged file arguments to pre-commit when there is no staged or unstaged overlap and the argv payload remains platform-safe.
- Fall back to the staged-index execution path whenever overlap, ambiguity, or platform argv limits make file-scoped execution unsafe.
- Emit explicit mode logs so operators can tell whether the fast path or fallback ran.

---

## Risks / Trade-offs

- [Risk] A fast path can miss unstaged interactions or exceed Windows process argv limits. -> Mitigation: gate it behind overlap detection, keep a Windows argv-limit fallback, and fall back conservatively.
- [Risk] Autofixes can desynchronize the changed-files manifest. -> Mitigation: keep the manifest refresh in the same hook flow after restaging.

---

## Migration Plan

1. Add overlap detection and fast-path command selection to `.githooks/pre-commit`.
1. Preserve restaging and manifest synchronization semantics.
1. Extend the pre-commit hook tests to cover both execution modes.

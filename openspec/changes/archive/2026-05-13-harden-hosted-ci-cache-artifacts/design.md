# Design: Harden Hosted CI Cache Artifacts

---

## Boundary

The change stays inside the GitLab CI bootstrap and local-emulator boundary. Hosted templates own
cache path preparation and Git metadata assumptions. The `di-effect ci gitlab-local` command plane
owns local-only emulator markers that are meaningful to those templates.

---

## Decisions

1. Use non-hidden cache sentinels.

   GitLab cache matching can treat hidden-only path content as no match. A visible
   `gitlab-cache.keep` file makes the cache path non-empty from GitLab's matcher perspective without
   changing package-manager cache semantics.
1. Make local-emulator repair explicit.

   The template may repair synthetic Git metadata for `gitlab-ci-local`, but real hosted CI should
   not silently fabricate repository state when Git metadata is unexpectedly missing. The emulator
   now passes `DI_EFFECT_GITLAB_LOCAL_EMULATOR=1`; the template accepts that marker or a linked
   worktree `.git` file before repair.
1. Keep warning triage ownership-based.

   Repo-owned cache warnings are fixed. Third-party package-manager and distro warnings remain
   classified unless they break repository proof behavior or come from repo-owned bootstrap logic.

---

## Validation Strategy

- Check generated CI templates are synchronized.
- Run focused unit coverage for GitLab emulator arguments and bootstrap cache paths.
- Run hosted `.gitlab-ci.yml` through the local `policy` emulator and scan for repo-owned warnings.
- Run the broader `ci_fast` emulator after OpenSpec delta coverage is present.
- After closeout, rerun local integration from the primary checkout before pushing `dev` and
  `master`.

# Tasks

## 1. Delete the archive

- [x] 1.1 Remove the 803 archived Change directories dated before 2026-10-01 from
      `openspec/changes/archive/`; done when `ls openspec/changes/archive` lists only names dated
      2026-10-01 or later. (2026-12-27: deleted 803 directories dated 2026-04-01 to 2026-07-14;
      140 archived Changes dated 2026-10-01 or later remain.)
- [x] 1.2 Commit the deletion with the Change; done when the Lane format check passes.
      (2026-12-27 on commit 11571bdc7: `ethos lane format --check --json` passes.)

## 2. Verification

- [x] 2.1 Check the repository; done when the check and the readiness proof pass. (2026-12-27 on
      commit 11571bdc7, after refresh-base onto dev a02fd0c53: `mise run check` passed under
      host-admission ticket 98417, queued 21:54:23, admitted 22:04:43, released 22:06:40, exit 0;
      the readiness proof reports `pass observed`.)

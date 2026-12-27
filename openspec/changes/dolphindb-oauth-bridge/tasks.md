# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0089 in the record form. Done when it records the measured DolphinDB
      requests, the bridge paths and scope, carries decision id DR-0089, status accepted, date
      2026-12-27, updates DR-0087, and has the five sections.

## 2. Kit model

- [x] 2.1 Add `DolphinDBOAuthBridge`. Done when it adds the configured scope when absent, keeps
      an existing scope, forwards userinfo with the bearer header, refuses other paths and
      methods, passes upstream errors through and returns 502 when unreachable.

## 3. Tests

- [x] 3.1 Add the acceptance tests named in the spec delta. Done when they pass.

## 4. Documentation

- [x] 4.1 Update the governance guide identity section with the bridge and its scope. Done
      when it states the paths, the default scope with `profile`, and the boundary.

## 5. Checks

- [x] 5.1 Run OpenSpec validation, Ruff and the governance tests. Done when all pass.

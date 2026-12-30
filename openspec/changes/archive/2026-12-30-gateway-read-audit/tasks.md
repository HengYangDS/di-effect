# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0097 in the record form. Done when it records the gateway read audit, the
      record fields, the deny reason codes, the fail-closed log and the out-of-scope items,
      and DR-0092 and DR-0093 carry their "(Added to by DR-0097.)" passages.

## 2. Kit change

- [x] 2.1 Add `AuditLog` to `di_effect_governance.policy.audit`. Done when it appends records,
      finds them by the existing filters and writes one JSON line per record to a path.
- [x] 2.2 Record each `AgentReadGateway.read()` decision. Done when allow and deny build the
      closed record with the stated fields, malformed requests record nothing and a failed
      append refuses the read.
- [x] 2.3 Wire the service. Done when `GatewayService` holds an audit log and its audit-log
      file option appends each served decision to the file.

## 3. Tests

- [x] 3.1 Add the acceptance tests named in the spec delta. Done when they pass.

## 4. Documentation

- [x] 4.1 Update the governance guide. Done when it states the recorded decisions, the fields
      and the `--audit-log` option.

## 5. Checks

- [x] 5.1 Run OpenSpec validation, Ruff, the type check and the governance tests. Done when all
      pass.

## 6. Review fixes

- [x] 6.1 Close the independent review findings. Done when an audit log with a file keeps no
      in-memory copy and truncates a failed line, the edge answers 503 `audit_unavailable` on
      a failed audit write, the spec names `build_service`, the ordering note covers table and
      purpose, and the unrelated formatting churn is reverted.

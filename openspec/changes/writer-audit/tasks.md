# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0098 in the record form. Done when it records the writer audit, the record
      fields, the reason codes, the read-mode change and the out-of-scope items, and DR-0066 and
      DR-0097 carry their "(Added to by DR-0098.)" passages.

## 2. Kit change

- [x] 2.1 Make the record's read mode a read-only field. Done when an absent mode is accepted,
      a value outside the modes is refused and a read record without one is refused.
- [x] 2.2 Record each `ControlledWriter.admit_write` decision. Done when allow and deny build
      the closed record with the declaration's purpose and policy version, a malformed target
      records nothing and a failed append refuses the write.
- [x] 2.3 Share the record building. Done when one private helper serves the gateway and the
      writer and the gateway tests still pass.

## 3. Tests

- [x] 3.1 Add the acceptance tests named in the spec delta. Done when they pass.

## 4. Documentation

- [x] 4.1 Update the governance guide. Done when it states the writer declaration's purpose and
      policy version and the recorded write decisions.

## 5. Checks

- [x] 5.1 Run OpenSpec validation, Ruff, Prettier, the type check and the governance tests.
      Done when all pass.

## 6. Review fixes

- [x] 6.1 Close the independent review findings. Done when a non-read record with a read mode
      is refused, a non-string action still raises `ValueError`, DR-0098 names the log failure
      on a deny, and the writer records through one small method.

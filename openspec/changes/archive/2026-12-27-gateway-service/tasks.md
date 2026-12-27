# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0093 in the record form. Done when it records the service object, module
      entry point, policy list loader, boundary and live Zitadel measurement, carries decision
      id DR-0093, status accepted, date 2026-12-28, updates DR-0092, and has the five
      sections.

## 2. Kit service

- [x] 2.1 Add `PolicyRule.from_payload` and `PolicyList.from_payload`. Done when a policy list
      round-trips through its payload and unknown keys and wrong types are refused.
- [x] 2.2 Add `GatewayService`, the argument parser, `build_service` and the module entry
      point. Done when the service binds the standard library WSGI server, prints its
      listening URL, and refuses invalid configuration.

## 3. Tests and probe

- [x] 3.1 Add the acceptance tests named in the spec delta. Done when they pass.
- [x] 3.2 Run the live probe against Zitadel v4.23.2. Done when a real access token gets 200
      for an allowed table, 403 for a table without a rule and 401 for a missing or tampered
      token, and the probe results are saved.

## 4. Documentation

- [x] 4.1 Update the governance guide gateway section with the service and its entry point.
      Done when it states the command, the policy file and the boundary.

## 5. Checks

- [x] 5.1 Run OpenSpec validation, Ruff, the type check and the governance tests. Done when
      all pass.

## 6. Review fixes

- [x] 6.1 Close the independent review findings. Done when the request handler writes no
      access line, a configuration error prints one line and exits 2, the subprocess test
      reports startup stderr, the host is stripped and IPv6 refused, a wildcard bind prints
      127.0.0.1, negative leeway and non-positive timeout are refused, and the loader's
      remaining branches have tests.
- [x] 6.2 Close the proof findings. Done when the gateway edge and service live in the
      `policy/gateway_http/` namespace, the module entry point is
      `di_effect_governance.policy.gateway_http.service`, and the subprocess test closes its
      pipes.

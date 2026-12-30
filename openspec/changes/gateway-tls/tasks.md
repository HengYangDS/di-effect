# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0107 in the record form. Done when it records the TLS socket wrapping, the
      scheme announcement, the configuration error rule and the out-of-scope items, and DR-0093
      and DR-0105 carry their updated passages.

## 2. Kit change

- [x] 2.1 Add `tls_cert` and `tls_key` to `GatewayService` and `--tls-cert` and `--tls-key` to
      the module entry point. Done when both set wraps the listening socket and announces
      `https`, one alone is refused, and a missing file is one configuration error line with
      status 2.

## 3. Tests

- [x] 3.1 Add the acceptance tests named in the spec delta. Done when they pass.

## 4. Documentation

- [x] 4.1 Update the governance guide. Done when it states the TLS flags and their behaviour.

## 5. Checks

- [x] 5.1 Run OpenSpec validation, Ruff, Prettier, the type check and the governance tests.
      Done when all pass.

## 6. Review fixes

- [x] 6.1 Fix the independent review findings: record the handshake timeout limit in the design
      and DR-0107, run the TLS test with two workers, strip and validate TLS paths before
      loading the certificate, mark the WSGI environment `HTTPS` on a TLS socket, list both
      updated records in DR-0107 and state the blank-path refusal in the spec delta.

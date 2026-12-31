# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0108 in the record form. Done when it records the image build, the
      non-root entry point, the Compose stack and its mounts, and the out-of-scope items, and
      DR-0093, DR-0105 and DR-0107 carry their updated passages.

## 2. Container image and stack

- [x] 2.1 Add `tools/gateway/Dockerfile` and `tools/gateway/Dockerfile.dockerignore`. Done when
      the image builds from the workspace with the governance package and the `oidc` extra,
      runs as the non-root user `gateway` and uses the module entry point.
- [x] 2.2 Add `tools/gateway/docker-compose.gateway.yml`. Done when the stack builds the image,
      mounts the configuration read-only, keeps the audit database in a named volume and
      publishes the HTTPS port on loopback only.

## 3. Tests

- [x] 3.1 Add the gateway fixture and the acceptance test named in the spec delta. Done when
      the stack builds and the test passes over HTTPS.

## 4. Documentation

- [x] 4.1 Update the governance guide, the tools README and CONTRIBUTING. Done when each names
      the image, the stack, its variables and how to run the service test.

## 5. Checks

- [x] 5.1 Run OpenSpec validation, Ruff, Prettier, the type check and the governance tests.
      Done when all pass.

## 6. Review fixes

- [x] 6.1 Fix the independent review findings: put the configuration directory in the system
      temporary directory with mode 0755 and remove it at teardown, return `Path` from the
      certificate helper and set the file modes there, assert the non-root user, the module
      entrypoint and the loopback-only publication in a second scenario, correct the design
      wording, extend the dockerignore, and comment the key file mode.

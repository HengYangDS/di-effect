# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0105 in the record form. Done when it records the pre-fork design, the
      supervision and validation rules and the out-of-scope items, and DR-0093 carries its
      updated passage.

## 2. Kit change

- [x] 2.1 Add a `workers` count to `GatewayService` and a `--workers` flag to the module entry
      point. Done when one worker keeps the current behaviour, workers above one bind once,
      fork that many children sharing the socket, print one listening line and terminate them
      on interrupt or termination, and an invalid count is refused.

## 3. Tests

- [x] 3.1 Add the acceptance tests named in the spec delta. Done when they pass.

## 4. Documentation

- [x] 4.1 Update the governance guide. Done when it states the `--workers` flag and the
      pre-fork behaviour.

## 5. Checks

- [x] 5.1 Run OpenSpec validation, Ruff, Prettier, the type check and the governance tests.
      Done when all pass.

## 6. Review fixes

- [x] 6.1 Fix the independent review findings: install the signal handlers before forking and
      reset them in the child, reap any exited child with `waitpid(-1)` and signal only live
      pids, kill and reap already-forked children when a fork fails, and make the test assert
      the recorded child pids are gone after termination.

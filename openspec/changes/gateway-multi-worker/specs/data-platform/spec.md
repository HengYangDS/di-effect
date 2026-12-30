# data-platform Delta

## ADDED Requirements

### Requirement: The gateway service can serve from several worker processes

The gateway service MUST accept a worker count of at least one (default one) and, when it is
above one on a platform with `os.fork`, bind the socket once, print the listening line once,
fork that many worker processes sharing the socket and terminate them when the service is
interrupted or terminated. It MUST refuse a worker count that is not an integer, a boolean, a
number below one, or above one on a platform without fork.

#### Scenario: Workers above one answer requests from child processes

- GIVEN the gateway service started as a process with two workers, a policy list and a provider
  key set
- WHEN it prints its listening line and a bearer request is made
- THEN it MUST print exactly one listening line, the service process MUST have two child
  processes and the request MUST be answered with 200
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_service.py::test_workers_above_one_serve_requests_from_child_processes

#### Scenario: An invalid worker count is refused

- GIVEN worker counts of zero, a negative number, a boolean, a string and a count above one
  where the platform has no fork
- WHEN the service is built
- THEN each MUST be refused with `ValueError` or `TypeError`
- Acceptance:
  tests/unit/di_effect_governance/test_gateway_service.py::test_invalid_worker_counts_are_refused

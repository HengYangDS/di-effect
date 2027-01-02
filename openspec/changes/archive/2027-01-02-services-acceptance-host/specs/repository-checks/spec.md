# repository-checks Delta

## REMOVED Requirements

### Requirement: The proof runs the service tests

**Reason**: The gate fails on the macOS GitHub runner, which has no Docker daemon, and ETHOS 0.3.0-beta.3 gives a proof gate no host condition (DR-0111).

**Migration**: None. The service tests run by hand and in the weekly scheduled check on the owner's host (services-tests-weekly).

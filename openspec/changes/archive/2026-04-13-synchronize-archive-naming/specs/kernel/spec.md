# Kernel: Spec for Archive Naming Synchronization

## MODIFIED Requirements

### Requirement: Standardized Archive Terminology

The repository MUST use the singular 'archive' directory name for all historical document storage.

#### Scenario: Verify Directory Naming

- Given a repository check
- When scanning for 'archives' directories
- Then none are found.

### Requirement: Stable CI Baseline

The kernel MUST maintain passing unit tests and policy gates across all core modules.

#### Scenario: Verify Local Policy Success

- Given a clean environment
- When running di-effect policy run --mode fast
- Then all core gates return success.

## ADDED Requirements

### Requirement: Delegated Check Help Preserves Declared Usage

Repository proof lanes MUST preserve declared check usage strings when command-plane delegation
renders package-owned check help.

#### Scenario: RootIssueCheck usage retains option details

- GIVEN a package-owned `RootIssueCheck` declares a usage string with option details
- WHEN the unified command plane delegates a `--help` request to that check
- THEN the rendered help MUST use the declared usage string
- AND the command-plane injected public command name MUST only be used when the check does not
  declare usage

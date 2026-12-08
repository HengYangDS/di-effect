## ADDED Requirements

### Requirement: A refused commit is retried from a fresh read

The research zone SHALL offer a runner that executes a caller's reads and writes in one transaction
and, when the commit is refused for a conflict, executes them again from the start in a new
transaction, up to a stated number of attempts. Any other failure MUST roll back and propagate at
once, and a run whose every commit is refused MUST fail naming the number of attempts.

#### Scenario: The writer that loses a conflict sees the winner's state

- **WHEN** two processes each run a read-and-write through the runner that replaces the same record,
  and both reach their commit together
- **THEN** both succeed, one of them on its second attempt, and that attempt reads the rows the other
  committed

#### Scenario: A failure that is not a conflict is not retried

- **WHEN** the caller's work raises an error
- **THEN** the transaction is rolled back, the work ran once, and the error reaches the caller
  unchanged

#### Scenario: Exhausted attempts fail loudly

- **WHEN** every commit the runner attempts is refused for a conflict
- **THEN** it fails naming the number of attempts, and the dataset holds no row of the work

### Requirement: Named partitions are replaced whole

Replacing partitions SHALL make the rows whose partition column holds one of the named values
exactly the given rows, and leave every other row as it was. It MUST refuse, before writing
anything, given rows whose partition value is not among the named values. Two transactions that
replace partitions of one dataset at once MUST NOT both commit.

#### Scenario: A replaced day holds only the new rows

- **WHEN** a day that holds rows is replaced with new rows inside a transaction
- **THEN** that day holds exactly the new rows, and every other day is unchanged

#### Scenario: Overlapping replacements do not both commit

- **WHEN** two transactions each replace a partition of the same dataset, also one that holds no row
  yet, and both reach their commit together
- **THEN** one commit succeeds and the other is refused for a conflict

#### Scenario: A row outside the named partitions is refused

- **WHEN** the given rows include a day that was not named
- **THEN** the call fails naming the partition column, and the dataset is unchanged

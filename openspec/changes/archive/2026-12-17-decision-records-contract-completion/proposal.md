# Proposal: Complete the Decision Records to the beta.16 Index and Restoration Form

## Why

ETHOS 0.2.0-beta.16's documentation contract (`docs-registry.md`, "Decision records") fixes the
form of the decision index and brings back every record that left the accepted branch before that
form. The index `docs/decisions/README.md` is still in its older form: it states rules of its own,
labels its table "Number | Record", and keeps a second table for the earlier ADR and DEC series.
The 13 ADR and DEC records that the old lines still describe as withdrawn were removed with
`6726a0f6a` and are absent from the directory: nine carry a DR number in the old index, and four
(DEC-002, DEC-005, DEC-006 and DEC-007) had no DR number. The owner answered 「按合约补全」 to
complete both.

## What Changes

- Restore the 13 removed records as superseded DR files under `docs/decisions/`: DR-0019, DR-0038,
  DR-0039, DR-0042, DR-0043, DR-0045, DR-0046, DR-0047 and DR-0048 under the numbers the old index
  recorded, and DR-0055, DR-0056, DR-0057 and DR-0058 for DEC-002, DEC-005, DEC-006 and DEC-007
  from the highest number in the directory plus one. Each comes back as it last was at
  `6726a0f6a^`, with the contract front matter (`current_owner`, `superseded_by`, `formerly` and
  `restored_from`), the title `# DR-NNNN: Title`, the banner under the title and under each `##`
  heading, and its old sections; the old status and date bullets come out and relative links are
  repaired for the new directory.
- The successors gain the reverse `supersedes` relation: DR-0018 names DR-0019; DR-0049 names the
  eight records it replaced; and the restored DR-0043, DR-0045 and DR-0046 name DR-0055, DR-0056,
  DR-0057 and DR-0058.
- `docs/decisions/README.md` is rewritten to the index form: the same front matter, a `Purpose:`
  sentence, a `See also:` pointer to the documentation contract, one table of three columns
  (record, status, date) with a row for each number 1 to 58, and the contract's legend line. The
  rule paragraphs and the `Earlier series` table leave.

Out of scope: the ruling and the old sections of the restored records, and the appendix pages
already under `docs/decisions/`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The Change brings the records and their index to the documentation contract's form; no
requirement changes.

## Impact

- `docs/decisions/`.

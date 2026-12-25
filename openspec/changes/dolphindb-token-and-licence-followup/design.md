# Design: DolphinDB Access Token on 3.00.6.4 and the Licence Limits

## Context

DR-0076 measured short-lived credentials, audit and multi-engine writes on DolphinDB 3.00.6
(build 2026.07.07) and a DuckLake Postgres catalog. Its 3.00.6 build lacked
`createAccessToken`, documented as first released in 3.00.6.3. On 2026-12-26 the owner asked
which items remained unproved and to verify them, and how the commercial and community
editions differ. `proposal.md` states why the record changes; DR-0077 records the results.

The token probe ran against `dolphindb/dolphindb:v3.00.6.4` (3.00.6.4, build 2026.10.20,
x86_64 image run on the arm64 host under emulation) in Docker on loopback with dolphindb
3.0.6.4 on Python 3.9.6. The licence readings came from `license()` on that container and on
the 3.00.6 (build 2026.07.07) container of DR-0076, and from the official product page at
dolphindb.cn/product read on 2026-12-26. The script and raw results are in
`build/evidence/dolphindb-o3-gates/`: `probe_ddb_token.py` and `probe_ddb_token_results.json`.

## Goals / Non-Goals

**Goals.** Verify whether a newer 3.00.6 build provides short-lived access tokens and their
scope; state the community, community Pro and enterprise limits from the vendor's own page
and from `license()`.

**Non-Goals.** HA stream write rate (needs an enterprise trial licence); paid-licence billing
(vendor quote); a DolphinDB server on a second host; a physical or wide-area second host.

## Measured results

| Check                                                  | Result                                                                                                                     |
| ------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------- |
| createAccessToken on v3.00.6.4 with a 10-second expiry | tokenId and token returned                                                                                                 |
| listAccessTokens                                       | tokenId, userId, createTime, expireTime, description, status valid                                                         |
| authenticateByTicket with the token                    | login as u_tok; reads the one granted table, 2 rows                                                                        |
| revokeAccessToken then authenticate                    | refused: The access token has been revoked.                                                                                |
| 4-second token after 7 seconds                         | refused: The access token has expired.                                                                                     |
| token arguments                                        | userId, expire, description only; no table argument                                                                        |
| license() on the free licence                          | authorization free, maxNodes 3, maxCoresPerNode 2, maxMemoryPerNode 8, expiration 2042-01-01, modules 0, moduleNames empty |

The official product page lists: community edition free with a permanent licence, one
controller plus two compute or data nodes, 2 cores and 8 GB per node, single or multi-machine,
free plugins, community support; community Pro is an annual subscription with 16 GB per node and
single-machine only; enterprise adds HA clusters, custom CPU and memory, unlimited plugins,
5 by 8 support, emergency response, custom development and training. The owner said commercial
licensing is annual and priced by node or by vCPU; no price is recorded. The `license` function
page names authorization values trial, test and commercial, lists the commercial modules, and
states that the community edition returns `moduleNames` empty.

## Decisions

- **The access token exists on 3.00.6.4 and stays user-scoped.** DR-0076's statement holds for
  the 2026.07.07 build; the newer build adds a persistent, revocable, optionally expiring
  token that still carries the user's grant set.
- **The community licence blocks the HA stream write rate measurement.** Three nodes in total
  cannot hold a controller and a three-data-node Raft group; an enterprise trial licence is
  required.
- **DR-0076 stays accepted in part.** DR-0077 is added to `updated_by` and its passage carries
  the "(Added to by DR-0077.)" mark.

## Risks / Trade-offs

- The v3.00.6.4 image is x86_64 and ran under emulation on the arm64 host; only the token
  behaviour was measured there.
- The edition comparison is the vendor's published page, not a contract; prices and terms can
  change.
- The token probe used one user, one table and short expiries.

## Open questions

Still unmeasured: HA stream write rate; paid-licence billing; a DolphinDB server on a second
host; a physical or wide-area second host.

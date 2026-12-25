---
subject: di-effect:decision:dolphindb-token-and-licence-followup
role: decision
state: canonical
decision_id: DR-0077
decision_status: accepted
date: 2026-12-26
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0076
---

# DR-0077: DolphinDB Access Tokens on 3.00.6.4 and the Community and Enterprise Licence Limits

## Context

DR-0076 recorded the O3 capability probe on DolphinDB 3.00.6 (build 2026.07.07), where
`createAccessToken` was not recognised; its documentation says the function was first released
in 3.00.6.3. It also left unmeasured HA stream write rate, paid-licence billing, a DolphinDB
server on a second host and a physical or wide-area second host. On 2026-12-26 the owner asked
which items remained unproved and to verify them, and asked how DolphinDB's commercial edition
differs from the community edition. This record adds the measurements made in answer.

## Decision

**On DolphinDB v3.00.6.4 `createAccessToken` works: it issues a persistent, revocable access
token with an optional expiry, still scoped to a user and not to a table. The free community
licence caps a deployment at three nodes, two cores and 8 GB per node and exposes no commercial
modules; an HA stream table needs three data nodes plus a controller, so the HA stream write
rate stays unmeasured on this licence.**

- **Access token on v3.00.6.4.** The image `dolphindb/dolphindb:v3.00.6.4` (version 3.00.6.4,
  build 2026.10.20, x86_64, run on the arm64 host under emulation) accepted
  `createAccessToken` with the user `u_tok`, an expiry 10 seconds ahead and a description,
  returning a tokenId and a token. `listAccessTokens` listed the tokenId, userId, createTime,
  expireTime, description and status valid. A guest session logging in with
  `authenticateByTicket` on the token became `u_tok` and read the one table it was granted
  (2 rows). After `revokeAccessToken` the same token was refused with "The access token has
  been revoked."; a second token with a 4-second life was refused after 7 seconds with "The
  access token has expired.". The function takes only a user, an expiry and a description:
  the token carries the user's grant set, so it is not a per-table credential.
- **Community licence limits.** `license()` on the running 3.00.6 container returned
  authorization free, maxNodes 3, maxCoresPerNode 2, maxMemoryPerNode 8 (GB), expiration
  2042-01-01, modules 0, moduleNames empty, productKey DOLPHIN and clientName Trial Users. The
  official product page (read 2026-12-26) states the community edition is free with a
  permanent licence, one controller plus two compute or data nodes, 2 cores and 8 GB per node,
  single-machine or multi-machine deployment, free plugins only and community support; the
  community Pro edition is an annual subscription that raises memory to 16 GB per node and is
  single-machine only; the enterprise edition adds HA clusters, custom CPU and memory,
  unlimited plugins, 5 by 8 support, emergency response, custom development and training.
  The owner said on 2026-12-26 that commercial licensing is annual and is priced either by
  node or by vCPU, and asked that the prices not be recorded here; no price is recorded. The
  `license` function documentation names the authorization values trial,
  test and commercial and lists the commercial modules (orderbook, internalFunction, cep,
  gpu, starfish, PowerTrading, Beluga, Backtest, MatchingEngineSimulator, starfishAI), which
  the community edition returns empty; modules 13 means all and `-1` none.

**What follows for the accepted direction.** DR-0076's finding stands for the build it
measured, and is narrowed: a DolphinDB 3.00.6.4 server offers a short-lived persistent token as
well as the session ticket, and both are user-scoped. The three-node community ceiling is why
HA stream write rate cannot be measured with the free licence; it needs an enterprise trial
licence. Paid-licence billing, a second-host DolphinDB and a wide-area second host stay
unmeasured for lack of a vendor quote and of a second host.

## Alternatives Rejected

- **Reading `createAccessToken` as absent from DolphinDB 3.00.6.** The 2026.07.07 build lacks
  it; the 3.00.6.4 build (2026.10.20) provides it.
- **Reading the access token as a per-table credential.** It takes a user, an expiry and a
  description only and carries the user's grants.
- **Measuring HA stream write rate on the community licence.** The licence allows three nodes
  in total; an HA stream table needs a three-data-node Raft group beside the controller.
- **Treating the community edition as feature-limited only by resources.** Commercial modules
  are unavailable and plugins are limited to free plugins.

## Consequences and Boundary

DR-0076 is updated in part: `relations.updated_by` lists DR-0077, and the passage DR-0077 adds
under Evidence and Revisit carries "(Added to by DR-0077.)" with its link; the rest of DR-0076
and DR-0060 stay in force. No requirement, package or behaviour changes.

Still unmeasured: HA stream write rate (needs an enterprise trial licence); paid-licence
billing (vendor quote); a DolphinDB server on a second host; a physical second host or
wide-area network.

## Evidence and Revisit

The owner asked on 2026-12-26 which items remained unproved, to verify them, and how the
commercial and community editions differ; the owner also said that commercial licensing is
annual and priced either by node or by vCPU, and that the prices are not to be written. The
Change `dolphindb-token-and-licence-followup` records the answer. Measured on 2026-12-26 on one host against `dolphindb/dolphindb:v3.00.6.4`
(3.00.6.4, build 2026.10.20, x86_64 under emulation) with dolphindb 3.0.6.4 on Python 3.9.6,
and `license()` read from the 3.00.6 (build 2026.07.07) container of DR-0076. The script and
raw results are in the ignored local evidence directory `build/evidence/dolphindb-o3-gates/`:
`probe_ddb_token.py` and `probe_ddb_token_results.json`. Documentation read: the DolphinDB
`license` function page, the 3.00.6 usage limits page, and the official product page at
dolphindb.cn/product.

Revisit when a DolphinDB 3.x release changes access tokens or the licence terms; when an
enterprise trial licence is available for the HA stream write rate; or when another DR-0060
gate reports.

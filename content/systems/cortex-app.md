---
title: "Cortex (MOCA)"
eyebrow: "A signed evidence-and-belief graph in one SQLite file, with value-keyed tombstones and a standing ladder"
description: "A self-hosted TypeScript memory engine that stores signed evidence and quote-cited beliefs in one SQLite file, with standing, value-keyed tombstones and a hash-chained audit."
root: ../..
page_kind: system
source_name: "mocaOS/cortex-app"
source_url: https://github.com/mocaOS/cortex-app
archive_name: "mocaOS--cortex-app"
revision: 991c29996316bd6c5bc6357205ffbf31b369c5d3
revision_url: https://github.com/mocaOS/cortex-app/commit/991c29996316bd6c5bc6357205ffbf31b369c5d3
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE, byte-identical in native/cortexd/LICENSE and agreeing with every package.json; no rider"
size: "241,465 lines of non-test TypeScript, 25,787 of Python and 17,746 of Rust; the memory core is packages/core/src (77,469 lines), of which engine.ts is 23,881 and gateway.ts 1,792"
activity: "932 commits from 13 January to 14 December 2026 by two authors; v1 frozen at ced8620 on 26 October 2026, and v2.0.0 written in 386 commits by one author from 8 to 14 December 2026"
tests: "253 test files and 189,495 lines of TypeScript tests, about 4,600 test( and it( calls by a grep; a 41-check conformance suite in evals/conformance where every negative case carries a positive control"
capabilities: "tombstone, trust_state, bitemporal, scope_enforced, audit_log, negative_eval"
capability_evidence:
  tombstone: "value-keyed refusal on every writer of evidence and beliefs | packages/core/src/gateway.ts:414-425, :1031-1092, :1120-1122, packages/core/src/engine.ts:4905-4912, :6026-6036, :7144-7178, :7727, :7773-7779, :23618-23640 | forget writes a signed row keyed on sha256 of the NFKC, case, accent, homoglyph and punctuation folded value, UNIQUE per scope; recordEvidence, the shared belief preparation used by assertBelief and the LLM enricher's assertBeliefBatch, rebuildFromEvidence and sync import each consult it and refuse or retract. Limits: the key is the whole normalised text, so a paraphrase walks past; TTL expiry of a belief also tombstones its value | evals/conformance/src/deletion-13.ts:173-207, evals/conformance/src/acceptance-20.ts:691-729"
  trust_state: "the belief standing column, on the live recall path | packages/core/src/gateway.ts:258, packages/core/src/engine.ts:3840-3855, :13171-13205, :8057-8068, :5818-5834 | standing is proposed, corroborated, accepted, contested, superseded or retracted, stored and moved by the gateway, approveBelief, supersede and forget. Retracted and superseded rows are excluded from every live recall and a caller's minStanding excludes rows below a rank. Limits: no default read excludes proposed or contested (adapters default minStanding to proposed and the context labels the standing), and a private scope makes every uncontested belief accepted at write | evals/conformance/src/deletion-13.ts:159-171"
  bitemporal: "beliefs and evidence | packages/core/src/gateway.ts:263-266, packages/core/src/engine.ts:3123-3144, :6331-6337 | valid_at and invalid_at are world time from the caller, recorded_at and expired_at are system time; recall takes asOfValid and asOfRecorded separately, and supersede closes invalid_at at the successor's valid_at while stamping expired_at with the clock. An undated belief keeps valid_at null rather than defaulting to now | packages/core/test/core.test.ts:371-395"
  scope_enforced: "recall and every scoped route | packages/core/src/engine.ts:3738-3752, :3773-3786, :11588-11590, packages/cli/src/auth.ts:616-641, :335-346 | every recall leg intersects its candidates with visibility maps built from WHERE scope_id = ?, and a scoped API key's allowlist is checked per MCP call and per route. Limits: a daemon with no keys configured runs in open mode and any caller may name any scope | evals/conformance/src/acceptance-20.ts:79-110"
  audit_log: "the gateway's hash-chained audit_log | packages/core/src/gateway.ts:428-440, :934-985, packages/core/src/types.ts:367-387 | every evidence record, belief assertion, approval, retraction, forget, archive, supersede, rebuild and sync import appends a row whose entry_hash covers the previous hash and is signed; no UPDATE or DELETE of audit_log exists outside tests. Limits: signing keys live in the same database | packages/core/test/core.test.ts:1004-1015"
  negative_eval: "deletion and scope, on the read path | evals/conformance/src/deletion-13.ts:159-171, :208-219, evals/conformance/src/acceptance-20.ts:79-110, evals/conformance/test/conformance.test.ts:21-30 | after forget, recall must not return the target token while a never-deleted twin in the same scope must still be returned; a second tenant's recall must not return the first tenant's record while the first still resolves it; the runner fails unless every positive control passes | evals/conformance/test/conformance.test.ts"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "Two record types. Evidence: an immutable, signed, content-addressed chunk with source URI, source class, recorder and asserter, payload AES-GCM encrypted by default. Belief: a fact, entity, relation, procedure, summary or community that cites evidence or beliefs with verbatim quotes, grouped by claim_key and carrying a standing"
  storage: "One SQLite file in WAL mode: evidence, beliefs, derivations, tombstones, audit_log, principals and encryption_keys, plus FTS5 tables, quantised vectors and a derived graph of entities, relations, communities and claim facets. A Postgres adapter package ships and is imported by nothing else in the tree"
  retrieval: "FTS5 BM25 over evidence and beliefs, dense vectors from a deterministic embedder or a configured endpoint, personalised PageRank over the entity graph, optional reranker and query decomposition, filtered by scope, live standing, minStanding and the two as-of clocks, with nothing_known abstention"
  write: "Agents call cortex_record and cortex_assert over MCP, HTTP, CLI or SDK; quotes must be byte-for-byte substrings of cited evidence; the gateway derives standing from scope policy and distinct supporting owners and evidence roots. A background enricher runs LLM extraction into beliefs through the same assertion path"
  update_delete: "Supersede requires a later valid_at and closes the old belief; contest marks a claim group; forget retracts by evidence, belief or value, cascades to beliefs left without live support, writes value-keyed tombstones and crypto-shreds the evidence payload; retracted belief text stays in its row"
  scoping: "A scope id on every record, private, team or org, each with a signed policy of distinct-principal and distinct-root thresholds; reads filter by scope, scoped API keys carry an allowlist, and writes take exactly one scope"
  integration: "A local daemon, cortex serve, with REST, a 23-tool MCP endpoint and a curator UI; a stdio MCP server, cortex-mcp, with eight tools; TypeScript and Python SDKs; adapters for Pi, OpenCode, Claude Code, Hermes and OpenClaw; importers for Mem0, Letta, OpenClaw and others"
  background: "Connector and git sync every minute, Tier D LLM enrichment of changed sources, community summary compilation, rebuild work orders after a cascade, and a TTL and pin prune"
  trust: "A six-value standing on beliefs, a four-level integrity on evidence and beliefs, signed records and an Ed25519-signed hash chain. The daemon and stdio MCP sign agent calls as a human principal by default, evidence integrity is a caller argument, and conflict resolution sits on the agent's MCP surface"
  strengths: "One write door that checks quotes, tombstones and scope before any row lands; value-keyed tombstones consulted by every writer including rebuild and sync; a deletion cascade that withdraws only beliefs left with no independent support; a conformance suite in which every negative case is paired with a control"
  risks: "An approval verb the agent holds: cortex_conflicts resolve promotes the winner to accepted with the curator key; the default signer kind is human, so the model-authority check is not reached; caller-chosen integrity skips write screening; forget leaves retracted belief text and quotes in plaintext"
---

## 1. Executive Summary

Cortex is a self-hosted memory engine for agent fleets, written in
TypeScript on Bun or Node with one SQLite file as the store. It keeps
immutable, signed **evidence** and **beliefs** that must quote that
evidence byte for byte. A gateway gives each belief a standing from the
scope's policy. `forget` cascades through derivations and leaves a
value-keyed tombstone that every writer consults. The weakness is
authority. The agent-facing servers sign as a human principal by default,
and the daemon's MCP surface carries a conflict-resolution verb that
promotes a belief to `accepted` under the curator key.

The design is specified in documents `00` to `21` under `docs/v2/`, and
the identifiers they name grep to implementations. Their test plan refers to
this atlas's findings and stages (`docs/v2/08-ROADMAP-AND-BENCHMARKS.md:97`,
`:104`, `:110`), and its thirteen-step deletion test follows the sequence on
the [benchmarks page](../../benchmarks/). The v1 system, a five-container Neo4j
stack per the README, is frozen at `ced8620`. This report reads v2.

## 2. Mental Model

**Evidence is what something said; a belief is what the scope holds.**
Evidence is never edited. Correcting it means recording new evidence and
retracting the old (`docs/v2/02-RECORD-AND-DERIVATION-MODEL.md`, invariant
E7). A belief cites one to 64 parents through `derived_from`, and each quote
it carries must be an exact substring of the cited evidence
(`packages/core/src/engine.ts:6021-6022`, `verifyQuotes`).

**Standing is computed, then moved by named acts.** On write the gateway
counts distinct owners and distinct evidence roots across the claim group.
A private scope accepts at once. A team scope accepts when either threshold
is met. An org scope never goes past `corroborated` on its own
(`packages/core/src/engine.ts:5818-5834`). A different live value under the
same `claim_key` makes the group `contested`. From there:

- `approveBelief` moves a belief to `accepted`, signed by a `human` or
  `curator` principal that is not the author and bound to the payload hash
  (`packages/core/src/engine.ts:6740-6775`).
- `supersede` needs a later `valid_at`, marks the old row `superseded`, and
  closes its `invalid_at` and `expired_at` (`:6331-6337`).
- `forget` marks the target `retracted`, retracts every descendant left with
  no live parent, withdraws any summary or community with one invalid parent,
  and tombstones the value (`:7096-7300`).

Retracted and superseded beliefs leave live recall. Proposed, corroborated
and contested beliefs stay in it, labelled with their standing, unless the
caller sets `minStanding` (`:3840-3855`, `:13203`, `:12517`).

**A tombstone is a ban on a value, not on a row.** It is keyed on the
SHA-256 of the folded text, so the same words cannot return through a new
upload, a re-extraction, a rebuild or a sync bundle. The TTL prune uses
`forget` for expired beliefs, so an expired belief's value is banned too
(`packages/core/src/ttl-prune.ts:18-24`).

```mermaid
%% caption: A belief's standing is derived at write and moved by named acts; forget bans the value for every writer, and the conflict verb on the agent's MCP surface reaches accepted with the curator key
flowchart TD
  agent["Agent over MCP<br/>daemon signer:<br/>kind human by default"]
  agent --> rec["cortex_record<br/>caller may set<br/>integrity, assertedBy"]
  rec --> ts1{"Value tombstoned<br/>in this scope?"}
  ts1 -->|yes| refuse["tombstone_blocked"]
  ts1 -->|no| ev["Evidence row<br/>signed, encrypted"]
  ev --> asrt["cortex_assert<br/>quotes checked<br/>byte for byte"]
  asrt --> ts2{"Content or<br/>claim+value<br/>tombstoned?"}
  ts2 -->|yes| refuse
  ts2 -->|no| st{"Scope kind<br/>and support"}
  st -->|"private, or team<br/>threshold met"| acc["accepted"]
  st -->|"org, or below<br/>threshold"| prop["proposed /<br/>corroborated"]
  st -->|"another live value<br/>same claim_key"| cont["contested"]
  prop -->|"POST /v1/approve<br/>curator token"| acc
  cont -->|"cortex_conflicts resolve<br/>write role, curator key"| acc
  acc --> live["Live recall<br/>standing shown,<br/>minStanding optional"]
  prop --> live
  cont --> live
  acc -->|"cortex_forget"| ret["retracted<br/>cascade, tombstone"]
  acc -->|"supersede,<br/>later valid_at"| sup["superseded<br/>invalid_at closed"]
  ret --> hist["Out of live recall;<br/>text kept in row"]
  sup --> hist
```

## 3. Architecture

A Bun workspace of twelve packages under `packages/`, five harness
adapters, three apps and five demos. The memory is `packages/core`: `CortexEngine`
(`engine.ts`), the `WriteGateway` that owns the schema and every mutation
(`gateway.ts:1-5`), the enrichment store and the retrieval modules. The
SQLite wrapper loads `bun:sqlite` or `node:sqlite` and opens WAL with a
five-second busy timeout (`packages/core/src/sqlite.ts:156-183`, `:245-260`).

Around it: `packages/cli` is the `cortex` command and the daemon
(`server.ts`, 12,657 lines) with REST, an MCP endpoint and a curator UI.
`packages/mcp` is a separate stdio and HTTP MCP server. `packages/worker`
runs LLM enrichment and work orders. `packages/sync` and `packages/hub`
exchange signed bundles between replicas. `native/cortexd` is a Rust engine
with its own gateway, and `packages/storage-postgres` a Postgres adapter
that no other package imports. Neither was read beyond a grep.

### Deployment and ergonomics

`cortex init` writes an Ed25519 identity and `~/.cortex/cortex.db`, and
`cortex serve` binds `127.0.0.1:8787`, refusing a LAN address unless auth is
enforced or `--insecure-bind` is given (`packages/cli/src/commands.ts:3544-3560`).
Tier A needs no key and no network: a deterministic embedder and a CPU
reranker. Tiers B to D add a reranker endpoint, neural embeddings, and an
LLM for extraction. The store is SQLite. Evidence payloads are ciphertext
by default, so it is not repairable by hand without the engine.

## 4. Essential Implementation Paths

**Capture.** `recordFromPayload` (`packages/cli/src/server.ts:937-1024`)
builds an `EvidenceInput` and calls `engine.recordEvidence`
(`packages/core/src/engine.ts:4893`). That checks the tombstone
(`:4905-4912`), sets integrity from the caller's argument or the signer's
kind (`:4931-4932`), optionally screens for injection, encrypts, embeds, and
inside one transaction inserts the row, auto entity links, the key row and
an `evidence.record` audit entry (`:5012-5040`).

**Assertion.** `assertBelief` (`:5964-5973`) calls
`prepareBeliefAssertion` (`:5983-6230`): the model-authority guard, scope
model and endpoint allowlists, parent resolution, quote verification,
both tombstone checks, the claim group, supersede or contest targets,
optional implicit-conflict detection by a decision model, then standing.
`commitValidatedBelief` writes the row, derivations, FTS, vector, entity
links and audit, and marks superseded or contested siblings (`:6331-6352`).

**Retrieval.** `recall` (`:11672-11695`) resolves the scope list and calls
`recallSingleScope` or `recallAcrossScopes`. Visibility maps are built from
`WHERE scope_id = ?` (`:3738-3752`, `:3773-3786`) and filtered by status,
standing, `minStanding` and the as-of clocks (`:13160-13205`).

**Correction.** `forget` (`:7096-7300`), `supersedeEvidence` (`:7531`),
`approveBelief` (`:6740`), `resolveScopeConflict`
(`packages/core/src/conflicts-timeline.ts:476-571`), and `pruneExpiredRecords`
in `ttl-prune.ts`, which mutates only through `forget` and
`supersedeEvidence`.

**Background.** The daemon ticks connector and git sync every minute and
enriches changed sources (`packages/cli/src/server.ts:12551-12620`). The
enricher writes beliefs through `engine.assertBeliefBatch`
(`packages/worker/src/enricher.ts:4594`), which runs the same preparation
per item (`packages/core/src/engine.ts:6612`).

**Agent surfaces.** The daemon's MCP tool list (`packages/cli/src/server.ts:6732`)
and dispatcher (`:7261`), with roles in `packages/cli/src/auth.ts:214-242`.
The stdio server's eight tools are in `packages/mcp/src/tools.ts:604-1720`.

## 5. Memory Data Model

The schema is one DDL string in `packages/core/src/gateway.ts:166-621`.

- **`evidence`** (`:187-211`): `content_hash`, `content` (null when
  encrypted), `source_uri`, `source_class`, `recorded_by`, `asserted_by`,
  `retrieved_at`, `valid_at`, `recorded_at`, `expired_at`, `status`,
  `integrity`, `crypto_shred`, `key_id`, `signature`, `seq`, unique per scope
  and seq.
- **`beliefs`** (`:248-278`): `claim_key`, `content`, `normalized_claim`,
  `integrity`, `standing`, author and owner principal, builder model and
  endpoint, the four time columns (`:263-266`), `superseded_by`,
  `payload_hash`, `signature`, and `signed_invalid_at` so a supersede does
  not break the signature check.
- **`derivations`**: child, parent, `edge_strength` strict or weak, and
  `attached_after_sign` for support added after signing.
- **`tombstones`** (`:414-425`): `value_hash`, `target_id`, `reason`,
  `signed_by`, `signature`, `UNIQUE(scope_id, value_hash)`.
- **`audit_log`** (`:428-440`): `prev_hash`, `entry_hash UNIQUE`,
  `signature`, `signed_by`, twenty entry types (`packages/core/src/types.ts:367-387`).
- **`principals`** (`:176-185`) holds `private_key_pem` beside the public
  key, and **`encryption_keys`** holds each evidence row's AES key.

Scopes are `private`, `team` or `org`, each with a policy of
`minDistinctPrincipals`, `minDistinctEvidenceRoots`, `requireHumanApproval`
and `autoAcceptCorroborated`. A principal is `human`, `agent`, `curator` or
`service`, with an optional owner so five agents under one person count once.

## 6. Retrieval Mechanics

Recall fuses FTS5 BM25 over `evidence_fts` and `belief_fts`, binary and int8
vector search over the `vectors` table through an in-memory index, and
personalised PageRank over the entity graph, then optionally reranks. The
recall path in `engine.ts` runs from about line 11,600 to 21,600 and was read
for visibility, standing and scope only. Untrusted evidence is excluded from
graph bridging and claim verification (`:9354`, `:12433`) and down-weighted
elsewhere. Contested beliefs lose 0.05 in one scoring branch (`:16892`) and
their opposing siblings are pulled into the result set together
(`:18771-18820`).

The response is `ok` or `nothing_known` with a machine-readable abstention
reason (`packages/core/src/types.ts:799-811`). The stdio server fences recall
as data in a `cortex_data_only` tag (`packages/mcp/src/wire.ts:31-34`), with
`k` 10 and `max_tokens` 4,000 by default (`packages/mcp/src/handlers.ts:684-685`).
Multi-scope recall clips an omitted or `*` scope to the caller's allowlist.

## 7. Write Mechanics

Writes are synchronous on the caller's request. Evidence is embedded before
the transaction (`packages/core/src/engine.ts:5009`), so at Tier A a write
costs a local hash embedding and one SQLite transaction, and is retrievable
on commit. Tier D enrichment runs after the write in the background, so
LLM-extracted beliefs lag their evidence by one enrichment pass.

Deduplication is by identity. An `add` by the same author with the same
normalised value, or a near-duplicate paraphrase by a zero-LLM test, joins
the existing row instead of minting a second (`:6043-6076`). A different
author mints its own row, because support counts owners.

The daemon's one timer drives sync and enrichment of changed sources
(`packages/cli/src/server.ts:12618`); no pass rewrites the whole store on a
schedule. `rebuildFromEvidence` re-derives FTS, vectors and the auto-graph
for a scope and retracts anything a tombstone now covers (`:7689`, `:7727`,
`:7773-7779`). Its one caller outside tests is the embedded SDK
(`packages/sdk/src/local.ts:712`); no CLI command or daemon route reaches it.

### Operational cost

Tier A writes block on no model. Tier D extraction is LLM-priced per changed
chunk. Per-turn injection is bounded by `k` and `max_tokens`. The committed
tier results, `evals/tier-ladder/results/tier-comparison.md`, report Tier A
query p50 at 42.9 ms and Tier D at 1,231.7 ms; I did not re-run them.

## 8. Agent Integration

The daemon's MCP endpoint lists 23 tools (`packages/cli/src/server.ts:6732-7258`).
It includes `cortex_record`, `cortex_assert`, `cortex_forget`, `cortex_archive`,
`cortex_prune` and `cortex_conflicts`, whose `resolve` action needs the same
`write` role as `cortex_assert` (`packages/cli/src/auth.ts:224`, `:237`).
The stdio server `cortex-mcp`, which `cortex install` wires as the local
fallback (`packages/cli/src/installer.ts:48`), carries eight. The Pi and
OpenCode adapters embed the engine, sign as an `agent` principal
(`packages/adapters/pi/src/extension.ts:1250`), and hook session start,
turn end and compaction (`:334-350`). The shipped skill documents
`cortex_conflicts resolve` for the agent (`apps/skills-portal/public/cortex/SKILL.md:611`).

## 9. Reliability, Safety, and Trust

**The approval the agent can reach.** `cortex_conflicts` with
`action: "resolve"` calls `resolveConflictFromPayload`, which signs with
the curator keypair the daemon always loads (`packages/cli/src/server.ts:10796`,
`packages/cli/src/commands.ts:3567-3577`). `accept_winner` retracts the
other sides and runs `approveBelief` on the winner with that key
(`packages/core/src/conflicts-timeline.ts:531-551`). A committed test
calls it over `/mcp` and asserts the winner's standing is `accepted`
(`evals/e2e/test/wave32-connectors-governance-e2e.test.ts:2929-2973`).
An agent that writes a second value under a claim key can promote it.

**`POST /v1/approve` without a token.** The route is dispatched before API
key authentication (`packages/cli/src/server.ts:11182-11193`). With
`CORTEX_CURATOR_TOKEN` set it compares a separate secret. Without it, it
accepts any request whose body names the curator id, `human:curator` by
default (`:5698-5719`, `packages/cli/src/commands.ts:3567`).

**The agent is a human by default.** `loadOrCreateIdentity` defaults
`kind` to `human` (`packages/cli/src/identity.ts:184`), the daemon signs
every MCP and REST call with that identity (`packages/cli/src/commands.ts:3574`),
and the stdio server signs with the first principal by id or a new
`human` one (`packages/mcp/src/cli.ts:95-107`). The check that refuses an
agent's claim of human authority keys on the signer's kind
(`packages/core/src/engine.ts:4246-4248`, `:5994-5999`), so it is not
reached on either server unless the operator sets `CORTEX_PRINCIPAL_KIND`.
Evidence then defaults to `verified_internal` rather than `agent_derived`
(`:4931-4932`).

**Integrity and asserter are arguments.** `recordFromPayload` passes a
caller's `integrity`, including `trusted_human`, and a caller's
`assertedBy` straight to the engine (`packages/cli/src/server.ts:970-979`,
`:993`). `trusted_human` skips the injection screen (`engine.ts:4935-4939`).
The source-class ceilings in `docs/v2/02-RECORD-AND-DERIVATION-MODEL.md`
§2.3 are not applied in `recordEvidence`.

**Keys beside the data.** Each principal's private key, the curator's
included once `cortex serve` registers it, is stored in `principals`
(`packages/core/src/gateway.ts:176-185`, `:845-861`). Signatures prove the
rows were not edited outside the engine. They do not prove which person
acted. Crypto-shred deletes the key row from the same file
(`:1262-1268`), and nothing in `packages/core/src` or `packages/cli/src`
sets `secure_delete` or runs `VACUUM`.

**A policy flag the ladder does not read.** `requireHumanApproval` is
stored per scope and forced true for `org` (`packages/core/src/engine.ts:4015-4016`),
and the pending-approval listings filter on it
(`packages/mcp/src/handlers.ts:2205`). `computeGroupStanding` branches on
`scope.kind` instead (`engine.ts:5825-5831`), so a `team` scope created
with the flag set still reaches `accepted` once a threshold is met. The
specification's `autoAcceptCorroborated` has no implementation.

**What forget leaves.** Forgetting evidence nulls its payload and key, but
a retracted belief keeps its `content` and its quotes in `metadata_json`
(`packages/core/src/engine.ts:7170-7187`). The deletion suite says so: step 9
counts *"retracted audit bodies retained for tombstone reconciliation"* in
sync bundles (`evals/conformance/src/deletion-13.ts:266-270`, `:286`).

## 10. Tests, Evals, and Benchmarks

The suite is large and specific. `evals/conformance` runs 13 deletion steps,
20 acceptance tests and 8 poisoning tests; each negative is paired with a
control, and the runner fails unless every control passes
(`evals/conformance/test/conformance.test.ts:9-19`). The deletion steps are
non-vacuous: step 4 requires the target absent and its twin present in the
same scope (`evals/conformance/src/deletion-13.ts:159-171`).

What the suite does not cover is the authority gap in section 9. The
poisoning case `poison.off_agent_approval_enforced` calls
`engine.approveBelief` with an agent keypair and expects refusal
(`evals/conformance/src/poisoning.ts:283-320`); it never goes through the
daemon, where the signer is human and conflict resolution holds the curator
key. The leak scan in the deletion suite reads live rows only, because
`listBeliefs` excludes retracted rows by default
(`evals/conformance/src/_harness.ts:257-268`). Step 9's control is an `or`
of recall and a Markdown export (`deletion-13.ts:287-288`).

The README's tier table and BEIR, LongMemEval and MuSiQue figures come from
committed runner output under `evals/tier-ladder/results/` and
`evals/benchmarks`. I read the README's claims and the result file's
existence, not the runs. `docs/v2/01-VISION-AND-COMPETITION.md:84-93` cites
arXiv papers as design inputs; no paper about Cortex itself is in the tree.

## 11. For Your Own Build

### Steal

- **Ban the value, not the row,** and check the ban in every writer:
  upload, assertion, LLM batch, rebuild and replica import. Fold case,
  accents, homoglyphs and punctuation before hashing.
- **Require quotes to be exact substrings of cited evidence** at the write
  door. It is cheap and it stops paraphrased provenance.
- **Withdraw a derived belief only when it loses its last live support,**
  and withdraw any summary with one invalid parent. Queue a rebuild instead
  of editing.
- **Count owners, not agents, and evidence roots, not chunks,** before
  raising standing.
- **Pair every absence test with a twin that must survive.**

### Avoid

- **An approval verb on the agent's tool surface under another name.**
  Conflict resolution that promotes the winner is an approval.
- **Deriving authority from the key the server holds.** If the agent's
  calls are signed by the server's identity, the server's kind is the
  agent's kind. Default it to `agent`, or bind kind to the credential.
- **Trust levels as request fields.** Compute integrity from the source and
  the recorder; accept only a request to lower it.
- **Private keys in the store they sign.** Then the signature records only
  that the engine wrote the row.

### Fit

This is a governed knowledge graph for a team or an institution that has an
operator able to run a daemon, mint scoped keys, set a curator token and
choose principal kinds. With that configuration done, the standing ladder,
tombstones and cascade are among the most complete in reach of one SQLite
file. With defaults, one developer gets a private scope where everything is
accepted at write and the governance machinery is idle. Anyone who needs the
human approval to bind an autonomous agent should remove `cortex_conflicts`
from the agent's surface before relying on it.

## 12. Open Questions

- Is `cortex_conflicts resolve` meant to be on the agent surface, or is it
  an operator tool that inherited the `write` rung?
- Should `cortex serve` refuse to start without `CORTEX_CURATOR_TOKEN` when
  any team or org scope requires human approval?
- Is the `human` default for the daemon identity deliberate for single-user
  installs, and would `agent` break the private-scope flow?
- Does `native/cortexd` carry the same authority rules, and is it on any
  shipped path?
- Will retracted belief bodies be redacted once a deletion certificate is
  issued, or are they needed for signature verification indefinitely?

## Appendix: File Index

- **Storage and schema:** `packages/core/src/gateway.ts`,
  `packages/core/src/sqlite.ts`, `packages/core/src/types.ts`,
  `packages/core/src/crypto.ts`.
- **Write path:** `packages/core/src/engine.ts` (`recordEvidence`,
  `assertBelief`, `prepareBeliefAssertion`, `computeGroupStanding`),
  `packages/cli/src/server.ts` (`recordFromPayload`, `assertFromPayload`).
- **Correction:** `engine.ts` (`forget`, `approveBelief`,
  `rebuildFromEvidence`), `packages/core/src/conflicts-timeline.ts`,
  `packages/core/src/ttl-prune.ts`.
- **Retrieval:** `engine.ts` (`recall`, visibility maps, `standingAllowed`,
  `temporalBeliefOk`), `packages/mcp/src/wire.ts`.
- **Authority:** `packages/cli/src/auth.ts`, `packages/cli/src/identity.ts`,
  `packages/cli/src/commands.ts` (`openCliContext`, serve, `commandApprove`),
  `packages/mcp/src/cli.ts`.
- **Agent surfaces:** `packages/mcp/src/tools.ts`, `packages/mcp/src/handlers.ts`,
  `packages/adapters/pi/src/extension.ts`, `apps/skills-portal/public/cortex/SKILL.md`.
- **Tests:** `evals/conformance/src/*`, `evals/conformance/test/conformance.test.ts`,
  `packages/core/test/core.test.ts`,
  `evals/e2e/test/wave32-connectors-governance-e2e.test.ts`.
- **Not read:** `native/cortexd`, `packages/hub`, `packages/sync`,
  `packages/storage-postgres`, connectors, feeders and parsers, the apps and
  demos, the Python SDK and Hermes adapter, and most of the recall pipeline
  in `engine.ts` beyond visibility, scope and standing.

### Recorded searches

Run at the tree root of the pinned checkout. Each pattern was first run
against a term it ought to match.

- `git grep -n -i -E '(UPDATE|DELETE FROM) +audit_log' -- .` — test files
  only, plus `native/cortexd/src/gateway.rs:2696` inside `mod tests`
  (opened at `:2553-2554`); control `git grep -n -i -E 'INTO +audit_log' -- .`
  matches `packages/core/src/gateway.ts:952`.
- `git grep -n -E 'standing === "(proposed|corroborated)"|standing = .(proposed|corroborated).' -- packages/core/src`
  — no match; control `git grep -c -E 'standing === "retracted"' -- packages/core/src/engine.ts` — 5.
- `git grep -n -E 'approveBelief\(' -- packages/mcp/src packages/cli/src/server.ts`
  — one hit, `server.ts:5754`, the `/v1/approve` handler; the conflict path
  reaches it through `conflicts-timeline.ts:549`.
- `git grep -n 'CORTEX_PRINCIPAL_KIND' -- .` — `commands.ts:495`, `:556`,
  two tests and `apps/docs/pages/reference/configuration.mdx:24`, which gives
  the default as `human`; no skill or installer sets it.
- `git grep -n -E 'autoAcceptCorroborated' -- . ':!*.md' ':!*.mdx'` — no
  match; control `git grep -c -E 'requireHumanApproval' -- packages/core/src/engine.ts`
  — 10.
- `git grep -n -i -E 'secure_delete|VACUUM' -- packages/core/src packages/cli/src`
  — only the write-keyword list in `packages/core/src/sqlite.ts:84`, `:106`.
- `git grep -n -E 'cortex-storage-postgres' -- . ':!packages/storage-postgres'`
  — documentation pages only, no `package.json` or import; control
  `git grep -l 'cortex-core' -- 'packages/*/package.json'` matches.
- `git grep -n -E 'rebuildFromEvidence' -- packages ':!*.test.ts' ':!*.md'` —
  the definition at `engine.ts:7689`, doc comments, and
  `packages/sdk/src/local.ts:712`; control
  `git grep -n -E 'forgetBySourcePrefix' -- packages/cli/src` matches.
- `git grep -n -E 'tombstoneForValue|findTombstone|tombstoneForTarget' -- packages ':!*.test.ts'`
  — 32 hits: the definitions in `gateway.ts`, consumers in `engine.ts`,
  `importers.ts`, `importers-ecosystem.ts`, `knowledge-pages.ts` and
  `skill-compiler.ts`, and a leak check in `storage-postgres/src/adapter.ts`.

## History

**2026-12-15** — [`991c29996316bd6c5bc6357205ffbf31b369c5d3`](https://github.com/mocaOS/cortex-app/commit/991c29996316bd6c5bc6357205ffbf31b369c5d3) — first report, at `991c299` (a README rewrite three days after the 2.0.0 release commit, dated 14 December 2026). Six marks; `human_review` withheld because `cortex_conflicts resolve` promotes a belief with the curator key from the agent's MCP surface ([section 9](#9-reliability-safety-and-trust)). Screened before reading from a blobless clone: no auto-run surface or build-time execution reported, and fourteen `package.json` files and `bun.lock` inside the cooldown. Read only; nothing installed, built or run.

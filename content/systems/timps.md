---
title: "TIMPS"
eyebrow: "A coding-agent MCP memory whose write guard refuses the correction it was meant to catch"
description: "A TypeScript MCP server and coding CLI that keep per-project facts in JSON files behind a hash-chained audit log and a lexical write guard."
root: ../..
page_kind: system
source_name: "Sandeeprdy1729/timps"
source_url: https://github.com/Sandeeprdy1729/timps
archive_name: "Sandeeprdy1729--timps"
revision: a97919511de0380ab73a71253ae35ec3520bb199
revision_url: https://github.com/Sandeeprdy1729/timps/commit/a97919511de0380ab73a71253ae35ec3520bb199
analyzed_at: 2026-12-15
licence: "MIT in LICENSE and in each published package, agreeing with every manifest; no rider. The root also commits a 16 MB arm64 executable, mcp-publisher, with no source or terms in the tree"
size: "About 237,000 lines of TypeScript and 14,600 of Rust in one monorepo; the memory read here is packages/memory-core (36,820 non-test lines in 139 files), timps-mcp/src (3,411), the memory paths of timps-code, and the Postgres retrieval and routes of packages/server"
activity: "435 commits from 16 February to 5 November 2026: 368 by Sandeeprdy1729, 28 by copilot-swe-agent[bot], 18 by Sandeep Thummala, 17 by sanjucoder-96, 3 by dependabot[bot] and 1 by Sanjay Utchula; timps-mcp 2.0.3, memory-core 1.0.3"
tests: "1,319 it/test cases in 79 committed test files, 733 of them in packages/memory-core; one committed eval result, one passing case in five"
capabilities: "scope_enforced, audit_log, negative_eval"
capability_evidence:
  scope_enforced: "server mode, packages/server's memories table | packages/server/memory/longTerm.ts:118-158, packages/server/core/agent.ts:150, packages/server/api/routes.ts:159-176 | LongTermMemoryStore.retrieveMemories applies user_id and project_id to the Qdrant filter and to both SQL fallbacks, and /api/chat takes userId from a verified HS256 token before building the Agent that calls it. Limits: nothing in the tree issues that token, and the MCP proxy, chat.html and the mobile app send none, so every in-tree client gets 401; project_id is the constant 'default' from /chat; the default local MCP mode is a physical partition, one directory per project hash, and carries no key | packages/server/test/auth.test.ts (rejects cross-user access on scoped endpoints)"
  audit_log: "EngramLog, the per-project HMAC-chained mutation record | packages/memory-core/src/EngramLog.ts:291-322, packages/memory-core/src/MemoryEngine.ts:885-893, :924-932, :1646-1665 | MemoryEngine.store appends op store before the semantic commit and op update with rejectedContent when the guard refuses, reached from timps_store_memory; runPruneSweep appends archive and delete with the policy. Limits: the REST and gRPC deletes, consolidate, runCompaction and timps-code's direct sweep write no entry, and the HMAC secret is stored in the same directory as the log | packages/memory-core/src/engram-rotation.test.ts"
  negative_eval: "scope boundary, local engine | packages/memory-core/src/memory-unified.test.ts:100-116 | two engines on one project path with userId user-a and user-b each store a secret, and each recall must return exactly one entry, its own; a broken partition fails it because the second store would be deduplicated onto the first. Limits: tenantIsolation.test.ts gives each engine its own InMemoryBackend, so its not.toContain cases cannot fail on scope, and the supersession case in Governed forgetting.test.ts asserts absence on a result it never shows is populated | none"
stack_storage: "files, postgres, qdrant"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A semantic entry: id, timestamp, type, content and tags in semantic.json, mirrored as a ChronosForge node with validity fields and into several derived forge stores; plus episodes, working state and an EngramLog line per mutation. Server mode stores rows in a Postgres memories table"
  storage: "Local default: JSON files under ~/.timps/memory/<sha256 of the real project path, 12 hex>, written whole through a WAL FileBackend; Postgres, SQLite, Redis and Qdrant backends are optional. packages/server keeps Postgres tables and optional Qdrant vectors"
  retrieval: "MiniSearch BM25 over the whole semantic file rebuilt per call, top 50, rescored by provenance, a confidence calibrator, false-memory risk and boosts, ChronosForge-superseded entries dropped unless includeSuperseded; Qdrant hybrid with RRF only when configured and the store holds 1,000 or more entries"
  write: "Synchronous, no model: a word-Jaccard dedup at 0.8, then a write guard that refuses content overlapping any existing general-domain Chronos node, then Chronos supersession at trigram 0.82, the engram line and a whole-file rewrite of semantic.json; timps-code also stores the first 300 characters of every long assistant reply"
  update_delete: "No MCP tool deletes or edits; supersession hides an older near-identical fact from recall; REST and gRPC delete filter semantic.json by id or substring and touch nothing else; the CLI's /forget clears working state only"
  scoping: "Local: one directory per canonical project path, plus a userId and teamId suffix when a scope is passed; no key on a record. Server mode: user_id from a verified token and project_id filtered on every memories read"
  integration: "timps-mcp, 69 MCP tools over stdio or loopback HTTP with an optional bearer token; the timps-code CLI injecting getContextString into its prompt; a memory-core REST and gRPC server; a Cloudflare Worker proxy; packages/server for server mode"
  background: "None scheduled in the local path; store enqueues forge recomputation fire-and-forget; pruning, consolidation and compaction run only when called"
  trust: "Provenance sourceKind, a calibrated confidence and a false-memory risk score rank results and are shown in the context line; a supersession status filters recall by default; nothing marks a fact as checked or doubted"
  strengths: "An append-only HMAC chain with a head anchor and segment rotation covering every store and every refusal; a validFrom guard against a backdated write superseding a current fact; a supersession filter on recall with an explicit opt-out; honest scope notes in its own tests"
  risks: "The write guard refuses any general-domain fact sharing a quarter of its words with a stored one, so corrections are dropped while the MCP tool replies Stored; no MCP delete, and the CLI forget clears working state only; deletes outside the MCP path skip the audit and leave the Chronos copy in the injected context"
---

## 1. Executive Summary

TIMPS is a TypeScript monorepo whose core is an MCP server, `timps-mcp`, and a
coding CLI, `timps-code`, both over one engine, `@timps-ai/memory-core`. Per
project, it keeps facts in a JSON file and appends every write to an
HMAC-chained log, `EngramLog`. The notable part is that log, and the
care around it: every store and every refused store is recorded with an actor
and a reason. The weakness is the write guard. It refuses any new fact whose
wording overlaps a stored fact in the default domain, so a correction is
dropped while the tool replies `Stored`.

Around that core sit some twenty further "forge" layers with lattice, sheaf
and reservoir vocabulary, a Postgres server (`packages/server`), a desktop
app, a mobile app, IDE extensions and a Rust workspace. The README says the
MCP server and CLI are the parts its author trusts and the rest is younger
(`README.md:31`). This report reads the MCP local path end to end, the
CLI's use of it, and the server's memory retrieval and route guards.

The engine has honest internals. Its own test says that the write-time gate
pre-empts the supersession it is trying to test, and turns it off to test it
(`packages/memory-core/src/Governed forgetting.test.ts:24-41`). No shipped
caller turns it off.

**Licence.** MIT, and the tree commits a binary the grant does not account
for: `mcp-publisher`, a 16,099,840-byte arm64 Mach-O executable at the root,
added in `fc02f37` (*"opensourcing the memory core"*, 28 August 2026), with
no source and no licence text beside it; `git grep -n -I mcp-publisher`
returns no text file that names it.
Second, thresholds in the engine are justified by data the tree does not
hold: `ConstitutionalGuard.ts:31-33` cites
`data/write-time-trust-gating-v2.json` and `ChronosForge.ts:111` cites
`eval/data/results-v2.json`, and neither file is committed.

## 2. Mental Model

A memory is a short string with a type and tags. Nothing extracts or
summarises it in the local path: the MCP tool stores the agent's text as
given, and `extractFacts` stores the first 300 characters of any assistant
reply longer than 50 (`packages/memory-core/src/MemoryEngine.ts:1589-1594`).
Every stored string is treated as true until something hides it.

A string becomes a memory only after two gates, both lexical:

- **Dedup.** If any stored fact has word Jaccard above 0.8, the write returns
  with nothing recorded (`MemoryEngine.ts:858-861`).
- **The guard.** `store()` asks `ChronosForge.checkConflict` about domain
  `'general'` at incoming reliability 0.7 (`MemoryEngine.ts:867`, `:874`).
  Every node `store()` weaves gets base importance 0.8
  (`ChronosForge.ts:292`), so every stored node counts as *more reliable*
  (`ChronosForge.ts:759`). A trigram overlap of 0.45 or a word Jaccard of 0.25
  with any of the 30 newest valid general-domain nodes is a conflict
  (`ChronosForge.ts:106-117`, `:762-769`), and `ConstitutionalGuard.evaluate`
  refuses it first (`ConstitutionalGuard.ts:72-80`).

The domain comes from keywords: content mentioning `bug`, `fix`, `code`,
`goal`, `decide` and a few others lands in another domain, and everything else
is `general` (`ChronosForge.ts:181-190`). By the dedup and guard formulas
(`storage.ts:206-215`, `ChronosForge.ts:123-138`),
*"The primary database is MySQL"* after *"The primary database is
PostgreSQL"* scores 0.6 on dedup and 0.5 on the guard's word Jaccard, so it
is refused. So is *"The project uses Tailwind"* after *"The project uses
TypeScript"*, which is not a correction at all.

A memory stops being served in one way on the MCP path. When a new write's
trigram overlap with a same-domain node reaches 0.82 and its `validFrom` is
not earlier, the old node gets `invalidAt` and a `supersedes` edge
(`ChronosForge.ts:311-325`). `recall` maps each entry to its newest Chronos
node and drops `'superseded'` unless `includeSuperseded` is set
(`MemoryEngine.ts:1131-1134`, `:1166-1168`). In the `general` domain this
cannot happen through `store()`, because the guard refuses at 0.45 before
weave runs at 0.82, which the project's own test comment states.

Nothing else retires a fact on the agent's side. There is no MCP delete. The
CLI's `/forget` clears working state and leaves facts, episodes, Chronos
nodes and the log in place (`timps-code/src/memory/memory.ts:342-345`,
`packages/memory-core/src/MemoryEngine.ts:828-831`).

```mermaid
%% caption: A fact reaches semantic.json only past a dedup and a lexical guard; a refusal is logged but the MCP tool still answers Stored, and supersession can only fire in domains the guard does not check
flowchart TD
  agent["timps_store_memory<br/>content, importance"]
  agent --> dedup{"Word Jaccard over 0.8<br/>with a stored fact?"}
  dedup -->|"yes"| gone["Returns early<br/>no record at all"]
  dedup -->|"no"| guard{"checkConflict, domain<br/>general only: trigram<br/>0.45 or words 0.25"}
  guard -->|"conflict"| rej["Engram op update<br/>rejectedContent<br/>fact not stored"]
  guard -->|"clear"| weave["Chronos weave:<br/>same-domain trigram<br/>0.82 supersedes"]
  weave --> commit["Engram op store,<br/>semantic.json<br/>rewritten whole"]
  gone ~~~ reply
  rej --> reply["Tool reply:<br/>Stored: content"]
  commit --> reply
  reply ~~~ recall
  recall["recall: BM25 top 50,<br/>rescored, superseded<br/>dropped by default"]
  recall --> ctx["getContextString:<br/>5 facts, 3 episodes,<br/>3 Chronos nodes"]
  ctx ~~~ forget
  forget["CLI /forget"] --> wk["clearWorking only;<br/>facts, Chronos,<br/>Engram stay"]
```

## 3. Architecture

`timps-mcp` decides its mode at start. With `TIMPS_URL` unset it builds a
`MemoryEngine` on the working directory and every tool runs locally
(`timps-mcp/src/index.ts:28`, `:71`). With it set, tools proxy to
`packages/server` over HTTP (`index.ts:33-42`). `timps-code` builds the same
engine in-process (`timps-code/src/memory/memory.ts:55-72`).

The local engine stores each layer as a JSON key under
`~/.timps/memory/<hash>`, where the hash is the first 12 hex of SHA-256 over
the real project path (`packages/memory-core/src/storage.ts:48-71`,
`:113-121`). `FileBackend` writes each key through a `.wal` file and an
atomic rename (`packages/memory-core/src/backends/FileBackend.ts:1-12`).
`semantic.json` is read and rewritten whole on every store, capped at 100,000
entries with the oldest discarded (`storage.ts:16`, `:175-183`).

`MemoryEngine` constructs some thirty layers lazily: ChronosForge, the other
forges, provenance, a guard, a pruner, rehearsal, context vectors and more.
Each store weaves four of the forges besides ChronosForge, three of them
fire-and-forget (`MemoryEngine.ts:222-322`, `:911-956`).
This report reads ChronosForge, the guard, EngramLog, provenance at the call
sites, the pruner and the storage layer. It does not read the internals of
AetherForgeERL, HarmonicSheafWeaver, EchoForge, ResonanceForge, QPTW, QERW,
QISRD, QITRL, TitanicForge, EclipseForge, CausalSheafFlux or SupraSheaf.

`packages/server` is a second stack: Express on Postgres with optional Qdrant
and an agent loop of its own. A third surface is the memory-core server, REST
and gRPC over one `MemoryEngine` per process
(`packages/memory-core/src/server/MemoryServer.ts:142`).

### Deployment and ergonomics

The local path needs Node and nothing else, no key, and works offline: there
is no model call in store or recall. `npx` or `npm install -g` is the install.
The store is JSON a person can open and repair, though a fact is mirrored in
several files (semantic, Chronos nodes, provenance, the engram segments), and
editing one leaves the others. Server mode needs Postgres, a JWT secret and a
model provider. The memory-core server warns at start that without
`TIMPS_JWT_SECRET` or `TIMPS_API_KEY_AUTH` *"anyone who can reach port"* it
listens on can read and write (`packages/memory-core/src/server/start.ts:90-95`).

## 4. Essential Implementation Paths

- **Capture.** `timps_store_memory` calls `localEngine.store` and returns
  `Stored: <content>` whatever happened (`timps-mcp/src/registerTools.ts:98-108`).
  `timps_chat` in local mode stores every message as a fact
  (`registerTools.ts:33-49`). `timps-code` calls `extractFacts` after each turn
  (`timps-code/src/core/agent.ts:919`).
- **Write.** `MemoryEngine.store`: dedup (`:858-861`), guard (`:867-894`),
  scope tags (`:898-904`), Chronos weave (`:914`), four other weaves, engram
  append (`:924-932`), provenance record with `sourceKind: 'agent_inference'`
  for every write (`:934-943`), then `facts.push` and `saveSemantic`
  (`:959-960`).
- **Retrieval.** `_recallCompute` (`MemoryEngine.ts:1049-1174`): BM25 through
  `searchEntries` (`packages/memory-core/src/search.ts:18-38`), per-candidate
  provenance, calibration, false-memory scoring, boosts, supersession lookup,
  filters, sort, slice. `recall` wraps it in a 60-second cache keyed per
  project (`MemoryEngine.ts:1177-1221`).
- **Context.** `getContextString` (`MemoryEngine.ts:1224-1259`) joins five
  recalled facts with reliability and confidence percentages, three recent
  episodes, ten active files, three ChronosForge nodes
  (`ChronosForge.ts:584-597`) and a burnout line.
- **Conflict.** Write-time: `ChronosForge.checkConflict`
  (`ChronosForge.ts:745-781`) feeding `ConstitutionalGuard.evaluate`
  (`ConstitutionalGuard.ts:59-130`). The MCP tool `timps_check_contradiction`
  is read-only advice built from the same overlap measures and a negation
  regex (`registerTools.ts:119-200`).
- **Delete.** None on MCP. REST `DELETE /memory/delete` and gRPC delete filter
  `semantic.json` by id or by substring and save
  (`packages/memory-core/src/server/routes.ts:123-157`,
  `packages/memory-core/src/server/grpc.ts:200-212`).
- **Pruning.** `runPruneSweep` logs each pruner decision to the engram
  (`MemoryEngine.ts:1646-1665`). `SynapticPruner.sweep` reads
  `memory-meta.json` (`packages/memory-core/src/SynapticPruner.ts:73`), and
  nothing outside tests writes that file, so a sweep finds nothing.
- **Server mode.** `/api/chat` verifies the token, builds an `Agent`, and the
  agent reads `memoryIndex.retrieveContext(userId, projectId, message)`
  (`packages/server/api/routes.ts:159-176`, `packages/server/core/agent.ts:150`).

## 5. Memory Data Model

`MemoryEntry` is `id`, `timestamp`, `type`, `content`, `tags` and optional
CRDT fields (`packages/memory-core/src/types.ts:9-21`). The CRDT status values
appear on branch metadata and are not read on recall. A `ChronosNode` adds
`entryId`, `domain`, `validFrom`, `validTo`, `invalidAt`, causal parent and
importance (`ChronosForge.ts:40-63`).

**Temporal fields.** The node separates when a fact holds from when it was
superseded. `store()` passes no validity, so `validFrom` is the write time and
`validTo` is null (`ChronosForge.ts:295`, `:346-347`). `MemoryEntry.timestamp`
accepts a caller value and is not forwarded to the weave (`MemoryEngine.ts:857`,
`:914`). `queryAt` reads the window, and the MCP tool that would reach it
refuses in local mode (`registerTools.ts:1328-1329`). The server's ChronosForge
has `validFromOverride` with no caller
(`packages/server/memory/chronosForge.ts:242-249`). So validity time equals
record time on every shipped path, and the `bitemporal` mark is withheld.

**Scope.** Locally the project is the directory, and a `MemoryScope`
`{userId, teamId}` appends a suffix to it (`storage.ts:113-121`). An `OrgScope`
prefixes backend keys, and no product constructor passes one: the MCP server,
the CLI, the SDK and the memory-core server all omit it. Server mode stores
`user_id` and `project_id` on each `memories` row and filters both on read
(`packages/server/memory/longTerm.ts:118-158`).

**Provenance.** Every local write records `agent_inference` with confidence
0.7 and evidence 1 (`MemoryEngine.ts:934-943`), including a fact the user
dictated through the MCP tool. The source kind therefore never discriminates
in the local path.

## 6. Retrieval Mechanics

Recall is lexical by default. `searchEntries` builds a MiniSearch index over
the whole semantic file on each call, with fuzzy 0.2 and prefix matching and a
2x content boost (`search.ts:31-37`). An empty query returns the ten newest
entries, which is what `timps_get_memories` sends (`search.ts:27-29`,
`registerTools.ts:56`).

The 50 candidates are rescored: BM25 normalised to the best hit, then a
calibrator over similarity, source reliability, evidence and a one-year
freshness term, times context and rehearsal boosts; a false-memory risk above
0.6 multiplies the score by its complement (`MemoryEngine.ts:1076-1139`).
Filters on minimum confidence and maximum risk apply only when a caller passes
them, and no MCP tool does (`MemoryEngine.ts:1157-1162`). The supersession
filter applies by default (`:1166-1168`).

Qdrant hybrid search with RRF and tag-graph expansion runs only when the
engine has a Qdrant backend and 1,000 or more entries (`MemoryEngine.ts:1053-1063`);
neither the MCP server nor the CLI passes one.

Injection is bounded by count: five facts at full length, three Chronos
nodes cut to 150 characters, three episodes and ten file names. The Chronos section is ranked by its own
decay score and does not consult `semantic.json`, so a fact deleted through
the REST route or merged away by `consolidate` can still be injected from its
Chronos node (`ChronosForge.ts:584-597`, `routes.ts:123-157`).

## 7. Write Mechanics

Writes are synchronous and model-free on the local path. A store loads the
whole semantic file, compares against every entry, loads the Chronos nodes
twice, writes Chronos, engram, provenance, context, rehearsal and schema
state, and rewrites `semantic.json` whole (`MemoryEngine.ts:851-960`). Cost
grows with the store on every write. A new fact is retrievable at once,
because the store invalidates the recall cache (`MemoryEngine.ts:991-995`).

The commit order is deliberate: every side write precedes the semantic save,
so a failed side write aborts with no fact stored
(`MemoryEngine.ts:906-911`). The other direction is not covered: a semantic
save that fails leaves an engram `store` line for a fact that does not exist.

Concurrency is unguarded between processes. `storage.ts` and `FileBackend.ts`
take no lock, and `store` is a read-modify-write of one file, so an MCP server
and a CLI on the same project can each drop the other's write. EngramLog
re-derives its tail from the head anchor on every append to keep one chain
across engines (`packages/memory-core/src/EngramLog.ts:7-14`,
`:291-322`).

Agent-generated text is handled like user text. The CLI stores the head of
every long reply as a `pattern`, so the agent's own prose accumulates as
memory, and the guard then refuses later replies in the general domain
that share its vocabulary.

## 8. Agent Integration

`timps-mcp` registers 69 tools: core memory, contradiction, decisions, bugs,
burnout, relationships, commitments, Chronos and Synapse, and the forge tools
(`registerTools.ts`, 1,615 lines). In local mode many server-flavoured tools
degrade to `store` or `recall('')`. The model holds store and read verbs only;
it has no delete, edit or supersede.

The HTTP transport binds loopback by default, rejects foreign origins and Host
headers, and requires a bearer token when `TIMPS_MCP_TOKEN` is set
(`timps-mcp/src/options.ts:13`, `timps-mcp/src/httpTransport.ts:1-60`). Its
tests cover those checks and nothing about memory behaviour
(`timps-mcp/test/index.test.ts`).

`timps-code` injects `getContextString` into its prompt and stores after each
turn (`timps-code/src/core/agent.ts:288`, `:919`). In server mode the MCP
proxy sends no `Authorization` header (`timps-mcp/src/index.ts:33-42`), and
`/api/chat` requires one (`packages/server/api/routes.ts:159`), so the proxy's
chat tool gets 401; `public/chat.html` and the mobile app send none either.

## 9. Reliability, Safety, and Trust

**Corrections are refused and reported as stored.** The guard compares new
content against existing general-domain nodes and refuses on modest overlap;
the refusal is logged as op `update` with the content and reason
(`MemoryEngine.ts:885-893`), and the MCP tool answers `Stored` regardless
(`registerTools.ts:105-107`). The stale fact keeps serving. The agent cannot
retire it: there is no delete tool, and supersession needs an overlap the
guard refuses first.

**Deletion is partial on every path that has one.** REST and gRPC delete
rewrite `semantic.json` only (`routes.ts:123-157`). The fact stays in the
Chronos nodes, which feed the context string, in provenance and the forge
stores, and in the engram payload, which is immutable by design. No engram
line records the delete, and the 60-second recall cache is not invalidated
(`MemoryEngine.ts:1753-1755`). The substring form deletes every entry
containing the given text, one character included (`routes.ts:144`). The
CLI's `forget` and `memory delete` print *"Memory cleared for this project"*
and clear working state only (`timps-code/src/core/app.ts:571-575`,
`:614-617`).

**The audit chain detects accidents, not an adversary with disk access.**
Entries are HMAC-chained with a head anchor, and the secret is generated
per project and stored as `engram/engram.secret` in the same backend
(`EngramLog.ts:115-122`, `:298`). Anyone who can rewrite the log can read the
key. `timps-code` also writes the engram directly with a size-only payload
(`timps-code/src/memory/sessionIngestion.ts:271-276`) and calls the pruner
around `runPruneSweep`, so those sweeps log nothing
(`timps-code/src/memory/memory.ts:457-461`, `sessionIngestion.ts:280`).

**Conflict review exists on the memory-core server and is not a gate.**
`POST /memory/store` returns 409 with a pending conflict when
`checkBeforeStore` finds one (`routes.ts:41-76`). The queue is a process-local
`Map` (`routes.ts:9`), resolution takes `resolvedBy` from the body
(`routes.ts:426`), and the same authenticated caller that stored can resolve.
The `human_review` mark is withheld on those three grounds.

**Trust state.** A memory carries no epistemic status field. `chronosStatus`
is derived at read time from another store's timestamps, and the
false-memory risk is a float that ranks and filters only on request. The
`trust_state` mark is withheld.

**Tombstone.** The refusal record holds the rejected value, and nothing reads
it: the only reader of the log, `audit`, keeps `store` lines
(`MemoryEngine.ts:1886-1898`). A repeat is refused by the live overlap test,
not by the record, so a rejected value returns once the fact it collided with
is superseded or deleted. The `tombstone` mark is withheld.

**Server mode routes.** The chat and memory routes require a token, and the
scoped ones check the path's `userId` against it (`packages/server/api/routes.ts:20-67`). Retrieval
filters on the verified user and on `project_id`, which `/chat` leaves at
`'default'` (`packages/server/core/agent.ts:84`).

## 10. Tests, Evals, and Benchmarks

The tree commits 1,319 test cases in 79 files; I ran none. memory-core's 733
cover the forges, backends, cache, compaction, migrations and the engram
chain. Several are unusually candid about what they do not show:
`Audit reconstruction.test.ts:3-18` states it establishes log completeness,
not that a person can reconstruct a pruning decision, and names a
`paper2-audit-reconstruction-protocol.md` that is not committed.

Negative cases, and which of them can fail:

- `memory-unified.test.ts:100-116` stores a secret under each of two user
  scopes on one project and requires each recall to return exactly its own.
  It can fail: without the partition the second write would be deduplicated
  onto the first. This carries the `negative_eval` mark.
- `tenantIsolation.test.ts:14-45` asserts `not.toContain` across orgs, and
  `createEngine` gives each engine a fresh `InMemoryBackend`. Separate objects
  cannot share data, so the key-prefix isolation the file names is not what
  it tests.
- `Governed forgetting.test.ts:20-49` stores two near-identical facts with
  `skipGuard: true` and asserts no default result is superseded. It never
  asserts the default result holds anything, so a filter dropping everything
  passes. Its forensic half does show the superseded entry exists.
- The prune-audit case writes `memory-meta.json` by hand, the only writer of
  that file in the tree (`Governed forgetting.test.ts:95-124`).

No test stores a correction through the guard and checks what recall returns.

The README's benchmark, Recall@5 19/20 and contradiction 10/10 on a 50-fact
synthetic corpus, is described there as self-run (`README.md:134-144`); the
runner and dataset are in `benchmark/`, and no result file is.
`evals/results/run-1785243777365.json`, dated 28 July 2026, is the one
committed eval run: one case passed in five, and the failures show the harness
invoking `timps --prompt`, which the CLI rejected as an unknown option. No
paper is committed or cited for the system.

## 11. For Your Own Build

### Steal

- **Log the refusal, not only the write.** Recording a rejected write with its
  content, reason and actor makes a gate's behaviour reviewable after the
  fact, which is the part most write gates leave dark.
- **Commit side writes before the fact.** Ordering the audit line and
  derived-store writes before the primary save means a failure leaves no fact
  without an audit line.
- **Refuse backdated supersession.** A write whose validity starts before the
  node it resembles records a contradiction instead of superseding it
  (`ChronosForge.ts:309-329`).
- **Say in the test what the test does not prove.** The scope notes at the top
  of the audit and forgetting tests are a habit worth copying.

### Avoid

- **A conflict detector as a write refusal.** Overlap says two statements are
  about the same thing, which is exactly what a correction is. Route an
  overlap to supersession or review; refusing it freezes the first version.
- **A tool reply that does not reflect the write.** `store` returning void
  lets every caller report success; return the outcome and surface it.
- **A delete that reaches one copy.** When a fact is mirrored into several
  stores, the delete has to walk all of them, including the one the context
  builder reads.
- **An HMAC key beside the log it protects.** It detects corruption; for
  tamper evidence, anchor the head somewhere the writer cannot rewrite.

### Fit

For a single developer who wants project notes to survive sessions, the local
MCP path is small to run: no key, no model, readable files. It assumes facts
are added and rarely revised, which is the case it handles. Anyone whose
facts change, a database, a convention, a decision, should expect the old
version to persist and the new one to be dropped silently in the general
domain. The surrounding forge layers add write cost and files without
changing what recall returns on that path. A team deployment depends on
`packages/server`, whose clients in the tree do not send the token its chat
route requires.

## 12. Open Questions

- Whether the guard's refusals are visible to anyone in practice: does any
  surface read `op: 'update'` engram lines back to the user?
- Whether `memory-meta.json` was once written by a path since removed, which
  would explain a pruner with an audited delete and no input.
- What `data/write-time-trust-gating-v2.json` and `eval/data/results-v2.json`
  contained, since the thresholds the guard and supersession use are
  calibrated on them.
- Whether `mcp-publisher` is the Model Context Protocol registry publisher,
  and under what terms it is redistributed.
- How the server-mode tokens are issued in a real deployment, given that no
  in-tree client sends one.

## Appendix: File Index

- **Storage and schema:** `packages/memory-core/src/storage.ts`,
  `packages/memory-core/src/backends/FileBackend.ts`,
  `packages/memory-core/src/types.ts`, `packages/server/memory/longTerm.ts`.
- **Write path:** `packages/memory-core/src/MemoryEngine.ts` (`store`,
  `extractFacts`, `consolidate`, `runCompaction`, `saveSemanticEntries`),
  `packages/memory-core/src/ChronosForge.ts` (`weave`, `checkConflict`,
  `inferDomain`), `packages/memory-core/src/ConstitutionalGuard.ts`.
- **Audit:** `packages/memory-core/src/EngramLog.ts`,
  `packages/memory-core/src/SynapticPruner.ts`.
- **Retrieval and context:** `packages/memory-core/src/MemoryEngine.ts`
  (`_recallCompute`, `recall`, `getContextString`),
  `packages/memory-core/src/search.ts`,
  `packages/server/memory/memoryIndex.ts`, `packages/server/core/agent.ts`.
- **MCP, CLI and servers:** `timps-mcp/src/index.ts`,
  `timps-mcp/src/registerTools.ts`, `timps-mcp/src/httpTransport.ts`,
  `timps-mcp/src/worker.ts`, `timps-code/src/memory/memory.ts`,
  `timps-code/src/memory/sessionIngestion.ts`, `timps-code/src/core/app.ts`,
  `packages/memory-core/src/server/routes.ts`,
  `packages/memory-core/src/server/MemoryServer.ts`,
  `packages/server/api/routes.ts`.
- **Tests and evals:** `packages/memory-core/src/memory-unified.test.ts`,
  `tenantIsolation.test.ts`, `Governed forgetting.test.ts`,
  `Audit reconstruction.test.ts`, `engram-rotation.test.ts`,
  `packages/server/test/auth.test.ts`, `benchmark/`, `evals/`.
- **Not read:** the forge internals named in section 3, `packages/timps-desktop`,
  `apps/`, `crates/`, `packages/memory-core-rs`, the IDE extensions, the
  Python harness, and `packages/server` beyond its memory store, agent read
  and route guards.

### Recorded searches

Run with `git grep` from the tree root at the pinned revision. Each pattern was
first run against a term it ought to match.

- `git grep -n -E 'validFrom|validTo' -- timps-mcp/src timps-code/src` — no match; control `git grep -c -E 'validFrom' -- packages/memory-core/src/ChronosForge.ts` — 14.
- `git grep -n -E 'validFromOverride|validToOverride' -- packages/server` — only the declaration and default at `memory/chronosForge.ts:242-249`.
- `git grep -n -E 'orgScope:' -- timps-mcp timps-code packages/memory-core/src/server packages/sdk ':!*.test.ts'` — no match; control `git grep -c -E 'orgScope:' -- packages/memory-core/src/tenantIsolation.test.ts` — 3.
- `git grep -n 'memory-meta.json' -- ':!*.test.ts' ':!*.md'` — `SynapticPruner.ts:73` and `:96`, the sweep's own read and rewrite; three test files write it.
- `git grep -n -I mcp-publisher` — no match; control `git grep -c mcp-publisher` matches the binary itself only.
- `git grep -n -I 'rejectedContent'` — `MemoryEngine.ts:890` only, the writer.
- `git grep -n -i -E "registerTool\('timps_[a-z_]*(forget|delete|remove|purge)" -- timps-mcp/src` — no match; control `git grep -c -E "registerTool\('timps_" -- timps-mcp/src/registerTools.ts` — 69.
- `git grep -n -E 'saveSemanticEntries\(' -- ':!*.test.ts' ':!*.md'` — the REST and gRPC deletes, `packages/sdk`, and the VS Code extension's own copy; none appends to the engram.
- `git grep -n -i -E 'chronos|engramLog|invalidate' -- packages/memory-core/src/server/routes.ts` — no match; control `git grep -c 'engine\.' -- packages/memory-core/src/server/routes.ts` — 42.
- `git grep -n -i -E 'flock|lockfile|proper-lockfile' -- packages/memory-core/src/backends/FileBackend.ts packages/memory-core/src/storage.ts` — no match; control `git grep -c -i -E 'fsync' -- packages/memory-core/src/backends/FileBackend.ts` — 8.
- `git grep -n -i -E 'jwt\.sign|/auth/(login|token|register)' -- packages/server` — no match; control `git grep -c -E 'createHmac' -- packages/server/api/routes.ts` — 2.
- `git grep -n -E 'Authorization' -- packages/server/public/chat.html timps-mcp/src/index.ts apps/mobile/src/screens/ChatScreen.tsx` — no match; control `git grep -c -E 'Content-Type' -- timps-mcp/src/index.ts` — 1.
- `git grep -n -E 'sqliteStore' -- timps-code/src` — no match: `timps-code/src/memory/sqliteStore.ts` has no importer.
- `git grep -n -i -E 'qdrant' -- timps-code/src timps-mcp/src` — no match; control `git grep -c -i 'qdrant' -- packages/memory-core/src/MemoryEngine.ts` — 30.
- `git grep -n -E 'minConfidence|maxFalseMemoryRisk' -- timps-mcp/src timps-code/src` — no match; control `git grep -c -E 'minConfidence' -- packages/memory-core/src/server/routes.ts` — 3.
- `git ls-files | grep -E 'results-v2|write-time-trust-gating'` — no match; control `git ls-files | grep -c -E 'results/run-'` — 1.
- `git grep -n -I 'mcp-publisher'` — no match outside the binary itself.
- `git grep -n -i -E 'arxiv|bibtex|@article|citation' -- '*.md' 'CITATION*'` — no match; control `git grep -c -i 'arxiv' -- packages/memory-core/src/ChronosForge.ts` — 3, citations of other systems' papers.

## History

**2026-12-15** — [`a97919511de0380ab73a71253ae35ec3520bb199`](https://github.com/Sandeeprdy1729/timps/commit/a97919511de0380ab73a71253ae35ec3520bb199) — first report, at `a979195` (a dependabot GitHub Actions update dated 5 November 2026). Three marks: `scope_enforced` on the server stack, `audit_log` on EngramLog and `negative_eval` on the user-scope recall test; the near-misses are in [section 9](#9-reliability-safety-and-trust). Screened before reading: one auto-run surface (`.devcontainer/devcontainer.json`), five build-time execution surfaces (two `build.rs`, three `package.json` scripts) and eight unpinned dependency manifests. Read only with `git grep` and `sed`; nothing installed, built or run.

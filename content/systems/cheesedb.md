---
title: "CheeseDB"
eyebrow: "An embedded Go store where every memory names its sources, and recalling a source removes what was built on it"
description: "An embedded Go memory engine where each memory declares its sources, so recalling one removes every conclusion built only on it."
root: ../..
page_kind: system
source_name: "govinargo-labs/cheesedb"
source_url: https://github.com/govinargo-labs/cheesedb
archive_name: "govinargo-labs--cheesedb"
revision: 9ede05044a38b1517b513d046fee1e77cc770aaf
revision_url: https://github.com/govinargo-labs/cheesedb/commit/9ede05044a38b1517b513d046fee1e77cc770aaf
analyzed_at: 2026-12-14
licence: "Apache-2.0 in LICENSE, the unmodified text; no rider, no NOTICE file, and no module dependency outside the Go standard library"
size: "13,664 lines of non-test Go outside bench/ and examples/; the engine is internal/ledger (3,916), internal/logfile and internal/record (2,021) and cheesedb.go (1,322); internal/tools (1,149) is the MCP tool surface"
activity: "26 commits from 29 October to 11 December 2026, 22 by the author under two names and four by three other contributors; v0.7.0, marked preview"
tests: "350 Go test and fuzz functions in 57 files, run with -race on Linux and macOS in CI; the Windows job may fail"
capabilities: "scope_enforced, audit_log, negative_eval"
capability_evidence:
  scope_enforced: "scopes inside one agent: the scope id on every lot and memory, filtered before Active, ActiveWhere and Search rank | internal/ledger/state.go:64-74, :226-250, internal/ledger/filter.go:107-178, internal/ledger/vector.go:611-667, cheesedb.go:699-718, :988-994, :1204-1210 | each LOT and MEMORY record's structure carries its scope, replay puts it on the node, and inPlaces keeps only nodes at or below a handle's places, so a search returns the exact top k of what the handle can see; Get, Trace, Recall and Remember answer ErrUnknownID for an id outside the view. Limits: the scope is chosen by whoever holds the agent token (Agent.Scope, --scope, the Cheesedb-Scope header), and the code calls it a filter, not a permission; agents themselves are separate folders reached by token, a physical partition the mark does not rest on | internal/ledger/scope_test.go:409-454 (TestSearchInPlaces), scope_test.go:50-122 (TestScopedHandles)"
  audit_log: "the agent's main log: LOT, MEMORY, SCOPE and RECALL records, hash-chained, with no update verb | internal/record/record.go:7-26, internal/ledger/ledger.go:440-501, :735-751, internal/logfile/redact.go:15-31 | every write appends one record whose header chains the previous record's hash; no path rewrites a memory's content, and every removal is a RECALL record holding target, mode, reason and cause, kept through erasure. Erase, Compact and EraseScope redact content only, rewriting a segment while keeping each record's header, structure and chain hash. Limits: no actor (keyID and signerKeyID reserved at 0), damage at the tail is cut rather than refused and noted in a cuts file, DeleteAgent removes the agent's folder, and the chain shows an edit only against a head fingerprint kept outside the store's folder | internal/logfile/chain_test.go:115 (TestRedactionKeepsChain), internal/logfile/redact_test.go:33 (TestRedactErasesContentKeepsEverythingElse)"
  negative_eval: "MCP search after a recall, and scoped vector search | internal/tools/search_test.go:77-103, internal/ledger/scope_test.go:409-454 | TestSearchFindsAndForgets recalls the weather lot through both recall calls and asserts search returns neither memory built on it, while memory 4, backed by two other lots, is still returned first; TestSearchInPlaces asserts every scoped search equals the filtered top k of the unfiltered ranking, so an acme search excludes acme-corp and globex from a non-empty result | internal/tools/search_test.go:77-103"
stack_storage: "files"
stack_retrieval: "vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A lot (a source: user message, web page, tool result, with a caller-chosen source type) or a memory (text with one or more legs, each leg a list of lot or memory ids it needs all of); a summary is a memory with one leg holding every source"
  storage: "One folder per agent under the store folder: append-only segment files of hash-chained records, a state.snap snapshot of the in-memory graph, an agent.key holding the token's SHA-256, and one log per vector index"
  retrieval: "By id, a newest-first list of live memories, and exact cosine search over int8 rows re-scored in float32; Since, Until, SourceType and From filters, and a scope set, applied before ranking; dead and expired items never returned"
  write: "AddLot and Remember append one fsynced record; Remember refuses a memory with no leg, a dead or expired parent, or a parent in a scope it may not depend on. The engine calls no model; the CLI's learn and demo ask a chat model for facts and legs"
  update_delete: "No update. Recall of a lot or memory, Fair or Strict, kills it and every memory with no live leg left; Erase redacts content and vectors at once, Untrusted keeps them until Compact; Expire records TTL expiry as a recall; EraseScope erases a whole scope; DeleteAgent removes the folder"
  scoping: "Agents are separate folders reached only by token. Inside an agent, a scope path stored on every record and filtered on every read; tenant scopes may not be depended on from outside, shared scopes may; the scope is chosen by the token holder"
  integration: "Go library; cheesedb CLI; an MCP server over stdio (six tools, seven with an embedding model) fixed to one agent and optionally one scope; an HTTP JSON server with an optional /mcp endpoint, bearer token per agent"
  background: "None in the library. cheesedb serve runs Expire once a minute per agent; the CLI runs it before each command; Compact runs only when called"
  trust: "Every memory must cite live sources, and a recall cascades over the declared legs. Alive or dead is the only status; the recall's reason is stored but not read back. Legs are declared by the caller or the model, and nothing checks them"
  strengths: "Provenance enforced at write, so a recall removes every conclusion that depended only on the recalled source; erasure that removes text and vectors from disk while the hash chain still verifies; a recall preview whose confirm code fits only the exact list shown; standard library only"
  risks: "Legs are only as complete as the model declares; a recalled source's text added again as a new lot is accepted and re-learned; the MCP recall confirm is a speed bump unless the app supports elicitation; scope is a caller's filter, not a permission; whole graph in RAM and every MCP call reopens the store"
---

## 1. Executive Summary

CheeseDB is an embedded Go storage engine for agent memory. A memory is
stored with the sources it was learned from, and the engine refuses one that
names none. Recalling a source removes it and every memory that no longer has
an independent line of support. The notable part is that provenance is
enforced at write and the cascade is one record, so forgetting a poisoned web
page reaches the conclusions drawn from it. The weak part is that the legs are
whatever the caller declares, and nothing stops the same text coming back as
a new source.

It is a library first. The agent-facing layer is in the same repository: a
`cheesedb` CLI, an MCP server over stdio fixed to one agent, and an HTTP
server with an optional `/mcp` endpoint. The engine never calls a model. The
CLI's `learn` and `demo` commands, and any MCP client, supply the text and the
legs. The README marks the project as a preview with no independent security
review.

**Licence.** Apache-2.0, unmodified, with nothing else in the tree granting
or withholding anything. The Go module has no dependency outside the standard
library, so nothing bundled carries other terms. `SECURITY.md` asks for
private disclosure through GitHub's advisory form.

## 2. Mental Model

A memory is a claim with a derivation. There are two kinds of node. A **lot**
is a source: raw text with a caller-chosen source type such as `web_page`.
A **memory** is text plus one or more **legs**, each a list of lot or memory
ids that it needs all of. A memory is alive while any leg has no dead parent
(`internal/ledger/state.go:64-74`, `:94-97`).

Nothing is extracted, ranked for belief or held for review. A memory is
alive from the moment it is written. It stops being alive in one of four ways,
all permanent:

- **Recall.** `Recall(id, mode, reason)` appends a RECALL record. In `Fair`
  mode a descendant dies only when its last leg dies; in `Strict` mode every
  descendant dies, walking through nodes an earlier Fair recall had already
  killed (`internal/ledger/state.go:510-550`).
- **Expiry.** A TTL hides an item from reads at once, and `Expire` makes it
  permanent as a recall with reason `Expired`; a memory never outlives its
  sources' expiry (`internal/ledger/state.go:161-171`,
  `internal/ledger/ledger.go:577`).
- **Scope erasure.** `EraseScope` is one RECALL record against a SCOPE record,
  killing everything in and below it (`internal/ledger/ledger.go:515-560`).
- **Cascade.** Any of the above reaching a parent.

The state that reads honour is one bit, `dead`, materialised in the node and
in the snapshot (`internal/ledger/snapshot.go:67`). The recall's `Reason`
(`Untrusted`, `Erase`, `Expired`) is written into the RECALL record, but
replay keeps only whether it was `Erase`
(`internal/ledger/state.go:820-845`). A cause, the lot that showed the item
was wrong, is kept and returned by `Get` as `RecalledBecause`
(`internal/ledger/state.go:44-62`).

Memory is caller-managed. The library takes whatever legs it is given; over
MCP the model declares them; in the CLI's `learn` a chat model proposes facts
and legs from every live lot (`cmd/cheesedb/agent.go:50-85`).

```mermaid
%% caption: A memory cites live parents; a recall is one record that kills everything left without a live leg; the same text added again is a new lot and nothing compares it with the recalled one
flowchart TD
  src["add_lot<br/>text, source type"]
  src --> lot["LOT record<br/>appended, fsynced,<br/>hash-chained"]
  lot --> rem["remember text, legs<br/>every parent alive,<br/>scope link allowed"]
  rem --> mem["MEMORY record<br/>alive while any<br/>leg has no dead parent"]
  mem --> reads["Active, Search, Get<br/>skip dead, expired,<br/>out-of-scope"]
  reads ~~~ rc
  rc["recall id<br/>MCP: preview, then<br/>call with confirm code"]
  rc --> rec["RECALL record<br/>target, mode,<br/>reason, cause"]
  rec --> walk{"Fair or Strict<br/>walk the children"}
  walk -->|"another leg holds"| kept["memory stays alive"]
  walk -->|"no live leg left"| dead["dead: hidden from<br/>reads, refused<br/>as a parent"]
  dead --> er{"reason"}
  er -->|"Erase"| red["content and vectors<br/>redacted, header<br/>and chain kept"]
  er -->|"Untrusted"| disk["text on disk<br/>until Compact"]
  disk ~~~ again
  again["same text added<br/>again as a new lot"]
  again -->|"no content check"| back["new id, alive;<br/>learn extracts<br/>it again"]
```

## 3. Architecture

Four internal packages under one public package. `internal/record` encodes
one record: a fixed header with id, previous chain hash, reserved key and
signature fields, a SHA-256 content digest and a write time, then a
structural section (legs, scope, recall target) kept by redaction, then the
content, salted with 16 random bytes and removed by redaction
(`internal/record/record.go:7-26`, `:143-170`). `internal/logfile` appends,
seals segments, verifies the chain and redacts. `internal/ledger` holds the
graph in RAM, rebuilt from a snapshot plus the newer records, and the vector
indexes. `internal/vecindex` is an exact search over int8 rows with a float32
re-score. `cheesedb.go` is the public API: a `Store`, and `Agent` handles
reached only through a token (`cheesedb.go:297`, `:356`, `:512-521`).

On top sit `internal/tools` (the MCP tools and their text for the model),
`internal/server` (HTTP JSON routes and `/mcp`) and `cmd/cheesedb` (CLI,
stdio MCP, the LLM and embedding clients).

### Deployment and ergonomics

Nothing runs beside the process. The library is a folder created `0700`. The
CLI keeps its data in `~/.cheesedb` and reads a chat and embedding server from
`llm.conf`, refusing to run while a file holding a key is readable by others.
Without an embedding model, everything but search works and nothing leaves the
machine. Install is `go get` or `go install`; Go 1.26.11 or newer.

The store is binary and not repairable by hand. `cheesedb find` scans the raw
files for a string, and `Verify` returns a head fingerprint to keep outside the folder.
The whole graph sits in RAM at about 205 bytes per memory, and a vector index
loads whole on first search, per the README's own measurements. Each MCP call
and CLI command opens and closes the store, so every search reloads the index.

## 4. Essential Implementation Paths

- **Capture.** `Agent.AddLot` and `Agent.Remember` (`cheesedb.go:759-791`)
  check visibility, then `Ledger.AddLotIn` and `Ledger.RememberIn`
  (`internal/ledger/ledger.go:271-331`). `RememberIn` canonicalises legs,
  takes the write lock, calls `checkParents` (every parent a live,
  unexpired lot or memory, `internal/ledger/state.go:426-441`) and
  `checkLinks` (tenant and shared rules), then appends.
- **Extraction.** None in the engine. `learn` in the CLI sends every live,
  unredacted lot to a chat model and stores the facts and conclusions it
  returns with the legs it names (`cmd/cheesedb/agent.go:50-85`).
- **Retrieval.** `Ledger.keep` builds a per-id keep mask from scope places,
  expiry, write time, source type and descendant filters
  (`internal/ledger/filter.go:107-178`). `ActiveWhere` applies it to live
  memories (`internal/ledger/ledger.go:773-786`); `SearchWhere` passes it into
  the index scan, then drops any hit whose node died during the scan and
  retries (`internal/ledger/vector.go:611-667`).
- **Context assembly.** None in the engine. The MCP `Instructions` text tells
  the model to add every source as a lot, cite legs, trace to explain, and
  search before forgetting (`internal/tools/tools.go:209-222`).
- **Recall.** `Ledger.RecallWith` (`internal/ledger/ledger.go:440-501`):
  validate the cause, run the caller's expectation check under the write lock,
  append the RECALL record, apply it to the state, remove dead vectors from
  every loaded index, then for `Erase` erase vectors before text.
- **Compaction.** `Ledger.Compact` redacts every dead record that still has
  content (`internal/ledger/ledger.go:735-751`).
- **MCP.** `tools.Call` dispatches six tools and `search`
  (`internal/tools/tools.go:227-256`); `recall` is two calls with an HMAC
  confirm code over the target, mode, reason, cause, the removed ids, the
  caller and the scope (`:650-749`, `:803-859`).
- **Tests.** `internal/ledger`, `internal/logfile` and `internal/tools`
  carry most of them; the root package tests scopes and the public API.

## 5. Memory Data Model

```text
record header   version, type (LOT 1, MEMORY 2, RECALL 3, SCOPE, VECTOR), id,
                prevHash, keyID 0, signerKeyID 0, signature zeros,
                contentDigest SHA-256(salt+data), written ms
LOT structure   scope id, expiry, source type
MEMORY struct.  scope id, expiry, role (memory | summary), legs [[ids]]
RECALL struct.  target, mode (fair | strict), reason (untrusted | erase | expired), cause
SCOPE           parent scope, kind (plain | tenant | shared); name in content
in-memory node  kind, dead, redacted, role, scope, legs with dead-parent counts,
                aliveLegs, effective expiry, children
```

Ids run 1, 2, 3 across one agent, recalls and scopes included. Provenance is
structural: a memory's legs are kept through every erasure, so `Trace` still
shows what an erased memory was built on (`internal/ledger/trace.go:42-62`).
The only time on a record is when it was written; `Expires` is a TTL, not a
validity interval. Scopes are a tree of SCOPE records, and each lot and memory
points at one (`internal/ledger/state.go:82-92`).

## 6. Retrieval Mechanics

There are three reads: by id, a list of live memories newest first, and
vector search. The search is exact cosine over every row, int8 in RAM with
float32 re-scoring of the rows that could reach the top k, per the README.
Filters and scope are applied as a mask inside the scan, so a filtered search
is still the exact top k of what passes (`internal/ledger/vector.go:600-667`).
There is no lexical or graph-ranked retrieval; the README says keyword search
is planned.

The engine does not assemble context. The CLI's `ask` sends the top ten
memories to a chat model with an instruction to answer only from them.
Over MCP the model reads results itself. A dead item is never returned by
`Active` or `Search`, and its text is withheld by the MCP `get` and `trace`
and by the HTTP `GET /v1/items/{id}` even while it is still on disk
(`internal/tools/tools.go:1116-1128`, `internal/server/routes.go:233-234`).
The library's own `Get` returns it to a Go caller.

## 7. Write Mechanics

Writes are synchronous: one record, fsynced before the call returns, behind a
per-agent write lock. The README measures about 200 durable writes per second
per agent. A memory is searchable as soon as its vector is written; over MCP
`remember` computes the vector before opening the store and saves the memory
even when the embedding server fails (`internal/tools/tools.go:282-346`).

There is no deduplication, consolidation or contradiction handling. `learn`
re-reads every live lot on each run and stores whatever the model returns,
duplicates included. There is no update: a correction is a new lot, a new
memory and a recall of the old one with the new lot as its `because`. No
background pass rewrites the store; `Compact` and `Expire` run when called,
and `cheesedb serve` calls `Expire` once a minute per agent
(`internal/server/server.go:78`, `:312-328`).

## 8. Agent Integration

`cheesedb mcp <agent>` serves one agent over stdio; no tool takes an agent or
a scope, so the model cannot widen either. The tools are `add_lot`,
`remember`, `recall`, `get`, `list_memories`, `trace` and, with an embedding
model, `search` (`internal/tools/tools.go:81-170`). The tool descriptions and
the server's instructions carry the whole discipline: register each source,
cite legs, never cite a new lot for a conclusion.

`recall` erases by default (`internal/tools/tools.go:673-676`) and takes two
calls. The first returns a preview and a confirm code; the second, with the
code, recalls only if the removal is still exactly what was shown. If the
client declared MCP elicitation, the server also asks the person in a form
before the second call recalls (`cmd/cheesedb/mcp.go:176-232`, `:339-363`).
The HTTP `/mcp` never asks.

## 9. Reliability, Safety, and Trust

**Provenance is enforced, and it is declared.** The engine refuses a memory
with no leg or with a dead parent, and the cascade follows the legs exactly.
It cannot know that a memory was learned from a source no leg names. The
README says so in its Limits, and the MCP instructions are the only
defence against a model that cites the wrong lot.

**The tombstone is withheld: a recall is keyed on the record id.** The
refusal to build on a recalled source is `ErrDeadParent` on a parent id
(`internal/ledger/state.go:426-441`). `AddLotIn` checks the source type,
role and scope path and nothing about the content
(`internal/ledger/ledger.go:271-292`). The same web page added again is a new,
live lot, and `learn` extracts from it again. The record format rules out a
value key by design: each content digest covers a random 16-byte salt
(`internal/record/record.go:143-170`), so two writes of the same text never
share a digest, and an erased value leaves nothing to match against.

**The trust state is withheld: alive or dead is a removal flag, not a
verdict.** The bit every read honours is set by a recall for being wrong, by
a privacy erasure, by a TTL and by a scope erasure alike. The `Untrusted`
reason is stored on the RECALL record and never read back: replay keeps only
whether a recall was `Erase` (`internal/ledger/state.go:820-845`), and
`Item` reports `Alive`, `Redacted`, `Expired` and a cause, not a reason
(`internal/ledger/ledger.go:84-108`). No state holds a memory pending, and
none returns to alive. It is the closest thing to a status the design has,
and it is enforced everywhere a reader looks, including the write path's
parent check and `learn`'s source list (`cmd/cheesedb/agent.go:53`).

**Human review is withheld: the gate guards deletion, not admission, and it
is advisory without elicitation.** Nothing a model writes waits for anyone.
The recall confirm code is returned to the model that asked, and the
committed test helper `confirmed` makes both calls itself
(`internal/tools/tools_test.go:52-62`). The threat model states the limit:
without elicitation an injected model *"can make both"* (`THREAT_MODEL.md:46`).
With elicitation the form is the person's, which is a real gate on recall and
on nothing else.

**Scope is a filter the token holder chooses.** Every read path applies it,
but `Agent.Scope` narrows a handle the caller already holds, and the code says
*"It is a filter chosen by the caller, not a permission"*
(`cheesedb.go:541-542`). Agent isolation is the stronger boundary: one folder
and one token per agent, with the token stored only as a hash.

**Integrity.** Each record carries a CRC, a content digest and a chain hash.
`Open` from a snapshot checks only the newer records and each segment's ends;
`Verify` reads everything. A torn or damaged tail within the last batch is cut
and the cut is recorded in a `cuts` file that every later open reports
(`internal/logfile/logfile.go:130-153`). Anyone with write access to the
folder can rebuild the chain, so detection needs the head kept outside the folder.

**Deletion.** `Erase` rewrites each affected segment without the content and
erases the vectors first, so a crash leaves text that the next open finishes
erasing (`internal/ledger/ledger.go:490-499`). `Untrusted` leaves the text on
disk until `Compact`, and an MCP `recall` with `erase: false` does the same.
Text sent to a hosted embedding server is outside any erase.

## 10. Tests, Evals, and Benchmarks

The suite is 350 test and fuzz functions in 57 files, run with `-race` on
Linux and macOS, with `staticcheck` and `govulncheck` gating, `gosec` in
report-only mode, and short fuzz runs of four decoders
(`.github/workflows/test.yml`). I ran none of it; I read the tests.

Two kinds of negative assertion carry `negative_eval`. On content,
`TestSearchFindsAndForgets` recalls lot 3 through the MCP tools and asserts
the search returns neither memory 5 nor 6, while memory 4, backed by two
other lots, is still first (`internal/tools/search_test.go:77-103`). The
result is non-empty by construction. On scope, `TestSearchInPlaces` compares
each scoped search to the filtered prefix of the unfiltered ranking, with
`acme-corp` and `nowhere` among the cases
(`internal/ledger/scope_test.go:409-454`). `TestRecallRemovesVectors` asserts
the exact surviving set after Fair and Strict recalls, before and after a
reopen (`internal/ledger/vector_test.go:196-219`).

Integrity is tested directly: an edited, removed or reordered record is
corrupt, and a redaction keeps the chain
(`internal/logfile/chain_test.go:54-131`).

What is missing: no test adds a recalled source's text back as a new lot,
which would document the re-assertion path; no crash test kills the process
mid-write, which the README lists as roadmap.

There is no paper. Committed benchmarks under `bench/results/v0.3.0` compare
durable writes, reads and recall against SQLite, PostgreSQL and Neo4j models
the author wrote. `bench/compare` runs one forgetting story against
[Graphiti](../graphiti/), [mem0](../mem0/), [Cognee](../cognee/) and
[LangMem](../langmem/) with raw output committed, and its README says recall
quality was not measured.

## 11. For Your Own Build

### Steal

- **Refuse a derived memory with no live source.** One check at write time
  makes every later recall complete with respect to what was declared.
- **Count dead parents per leg.** A recall updates one counter per child and
  stops where another leg holds, so its work is proportional to what it
  reaches.
- **Bind a destructive preview to its exact effect.** A confirm code over the
  ids that would be removed, checked again under the write lock, cannot be
  reused when something new comes to depend on the target.
- **Redact content, keep structure.** Erasing text and vectors while keeping
  ids, legs, times and the recall's cause leaves the log answering what was
  removed and why.
- **Withhold a recalled item's text on every agent-facing read**, even while
  it is still on disk.

### Avoid

- **A recall keyed only on the record.** Without a value key, the next
  ingestion of the same text undoes it. A digest of normalised text, checked
  at `AddLot`, would close it at the cost the salt was chosen to avoid.
- **A model-supplied confirm code as the only gate on a permanent delete.**
  Without a channel the model cannot answer, the second call is a formality.
- **Storing a reason nothing reads.** If `Untrusted` and `Expired` mean
  different things, put the difference where a reader can branch on it.

### Fit

This suits a Go program that owns its agent loop, can state where each fact
came from, and needs a forgotten source to take its conclusions with it.
It suits an MCP agent less, because the completeness of every recall rests on
the model citing its sources correctly, and nothing checks that. At a million
memories the graph alone needs about 205 MB of RAM, 1.1 GB with a 768-value
index, and each MCP search reloads the index, per the README's measurements. Anyone who needs keyword search, contradiction handling, review before
a memory is acted on, or a production guarantee should not adopt it at this
pin.

## 12. Open Questions

- Is a value-keyed refusal planned for a recalled source added again, and how
  would it sit beside the salted digest?
- Will the recall's reason reach the read model, so a caller can tell a
  disproved memory from an expired one?
- How often do MCP clients in practice support elicitation, which decides
  whether the recall gate is a person or a second call?
- What will "sessions approved by a person" in the roadmap gate: recall only,
  or writes too?

## Appendix: File Index

- **Storage and schema:** `internal/record/record.go`, `internal/logfile/logfile.go`,
  `internal/logfile/redact.go`, `internal/logfile/seal.go`,
  `internal/ledger/structure.go`, `internal/ledger/snapshot.go`.
- **State and recall:** `internal/ledger/state.go`, `internal/ledger/ledger.go`,
  `internal/ledger/trace.go`.
- **Retrieval:** `internal/ledger/filter.go`, `internal/ledger/vector.go`,
  `internal/vecindex/vecindex.go`.
- **Public API and scopes:** `cheesedb.go`.
- **Agent surfaces:** `internal/tools/tools.go`, `cmd/cheesedb/mcp.go`,
  `cmd/cheesedb/mcphttp.go`, `internal/server/server.go`,
  `internal/server/routes.go`, `cmd/cheesedb/search.go`, `cmd/cheesedb/agent.go`.
- **Tests:** `internal/tools/search_test.go`, `internal/tools/tools_test.go`,
  `internal/ledger/scope_test.go`, `internal/ledger/vector_test.go`,
  `internal/logfile/chain_test.go`, `internal/logfile/redact_test.go`,
  `scope_test.go`.
- **Docs read:** `README.md`, `ARCHITECTURE.md`, `THREAT_MODEL.md`,
  `SECURITY.md`, `CHANGELOG.md`, `bench/compare/README.md`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root, each
with a control that ought to match.

- `git grep -n -E 'ContentDigest' -- '*.go' ':!*_test.go'` — six hits, all in `internal/record/record.go`; no ledger or write path compares a digest. Control: `git grep -c -E 'AddLotIn' -- '*.go' ':!*_test.go'` matches `cheesedb.go` and `internal/ledger/ledger.go`.
- `git grep -n -E 'reason' -- internal/ledger/state.go` — the `eraseTargets` comment and the replay lines decoding a recall and testing `reason == Erase` or `!= Erase`; no read of `Untrusted` or `Expired`. Control: the same pattern on `internal/ledger/ledger.go` matches four lines.
- `git grep -n -i -E 'valid_?from|valid_?until|valid_?to|validity|valid_at|event_?time' -- '*.go'` — no match. Control: `git grep -c -i -E 'written' -- internal/ledger/ledger.go` matches twelve lines.
- `git grep -n -i -E 'bm25|fts5|keyword' -- '*.go'` — no match. Control: `git grep -c -i -E 'cosine' -- '*.go'` matches in three files.
- `git grep -n -i -E 'pending|candidate|unverified|quarantine' -- internal/ledger/state.go internal/ledger/ledger.go` — only `pendingErase`, an unfinished erase; no admission state.

## History

**2026-12-14** — [`9ede05044a38b1517b513d046fee1e77cc770aaf`](https://github.com/govinargo-labs/cheesedb/commit/9ede05044a38b1517b513d046fee1e77cc770aaf) — first report, at 9ede050 (a README and diagram logo commit after the v0.7.0 docs, dated 11 December 2026). Three marks: `scope_enforced`, `audit_log` and `negative_eval`; `tombstone`, `trust_state` and `human_review` withheld with the reasons in [section 9](#9-reliability-safety-and-trust). Screened before reading: no auto-run, build-time or dependency findings. Read with `git grep` and `sed`; nothing installed, built or run.

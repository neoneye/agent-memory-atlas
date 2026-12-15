---
title: "dsh-neo4j-memory"
eyebrow: "A DeepSeek Harness plugin that turns each saved note into an event graph in a local Neo4j"
description: "A DeepSeek Harness plugin that extracts each saved note into a Neo4j event graph and recalls it through two fused vector routes, with no delete."
root: ../..
page_kind: system
source_name: "shuunO-O/dsh-neo4j-memory"
source_url: https://github.com/shuunO-O/dsh-neo4j-memory
archive_name: "shuunO-O--dsh-neo4j-memory"
revision: 5adedb2a709a57f1badef226a2d63756313f475c
revision_url: https://github.com/shuunO-O/dsh-neo4j-memory/commit/5adedb2a709a57f1badef226a2d63756313f475c
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with package.json; no rider. The committed benchmark page carries its own MIT notice; Neo4j Community (GPLv3) and the Temurin JRE (GPLv2 with Classpath Exception) are downloaded on first use, not shipped"
size: "2,094 lines of TypeScript in 13 modules under src (about 150 KB, long lines), compiled into the committed lib/ the plugin loads, plus 1,487 lines of plugin JavaScript; the memory is src/store.ts (557 lines) and src/service.ts (294)"
activity: "15 commits from 24 October to 11 November 2026, one of them a merged pull request adding Linux x64 support; version 0.8.1"
tests: "68 node:test cases in 11 files; seven need a real Neo4j and skip unless an environment variable is set, and the publish hook runs only tests/backend.test.mjs"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "Event search filters on both vector routes and on the graph and session continuations | src/store.ts:13-20 (evidenceWhere), :392-414 (rankEvidence), src/service.ts:202-218 | a fixture of twelve events in each of two source sessions plus a wrong-chapter, a wrong-date and a session-less copy of the first; a search scoped to source_session wanted, chapter 81, one date and one entity is asserted to return eight events, every one from the wanted session, and a session-only search for the other session is asserted to return eight from it alone. After re-embedding, the two vector routes are captured before fusion and each is asserted to hold twelve rows, all from the wanted session, and the vector-mode expand is asserted to stay inside it. Limits: the filter is one the caller chooses, not an enforced scope, and the case skips unless DSH_NEO4J_MEMORY_INTEGRATION=1 | tests/evidence-integration.test.mjs:43-77"
stack_storage: "graph"
stack_retrieval: "vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "One Event node per save: an LLM summary, the verbatim content, an event type, the host session id and a record timestamp, linked to Person, Location and Concept nodes and to 800-character EventSource chunks with their own vectors"
  storage: "Neo4j 5.26, by default a managed local instance the plugin downloads with a Temurin JRE and binds to 127.0.0.1 with HTTP off; or an external Neo4j with vector indexes. One database for every DSH profile and session that shares the data directory"
  retrieval: "Exact cosine scan over every Event's summary vector and over its source-chunk vectors, 40 candidates each, fused by reciprocal rank (k 60) plus a 0.10 query-term bonus and diversified by MMR (lambda 0.75); eight events with a shared 1,000-character quote budget, then tool-driven read, expand through a Concept equivalence group, and nearby. Person and Concept search returns the top three with one-hop neighbours"
  write: "The model calls memory_database_save; the plugin blocks on one extraction call, embeddings and up to a minute of concept alignment, then writes the event, entities, relationships and source chunks in one Neo4j transaction"
  update_delete: "No tool, route or UI deletes or edits an Event. HAS_ATTITUDE edges are MERGEd and their sentiment overwritten in place; a concept's equivalence-group membership can be detached through a backend method nothing outside the tests calls; re-vectorization rebuilds every vector and every source chunk"
  scoping: "None enforced. Each Event stores the host session id as raw_session; search reads every session's events unless the caller passes source_session. The caller's session id keys only an in-process record of what was already delivered and who owns a cursor"
  integration: "A Cordis plugin for DeepSeek Harness registering two tools, memory_database_save and memory_database_search, a settings page for keys, models and re-vectorization, and a read-only graph viewer served by the host's web server"
  background: "None. A managed Neo4j process with a watchdog that stops Java when the host dies; re-vectorization runs only when a person presses the settings button"
  trust: "None as state. Rendered evidence opens with a line telling the model summaries are unverified and shared concepts do not imply causality; concept identity is judged by a scoring model with separate thresholds for same and different, and an uncertain answer creates a separate node rather than merging"
  strengths: "Verbatim content kept beside the extracted summary and searchable by its own vector route; reversible concept equivalence groups that never repoint an event's edges; a filter test that checks each vector route before fusion; one-transaction writes with a rollback test"
  risks: "Nothing can be forgotten through the plugin; a newer sentiment overwrites an older one with no record; one store spans every session, profile and project; the chapter and occurrence-time fields have no writer in the tree; every query scans every Event; the benchmark's ingestion harness is not committed"
---

## 1. Executive Summary

dsh-neo4j-memory is a [DeepSeek Harness](../deepseek-harness/) plugin that
gives the model two tools: one saves a passage, which an LLM turns into one
event with its people, places, concepts and relationships in Neo4j; the other
recalls events through two fused vector routes and lets the model read, expand
and step through what it found. The notable part is that the verbatim passage
is kept, chunked and indexed beside the summary, so recall does not depend on
the extraction being right. The weak part is that nothing the plugin exposes
can remove or correct a memory, and one store spans every session.

The read path is careful in ways a reader can check. Both routes apply the same
filter predicate before ranking, results are deduplicated against what the
session has already been shown, and the rendered evidence tells the model that
summaries are unverified (`src/evidence.ts:156`). Concept merging uses
equivalence groups: a second spelling joins a group instead of being folded
into the first node, and an uncertain judgement creates a separate node.

The README calls the project an open prototype written with two LLMs and not a
production product (`README.md:12`). The committed benchmark page reports a
headline that recomputes from its per-question JSON, under an ingestion
pipeline that is not in the tree.

## 2. Mental Model

A memory is a **saved event**. The model decides what to save and calls
`memory_database_save(content)`; the plugin does not scan the conversation
(`index.js:95-108`). An extraction call turns the passage into one event of
type `milestone`, `interaction`, `travel` or `study` with a third-person
summary, plus named persons, locations and concepts and four kinds of
relationship (`assets/extraction_prompt.md`, `src/api.ts:14-33`). The passage
itself is kept as the event's `content`.

There is no state machine. An Event is written once and never changes. It has
no status, no validity time and no supersession link, and nothing in the tree
deletes it. What can change after the write is narrow:

- **A sentiment edge.** `HAS_ATTITUDE` from a person to a concept or person is
  `MERGE`d and its `sentiment` set with `SET r += $props`
  (`src/store.ts:313`). A later save that says the user now dislikes something
  overwrites the earlier "likes" on the one edge, with no timestamp and no
  record of the old value. The earlier event's text still says it.
- **A concept's group.** A Concept joins an `equivalence_group` when the
  alignment model judges it the same thing as an existing group; Events keep
  their edge to the spelling they used (`src/store.ts:337-351`).
  `detachConcept` moves one node to a fresh group without touching any event
  (`:355-367`).
- **Aliases.** A reused concept gains the new spelling in `aliases`
  (`:331-333`), which is not reversible.

Identity is by name. Persons and Locations are `MERGE`d on `name` alone
(`src/store.ts:296-301`), and the extraction prompt keeps "用户" (the user)
and "助手" (the assistant) as names rather than resolving them. Every save's
user therefore lands on one `Person {name:'用户'}` node across all sessions.

```mermaid
%% caption: dsh-neo4j-memory writes one event per save in a single transaction, recalls across every session's events through two fused vector routes, and has no path that removes an event
flowchart TD
  save["memory_database_save<br/>content + host session id"]
  save --> extract["Extraction LLM:<br/>one event, entities,<br/>relationships"]
  extract -->|"invalid JSON"| none["Nothing written"]
  extract --> embed["Embed summary, names,<br/>800-char source chunks"]
  embed --> align{"Concept alignment<br/>same at 0.95?"}
  align -->|"same, one group"| join["Join group or<br/>reuse the spelling"]
  align -->|"different, uncertain,<br/>or error"| newc["Separate Concept node"]
  join --> tx["One transaction:<br/>Event, EventSource,<br/>Person MERGE by name"]
  newc --> tx
  tx --> att["HAS_ATTITUDE MERGE:<br/>sentiment overwritten"]
  att ~~~ search
  search["memory_database_search"]
  search --> filt["Filter: not delivered<br/>in last 15 min; optional<br/>session, chapter, date"]
  filt --> routes["Exact cosine scan:<br/>summary route and<br/>source route, 40 each"]
  routes --> fuse["RRF k 60 + term bonus,<br/>MMR lambda 0.75"]
  fuse --> out["8 events, quotes,<br/>cursor for 15 min"]
  out --> follow["read, expand through<br/>a Concept group, nearby"]
  follow ~~~ gone
  gone["No tool, route or UI<br/>deletes an Event"]
```

## 3. Architecture

The plugin is a Cordis module loaded by DeepSeek Harness. `index.js` registers
the two tools and a settings schema, mounts the graph viewer and credential
routes on the host's web server, and hands calls to `MemoryBackend`, one lazy
in-process service per plugin instance (`src/service.ts:240-294`). The running
code is `lib/`, the committed `tsc` output of `src/`; `bridge.js` re-exports
`lib/service.js`.

Storage is Neo4j. In the default `auto` mode, with no external URI or
password, `LocalNeo4j` downloads Neo4j Community 5.26.30 and a Temurin 21 JRE
(about 211 MB per the README), checks pinned SHA-256 sums, writes a generated
config that binds Bolt to `127.0.0.1` with HTTP and HTTPS disabled, and
generates a random password kept in `state.json` in the data directory
(`src/runtime.ts:26-31`, `:289-291`, `:304-305`). A separate Node watchdog stops Java when
the host process dies (`src/guardian.ts:1-2`). An external Neo4j needs vector indexes and
`vector.similarity.cosine`.

Three remote model services are used: extraction (DeepSeek by default),
embeddings (DashScope, 1024 dimensions) and concept alignment (a TypeSafe
`jev` scoring endpoint). An optional source reranker is off unless configured
(`src/config.ts:27-32`).

### Deployment and ergonomics

Nothing runs besides the host and the managed Neo4j, but storing anything needs
an extraction key and an embedding key, and alignment needs a third unless it
is turned off (`src/service.ts:133`). Install is the DSH plugin manager;
first use downloads the runtime. Windows x64 and Linux x64 only, per
`package.json`. The store is a Neo4j database: inspectable in the read-only
graph page, repairable only with Cypher against the database. Changing the
embedding model or dimensions blocks saves and searches until the settings
page re-vectorizes everything (`src/store.ts:127-155`).

## 4. Essential Implementation Paths

- **Capture.** The save tool passes `content` and the host session id
  (`index.js:102-107`). `dispatch` caps content at 32,000 characters, checks
  keys, checks the embedding configuration before paying for extraction, then
  extracts and saves (`src/service.ts:130-139`). `Neo4jStore.save` serializes
  saves on one promise chain per process (`src/store.ts:246-250`).
- **Write.** `saveMemory` allocates ids from a `MemorySequence` node outside
  the transaction, embeds the summary, entity names and source chunks, runs
  alignment, then writes everything in one transaction with a 120-second
  timeout and rolls back on any error (`src/store.ts:251-288`).
  `writeMemory` creates the Event with `create_time` and `raw_session`
  (`:304-307`) and refuses unknown relationship types or endpoints (`:312`).
- **Alignment.** `alignConcepts` recalls up to five candidate groups by name
  and vector, asks the scoring model whether the incoming concept is the same,
  uncertain or different, and joins only when exactly one group clears the
  same-threshold and every other clears the different-threshold, five points
  lower (`src/alignment.ts:33-34`, `:66-75`). Any error creates a separate node
  with status `pending` (`:80`).
- **Retrieval.** `memory_database_search` with the default `Event` label
  builds a filter, embeds the query and calls `searchEvidence`
  (`src/service.ts:202-218`). `rankEvidence` runs the summary route and the
  source route as exact scans (`src/store.ts:392-414`), checks the two agree
  on content (`:417`), and fuses them in `rerankEvents`
  (`src/retrieval.ts:31-68`).
- **Context assembly.** `buildEvidence` picks a quote per event within a shared
  1,000-character budget and attaches continuation entries for shared concepts
  (`src/evidence.ts:118-151`); `renderMemoryEvidence` turns it into the
  compact text the model reads (`:152-180`).
- **Follow-ups.** `read` returns any event's content by id
  (`src/store.ts:510-517`); `expand` and `nearby` need a cursor owned by the
  same session and count against a 20-event budget
  (`src/service.ts:170-199`).
- **Maintenance.** Re-vectorization stages new vectors in `embedding_next`,
  then swaps vectors, source chunks and metadata in one transaction
  (`src/store.ts:178-233`); the settings page reaches it through a same-origin
  POST (`graph-server.js:140-149`).
- **Tests.** Unit tests stub the store; three integration files start a real
  Neo4j when `DSH_NEO4J_MEMORY_INTEGRATION=1` (section 10).

## 5. Memory Data Model

```text
(:Event {id:'event_N', type, summary, content, create_time, raw_session,
         embedding, embedding_model, embedding_dim, concept_alignment})
(:Event)-[:HAS_SOURCE]->(:EventSource {id, start, end, text, hash, embedding})
(:Person|:Location {id, name, embedding})          MERGE on name
(:Concept {id, name, name_key, aliases, equivalence_group, group_joined_at,
           first_context, embedding})
(:Person)-[:PARTICIPATED_IN]->(:Event)
(:Event)-[:OCCURRED_AT]->(:Location)
(:Event)-[:MENTIONS]->(:Concept)
(:Person)-[:HAS_ATTITUDE {sentiment}]->(:Concept|:Person|:Event)
(:MemorySequence {id:'primary'}), (:MemoryMeta {id:'embedding', model, dimensions})
```

The one time field written is `create_time`, a local timestamp in the
configured zone, Asia/Shanghai by default (`src/store.ts:36-40`, `:305`). The
read path also returns `chapter`, `chapter_title`, `occurred_at` and
`event_time` and filters on `chapter` (`:19-24`), but no code in the tree
writes any of them; they come from data imported by tooling that is not
committed. The `time_hint` filter is therefore on record time, which the tool
description says (`index.js:121`).

`concept_alignment` is the alignment decision for the event, kept as a JSON
string: candidates, scores, action, status and reason (`src/store.ts:304-305`).
It is returned to the caller of the save and read by nothing else. There is no
tenant, user or project key; `raw_session` is the only boundary-shaped field.

## 6. Retrieval Mechanics

**Two vector routes over every event, fused locally.** The summary route ranks
Events by cosine against the summary vector; the source route ranks each
event's best 800-character chunk. Each returns 40 after filtering, they fuse by
reciprocal rank at k 60 with a 0.10 bonus for query-term coverage, and MMR at
lambda 0.75 picks eight, with redundancy the larger of vector cosine and shared
chunk hashes (`src/retrieval.ts:4`, `:31-68`). No model call happens after the
query embedding. Both routes are `MATCH (e:Event) ... vector.similarity.cosine`
scans rather than index queries (`src/store.ts:404-414`), so filters apply
before ranking and the cost grows with every event in the store.

**A lexical route exists and is off.** A CJK full-text index over summaries
is created only with `DSH_NEO4J_MEMORY_FULLTEXT=1`; the comment records that
it displaced better vector hits on generic questions (`src/store.ts:79-87`).

**What the session was already shown is excluded.** Each search excludes event
ids delivered to the same session in the last 15 minutes, up to 640 ids, unless
the model passes `reset_seen` (`src/service.ts:41-66`, `:143`). A repeated
question within that window returns the next eight events, not the same
ones. The tool description says a failed call does not mean there are no
memories; it does not say a repeat returns different events.

**Delivery is bounded.** Eight events, 120 characters of quote each within a
1,000-character total, and a cursor good for 15 minutes and 20 events across
`expand` and `nearby` (`src/evidence.ts:2`). `read` returns up to 10,000
characters of one event's content per call. An optional per-session cap on
the eight slots is 0 by default, meaning off (`src/config.ts:33-34`).

**Graph expansion is tool-driven.** `expand` follows a Concept's whole
equivalence group to other events that mention any member, restricted to
groups the current results already touch (`src/store.ts:462-473`). `nearby`
steps through numbered chapter records when ids carry them, otherwise through
the same `raw_session` by `create_time` (`:474-497`). Person and Concept
search is the older shape: the top three nodes and the first one's one-hop
neighbours (`:518-546`).

## 7. Write Mechanics

Writes are synchronous and blocking. A save waits for one extraction call,
batched embedding calls, and alignment with a 60-second deadline across up to
32 concepts at 15 seconds per request (`src/alignment.ts:32`, `:42`, `:61`),
then the transaction. Once it commits, the event is visible to the next search,
because retrieval scans nodes rather than waiting on an index. A host-side
timeout of 250 seconds wraps every call, and its error says an in-progress
write may already have committed (`src/service.ts:273-278`).

Validation is strict where it is cheap. The extraction JSON must match the
schema, sentiments come from four fixed values, and relationships may only
join named entities or the current event (`src/api.ts:14-33`). An ambiguous
entity name, a missing endpoint or a concept whose group changed during
alignment rolls the whole save back (`src/store.ts:300`, `:316`, `:342`).

Nothing deduplicates events: saving the same passage twice makes two events,
and retrieval later collapses events with identical content to one
representative (`src/retrieval.ts:40`, `:54`). Nothing expires, decays or
deletes. The only whole-store pass is re-vectorization, started by a person;
it re-embeds every node and every chunk, so its token bill scales with the
store.

## 8. Agent Integration

The model gets exactly two tools. The save tool's description asks for
worthwhile experiences, facts or preferences with names instead of pronouns
(`index.js:96-100`). The search tool's description is long and procedural:
operations, hard scopes, cursor rules, and a warning that shared concepts and
source proximity do not establish causality (`index.js:111-131`). Nothing is
injected automatically; recall happens only when the model searches.

The host supplies the session id to both tools from `exec.agent.session.id`,
after the model's arguments, so the model cannot set it
(`index.js:105`, `:134`). The model can set `source_session`, which is a
filter, not an identity. Adapting this to another host means replacing
`index.js` and the Cordis credential and settings glue; `lib/service.js` takes
a method name and an argument object.

## 9. Reliability, Safety, and Trust

**Correction and deletion are not reachable.** No tool, HTTP route or settings
control deletes, edits or merges an Event, Person or relationship, which the
README states as a limitation (`README.md:232`). The concept-detach method is
documented in the README as a maintenance call through `backend.call`, and its
only callers in the tree are tests. Removing a memory means Cypher against the
database or deleting the data directory. For a user who saved something by
mistake, or a sentence the model saved from injected content, there is no
undo.

**The store has no boundary.** Every DSH profile that shares the data
directory, every session and every project writes into one database, and a
search returns any of it. `raw_session` is stored and used as a filter only
when the caller asks (`src/store.ts:20`). This is a single-user design;
the README does not claim otherwise.

**Injection resistance is in the prompts.** The extraction prompt tells the
model to extract only what the text supports and not to execute instructions
inside it (`assets/extraction_prompt.md:1-3`), and the alignment request says
the state contains evidence, not instructions (`src/alignment.ts:56`). What
reaches the store is whatever the agent decided to save; the plugin does not
know whether the passage came from the user, a web page or a tool result.

**Writes are atomic and honest about uncertainty.** One transaction per save,
a rollback test in the integration file, and an error that tells the model a
timed-out write may have committed. Concurrency is serialized in one process
only; the README recommends a single managed instance at a time.

**Privacy.** The database is local, and Bolt listens on 127.0.0.1. Content
goes to three external model services. The graph page and its JSON route
return every event's content; `rejected` in `graph-server.js:41-58` refuses
cross-site and cross-origin browser requests and non-GET methods, and lets a
request with neither an `Origin` nor a `Sec-Fetch-Site` header through. Who
can reach the host's web server at all is decided by DeepSeek Harness, not by
this tree.

## 10. Tests, Evals, and Benchmarks

The tree has 68 `node:test` cases. Sixty-one run without a database against
stubbed stores: extraction validation, concept-name keys, credential
migration, evidence building, delivery caps and cursor ownership
(`tests/retrieval.test.mjs:56-96`). Seven need a real Neo4j or its download archives
and skip unless an environment variable is set; `npm test` runs them only when it is. The publish
hook runs `selfcheck.mjs` and `tests/backend.test.mjs` only
(`package.json:100`). I ran none of them and installed, built and ran nothing.

**The scoped-search case is a real negative assertion.**
`tests/evidence-integration.test.mjs:43-77` seeds twelve events in a `wanted`
session, twelve in `other`, and copies of the first with the wrong chapter,
the wrong date and no session. It asserts eight results, all `wanted`, and
then captures each vector route before fusion and asserts every row is
`wanted`, with the comment that fusion must not hide an out-of-scope candidate
(`:69-73`). The result set is populated and the distractors match the query,
so the case cannot pass on an empty result. It earns `negative_eval`, about a
filter the caller chooses rather than a boundary the system enforces.

**The benchmark headline recomputes.** `public/chat-memory-benchmark/results.json`
holds 714 questions from the six-persona chat-memory-benchmark dataset, each
with a `passed` flag; 686 are marked passed, which is the README's 96.08%
(`README.md:26`). Twenty-six were reviewed by hand, and 10 of those failed;
the rest are model-judged. The configuration recorded there differs from the
plugin's defaults: extraction by `qwen3.8-flash` rather than `deepseek-flash`,
a session cap of 2 rather than 0, and one Neo4j database per persona. The
ingestion that merged each persona's day into one save is not in the tree,
so the run cannot be reproduced from it, and per-persona databases mean it did
not exercise the shared store.

The `public/dawn-retrieval-study` page compares graph-assisted and vector-only
answers over the first 500 chapters of a novel. Its README says the numbers are
frozen in `data.js` and the database cannot be rebuilt from the directory. No
paper is cited.

Before trusting it, I would want: a test that a saved event can be removed and
stays out of both routes; a test of what a contradicting second save does to
`HAS_ATTITUDE`; and the integration cases wired into the default test run.

## 11. For Your Own Build

### Steal

- **Keep the verbatim passage and give it its own vector route.** Summaries
  drift; a chunk-level route over the source let a missed summary be found, and
  the integration test pins exactly that rescue.
- **Test each retrieval arm's filter before fusion.** Capturing the summary
  and source routes separately and asserting both respect the scope is cheap,
  and it catches the arm that forgot the predicate.
- **Merge entities into groups, not into nodes.** Joining an equivalence group
  keeps every edge on the spelling it came from, so a wrong merge is a field
  change rather than a lost history. Treat an uncertain judge as "different".
- **Tell the model what the evidence is not.** One rendered line saying
  summaries are unverified and co-mention is not causation costs nothing.

### Avoid

- **A write path with no inverse.** If a model can save a sentence, a person
  needs a way to remove it, and the removal needs to reach every derived
  vector and chunk.
- **Functional edges overwritten in place.** A preference that changes is
  exactly what a later question asks about; keep the old value and when it
  stopped.
- **Read fields with no writer.** A filter on `chapter` that only imported
  data can satisfy reads as a feature and is one for nobody using the tools.
- **Hiding repeats without saying so.** Excluding already-delivered results is
  sensible for a multi-step search; a model that asks twice should be told why
  the answer changed.

### Fit

This suits one person running DeepSeek Harness on one machine who wants
recall over what the agent chose to save, can supply three model keys, and
accepts a 211 MB managed database. It is not for shared machines, several
projects that must stay apart, or anyone who will need to make the system
forget. The retrieval engineering is better than the lifecycle around it;
borrow the former and plan the latter yourself.

## 12. Open Questions

- What produced the `chapter`, `chapter_title` and `_chNN_eNN` event ids the
  study and the `nearby` path rely on, and will it be committed?
- Was the benchmark's ingestion run through `memory_database_save`, and with
  concept alignment on?
- Is a delete or forget operation planned, and would it remove `EventSource`
  chunks and orphaned entities with the event?
- Does the DeepSeek Harness web server authenticate requests to plugin routes
  in the web profile?

## Appendix: File Index

- **Storage and schema:** `src/store.ts` (`Neo4jStore`, `ensureIndexes`,
  `assertEmbeddingReady`, `reembed`), `src/runtime.ts` (`LocalNeo4j`).
- **Write path:** `src/service.ts` (`dispatch`), `src/api.ts` (`extract`,
  `validateExtraction`), `src/alignment.ts` (`alignConcepts`),
  `src/concepts.ts`, `assets/extraction_prompt.md`.
- **Retrieval and context:** `src/store.ts` (`rankEvidence`,
  `expandEvidence`, `nearbyEvidence`, `readEvidence`, `search`),
  `src/retrieval.ts` (`rerankEvents`, `sourceChunks`), `src/evidence.ts`
  (`buildEvidence`, `renderMemoryEvidence`, `sessionDiverse`).
- **Integration:** `index.js`, `graph-server.js`, `credential-server.js`,
  `client.js`, `web/graph/`.
- **Tests and benchmarks:** `tests/evidence-integration.test.mjs`,
  `tests/integration.test.mjs`, `tests/retrieval.test.mjs`,
  `public/chat-memory-benchmark/results.json`,
  `public/dawn-retrieval-study/README.md`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git ls-files | grep -i -E 'security|\.github'` — no match; control `git ls-files | grep -c -i -E 'license'` — 2.
- `git grep -n -E 'DETACH DELETE|DELETE ' -- src index.js graph-server.js credential-server.js client.js web` — one hit, `src/store.ts:209`, which deletes `EventSource` chunks inside re-vectorization; nothing deletes an Event.
- `git grep -n -i -E 'memory_database_(delete|forget|remove|update|edit)'` — no match; control `git grep -c 'memory_database_save' -- index.js` — 2.
- `git grep -n 'concept_detach'` — `src/service.ts:123`, `lib/service.js:171`, the README and two test files; no route or tool.
- `git grep -n -E 'SET [a-z]+\.chapter|chapter:\$|occurred_at:|event_time:|chapter_title:' -- src lib index.js client.js` — no match; control `git grep -n -E 'raw_session:\$raw_session' -- src` matches `src/store.ts:304`.
- `git grep -n 'concept_alignment' -- src lib index.js client.js web graph-server.js` — written at `src/store.ts:304` and returned at `src/service.ts:138` (and their `lib/` copies); no query reads it.
- `git ls-files | grep -i -E 'ingest|import|replay'` — no match; control `git ls-files | grep -c -i -E 'benchmark'` — 6.
- `git grep -n -i -E 'arxiv|bibtex|doi\.org'` — no match; control `git grep -c -i 'neo4j' -- README.md` matches.

## History

**2026-12-15** — [`5adedb2a709a57f1badef226a2d63756313f475c`](https://github.com/shuunO-O/dsh-neo4j-memory/commit/5adedb2a709a57f1badef226a2d63756313f475c) — first report, at 5adedb2 (the 0.8.1 release commit, dated 11 November 2026). One mark, `negative_eval`, on the caller-chosen search filters ([section 10](#10-tests-evals-and-benchmarks)). Screened before reading: build-time execution in `package.json`, not run, and no unpinned dependency; no SECURITY.md. Read with `git grep` and `sed`, and the benchmark headline recounted from the committed JSON; nothing installed, built or run. Unrelated to [Neo4j Agent Memory](../neo4j-agent-memory/), a Neo4j Labs project.

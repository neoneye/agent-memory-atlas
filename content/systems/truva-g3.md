---
title: "TruvaG3"
eyebrow: "A Go microagents framework whose per-user fact store is reconciled by a model and keyed on a user id on every read"
description: "A Go framework for Kubernetes-hosted agents with a per-user fact store, LLM-reconciled on every turn, beside domain-scoped episodic events and shared knowledge."
root: ../..
page_kind: system
source_name: "truvaagents/truva-g3"
source_url: https://github.com/truvaagents/truva-g3
archive_name: "truvaagents--truva-g3"
revision: 56bd4642786ac428c5fd5fba128d50dc466125ae
revision_url: https://github.com/truvaagents/truva-g3/commit/56bd4642786ac428c5fd5fba128d50dc466125ae
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE, with NOTICE reserving the TruvaG3 mark and naming one ODbL dataset bundled in an example; no rider"
size: "254,549 lines of Go in 750 non-test files, 131,820 of them outside examples/; the memory is memory/ (5,443 non-test lines), the memory interfaces in core/interfaces.go, and the hooks in orchestration/, chiefly user_memory_extraction.go (2,502 lines), user_memory_hooks.go (674) and memory_hooks.go (1,656)"
activity: "357 commits from 17 April to 12 December 2026, 310 under three spellings of Neelabh Tripathi's name and 47 by dependabot; version v0.7.1"
tests: "573 Go test files with 5,383 test functions across the tree, 22 files in memory/; the eight VectorUserMemory integration tests are TODO stubs that skip unconditionally"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "per-user facts and domain-scoped episodic events | memory/vector_user_memory.go:286-303, :357-361, :608-619, memory/stream_episodic.go:402-413, memory/episodic_query.go:107, memory/vector_shared_knowledge.go:268, :405-450 | Recall, RecallByCategory, ListFacts and every delete build their Qdrant filter from userIDFilter, a must-match on the user_id payload the writer sets from its own argument; episodic reads drop events through isVisible on the caller's domain and scope; shared knowledge is filtered to global or the caller's domain. The live readers are UserMemoryEnrichmentHook.BeforePlanning and MemoryEnrichmentHook.BeforePlanning. Limits: the user id is whatever the application puts in pctx.Metadata, and the in-memory backend partitions by a map key rather than filtering | memory/inmemory_user_memory_test.go:250-272, memory/stream_episodic_test.go:121-126"
  negative_eval: "user isolation, domain scope and correction | memory/inmemory_user_memory_test.go:250-272, memory/stream_episodic_test.go:88-136, orchestration/user_memory_hooks_test.go:355-382 | TestInMemoryUserMemory_UserIsolation seeds a fact under each of two users and asserts each recall returns exactly one result, its own; TestStreamEpisodicMemory_ScopeFiltering runs the production stream backend on miniredis and asserts another domain gets exactly one event, the global one, while the same domain with the agent name gets all three; TestUserMemoryExtractionHook_HandlesContradict asserts the contradicted fact is gone and the correction present. Limits: the user isolation case runs on the in-memory backend, and the Qdrant isolation test is a skipped TODO | memory/inmemory_user_memory_test.go:250-272"
stack_storage: "qdrant, redis, memory"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "Three kinds. A UserFact: one sentence about a user with a category, a source, a confidence and a lifetime. An AgentEvent: what an agent did to which entities, with outcome, scope and importance. A KnowledgeFragment: an LLM-written lesson from a finished execution or a reflection pass"
  storage: "Qdrant collection truvag3_user_memory, one point per fact keyed by fact id with user_id, namespace and category payload indexes, or an in-process map per user; Redis streams, sorted-set indexes and JSON values per domain for events, 60-day TTL; a Qdrant collection for shared knowledge"
  retrieval: "Before planning, five user-fact reads: identity from namespace universal, summaries, two per stable category, a dense query on the request, and universal facts; deduplicated, floored at confidence 0.3, budgeted 8 durable, 4 transient, 3 summary, 15 in all. Events newest-first by entity or domain; knowledge by dense search reweighted for recency and importance"
  write: "After synthesis, by default in a detached goroutine: an LLM extracts candidate facts, a rule policy drops task-funding facts, each candidate is compared with five neighbours and an LLM returns ADD, UPDATE, DUPLICATE or CONTRADICT; a one-sentence session summary is stored as a fact. Events are recorded after execution; knowledge after synthesis and by a 24-hour reflection job"
  update_delete: "UPDATE upserts under the target id the model names; CONTRADICT deletes the target with ForgetFact and writes a new point; transient facts are hidden from recall after 168 hours and never deleted; Forget, ForgetNamespace and ForgetFact are declared, and the only caller in the tree is the CONTRADICT branch; knowledge fragments have no delete"
  scoping: "User facts by user_id, applied on every Qdrant read, and by namespace; events by domain key prefix plus a scope check of private, shared_domain or global; knowledge by global or the caller's domain. The user id comes from request metadata the application sets"
  integration: "A Go library: BuildUserMemoryHooks returns a BeforePlanning and an AfterSynthesis hook for the orchestrator; BuildMemoryHooks adds event, knowledge and activity hooks; an example tool exposes events and knowledge read-only as capabilities"
  background: "Asynchronous fact extraction per turn, drained on Close; a reflection job every 24 hours turns week-old events into knowledge fragments; event compaction is implemented and has no caller"
  trust: "A source of explicit, inferred or derived and a confidence float, rendered into the prompt as a label; only a 0.3 floor filters. Nothing marks a fact as candidate or verified, and no person reviews a write"
  strengths: "A user key on every vector query and every delete; a typed reconciliation vocabulary with neighbours retrieved per candidate and one batched model call per turn; lifetimes that keep transient context out of the durable profile; prompt rules that refuse to credit the user with what only the assistant said"
  risks: "Correction is a model verdict followed by a hard delete before the new write; the identity read targets a namespace nothing writes; the retrieval weights option is stored and never applied; Forget has no route; the Qdrant tests are stubs; shared knowledge has no delete and no review"
---

## 1. Executive Summary

TruvaG3 is a Go framework for agents deployed as Kubernetes services that find
each other through a capability registry. Its memory has two halves. Per-user
facts are extracted and reconciled by a model after every turn, then recalled
under a user key before the next plan. Domain-scoped events and lessons are
shared between agents. The notable part is the user-fact pipeline: lifetimes,
typed reconciliation with neighbours, and prompt rules about whose words a fact
came from. The weak part is correction. A `CONTRADICT` verdict deletes the old
fact outright, and the read that is meant to carry identity looks in a
namespace nothing writes.

The framework is large and memory is one module of it. Everything else, from
the DAG planner to provider adapters and telemetry, was read only where it
touches memory. The project describes itself against a blog post on a
"microagents reference architecture", not a paper; no arXiv id, citation file
or BibTeX is in the tree.

## 2. Mental Model

**A user fact is a sentence a model extracted and another model admitted.**
After synthesis, the extractor reads the user's message and the assistant's
reply and returns facts with a category, a source of `explicit` or `inferred`,
and a confidence (`orchestration/user_memory_extraction.go:1242-1294`,
`:1347-1393`). Its rules say a name or decision that appears only in the
assistant's reply is not a user fact until the user confirms it (`:1246`).
A rule policy then drops task-funding statements (`:1575-1606`), and the
lifetime is set from the category: identity, preference, constraint and
relationship are `durable`, context is `transient`, and summaries are
`summary` (`core/interfaces.go:934-952`).

**Admission is a verdict against five neighbours.** Each candidate is compared
with the five nearest facts for the same user and namespace
(`orchestration/user_memory_extraction.go:497`). One batched model call returns
`ADD`, `UPDATE`, `DUPLICATE` or `CONTRADICT` per candidate, with a target fact id
(`:2319-2338`, `:2470-2499`). `ADD` writes a new point. `UPDATE` writes under the
target id the model returned, replacing the old text (`:2475-2480`). `CONTRADICT`
deletes the target with `ForgetFact` and writes the new fact under a new id
(`:609-614`, `:2481-2482`). Nothing records the verdict or the old value, and
the target id is not checked against the neighbour list before the delete.

**A fact stops being used in four ways.** It is overwritten by an `UPDATE`,
deleted by a `CONTRADICT`, aged out of recall when it is `transient` and older
than 168 hours (`memory/user_memory_backend.go:31`, `:142-153`), or falls under
the 0.3 confidence floor at read time
(`orchestration/user_memory_hooks.go:383-402`). An aged transient fact stays in
the store. The `correction` source a user's correction ought to carry is
declared and never produced: the extractor is called with `corrections` set to
`nil`, and its prompt offers only `explicit` and `inferred`
(`orchestration/user_memory_extraction.go:328`, `:1293`, `core/interfaces.go:894`).

**Events and lessons are records shared within a domain.** An `AgentEvent`
records what an agent did to which entities, and a `KnowledgeFragment` is a
lesson a model wrote from a finished execution
(`orchestration/knowledge_extraction_hook.go:200-215`). Neither carries a user.
Knowledge is stored `shared_domain` with no review and has no delete path.

```mermaid
%% caption: TruvaG3's user facts are admitted by a model verdict against five neighbours, corrected by a hard delete, and read back under the user key, except the identity read, which looks where nothing writes
flowchart TD
  turn["Turn ends:<br/>request and reply"] --> ext["Extractor LLM<br/>returns facts"]
  ext --> pol["Rule policy<br/>drops funding facts"]
  pol --> nb["Recall 5 neighbours<br/>same user, namespace"]
  nb --> rec{"Reconciler LLM<br/>one call per turn"}
  rec -->|"ADD"| add["New point,<br/>new uuid"]
  rec -->|"UPDATE"| upd["Upsert under the<br/>model's target id"]
  rec -->|"CONTRADICT"| del["ForgetFact target,<br/>then write new"]
  rec -->|"DUPLICATE"| dup["Nothing written"]
  add --> store["Qdrant point<br/>or in-process map"]
  upd --> store
  del --> store
  store --> read["Next turn: five reads<br/>filtered on user_id"]
  read --> uni["Identity read from<br/>'universal': no writer"]
  read --> prof["Floor 0.3, budgets,<br/>user_profile block"]
  prof --> plan["Planner and<br/>synthesizer prompts"]
  forget["Forget, ForgetNamespace:<br/>declared, no route"] -.-> store
```

## 3. Architecture

The repository is a Go workspace of seven modules. `core` defines the
interfaces, `memory` implements the backends, and `orchestration` holds the
pipeline hooks that call them (`memory/README.md`). The memory interfaces are
`UserMemory` and `UserMemoryAdmin` for per-user facts, and `EpisodicMemory`,
`SharedKnowledge`, `InvestigationCoordinator`, `MemoryReflector`,
`ActivityCoordinator` and `DigestCache` for shared memory
(`core/interfaces.go:555-578`, `:692-709`, `:960-995`).

Per-user facts live in a Qdrant collection, `truvag3_user_memory`, with keyword
indexes on `user_id`, `namespace`, `category` and `fact_id`
(`memory/vector_user_memory.go:68-72`, `:157-172`). The backend embeds each fact
itself through an injected `EmbeddingClient` (`:187-194`).
`NewUserMemoryBackend` picks Qdrant only when `TRUVAG3_VECTOR_DB_URL` is set and
an embedder is present. Otherwise, or when Qdrant is unreachable, it falls back
to `InMemoryUserMemory`, a map from user id to a slice capped at 1,000 facts
(`memory/user_memory_backend.go:66-117`, `memory/inmemory_user_memory.go:28-46`).

Shared memory runs on Redis and Qdrant. Events go to a per-domain stream with
sorted-set indexes by entity and agent and a JSON value per event, kept 60 days.
Global events are also written to a global stream
(`memory/stream_episodic.go:107-240`). Knowledge fragments go to a second Qdrant
collection (`memory/vector_shared_knowledge.go:109-200`).

Conversation history is a separate, session-scoped store with its own
compactor (`orchestration/conversation_history_processor.go`). That is
context-window management and this report does not cover it.

### Deployment and ergonomics

The intended deployment is a Kubernetes cluster with Redis or Valkey and
Qdrant, an embedding endpoint and an LLM provider. User memory runs with no
infrastructure on the in-memory fallback. That fallback recalls by
case-insensitive substring and loses everything on restart, and its own comment
says tests passing on it may fail on Qdrant
(`memory/inmemory_user_memory.go:16-27`). Extraction, reconciliation and the
session summary all need a model; with no AI client, extraction returns nothing
(`orchestration/user_memory_extraction.go:1299-1301`). The Qdrant store is not
readable by hand.

## 4. Essential Implementation Paths

- **Wiring.** `BuildUserMemoryHooks` returns an enrichment hook and an
  extraction hook. Extraction is asynchronous unless the caller passes
  `WithSynchronousExtraction` (`orchestration/user_memory_hook_builder.go:249-311`).
  The travel chat example wires it with namespace `travel`
  (`examples/travel-chat-agent/chat_agent.go:256-267`).
- **Capture.** `UserMemoryExtractionHook.AfterSynthesis` reads
  `pctx.Metadata["user_id"]` and normalises it. In asynchronous mode it runs
  `extractAndStore` in a goroutine on `context.WithoutCancel`
  (`orchestration/user_memory_extraction.go:236-271`).
- **Extraction and policy.** `DefaultUserFactExtractor.ExtractFacts` and
  `normalizeExtractedFact` (`:1298-1393`), then `expandCandidatesForStorage`
  splits mixed statements (`:1395-1438`). `DefaultUserFactPersistencePolicy`
  drops funding facts (`:1539-1545`).
- **Reconciliation.** Neighbours by `Recall(…, 5)` (`:497`), then
  `reconcileAll` with the batched `ReconcileBatch` and a per-candidate fallback
  (`:933-1145`, `:2354-2502`). `markRedundantDurableWrites` skips durable writes
  whose clause set is a subset of another in the same turn (`:1483-1536`).
- **Apply.** The switch at `:577-647`: `Remember` for `ADD` and `UPDATE`,
  `ForgetFact` then `Remember` for `CONTRADICT`. The summary fact follows
  (`:650-893`).
- **Storage.** `VectorUserMemory.Remember` embeds, keeps `use_count` from an
  existing point of the same id, and upserts (`memory/vector_user_memory.go:180-258`).
- **Retrieval.** `UserMemoryEnrichmentHook.BeforePlanning` runs five reads,
  dedups, selects and formats `<user_profile>` into
  `pctx.Enrichments` (`orchestration/user_memory_hooks.go:172-361`).
  The planner, synthesizer and prompt builder read it
  (`orchestration/orchestrator.go:3539`, `orchestration/synthesizer.go:360`).
- **Deletion.** `Forget`, `ForgetNamespace` and `ForgetFact` delete by filter
  with `user_id` always included (`memory/vector_user_memory.go:488-594`).
- **Shared memory.** `MemoryRecordHook.AfterExecution` records events with a
  scope from `determineEventScope` (`orchestration/memory_hooks.go:898`,
  `:1332-1339`). `MemoryEnrichmentHook.BeforePlanning` reads entity history and
  searches knowledge with the agent's domain (`:427`, `:543`, `:614`, `:627`).
  `KnowledgeExtractionHook` stores up to three lessons per execution
  (`orchestration/knowledge_extraction_hook.go:200-347`).
- **Background.** `ReflectionJob.RunOnce` calls `Reflect` and stores the
  fragments, and says in a comment that it deliberately does not call
  `Compact`, which deletes events (`memory/reflection_job.go:214-220`, `:350`,
  `:400`). The examples start it through `BuildReflectionJob`
  (`examples/devops-chat-agent/main.go:225`).

## 5. Memory Data Model

`UserFact` carries `FactID`, `UserID`, `Namespace`, `Category`, `Content`,
`Source`, `Confidence`, `CreatedAt`, `UpdatedAt` and a string map for metadata,
where `lifetime` lives (`core/interfaces.go:906-930`). The Qdrant payload adds
`use_count` and `last_used_at` (`memory/vector_user_memory.go:225-237`). The
struct's comment says supersession tracking "stays in the implementation"
(`core/interfaces.go:903-905`). No implementation in the tree tracks it.

Two temporal fields exist and neither is validity time. `CreatedAt` is set at
extraction and `UpdatedAt` at every write. Transient expiry and the recency
labels in the prompt both read `UpdatedAt`.

The namespace is an agent type such as `travel` or `devops`, with `universal`
as the shared one by convention (`core/interfaces.go:909`). Every extracted fact
is stamped with the hook's own namespace
(`orchestration/user_memory_extraction.go:419`, `:493`). So the
`universal` namespace the enrichment hook reads for identity has no writer in
the tree outside tests (recorded search 2).

`AgentEvent` has `Scope` of `private`, `shared_domain` or `global`, an
`Importance` of 1 to 10, a confidence and entity references
(`core/interfaces.go:481-528`). Its comment calls it "immutable once recorded —
append-only by design" (`:509`), and the same interface declares `DeleteEvents`
for compaction (`:576`). `KnowledgeFragment` carries `SourceEvents`, domain,
scope, importance and access counts (`:647-660`).

## 6. Retrieval Mechanics

User facts are read through five calls before planning
(`orchestration/user_memory_hooks.go:187-314`):

1. `RecallByCategory` for `identity` in namespace `universal`, up to 5.
2. `RecallByCategory` for `summary` in the agent's namespace, up to 3.
3. Up to two each of `constraint`, `preference` and `relationship` in the
   agent's namespace (`:365-378`).
4. A dense `Recall` on the request text in the agent's namespace, up to 15.
5. A dense `Recall` on the request in `universal`, up to 5.

Category reads scroll Qdrant ordered by `created_at` descending, with an
unsorted fallback when the range index is missing
(`memory/vector_user_memory.go:350-424`). Dense reads overfetch three times the
limit, drop aged transient facts, and truncate (`:262-344`). Results are
deduplicated by id and floored at confidence 0.3. Durable facts are then taken
first. Transient and summary facts enter only when a token of the request
appears in them (`orchestration/user_memory_hooks.go:404-535`).

The block is grouped by category. Durable facts carry a confidence band, and
transient and summary facts carry their age instead
(`:586-640`). The default budget is 15 facts per turn
(`:68-75`). The block is rebuilt for every request; where the prompt builder
places it relative to a provider's cached prefix was not traced.

`WithUserMemoryRetrievalWeights` stores recency, relevance and importance
weights in the builder's config, and nothing reads them
(`orchestration/user_memory_hook_builder.go:181-186`, `:261`). The test for the
option asserts the field was set (`orchestration/user_memory_hooks_test.go:1188-1195`).
The reconciler's `threshold` is commented "reserved for future"
(`orchestration/user_memory_extraction.go:2161`).

Shared knowledge is filtered to `global` or `shared_domain` of the caller's
domain, then reranked by a weighted sum of a 24-hour-half-life recency,
cosine relevance and importance (`memory/vector_shared_knowledge.go:268-325`,
`:590-600`). The weights apply to the top K Qdrant already chose.

## 7. Write Mechanics

The default preset writes off the response path. `AfterSynthesis` returns the
response and extraction runs in a goroutine the closer drains at shutdown
(`orchestration/user_memory_hook_builder.go:298-310`). A fact is retrievable
after three model calls and up to N neighbour searches: extraction,
reconciliation and the summary. Nothing in the tree measures the lag, and a
follow-up message sent within a few seconds may be planned without it.

The reconciler is the only conflict handling. The two prompts give one example
each: *"likes cricket"* to an `UPDATE`, *"window seats"* to *"aisle seats"* a
`CONTRADICT` (`orchestration/user_memory_extraction.go:2189-2192`). The model's
`target_fact_id` is used as given. On `UPDATE` it becomes the id of the write,
and on `CONTRADICT` it is the id deleted (`:2479`, `:612`). An empty id on
`UPDATE` writes a new fact. An unknown id on `CONTRADICT` deletes nothing and
adds the new fact beside the old one. The delete's error is discarded, and
it runs before the new write. If `Remember` then fails, the user loses both
values (`:609-634`).

A backend that does not implement `UserMemoryAdmin` skips the delete entirely
(`:611`), so both values survive. The session summary is stored every turn as a
`summary` fact with source `derived` and confidence 0.80 (`:771-779`).

Events are written after execution, summarised per step by a model when the
builder has an AI client (`orchestration/memory_hook_builder.go:291-317`).
Lessons are written after synthesis by one model call that may return up to
three fragments. Each is embedded and stored `shared_domain` with
the request id as its only source (`orchestration/knowledge_extraction_hook.go:200-347`).
The reflection job reads week-old events every 24 hours and stores the
fragments a model derives from them (`memory/reflection_job.go:37-38`, `:350-400`).

## 8. Agent Integration

The agent has no memory verb. Memory is injected by hooks around the
orchestrator: user facts and events before planning, writes after execution
and synthesis. The model never decides what is stored except through the
extraction, reconciliation and lesson prompts. An example tool,
`agentic-memory-tool`, exposes `query_events`, `query_knowledge` and
`query_investigations` as read-only capabilities other agents can call
(`examples/agentic-memory-tool/memory_tool.go:129-215`).

Identity is the application's. Both user hooks read `pctx.Metadata["user_id"]`
and skip when it is absent
(`orchestration/user_memory_hooks.go:173-176`). The user guide says it
typically comes from a header, a JWT claim or a session store
(`docs/memory-and-chat/AGENT_MEMORY_USER_GUIDE.md:1031`). The travel example
lowercases it at the edge and in the hooks, so recall and storage agree
(`examples/travel-chat-agent/handlers.go:332-340`,
`orchestration/user_memory_hook_builder.go:162-178`).

## 9. Reliability, Safety, and Trust

**Correction cannot be reviewed or undone.** A `CONTRADICT` leaves no record of
the old value, of the verdict, or of the turn that caused it. The LLM debug
store does record `operation=… target=…` per candidate
(`orchestration/user_memory_extraction.go:549-571`). It is a debugging trace
with a 72-hour default TTL (`orchestration/llm_debug_store.go:295-300`). It is
not a mutation log, and `audit_log` is withheld. Nothing keyed on a rejected
value stops the next turn from re-extracting it, so `tombstone` is withheld.

**Trust is a label, not a state.** `Source` has four declared values, of which
the pipeline produces three (`core/interfaces.go:890-897`, recorded search 7).
It is printed beside each fact in the profile. No read filters on it. The only
filter is the 0.3 confidence floor, and extracted facts default to 0.70
(`orchestration/user_memory_extraction.go:1375-1378`). `trust_state` is
withheld. Lifetimes are scheduling, not epistemic status.

**No person reviews a write.** No memory write in the user-fact, event or
knowledge paths waits for anyone (recorded search 10). The registry viewer
displays the per-request memory interactions and edits nothing
(`examples/registry-viewer-app/execution_detail.go:454-455`). `human_review` is
withheld.

**Deletion is declared, not offered.** `Forget` is documented as GDPR
erasure with "no residual data in indexes, embeddings, or caches"
(`core/interfaces.go:974-976`). The only caller of any forget method outside
tests is the `CONTRADICT` branch (recorded search 1). No HTTP route or tool in
the tree reaches `Forget`. Lessons derived from a user's requests sit in shared
knowledge with no user key and no delete (recorded search 8).

**Lessons are shared and unreviewed.** A fragment written from one execution
is searched by every agent in the domain before its next plan
(`orchestration/memory_hooks.go:614-627`). Its only provenance is a request id.

**Other limits.** Access tracking increments `use_count` by read-modify-write
in a detached goroutine, so concurrent reads lose counts
(`memory/vector_user_memory.go:636-657`). Recall fails open, so an embedding
outage removes the profile silently (`:274-284`). Event compaction, which
deletes events into digests, is implemented and has no caller
(`memory/reflector.go:314-457`, recorded search 6).

## 10. Tests, Evals, and Benchmarks

The tree commits 573 test files, and the memory-relevant ones are thorough on
the in-memory backend and the hooks. CI runs the framework tests through
`scripts/framework-ci.sh test` (`.github/workflows/ci.yml:89`). I ran nothing.

The negative assertions that earn `negative_eval` are populated and can fail.
`TestInMemoryUserMemory_UserIsolation` stores one fact under each of two users
and asserts each recall returns exactly one, its own
(`memory/inmemory_user_memory_test.go:250-272`).
`TestStreamEpisodicMemory_ScopeFiltering` records a global, a shared and a
private event on the production stream backend over miniredis. It asserts
another domain sees exactly one, the global one, and the owning domain sees two
(`memory/stream_episodic_test.go:88-136`). `TestUserMemoryExtractionHook_HandlesContradict`
asserts the contradicted *"window seats"* fact is gone and the correction
present, with a stub reconciler in place of the model
(`orchestration/user_memory_hooks_test.go:355-382`).

The gaps are at the production store. All eight `VectorUserMemory` integration
tests are TODO stubs. `skipIfNoQdrant` calls `t.Skip` without checking for
Qdrant (`memory/vector_user_memory_test.go:22-25`, `:27-65`). So user isolation,
`Forget` and `ForgetFact`'s user scoping are untested where they run in
production. The shared-knowledge scope test checks the filter's shape
(`memory/vector_shared_knowledge_test.go:151-158`). No committed case runs the
real reconciler or the real extractor, and no benchmark or retrieval-quality
eval is in the tree.

## 11. For Your Own Build

### Steal

- **Put the user key in one filter builder that every read and delete starts
  from.** `userIDFilter` is the first condition of every query, and
  `ForgetFact` deletes by user and id rather than by point id.
- **Give a fact a lifetime separate from its category**, and let transient
  facts age out of recall on a clock while durable ones do not.
- **Tell the extractor whose words count.** A name that appears only in the
  assistant's reply is not the user's until the user confirms it.
- **Batch reconciliation per turn, with neighbours retrieved per candidate**,
  and fall back to one call per candidate when the batch does not parse.

### Avoid

- **Deleting the old value before the new one is written.** Write the
  correction first, then mark the old fact superseded, and keep the old text.
- **Taking a model's target id as an address.** Check it against the neighbour
  list the model was shown.
- **Reading a namespace no writer fills.** A convention for a shared namespace
  needs a writer, or the read always returns nothing.
- **An option whose test only checks that it was stored.** Assert the effect on
  a ranking.
- **Integration tests that skip unconditionally.** They read as coverage in the
  file list.

### Fit

This suits a team already running agents on Kubernetes with Redis and Qdrant
that wants per-user personalisation with little code. It assumes a trusted
caller supplies the user id. It also assumes that a model's verdict is good
enough to correct a fact with no trace, which is acceptable for preferences
and not for anything a user may later dispute. Anyone who must honour erasure
needs to build the route, and to extend it to shared knowledge.

## 12. Open Questions

- Is `universal` meant to be written by a second hook, or should identity facts
  be stamped `universal` at extraction?
- Is `CONTRADICT` meant to keep the old value, as the struct comment about
  supersession tracking implies?
- Will the Qdrant integration tests be implemented, and will they run in CI
  against a service container?
- Is `MemoryCompactor` meant to be wired, given the reflection job's comment
  that compaction would delete what reflection reads?

## Appendix: File Index

- **Interfaces:** `core/interfaces.go` (`MemoryScope`, `AgentEvent`,
  `EpisodicMemory`, `KnowledgeFragment`, `SharedKnowledge`, `MemoryReflector`,
  `FactSource`, `UserFact`, `EffectiveUserFactLifetime`, `UserMemory`,
  `UserMemoryAdmin`).
- **User-fact storage:** `memory/vector_user_memory.go`,
  `memory/inmemory_user_memory.go`, `memory/user_memory_backend.go`.
- **User-fact hooks:** `orchestration/user_memory_hook_builder.go`,
  `orchestration/user_memory_hooks.go`, `orchestration/user_memory_extraction.go`.
- **Shared memory:** `memory/stream_episodic.go`, `memory/episodic_query.go`,
  `memory/vector_shared_knowledge.go`, `memory/reflector.go`,
  `memory/reflection_job.go`, `orchestration/memory_hooks.go`,
  `orchestration/memory_hook_builder.go`,
  `orchestration/knowledge_extraction_hook.go`,
  `orchestration/memory_compaction.go`.
- **Example wiring:** `examples/travel-chat-agent/chat_agent.go`,
  `examples/agentic-memory-tool/memory_tool.go`.
- **Tests:** `memory/inmemory_user_memory_test.go`,
  `memory/vector_user_memory_test.go`, `memory/stream_episodic_test.go`,
  `orchestration/user_memory_hooks_test.go`.

Not read: `ai/`, `telemetry/`, `resilience/`, the planner, DAG executor and
most of the 169 non-test files in `orchestration/`, the conversation-history
processor, activity coordination, the digest cache, the investigation
coordinator beyond its interface, the docs site, and most test files and
examples.

### Recorded searches

Run at the pinned revision from the tree root. Each pattern was first checked
against a term it ought to match.

1. `git grep -n -E 'ForgetFact|ForgetNamespace|Forget\(|ListFacts' -- '*.go' ':!*_test.go'` — 11 hits in `core/interfaces.go` (declarations and no-ops). The implementations take 7 in `memory/inmemory_user_memory.go` and 8 in `memory/vector_user_memory.go`, and there is one caller, `orchestration/user_memory_extraction.go:612`.
2. `git grep -n '"universal"' -- '*.go' ':!*_test.go'` — a comment at `core/interfaces.go:909`, and in `orchestration/user_memory_hooks.go` two reads (`:196`, `:299`), two span attributes (`:192`, `:296`) and a guard (`:366`); no write. Test files write it.
3. `git grep -n 'retrievalWeights' -- '*.go' ':!*_test.go'` — in `orchestration/user_memory_hook_builder.go`, only `:102`, `:183`, `:261`; the shared-memory builder passes its own at `orchestration/memory_hook_builder.go:267`.
4. `git grep -n 'UpdateImportance(' -- '*.go' ':!*_test.go'` — the interface, a mock, a no-op and the Qdrant implementation; no caller.
5. `git grep -n 'ImportanceThreshold' -- '*.go' ':!*_test.go'` — the field at `core/interfaces.go:715` and a log attribute at `orchestration/memory_compaction.go:205`.
6. `git grep -n -E 'RunCompaction\(|NewMemoryCompactor\(' -- '*.go' ':!*_test.go'` — the definitions and a comment at `core/config.go:274`; `git grep -n -E 'DeleteEvents\(' -- '*.go' ':!*_test.go'` — implementations and one caller, `memory/reflector.go:436`, inside `Compact`.
7. `git grep -n -E 'SourceCorrection|SourceDerived' -- '*.go' ':!*_test.go'` — the constants and one producer of `SourceDerived`, `orchestration/user_memory_extraction.go:776`; nothing produces `SourceCorrection`.
8. `git grep -n -E 'pointsClient.Delete' -- '*.go'` — three hits, all in `memory/vector_user_memory.go`; none in `memory/vector_shared_knowledge.go`.
9. `git grep -n -i -E 'tombstone|rejected' -- memory 'orchestration/user_memory*.go' core/interfaces.go` — test names, documentation and the private-scope rejection; no record of a rejected value.
10. `git grep -n -i -E 'approv' -- memory 'orchestration/user_memory*.go' orchestration/memory_hooks.go orchestration/knowledge_extraction_hook.go` — no match; control `git grep -c -i 'approv' -- examples/agent-with-human-approval` matches.
11. `git grep -n -i -E 'valid_from|valid_to|validfrom|valid_until' -- memory core/interfaces.go 'orchestration/*memory*.go'` — no match; control `git grep -c -i 'updated_at' -- memory/vector_user_memory.go` matches.
12. `git grep -n -E 'skipIfNoQdrant\(t\)$' -- memory/vector_user_memory_test.go | wc -l` — 8.

## History

**2026-12-15** — [`56bd4642786ac428c5fd5fba128d50dc466125ae`](https://github.com/truvaagents/truva-g3/commit/56bd4642786ac428c5fd5fba128d50dc466125ae) — first report, at 56bd464 (a documentation commit after the v0.7.1 release, dated 12 December 2026). Two marks, `scope_enforced` and `negative_eval` ([section 10](#10-tests-evals-and-benchmarks)). Screened before reading: one opt-in hook directory, `.githooks/`, one Makefile in an example that runs at build, and every `go.mod` and `go.sum` inside the cooldown. Read with `git grep` and `sed`; nothing installed, built or run.

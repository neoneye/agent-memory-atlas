---
title: Recoverable Background Work
eyebrow: Pattern · Reliability
description: Preserve inputs and checkpoints so extraction, consolidation, embedding, and indexing failures become retryable work instead of silent memory loss.
root: ../..
page_kind: pattern
stance: reporting
---

## Intent

Move expensive memory processing out of the interaction path without losing the information when a worker, model provider, parser, or write fails.

## The problem

Automatic memory capture is often asynchronous. The interactive request succeeds, but a later extraction call times out or a worker crashes between writing chunks and updating indexes. If the raw input or job state is ephemeral, the session appears remembered while its durable memory is incomplete.

## The pattern

Persist work before acknowledging it:

```mermaid
%% caption: the input is durable before the job runs and the output and checkpoint land atomically, so a failure retains the input for a bounded retry rather than losing it
flowchart TD
    A["Capture input"] --> B["Durable inbox / event"]
    B --> C["Idempotent job"]
    C --> D{"Processing succeeds?"}
    D -- "Yes" --> E["Atomic output + checkpoint"]
    D -- "No" --> F["Failure record + retained input"]
    F --> G["Bounded retry or operator review"]
    G --> C
```

Jobs carry stable IDs, input hashes, processor versions, attempt counts, and checkpoints. Outputs use deterministic identities or transactional upserts so retrying cannot duplicate memories. Poison inputs move to a reviewable dead-letter state rather than retrying forever.

For lossy extraction, retain a fenced raw fallback that can be redistilled after the provider or schema is repaired.

## Why it works

The interaction path stays responsive while the system gains at-least-once processing without accepting duplicate durable state. Operators can distinguish delayed memory from lost memory and can replay work after model or embedding upgrades.

## Tradeoffs

Queues and checkpoints add operational machinery and eventual consistency. Retained inputs may contain sensitive transcripts. Retry storms can amplify provider failures. Idempotency is difficult when one job writes several stores that lack a shared transaction.

Expose freshness to callers; do not make asynchronous derivation look immediately consistent.

**The failure this pattern does not cover is the job that succeeds and starves
the write path.** Recoverability protects work that fails; it says nothing about
a maintenance pass that shares one deadline with capture and runs first. A
drain bounded by item count rather than by time can spend the whole budget on a
full backlog and abort the capture it was meant to serve, with every queued item
intact. The rule is ordering, not durability: **a maintenance pass and the
write path it serves must not share one budget, and where they must, the write
path goes first and maintenance takes the remainder**, inside a loop that
honours a deadline and reports that it stopped early.
[PLUR1BUS](../../systems/plur1bus/) keeps the two apart: capture is queued per
agent and runs after the turn ends, and embeddings go to
`embedding-queue.jsonl`, drained by a cron — so a memory can be lexically
retrievable before it is vector-retrievable, which is the freshness gap that
separation costs.

## Cost to adopt

**Build:** durable input records, an explicit job state, idempotent processing,
and a dead-letter path with something that actually looks at it.

**Forces elsewhere:** idempotency is the expensive requirement — every extractor
and consolidator needs a stable key so a retry does not duplicate. Retrofitting
that is harder than building it in.

**Ongoing:** a queue is an operational surface. It needs monitoring, and a
dead-letter path nobody reads is the same as no dead-letter path.

**Skip it if** capture is synchronous and cheap. The pattern exists to protect
work that happens away from the user.

## Seen in the atlas

### Read these first

- [nanobot](../../systems/nanobot/) — the cheapest correct form: a consumption cursor over an append-only archive that advances only when the run completes, so failed work is simply read again.
- [Claude-Mem](../../systems/claude-mem/) — the durable hook queue: canonical SQLite before acknowledgement, failures returned to pending, the vector index a best-effort projection.
- [marm-memory](../../systems/marm-memory/) — the outbox in the memory row's own transaction, so a memory cannot exist without its indexing task.
- [Heimdall](../../systems/heimdall/) — idempotency by taking the payload out of the job: a queued path is a hint to recompute, and the projection lands before the journal row.
- [SESA](../../systems/sesa/) — the counterexample: the failure queue is cleared before the remote call that was meant to consume it.

### Every instance

[nanobot](../../systems/nanobot/) contributes the cheapest correct mechanism on
this page, and it is worth trying before any retry queue. Its `Dream`
consolidation runs against an append-only archive tracked by a **consumption
cursor**, and `MemoryStore.dream_run_completed` advances that cursor only when
the run's stop reason is `completed`. A run that ends on `error`, `tool_error`,
`max_iterations` or `cancelled` **does not advance the cursor** — so the
material is simply reprocessed next time. No retry queue, no
dead-letter table, no partial state to reconcile: the work is not recorded as
done, so it is not done.

The producer/consumer split is what makes this safe. `.cursor` marks how far the
Consolidator has written; `.dream_cursor` marks how far Dream has read. A slow or
failing consumer never blocks the producer and never silently skips material.

[Magic Context](../../systems/magic-context/) reached the same conclusion from
the opposite direction, and its code records the lesson: an earlier version used
a **global commit watermark with all-or-nothing coverage**, reworked to
per-memory `verified_at` so that "partial progress STICKS: a timed-out verify
banks the memories it checked; the next run skips them and continues (the
cold-start trap is gone)." Global watermarks make partial progress worthless.

[Claude-Mem](../../systems/claude-mem/) is the durable hook-queue example:
failures return claimed work to pending, canonical SQLite precedes
acknowledgement, and Chroma sync is a best-effort projection.

[Daimon](../../systems/daimon/) adds the part this pattern usually leaves to the
operator: a **classifier over the capture log, and a command that shows it**.
Every spawn and every result line is appended to one log, and a fold reduces it
per session into outstanding failures, hung children, and retry-exhausted cases —
which `daimon status` reports honestly, including crashes, and `daimon heal`
re-drives. Liveness is decided by a heartbeat the child touches at every chunk
and merge rather than by wall-clock, so a genuinely slow extraction is not
mistaken for a dead one. Retries are capped at one per session with an explicit
`--force` override, and the reasoning is recorded: the cap bounds token burn on
a permanently bad transcript.

Its recovery unit is the interesting choice. Chunk extractions are cached by
content under an explicit version key, so a heal, a merge failure, or simply a
transcript that grew re-pays only for the chunks that changed. The cache key is
deliberately separate from the prompt version — wording edits keep the cache
warm, semantic changes rotate it — which is the distinction between versioning
your *output format* and versioning your *unit of work*.
[Cognee](../../systems/cognee/) stamps artifacts with pipeline provenance, rolls
failed runs back, and recovers stale non-terminal runs at startup.
[llm-wiki-memory](../../systems/llm-wiki-memory/) retains failed inputs for
redistillation. [Hindsight](../../systems/hindsight/) queues consolidation with
capped exponential backoff and per-bank dedup.
[Redis Agent Memory Server](../../systems/redis-agent-memory-server/) debounces
and defers extraction, so a failure delays work rather than losing it.
[Mastra](../../systems/mastra-observational-memory/) persists buffers with
durable range markers before activation.
[Basic Memory](../../systems/basic-memory/) rebuilds projections through startup
reconciliation.

[Heimdall](../../systems/heimdall/) contributes the strongest form of the
idempotency this pattern asks for, by removing the payload from the job. Its
queue rows hold a path and nothing else: *"A queued path is a hint that SOMETHING
changed, never a description of what."* The worker reads that file from disk and
makes the graph match it, so a duplicated hint costs one hash comparison, a
missing hint is caught by a periodic audit that compares the journal against the
filesystem, and a *wrong* hint is harmless — there is no verb in it to be wrong
about. The design it replaced is the one this page is usually written against: an
agent hook that regex-parsed `mv` and `rm` out of tool output and issued deletes
directly, which the repository's own post-mortem says could not see a `git
checkout`, raced when two hooks ran at once, and *"wrote WRONG data, because the
command text was treated as the description of what changed."*

Two of its orderings are worth copying verbatim. The projection is written
**before** the journal row is committed, argued as: a crash between them leaves
the path dirty and it is redone, whereas the reverse order *"could mark a path
clean that was never projected, which is the one failure we cannot detect
later."* And errors dequeue rather than retry — an unreadable file and a
downed backend each drop out of the queue with the prior journal row left
untouched, so a poison row cannot starve the drain; the tests fail the run if the
loop spins more than five rounds. The gap it leaves is on this page's other axis:
the journal is declared authoritative over the graph, and nothing ever compares
the two, so a projection deleted by the system's own read path leaves an id in
the journal that no audit will ever question.

[SESA](../../systems/sesa/) is the compact counterexample, and the mistake is
three lines long. `maybe_apply_updates` snapshots the pending-failure queue,
**clears it**, releases the lock, and only then calls a remote judge model to
turn those failures into skill cards. The whole call is wrapped in a `try` that
logs the exception and returns `{'error': ...}`, so one judge timeout discards up
to three hundred failed rollouts — each of which cost a full multi-turn search
rollout to produce. The queue is also a `deque(maxlen=300)` that silently drops
its oldest entry when full, immediately before a priority function that tries to
pick the *most informative* failures from whatever survived. The cheapest fix on
this page applies exactly: advance the cursor after the work lands, not before it
starts.

[repowise](../../systems/repowise/) shows the loss this page is about happening
without a crash, which is the case a resumable-worker design does not cover. Its
incremental pipeline built the health analyzer without a coverage map, so every
changed file was scored as though coverage had never been ingested — and the
partial writer then upserted the whole row, *"overwriting the stored
`line_coverage_pct` with NULL for exactly the files that just changed — eroding
coverage one file per update, starting with files under active development."*

Nothing failed. Every pass completed, and each one destroyed a field it had no
input for. Two properties make it worth naming as a shape rather than a bug.
**An incremental writer that reconstructs a record from partial inputs and
upserts it will null whatever those inputs did not cover** — the write path
cannot tell "no coverage exists" from "coverage was not loaded this time". And
**the loss is biased toward the records that matter most**, because an
incremental pass by definition runs on what changed, so the fields that vanish
are the ones attached to the files someone is actively working on.

The fix is the general one: load the persisted values before re-scoring, and when
the store is unreadable return an empty map so the analyzer scores *without*
coverage rather than against a false zero. Any background pass that upserts a
full row from a partial computation needs the same question asked of it — which
columns does this pass have no input for, and what happens to them.

[Janus-Graph](../../systems/janus-graph/) builds almost every piece of this pattern and shows two failures it cannot see. The input is durable before extraction — an `add_episode` is one SQLite insert and payloads are kept after `done` — and the sweep has a reaper for stuck rows, an attempt cap and a dead-letter table with a replay verb. But a schema-repair wrapper between the model and Graphiti answers a malformed item with an empty list, so the job *succeeds* with nothing extracted and is marked done, and nothing distinguishes an empty success from a real one. And the nightly run labelled DLQ auto-repair requeues up to a hundred dead-lettered episodes per run without resetting its attempt count or closing its dead-letter row, so a poison input costs one model pass a night indefinitely. A dead-letter path that re-feeds itself is as unread as one nobody opens.

[RushDB](../../systems/rushdb/) has the failure this pattern exists to prevent, in one line. A record write is synchronous, then the embedding work is queued fire-and-forget with an empty catch at all three write paths. The once-a-minute backfill only ever reads indexes already flagged pending, so a rejected mark is not retried, not logged and not reconciled — the record is stored, queryable by `where`, and permanently invisible to semantic recall. The contract package's bounded in-process cache of recent episodes papers over the ordinary one-minute lag and dies with the process, and it holds episodes only, so a newly written fact is unrecallable until the cron catches up.

[marm-memory](../../systems/marm-memory/)'s concept indexer is the outbox done the way this page asks. The enqueue runs inside the memory row's own `BEGIN IMMEDIATE`, so a memory cannot exist without an indexing task and a process killed mid-extraction loses nothing — the task is a row with a lease token, a lease expiry, an attempt counter and a last-error column, parked after three failures rather than dropped. Two details are worth lifting. The aggregate counters are deliberately not the settle signal: the build takes an outcomes dict as an out-parameter because *"a build in which every extraction failed returns success with zeros, and a caller settling queue tasks on that would delete work it promised to retry."* And because the HTTP and STDIO servers are separate processes each running their own worker, the mutual exclusion is a leased row in the database rather than an in-process lock — released when the engine call returns rather than when the awaiting task is cancelled, since cancelling the await leaves the thread writing.

[create-context-graph](../../systems/create-context-graph/) ships this pattern *into generated projects* rather than running it itself, and its version is the resumable cursor plus the piece most omit. The generated importer keeps each connector's cursor in a local dict through the whole run and writes it to disk only when nothing failed — a fetch error, an ingest failure, anything — so a partial import leaves the window re-fetchable instead of silently skipped. Under it sits the retry queue: every failed entity, message or trace call appends a typed record to a JSONL deadletter, and a retry flag reconstructs a minimal payload from those lines and drives it through the same write path. The detail worth copying is the ordering — the retry renames the file aside *before* replaying, so a retry that fails again writes a fresh deadletter without having destroyed the old records. What the design does not protect is the graph itself: a crash mid-ingest leaves a half-populated store with no marker saying so, and on the default hosted backend there is no delete endpoint with which to clean it.

[second-brain (LindaHaviv)](../../systems/lindahaviv-second-brain/) guards the deletion that follows consolidation rather than the consolidation itself. `scripts/memory_expire.py` rotates raw runs and dialogue turns after 90 days only when the newest consolidated fact is at most seven days old, and fails the sync step loudly otherwise, so a silently broken distiller cannot let undistilled rows expire. The consolidation it protects is the counterexample: each run deletes every fact and inserts the model's answer in one transaction, so a failed call is recoverable and a successful short answer is not.

**[Tigerless agent-memory](../../systems/tigerless-agent-memory/) runs the cursor version with two watermarks per session.** A boundary hook appends the raw increment to `archive/sessions/` and advances `consumed` (`adapters/capture.py:31-44`). The detached distiller advances `distilled` only after a batch's operations are applied, and an executor failure raises before that, so the batch is read again at the next boundary (`core/distill.py:54-97`). Operations refused twice wait in `.state/pending` for the session's next boundary. Two gaps remain. The pending file is unlinked before its operations are re-applied, so a failure in the repair round loses them behind an advanced watermark. No lock spans a distillation, so two boundary hooks close together process the same backlog.

**[Resonant](../../systems/resonant/) advances its digest cursor on one path out of two.** The Scribe keeps `(digest.last_thread_id, digest.last_sequence)` and, when the daily thread has rolled over, flushes the old thread's tail into the previous day's Markdown file before reading the new day (`packages/backend/src/services/digest.ts:202-213`). The flush writes no cursor. Only the main path does, and it returns early below five new messages (`:215-218`, `:267-268`). So until the new day reaches five, every 30-minute tick re-reads the same tail, pays for another Haiku call and appends the same block again. **A side path that consumes input must advance the cursor itself, in the same step.**

**[Remembra](../../systems/remembra/) runs a background pass that fails on every item and reports nothing done.** The sleep-time worker is on by default every six hours, and its dedup pass calls `self.qdrant.search(embedding=..., threshold=...)` against a method whose parameters are `query_vector` and `score_threshold` (`src/remembra/services/sleep_time.py:345-350`, `src/remembra/storage/qdrant.py:454-466`). Each `TypeError` is caught per memory and logged at debug, so the report says zero duplicates merged. The tests use a fake whose `search(self, **_)` accepts anything, and a real-store test asserts every point survives the default run, which holds because the search raises. **A per-item except needs a failure count in the run report, or a dead pass reads as an idle one.**

**[Elephantasm](../../systems/elephantasm-core/) derives its synthesis cursor from the output table.** Collection keeps events whose client-supplied `occurred_at` is later than the newest memory's `created_at` (`app/workflows/memory_synthesis/nodes/event_collection.py:37-38`, `app/domain/event_operations.py:248-285`). The Dreamer's merges and splits and a manual `POST /memories` also insert memories stamped now. Each one moves the cursor past events that were pending, and nothing links or collects them afterwards. The pack's pending-events layer filters on the same memory time (`app/domain/memory_retrieval.py:241-261`), so they leave the prompt too. **A cursor is a watermark the consumer owns; any other writer of the output table must not be able to move it.**

**[memv](../../systems/memv/#7-write-mechanics) commits the episode before extraction.** Both `Pipeline.process` and `TaskManager.recover_buffer_state` take the latest episode end as the last processed message time. A failed model call leaves the transcript on disk but outside the next automatic pass. Track completion of extraction separately when saving its input is itself a durable step.

[Cindy](../../systems/cindy/) makes its nightly memory tidy reversible item by item. The run is registered before the first change, each change's before and after are written to `learning-history/<runId>.json` as it lands, and the watermark and turn count advance only when the run succeeds, so a failed model call leaves the conversations for the next night (`apps/desktop/src/main/maker-ipc/botNightlyLearning.ts:340-356`, `:441-451`). Undo refuses when the live memory no longer matches the recorded side rather than overwriting a later edit (`:592-631`). Retention is the weak edge: runs past the 30th are dropped with their backup files (`botNightlyLearningState.ts:151-163`).

[ZettelForge](../../systems/zettelforge/) writes the outbox and never reads it. Each causal-extraction, NER and neighbour-evolution job gets a row in an SQLite `enrichment_jobs` ledger, with a state, an attempt count and an error code, and is then put on an in-process queue of 500 (`src/zettelforge/memory_manager.py:1261-1288`). A full queue marks the row failed; a crash leaves rows `queued` or `running`. The ledger's two readers are called only from tests, so no path replays a row, and the atexit drain gives the queue 10 seconds (`:1480-1514`). The module docstring defers a ledger-aware `flush()` to later releases (`enrichment_ledger.py:1-7`). The durable half of the pattern is built; the worker that reads it back is the missing half.

[Synap Core](../../systems/maximem-synap-core/) puts the outbox inside the retirement's own transaction and leaves one store outside it. `retire_memory_with_audit` updates the memory row and inserts a `graph_sync_pending` row and the changelog row in one Postgres transaction (`synap/cloud/agents/ingestion/storage/sqlalchemy_rdbms_wrapper.py:737-875`). Stage 4 drains its own rows after the graph write, the delete route drains inline after its commit, and a worker started at boot takes the rest with a 120-second lease and a backoff from 5 seconds to an hour that never gives up (`synap/cloud/agents/ingestion/storage/graph_sync_outbox.py:32-57`). Its docstring records why an ingestion's rows wait 300 seconds: the worker took a row before Stage 4's graph write and held the lease while Stage 4 looked for it. Releasing an absent id changes nothing, so every retry is safe. The memory-vector delete at supersession is not in the outbox. It is called once and logged as non-fatal on failure (`synap/cloud/agents/ingestion/storage/coordinator.py:1169-1182`), and the vector arm does no liveness check, so a failed delete leaves the superseded text servable with nothing queued to retry it.

[Hivemind (Lesur)](../../systems/hivemind-lesur/) keeps the input and loses the queue. Notes stay in S3 until a consolidation job that accounted for them has applied its edits, so a crash or a refused plan costs a rerun and not the notes, while the job queue itself is in process memory and its acknowledgement says `in_memory_best_effort`. Compaction persists a verified full-space backup before writing and rolls back within bounds; normal consolidation has no batch-wide rollback, and a storage failure can leave earlier writes of a batch applied. The archive worker that projects compaction snapshots into long memory keeps a durable pending record, resumes after restart, and pauses a capture after three invalid model outputs with its sources retained, waiting for an operator retry.

[ECX (everything-claude-codex)](../../systems/everything-claude-codex/) repaired the acknowledgement and not the input. Its LightRAG ingest records why: "LightRAG logs extraction errors without raising, so earlier runs left docs FAILED while this script marked them done." It now reprocesses failed and pending documents before new work, saves a file's mtime only when the document reads back `processed`, and exits 1 when a real failure remains (`vault-search/lightrag_ingest.py:91-96`, `:131-135`, `:144-148`). The input is the note on disk, so a retry costs a rerun and loses nothing. What the job cannot do is retract: an edited note is inserted as a new document beside the old one and nothing in `vault-search/` deletes from the graph, so a complete run is also a stale one. **A retry that makes the index whole needs a delete beside it, or whole means every version.**

[Witself](../../systems/witself/) runs curation as a fenced job whose worker is the foreground agent. A capture marks a request due in the same transaction; the agent claims it, receives a frozen bounded view under a lease and a fencing generation, and submits a plan the server hashes. `ApplyCuration` refuses an expired lease, a moved fence, a changed plan hash or a stale head, applies every action or none, advances each frozen source cursor by compare-and-swap, and queues input an input cap cut off as a follow-up request (`internal/store/memory_curation_apply.go:98-360`, `:966-1015`). Rollback appends compensating versions for exactly the heads one apply receipt produced, never rewinds the cursors, and queues a replay (`internal/store/memory_curation_rollback.go:88-100`). Nothing on the server wakes a curator, so due work waits for the agent's next turn. **A lease, a fence and a cursor compare-and-swap make a model-written plan as safe to retry as any other job.**

**[MeetMaxxing](../../systems/meetmaxxing/) fails open at three points on one write path and records none of them.** The meeting-end pipeline is a FastAPI background task whose storage step runs in a `gather` with `return_exceptions=True` and discarded results, and a failed embedding batch leaves empty slots that the upsert silently drops (`backend/services/meeting_pipeline.py:575-581`, `backend/memory/embeddings.py:187-194`, `backend/memory/qdrant_client.py:141-145`). Underneath, a remote Qdrant that fails on first use is replaced by an in-process store for the life of the process (`backend/memory/qdrant_client.py:57-77`). Every point gets a fresh id and nothing deletes a meeting's points before writing, so `/reprocess`, the only retry, adds a copy rather than repairing (`backend/api/routes_meeting.py:82-109`). **A retry path needs deterministic ids, or every retry is a duplicate.**

**[Strands Stash](../../systems/strands-stash/) records the range in flight before it sends, and leaves one gap in front of the log.** Each mount keeps an ordered log per session of turns and notes on disk, read by each writable source and a read tracker through their own cursors (`crates/stash-sync/src/queue.rs:1-14`). A cursor saves the range of the group in flight before its first send, so a retry after a crash covers the same records (`:99-108`). Every create carries a client token over the memory and the actor or namespace, so that retry does not write twice (`crates/backends/agentcore-memory/src/source.rs:197-243`). A record goes only when every consumer has passed it, and a removal refuses while an unsent write remains (`docs/design/decisions.md:105-115`). The note path writes the file before the log append, and the code calls the crash between them a shortcut (`crates/stash-daemon/src/control/server.rs:461-463`). **Mark the range before the send, and the retry is the same request.**

**[Sno Station](../../systems/sno-station/) takes a snapshot before the night's first change, and keeps one.** The nightly precision pass merges duplicates, closes replaced facts and deletes rows a model judges not worth keeping. Before the first change the batch executor runs `VACUUM INTO`, and if that fails every change of the round is skipped and the failure logged (`packages/memory/src/sidecar/rem-batch-executor.ts:75-91`). Each verdict, undecided ones included, goes to `nodix_rem_journal` with its reason and row ids, and a destructive verdict applies only after a second call, another vendor's agent when one is connected, confirms it (`packages/memory/src/engine/precision-night.ts:149-185`). The gap is retention: `removeOlderPrecisionBackups` keeps only the newest snapshot (`packages/memory/src/store/backup.ts:217-230`), so a wrong deletion is recoverable for one night.

**[Neural Ram](../../systems/nram/) logs every dream operation with its before state, and its rollback reverses only some of them.** Each phase writes through `DreamLogWriter.LogOperation`, one `dream_logs` row per change with phase, target and before and after JSON (`internal/dreaming/log_writer.go:31-79`), and an admin route reverses a cycle from that log in reverse order (`internal/dreaming/rollback.go:50-128`). The reverse switch covers created, deleted, superseded and confidence-adjusted memories and entity and relationship changes. It returns nil for `contradiction_detected`, whose phase haircuts both memories and may supersede the loser, and returns an unknown-operation error for paraphrase, demotion, expiry and summary rows, after which the cycle is marked rolled back anyway (`:84-161`). The retention sweep replaces a cycle's rows with counts after 30 days, and a rollback then marks the cycle rolled back having reversed nothing (`:62-68`, `internal/dreaming/retention.go:44-104`). **A rollback is only as wide as the switch that reads the log; test it against every operation the writer can emit.**

**[Cross-Agent Memory Kit](../../systems/cross-agent-memory-kit/) builds the failure ladder on one trigger of three and keys completion on the wrong thing.** Its Codex scanner records each failure with an attempt count, backs off from an hour doubling to a seven-day cap, quarantines after three attempts, trips a circuit breaker after three in a row, saves state atomically after each session and holds a `flock` (`wrappers/codex_session_scan.py:45-64`, `:323-327`, `:351-388`). The Cursor scanner retries a failing session every night without a cap, and the Claude hook gets one attempt (`wrappers/cursor_session_scan.py:78-80`). Completion is keyed on the session id, and the recorded `mtime` is never compared, so a resumed session's later turns are never processed (`wrappers/codex_session_scan.py:174-177`, `:344`). The schedule drains five oldest-first from a 14-day window, so a backlog past that rate ages out with no failure record. **Mark done against a watermark of the input, not its name, and record what a window drops.**

**[Stratavell](../../systems/stratavell/) keeps the input immutable and makes publication the checked step.** Summary jobs are rows; at engine open, `running` jobs return to `queued` with an attempt added and any past `max_attempts` are abandoned, and at agent load each queued job is rebuilt from the current view or marked abandoned (`engine/engine.go:168-175`, `engine/sched.go:493-540`). A finished summary publishes only if it starts at the boundary, replaces a pointer over the exact range, or condenses an unchanged run; anything else is marked stale (`engine/view.go:295-350`). A summary that still fails validation after one stricter retry becomes a deterministic pointer node, so failure degrades the context rather than losing the range (`engine/sched.go:408-419`). **When the source can never change, the only race left is where the result lands; check that at publish.**

**[amem](../../systems/amemhq-amem/) aborts a nightly step before it writes, and reruns it from a fresh read.** Inside `runInBackground`, every LLM call throws `BackgroundPreempted` while the user's run is busy, before or after the call and before the caller writes from its answer, and the long CPU loops check between rows; the host reruns the step when the gateway is idle (`packages/amem-core/src/background.ts:1-24`, `:41-53`). The header gives the reason: a step that waited in place would hold notes read before the user's run changed them. Merges retire the absorbed note only after the merged text is written, so a failure leaves both (`packages/amem-core/src/memory.ts:895-907`, `:997-1003`). The gap is scope: consolidation and the contradiction sweep run for the default agent alone (`packages/openclaw-amem/src/index.ts:845`, `:863`). **Throw before the write rather than after the wait, and the retry starts from what is true now.**

[SpAIder](../../systems/spaider/) separates an outage from a bad input before charging an attempt. The episode is written before any model call; the sleep extract pass reads the error text, stops the whole batch on a provider outage without counting it, and backs off a bad input from 300 s doubling until it is marked `failed` after three (`backend/app/services/sleep_service.py:56-63`, `:316-337`). Supersession leaves an edge unchecked when any judge call failed, so the sleep `contradictions` pass retries it (`backend/app/services/supersession.py:254-274`). The cadence that runs those retries defaults to zero hours, which turns recovery off until someone sets it (`backend/app/config.py:291-294`).

[Skalex](../../systems/skalex/) orders an inline compaction so a failure costs a duplicate and never a loss, and tests the order stage by stage. `Memory.compress` reads the ids to retire before calling the model, inserts and embeds the summary, saves it under the normal policy, and only then deletes those ids, so a memory written while the summary is pending survives (`src/features/memory.js:153-181`). The suite fails summarisation, embedding, the insert hook, persistence, cleanup, the after-insert hook and the cleanup save in turn, and asserts originals or an embedded summary remain each time (`tests/integration/memory-compression.test.js:29-144`). The gap is the retry: the summary records no source ids, and the documentation's advice after a failed cleanup is to inspect history (`docs/documentation.md:1549`), so the next compression summarises the summary together with the originals it already covers. **Write the replacement first, and give it the list of what it replaces, or the retry double-counts.**

[Agora KB](../../systems/agora-kb/) derives the retry budget from the failures it kept. A run claims inbox events into `processing/<run-id>/` with a manifest, and `recover` finalises a run whose commit already landed without calling the model again, or returns its events (`src/agora_kb/curator/worker.py:1421`). The attempt count is read from the `error.json` records still under `failed/`, three by default (`src/agora_kb/curator/worker.py:1740`), so `agora requeue` grants exactly one more run unless `--reset-attempts` archives those records outside `failed/` (`src/agora_kb/curator/requeue.py:222`, `:512`).

[Wake](../../systems/tdotlab-wake/) keeps the job's state and leaves the input in someone else's store. Each nightly journal records per-day fingerprints in `.state.json`, stages the oldest day that needs a note, and leaves a day pending on a rejected draft, a failed model call or a source whose fingerprint moved after staging (`src/wake/core.py:253-291`, `:350-353`; `src/wake/cc_runner.py:130-160`). The transcripts themselves stay in Claude Code's and Hermes's stores under their own retention, so a backlog older than that window loses its evidence; the runner raises Claude Code's cleanup period for its own model run only (`src/wake/cc_runner.py:32`).

[Meelin](../../systems/meelin/#7-write-mechanics) claims a session in an immediate transaction before calling the reflector. Its tests race workers and retry after a failed model response. A different failure belongs between the first successful note and the session completion flag. When the claim expires, repeating the same output can increase the first note's strength even if the row count stays constant.

## Tests to require

- Crash before, during, and after each state mutation.
- Retry the same job and prove outputs are not duplicated.
- Preserve failed inputs and processor-version metadata.
- Enforce retry limits and dead-letter review.
- Delete a source while its jobs are queued.
- Report derivation freshness and partial failure accurately.

## Related patterns

- [Evidence before belief](../evidence-before-belief/)
- [Append-only memory audit](../append-only-memory-audit/)
- [Governed write gateway](../governed-write-gateway/)
- [Zero-LLM capture](../zero-llm-capture/)

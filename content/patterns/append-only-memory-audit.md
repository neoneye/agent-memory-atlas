---
title: Append-Only Memory Audit
eyebrow: Pattern · Observability
description: Record memory mutations and retrieval use as immutable events while keeping telemetry separate from the truth state of memory.
root: ../..
page_kind: pattern
stance: reporting
---

## Intent

Make it possible to reconstruct how memory changed, which memories entered context, and what feedback followed—without overwriting the evidence needed for investigation.

## The problem

Current rows answer what the system believes now, not how it arrived there. A counter such as `times_used = 12` cannot explain which conversations used a memory, whether it was actually injected, or which model and query selected it. Mutable history also makes concurrency and audits ambiguous.

## The pattern

Keep canonical memory state for efficient reads and append immutable events for changes and use:

```text
memory_mutation:
  created | corroborated | corrected | superseded | rejected | expired

retrieval_event:
  considered | retrieved | injected | cited | downvoted
```

Each event records memory ID, scope, actor, timestamp, request or conversation ID, reason, and relevant version identifiers. Derive counters and dashboards from events. Retention and privacy policies still apply; append-only means application code does not casually rewrite history, not that data can never be erased.

```mermaid
%% caption: mutation events and retrieval events accumulate beside the canonical state, feed dashboards and investigations, and are never read back as truth
flowchart TD
    W["write / correct /<br/>reject"] --> S["canonical memory<br/>state"]
    W --> M["memory_mutation<br/>events"]
    R["retrieval"] --> S
    R --> RE["retrieval_event<br/>log"]
    S --> A["answer"]
    M --> D["counters · dashboards ·<br/>investigations"]
    RE --> D
    D -. "never read back as truth" .-x S
```

The dashed edge is the whole discipline: events flow outward into
observability and never back into belief.

## Why it works

Events support debugging, eval generation, attribution, concurrency analysis, and product review. They reveal the difference between a memory matching a query and actually influencing a prompt.

## The critical boundary

Telemetry is not truth. A frequently retrieved memory is reachable, not necessarily correct. A downvote says the resulting interaction was unsatisfactory, not that the memory was false. Feed events into review and evaluation; do not silently promote, reject, or delete beliefs from weak behavioral signals.

## Tradeoffs

Event volume grows quickly. Schema evolution and privacy deletion become harder. Causal attribution remains limited: injection does not prove that a model used a memory. Audit events also need transactional coupling to state changes or they can describe mutations that never committed.

## Cost to adopt

**Build:** an event table, a writer on every mutation path, and a retention
policy for the log itself.

**Forces elsewhere:** the log is often the largest table in the system, and it
inherits the same deletion obligations as the memory it describes — an audit row
quoting a deleted value has not deleted it.

**Ongoing:** logs that nobody queries rot. The pattern pays off only if
something reads it: a review surface, an investigation path, or a test.

**Skip it if** you already have durable evidence records and git history. Two
audit trails that disagree are worse than one.

## Seen in the atlas

### Read these first

- [Midas](../../systems/midas/) — a hash-chained log of every SQLite mutation, with committed tests on the chain itself and no memory content in the entries.
- [aimee](../../systems/aimee/) — append-only enforced twice by independent means, triggers and a `SELECT`-only runtime role, with a statement of which one an attacker can remove.
- [Palazzo](../../systems/palazzo/) — the log entry is a precondition of the mutation rather than a consequence of it.
- [CSM](../../systems/csm/) — distinguishes considered, returned and injected memories in what it records.
- [Helix AGI](../../systems/helix-agi/) — the counterexample that shows why coverage comes before tamper-evidence.

### Every instance

[NornicDB](../../systems/nornicdb/#9-reliability-safety-and-trust) checks its HTTP audit trail against the store. A test observes data before and after each statement and requires exactly 1 event with the matching hash and read or write action. A successful statement can belong to a transaction that rolls back. Record the final transaction outcome separately if a reader needs proof of commit.

[kannaka-memory](../../systems/kannaka-memory/#9-reliability-safety-and-trust) derives the set of muted memories from the audit itself. A retraction appends the memory ID, a content hash, an optional correction ID, the actor, time, reason and the preceding line’s hash. Withdrawal appends a second decision. The test checks that the original file survives as a byte-for-byte prefix while the active set becomes empty. The chain covers retractions and withdrawals. Creation and deletion have a separate publication path.

[Ember Bots](../../systems/ember-bots/#9-reliability-safety-and-trust) gives retry receipts and claim history different lifetimes. Kiln keeps 64 successful call receipts per worker. A [replay test](../../systems/ember-bots/#10-tests-evals-and-benchmarks) completes 66 assignments, counts 66 appended outcomes, then retries the first call after its receipt has gone. The assignment version rejects the replay and the history must stay at 66.

[AgenticOS](../../systems/agenticos/#9-reliability-safety-and-trust) uses the audit on the next write. A forget operation records its transaction in the organization log. A resumed run compares that transaction with its admission snapshot, so an erasure that began before the run and committed after admission can block a stale write. Comparing start times alone would miss that ordering.

**[Aura](../../systems/aura/) and [aimee](../../systems/aimee/) are tamper-evident,
and between them they mark the upper bound of this pattern.** So is
[Midas](../../systems/midas/), below, whose rows carry their own chain. Most other
audits on this page are append-only by file handle, by grant or by trigger: never
rewritten by the code that owns them, and unable to show an edit made by anything
with enough access to bypass that. Aura keeps a SHA-256 hash
chain beside its receipt store, one JSONL line per receipt:

```text
seq:           monotonically increasing per-store
content_hash:  SHA-256 of the canonical JSON of the receipt body
prev_hash:     entry_hash of the previous entry (genesis is all zeros)
entry_hash:    SHA-256 over canonical JSON of seq, receipt_id, kind,
               content_hash, timestamp and prev_hash
```

Verification walks from genesis, recomputes the entry hashes *and* re-hashes the
receipt bodies on disk. The module states what that buys: deletion shows up as a
sequence gap, insertion as a broken link, because `entry_hash` covers
`prev_hash`. A modified body fails because the recomputed `content_hash` no
longer matches. `tests/test_audit_chain.py` covers those changes. The 16 tests at
the first pin passed. The file at the report's pin adds an encoder
compatibility case. I read it without running it.

The receipt and the link have different failure policies. A handled link
append failure leaves the receipt intact and `verify_chain` reports the
discrepancy. A failure to emit the receipt itself stops the memory gateway
before it replaces the previous file.

The gateway also checks the receipt on recall. For schema 2 the reader
requires the family, record id, byte count and SHA-256 digest to match.
That check catches a valid record copied under another id. The chain alone
could not see that copy because it changes none of the receipts.

**[aimee](../../systems/aimee/) enforces the same property twice by independent
means, and says which of the two an attacker can remove.** Its `audit_event`
table has `BEFORE UPDATE` and `BEFORE DELETE` triggers raising `'WORM:
audit_event is append-only'`, and the Postgres outbox that feeds it puts the runtime role on
`SELECT` alone at provisioning, with writes reaching the queue only through a
`SECURITY DEFINER` submit function. Neither is presented as the
guarantee. The comment in `audit_worm.c` is explicit that the triggers *"are NOT
the adversarial guarantee (a process with file write access can drop them) —
that is the hash-chain…"* Naming the threat model is the part to copy: a trigger
stops a bug and a hash chain stops an editor, and a page that lists both without
distinguishing them has told a reader less than it appears to.

Aura serializes appends under a lock and attempts a process file lock
(`core/runtime/audit_chain.py:270-286`, `:340-364`). In aimee, a
**single-writer mutex** guards the chain, so `seq` is
gap-free by construction rather than by convention — which matters because the
sequence gap is what a deletion is supposed to show up as. And `row_hash` is an
HMAC-SHA256 over a **length-prefixed injective encoding** of the fields, which
closes the concatenation ambiguity that lets two different records hash alike;
`ts` is deliberately excluded from the hashed material, so a clock correction
does not break the chain.

**[Palazzo](../../systems/palazzo/) makes the log entry a precondition of deletion
rather than a consequence of it, and writes the rule into the method's contract.**
Most audits on this page are written because a mutation happened;
[breadcrumbs](../../systems/breadcrumbs/), below, also writes its row before the
overwrite, and aimee's append aborts the mutation it fails to record. Palazzo's
write-ahead log has two methods, and the destructive paths call the second one:

```rust
/// Like `log`, but errors when the entry cannot be durably appended —
/// including when no WAL path is configured at all. Destructive operations
/// (palace_delete, palace_delete_by_filter) call this and abort before
/// touching Qdrant: the WAL is their only audit trail, so a delete that
/// can't be logged must not happen.
pub fn log_strict<T: Serialize>(&self, operation: &str, params: &T) -> anyhow::Result<()>
```

The split is the design. Ordinary writes use best-effort `log`, which warns and
continues; deletion uses `log_strict`, which fails the operation. A lost store
line is an inconvenience; a lost delete line is the erasure of the record that
the erasure happened, and that is the one case where continuing is worse than
stopping. `delete_aborts_before_qdrant_when_wal_unconfigured` pins the refusal:
with no WAL path the delete errors, and no delete request reaches Qdrant.

The second detail is what goes in the entry. Palazzo writes a text preview of
every point before deleting it, so the log says what was removed. Compare
[LoreKit](../../systems/lorekit/), whose audit rows carry `{scope, key}` and can
therefore prove a change occurred without being able to show what it was. An
audit that records only that something happened answers the compliance question
and not the operational one.

Both limits are worth stating with it, because they bound what this buys. The
file is append-only by file handle, not by storage — nothing signs or chains it,
so it defends against accident rather than against an adversary with disk access.
And the log path defaults to `$HOME`, so a process without one has no log at all:
deletes then fail loudly, which is correct, while stores go silently unlogged,
which is not.

**[Fireweed MCP](../../systems/fireweed-mcp/) ships the guard that catches the
defect this whole section keeps finding, and turns it on at server start.** Its `ledger.py` is
a complete append-only log — gap-free `seq`, `prev_hash` chain, canonical byte
serialization, a closed event vocabulary, and a `resolver_version` stamped into
every payload so the offline question *"would today's resolver have decided this
differently?"* is answerable. The server calls `attach_ledger` at start
and `seal()` on the next line (`src/fireweed_mcp/server.py:163-184`), so this
runs on every mutation:

```python
if self._ledger is None:
    if self._sealed:
        raise RuntimeError(f"sealed graph: {kind} write without an attached ledger — "
                           "every mutation must be a captured event")
    return
```

The `return` is the defect this page keeps finding and the `raise` is its fix, four
lines apart. **If you build an audit log, build the sealed mode with it**: a
chokepoint that fails loudly on an unlogged write converts "we forgot to wire it"
from a silent condition into a startup error. Fireweed's committed check on the
log asserts that `ledger.db` exists after a write, not that the chain verifies.

**[Helix AGI](../../systems/helix-agi/) is the counterexample that shows why the
*coverage* question comes before the tamper-evidence question.** Its
`CognitiveJournal` is append-only JSONL, one SHA-256 per line, and its module
docstring calls it *"the single source of truth for all Helix memories, beliefs,
and thought snapshots"*. Every belief write appends a full snapshot to it, and
so does `archive_belief`, which pins mass at `0.01` and tags the belief through
the same sync path. `remove_belief`, which rewrites the category file and clears
the runtime indexes, appends nothing. So the log is a complete record of everything the system has
believed **except what it was asked to forget**, which is the one entry an audit
exists for.

Two details make it worth studying rather than merely citing. The checksum is
recomputed on read and a line that fails it is *silently skipped* — integrity is
detected and the result discarded, so a truncated log reads as a shorter log. And
the nightly `compact()` named in the same docstring has no caller anywhere in the
tree, so the file grows one embedding-bearing snapshot per belief update, which
is the failure mode on the opposite side of the retention question from
[Palazzo](../../systems/palazzo/)'s. **Check what your log does on delete before
you check whether anyone could forge it.**

[Atomic Agent](../../systems/atomic-agent/) has the table this page asks for and
not the property that makes it worth having:

```sql
vote_events (id, kind, target_id, direction, session_id, turn_index, created_at)
-- and, on each votable row:
memories.vote_score, lessons.vote_score, profile_facts.vote_score  (indexed)
```

`applyVote` updates the score and inserts the event in one transaction, so an
applied vote is never unrecorded. The score is not a projection of the events,
though. It is incremented and clamped in place, a vote against a score already at
the clamp writes no event, each consolidator tick multiplies every score by a
decay factor in bulk `UPDATE`s that write no event, and `evictOldestEvents` deletes
the oldest events once the table passes `memory.voting.eventLogMaxRows`, 50,000
by default. A changed scoring rule cannot be replayed over that history. And
the score is read back into belief, and every use is on by default:
utility-weighted eviction deletes memories ordered by `vote_score ASC` ahead of
recall count, a lesson with a negative score and no recorded success is
deprecated at the next consolidator tick, the profile renderer hides a fact
whose score falls to −3, and past 500 active unpinned profile facts the lowest
score is deleted first. Set against the alternatives the
atlas has collected — [Holographic](../../systems/holographic/) mutating a trust
score in place until a fact falls below the retrieval floor,
[RainBox](../../systems/rainbox/) holding feedback behind a human gate,
[MetaClaw](../../systems/metaclaw/) letting telemetry tune retrieval policy
through a promotion gate — a complete vote log with the score derived from it is
the option that preserves every one of those choices for later. Atomic Agent's
schema has that shape; its store keeps a capped log beside a score that behaves
like Holographic's, which is the crossing of the dashed edge above that this
page warns against.

[Magic Context](../../systems/magic-context/) keeps dedicated mutation logs
(`storage-memory-mutation-log.ts`, `storage-m0-mutation-log.ts`) alongside
per-run dream records, so both what changed and what decided it are retained.

[Daimon](../../systems/daimon/) makes the log **load-bearing rather than
observational**, which is the strongest form this pattern takes: `events.jsonl`
is not a record of what happened to memory, it *is* where liveness lives, folded
at read time on every briefing. That forces two properties most audit logs never
need. The fold keys on the latest event by timestamp rather than by line order,
with same-second ties broken on event *content*, so a reordered or concurrently
written log folds identically. And an unknown status on a lifecycle row
resolves rather than vanishes, because a writer who bothered to record a
lifecycle fact meant something by it, while a row of a kind the fold does not
list stays inert.
It is append-only with one documented carve-out: after a forget's tombstone
lands, `scrub_event_fields` replaces any `item_text`, `status` or `note` whose
whole value is the forgotten one with a marker and keeps every row, so the
tombstone is the record of the redaction. That record carries the key and the
time and names no actor.

It also demonstrates when **not** to use one log. Rejections from the
verification gates go to a separate `verification.jsonl`, and the source explains
why in a sentence worth copying: the resolutions fold keys on the item reference
alone and treats anything unrecognized as resolved, so a rejection written there
would hide the very item it describes — from the briefing, from carry, and from
search. A demoted memory must stay visible and merely read as less trusted. Any
system tempted to add a `kind` column to one event stream should check what its
own fold does with the new kind first.

[nanobot](../../systems/nanobot/) shows that the audit's *scope* is itself a
design decision. Its git commits are grounded in the real working-tree delta over
an explicit allowlist of durable files — and deliberately exclude
`memory/.dream_cursor` "so progress bookkeeping never appears as a durable-memory
edit in the audit record." The log reads as a history of what the agent came to
believe, not of its counters.

One failure is worth naming because a project fixed it in public.
[ouroboros](https://github.com/razzant/ouroboros) journals every mutation of its
scratchpad and identity files, and a comment records what went wrong first:

> "An honest journal (P1): a failed write must be journaled as a failure and
> surfaced to the caller — the old path logged `block_appended` success for a
> block that was never persisted."

**An audit log that records only successes is not an audit log.** It is a record
of intentions, and it is worse than no log, because it is trusted. The fix is
two-part: journal the failure with its own event type, and re-raise so the
caller cannot proceed believing the write landed. Any append-only memory audit
needs a test that a failed write produces a failure event and an error, not
silence.

[RainBox](../../systems/rainbox/) combines claim/evidence state with
`RetrievalEvent`, feedback, review UI, and eval flows, while explicitly treating
telemetry as a review signal rather than truth. [Mem0](../../systems/mem0/) keeps
SQLite history around memory changes. [llm-wiki-memory](../../systems/llm-wiki-memory/)
uses git history for inspectable mutation groups — and demonstrates why audit
history is not privacy erasure.

[Nova AI](../../systems/nova-ai/) puts the log on the record and pays the
scaling cost for it. `ensure_concept` seeds an `audit_log` array on every
concept, and creation, sense upgrade, confidence change, relation add, rejection
and reactivation each append an entry carrying `old_value`, `new_value`, the
source and a timestamp; only concept creation and hard deletes are also written
to an external `logs/concepts.jsonl`. Exporting one concept exports its whole
history, which is the placement NOOA argues for. The cost is visible in the same
file: the store is one JSON document rewritten in full, atomically, on every
save, so the history that makes a concept auditable is also what a single
confidence bump rewrites. The log's coverage stops at `add_relation`: the
auto-extractor and the Wikipedia teacher's first store append edges directly
and log nothing, while a Wikipedia refresh keeps a sense's relations and writes
its own entry. The edges with the weakest provenance are the ones the log
cannot explain.

[memU](../../systems/memu/) is the clean separation of the two halves, one of
which is missing. Its event spool is careful about everything telemetry is
usually careless about — an allowlist per event type, no query text, bounded
payloads — and it records that a retrieval happened and how many results came
back. It records nothing about what changed in the store, it is deleted once
delivered, and it is addressed to a vendor analytics endpoint rather than to the
memory. A system can have a considered account of its own operation and no
account of its own contents, and this is what that looks like.

[NOOA Memory](../../systems/nooa-memory/) takes the opposite arrangement to
everything else here and states why: the access log "lives ON the record (capped
ring in `Memory.access_log`): copy or export one row and its usage story travels
with it." Each entry carries the score components that produced the retrieval —
`{rel, rec, imp, spread}` — plus the rank, the truncated query, the reader's
owner, and a trace span id. That answers "why was this surfaced" in a way a
separate event stream makes harder, since the interesting question is almost
always about one memory. The price is written into the design: a ring buffer
drops the earliest accesses, which are the ones explaining how a memory became
established. Both arrangements are defensible; only one of them is usually
chosen deliberately.

[CSM](../../systems/csm/) implements the third bullet below — *distinguish
considered, returned, and injected memories* — with a recorded reason for every
candidate, and it is worth copying whole. Alongside a conventional mutation stream (`memory_events`
for created/deleted/retention-cleanup, `memory_merges` for each merge with its
normalized hash) it writes a second pair of tables for **assembly**:
`context_injection_events` holds one row per injected block with an idempotency
key, a `block_hash`, a `builder_version` and a `config_hash`, and
`context_injection_items` holds one row per *candidate*, carrying its layer,
position, selection rank and score, a `disposition` of
`injected | trimmed | omitted`, and a `selection_reason_code` drawn from a
closed set — `importance_rank`, `recent_session`, `explicit_preference`,
`active_goal`, `budget_trim`, `layer_budget_exhausted`, `filter_rejection`,
`empty_source`.

The distinction that makes it useful is between the last three. A mutation log
tells you the memory exists; a recall log tells you it was found; this tells you
it was found, ranked fourth, and lost to a layer budget — which is the actual
answer to "why didn't the agent know that?". [RainBox](../../systems/rainbox/)
records the same fact without the reason: `build_profile_block` writes a
`considered` row for every selected profile fact and an `injected` row only for
those that fit the character budget, so the trimmed set is recoverable as the
difference between the two stages, without a per-item reason code. The `builder_version` and `config_hash` matter
for the same reason: without them, an old row cannot be read against the
selection rules that produced it. The cost is one row per considered item per
turn, which is the highest write volume of any audit design here, and CSM
attaches no retention policy to it.

[LoreKit](../../systems/lorekit/) contributes the cheapest correct
implementation of the invariant and the sharpest warning about what it buys.
The implementation: `audit_log` carries a SELECT policy and an INSERT policy and
**deliberately no UPDATE and no DELETE policy**, so immutability is enforced by
row-level security rather than by everyone remembering not to write the
statement. The migration numbers the choice (Decision D5) and says why app-layer
capture beats a trigger on the data tables — application code can see the
resolved actor and shape a human-readable target — then names the single table
where no call site exists and a trigger is therefore the right answer. The
actions are pinned in a CHECK constraint widened only by forward migrations, and
a committed spec fails when it and the TypeScript vocabulary disagree.

The warning is what the log then cannot answer. Every mutation is recorded with
`{scope, key}` as its metadata, and the write path is an in-place upsert with no
version chain — so the log proves that a memory changed, by whom and when, and
**cannot show what it replaced**. That is a complete answer to "who touched
this?" and no answer at all to "what did it used to say?", which in a memory
system is usually the question being asked. The two properties look like one
feature and are not: an audit trail is about *actors*, and memory history is
about *values*. If you want both, put the old value in the log or keep the
version — deciding you have history because you have an audit log is the failure
this entry exists to name.

[Midas](../../systems/midas/) is the strong form: `audit_log` rows carry
`prev_hash` and their own `hash`, `verify_audit_log` walks the chain, and the rows
store a `content_sha` rather than content — so the log proves a mutation happened
without retaining what was mutated, which is what makes it compatible with
erasure rather than in tension with it. Beside it, `forgetting_receipt` produces
an erasure certificate keyed on `sha256(id\x00content)`, "enough to later prove a
specific item was erased, not enough to reconstruct it". The receipt is returned
to the caller and never persisted or consulted, which is why it proves forgetting
and cannot prevent the value returning.

[ClawMem](../../systems/clawmem/) shows the motivation stated plainly: `judge_runs`
and `judge_events` exist because "interactive hosts do not persist hook stderr, so
these rows are the only durable evidence erosion calibration can read". A provider
failure that falls back to a heuristic writes two rows linked by
`fallback_from_run_id`, committed atomically before the heuristic verdict is used;
there is no `UPDATE` against either table anywhere in the tree, and the only
`DELETE` is retention pruning that cascades the pair as a unit.

[breadcrumbs](../../systems/breadcrumbs/) answers the value question and skips
the actor one, which is the mirror image of the warning above. Its
`store_fact()` writes a `SUPERSEDED` row to `episodes.jsonl` before overwriting
a semantic fact, carrying `prior_value`, `prior_status` and `new_value`, and
`reject_fact()` and `lift_tombstone()` add `REJECTED` and `TOMBSTONE_LIFTED`
rows with their required reasons, so the log shows what an entry used to say and
what it was forbidden to say again. It records no actor — a single-operator kit
does not need one — and, more consequentially, it records nothing on the trust
axis: promoting a fact to `verified` mutates the row in place and writes no
event. Writing first has a cost there too: the `SUPERSEDED` row is appended
before `store_fact()` validates its `scope` argument, so an unknown scope leaves
a record of an overwrite that then raises.

**What that costs is visible in the same repository, one function away.**
`build_context(as_of=…)` replays the store as of a past moment by filtering
facts on a `recorded_at` stamp. With no promotion event to replay, it reads the
trust axis from a second stamp on the row: `verify_fact` writes `verified_at`,
and a fact whose `verified_at` is missing or later than `as_of` renders as
`asserted`, so the replay never shows an oracle that did not exist at the
replayed moment. What the row cannot hold is a sequence — a second `verify_fact`
overwrites the stamp, the verifier and the evidence, and no event keeps the
first. The timeline query is only as deep as what is stamped or logged
underneath it. Decide which transitions the log covers by asking which ones you
would need to reconstruct, not by asking which ones happen to pass through the
function you instrumented.

[PLUR1BUS](../../systems/plur1bus/) records the *decision* alongside the change.
A reconsolidation event carries the action, the update source, the quoted
evidence, the caller's confidence and the measured semantic drift between the old
and new embedding, so the log answers not only what changed but how far it moved
and on whose word. The live event file is bounded: the daily consolidation
trims it by age and value above 5,000 lines, appending every removed line to a
monthly gzip archive before the rewrite. The record nothing trims is a separate file,
`destructive-ops.jsonl`, appended for deletions, trust transitions and curation
decisions, and it carries no evidence quote and no drift. The mechanism worth
stealing is beside it. The store is
append-only JSONL with an id index, and a status transition returns the record
with the *same id*, so an id-keyed dedupe would have silently swallowed every
promotion — the append key is therefore computed as `status:<id>:<status>:<updatedAt>`
for a transition, and the bare id is the key only for a record that was never
mutated. Making a log append-only is the easy half; choosing
a key under which a mutation cannot be mistaken for a duplicate is the half that
decides whether the log is complete.

[OmniIntelligence](../../systems/omniintelligence/) stores the *evidence* beside
the decision. `pattern_lifecycle_transitions` carries the usual from/to, trigger,
actor, reason and correlation id — and a `gate_snapshot JSONB` holding the gate
conditions as they stood at the moment of the transition. "Why was this promoted"
is then answerable from one row, rather than requiring a reconstruction of what
the metrics were that afternoon. Its foreign key is `ON DELETE RESTRICT` with the
reason written beside it: *"Audit records must never be silently deleted when
parent patterns are removed."* An audit that holds only verdicts tells you what
happened; one that holds the inputs tells you whether it should have.

[Memory Palace](../../systems/memory-palace/) is the counterexample and worth
knowing about before trusting a schema. Migration 0004 creates `access_log` as
"the L0 layer" persisting read, write, search-hit and compact events "used by the
forgetting engine, reflection workflow, and observability dashboards", with two
indexes, a paired rollback, an ORM class and a dashboard counter. Nothing inserts
into it. Every artifact of an audit trail is present except the write, and the
forgetting engine named as its consumer works from denormalised counters on the
memory row instead.

**[Hats](../../systems/one-agent-many-hats/) is the near-miss that fails in the
opposite direction: the log is built, hash-chained and written to, and memory is
not among the things it records.** `src/core/audit.ts` is one of the more careful
implementations of this page in the corpus — a single stream rather than one per
run, because *"the question is 'everything done to this workspace', which cannot
be answered by a store partitioned by the thing you are searching for"*; mode
`0600`; serialised writes so *"two appends must not interleave or the chain
forks"*; a per-record SHA-256 over the previous hash and this body;
`verifyAuditChain` to recompute it; and `auditForSubject` for the query it is
shaped around. Its docstring then names what belongs in it, including *"data
export, deletion, admin or tool access to workspace data"*. Nine of the twenty
actions in its closed vocabulary have no producer, `data.written` and
`data.deleted` among them, and **no memory mutation reaches it at all** —
distilling a lesson, rejecting a takeaway, forgetting a persona fact, disabling a
lesson and pruning the memory folder are all invisible to it. Two further
details are worth carrying into your own review. The module argues that
completeness is the property the stream exists for, so writes are *"awaited
rather than fire-and-forget, and a failure is surfaced to the caller instead of
being counted and dropped"*, and exports `audit()` to do exactly that — while all
thirteen call sites use the non-throwing `auditQuietly`, two of them prefixed
`void`. And the retention policy exempts the audit stream on the correct ground
that trimming the front of the file would break the chain. A log this careful,
with this vocabulary, that a memory system does not write to, is the shape to
check for: the schema is not the evidence, the call sites are.

[Forgetful](../../systems/forgetful/) has the schema — `activity_log` with entity type and id, action, a full JSON snapshot, a per-field `{old, new}` diff on updates, actor and metadata — and two properties that keep it near the bottom of the reliable bracket. The bus that writes it exists only when `ACTIVITY_ENABLED=true`, which defaults to false; and `emit` dispatches the writer with `asyncio.create_task` and returns, the handler's exception logged and swallowed, so the mutation commits whether or not its row does. The one-shot CLI drains the pending tasks before exit precisely because a process that did not would lose them. A retention setting deletes old rows lazily on read; nothing rewrites one. The declared `system` and `llm-maintenance` actors have no writer, so every row says `user`.

[Utopia](../../systems/utopia/) defends its ledger at three levels and is candid about what each buys. The application only inserts; two triggers raise on UPDATE, DELETE and TRUNCATE, the second present because a statement-level TRUNCATE does not fire row triggers; and the compose file can provision a restricted role with those privileges revoked on that one table while migrations run under the owner on a separate connection. The migration's own comment states the ceiling — a superuser can still `DROP TRIGGER`, so the mechanism raises tampering from *trivial* to *requires DDL*, and DDL lands in the database's log — and names the hash chain that would close the gap and does not exist at this commit. `kb_id` and `actor_id` deliberately carry no foreign key, so deleting a knowledge base does not delete the record of deleting it, and an actor's email is snapshotted into the row so a retired account does not turn its history into bare UUIDs. The unusual part is the consumer: an optional governance agent reads past human verdicts out of the ledger as *precedent* before adjudicating a duplicate pair and cites the events it relied on.

**[GrayMatter](../../systems/graymatter/) writes the trail and never reads it.** Every reflect action — add, update, forget, link, pin, unpin — appends one entry carrying timestamp, action, agent, old and new text and source to an audit bucket inside the store's own database, keyed by a fixed-width RFC3339 timestamp so the byte order is time order and pruning walks oldest-first. The producer is reachable and the format is shared between the direct and daemon paths. No reader exists: the package exports only a write and a failure counter, and a tree-wide search for the bucket name finds the writer, its test and a changelog line. The package added error returns specifically so an audit write could not fail invisibly, and its one caller discards the result while nothing reads the failure counter. The CLI correction commands write no entry at all, so a person's correction leaves less trace than an agent's.

[Goolux](../../systems/goolux/#9-reliability-safety-and-trust) gives the save event the lifetime of the conversation. The assistant appends `memory_saved` to the task stream after a write. Deleting the session removes the event even when the saved project fact survives. Test deletion of the event's parent as well as deletion of the fact.

**[Membrane](../../systems/membrane/) is the cascade version of this failure.** Its audit table is genuinely insert-only with a closed action vocabulary — create, revise, fork, merge, delete, reinforce, decay — and, unusually, every value in it has a producer on a reachable path. The defeat is one clause in the schema: `record_id … ON DELETE CASCADE`. The prune pass writes its own audit entry and deletes the record in the same transaction, so the entry documenting the deletion is removed by the deletion it documents, along with the record's entire history. An audit meant to outlive what it describes cannot be keyed to it by a foreign key that cascades.

**[Memorizer](../../systems/memorizer/) writes its events on the right path and
too few of them.** Each edit and revert inserts a `memory_events` row inside the
same transaction as the snapshot and the UPDATE, which is the placement this
pattern asks for. The vocabulary declares six event types and two have
producers; store, archive, move and delete write nothing, a purge tool deletes
events by age, and `ON DELETE CASCADE` removes a memory's events with it — so
the log explains edits to memories that still exist and nothing else, and the
report withholds `audit_log` on that ground.

**[Lore (AgentKit)](../../systems/lore-agentkitai/) has an insert-only log that its own foreign keys rewrite.** `memory_supersessions` takes a row per supersede and un-supersede from four producers, the REST route, write-time reconciliation, the contradiction detector and the dream subagent, and no statement updates or deletes it; the latest row per memory decides the state, and a null `superseded_by` is read as an explicit restoration. The schema declares `memory_id … ON DELETE CASCADE` and `superseded_by … ON DELETE SET NULL`, so deleting a memory removes its history, and deleting its replacement turns the row that recorded the correction into a restoration that never happened, which `are_superseded` then serves to recall. The general `audit_log` table has no writer. **An audit row that names another memory needs the id as plain text, not as a foreign key with an action.** The report withholds `audit_log`.

**[Mnemosyne (Nabzx)](../../systems/mnemosyne-nabzx/) removes the transactional-coupling problem by making the log the state.** Each write is a `Commit` object and a new `State` in an insert-only redb table, written with a per-commit change set and the branch compare-and-swap in one transaction, so the audit cannot describe a mutation that never committed. It shows the pattern's other obligation from the opposite side: because nothing ever leaves the table, `forget` is a new snapshot and not a deletion, and the agent's own `recall_at` tool reads the forgotten value back. The one gap in coverage is before the log — a staged node is served by `recall` before any commit records it.

**[Mainline](../../systems/mainline/) makes the log the state with Git as the engine.** Each event is a blob in a one-file tree, committed on a per-actor ref and published by an `update-ref` compare-and-swap that retries on the new head rather than overwriting a concurrent append, and every intent, constraint and risk is a replay of all actors' logs. Two limits come with the substrate: the fetch refspec is forced, so a force-pushed log replaces the remote-tracking copy, and the replay does not check that an event's actor owns the record it changes — only `actor import` does. The vocabulary also declares `intent.superseded` and `intent.merge_acknowledged`, which have readers and no producer outside tests.

**[Selvedge](../../systems/selvedge/) chains the memory itself rather than a log beside it, and gives each legitimate mutation its own record kind.** Each event insert appends an `event` record to the `event_chain` sidecar in the same `BEGIN IMMEDIATE` transaction. `migrate-paths --apply` appends one `amend` record re-binding the rewritten rows, and a gated prune appends a count-only `tombstone` before its `DELETE` commits, so a silent `sqlite3` deletion fails `selvedge verify` while a sanctioned one does not. The chain declares two omissions in its manifest — `git_commit`, back-filled by `UPDATE`, and the telemetry table — and misses a third: the `embeddings` table, which keeps a pruned event's vector.

**[GMEOW](../../systems/gmeow-ontology/) keeps the mutation record in the file it records, and writes it in a separate append.** Every committed `store_claim` or `revise_belief` appends a `ToolCall` with the tool, its JSON arguments, its result and the generated claim id, then a trajectory-audit segment, to the same append-only GTS package, and a test pins that a recall between writes records nothing. The three appends are not coupled: the claim lands first, with no lock, so a failure after it leaves an unrecorded claim — the outcome the same crate's library path avoids by committing its verdict and audit segments in one atomic replace, as its own comment says.

**[Mnemo](../../systems/mnemo/) has the table and no writer.** Migration `mem_003` creates `memory_audit` with `memory_id`, `prev_state_hash`, `new_state_hash`, `operation`, `commit_sha` and `occurred_at`, and a test asserts its columns and index. No statement under `src/` inserts into it, while the README's comparison table claims an audit trail with state hashes and the `knowledge-audit` skill tells the agent to treat a memory with no audit row as an out-of-band write — a query that, at this commit, returns every memory in the store. The mutations themselves leave `[AUDIT]` lines in the loguru process log and closed rows with `superseded_by` in the table, which is a version chain, not an event record.

**[Graft](../../systems/graft/) audits one door and leaves the others open.** `maintenance_log` is appended inside the same `BEGIN IMMEDIATE` transaction as every `maintain resolve` transition and dismissal, each apply-safe purge writes its own `purge` row, and the `nodes` column is text with no foreign key, so a row outlives the node it names and records its removal. No statement updates or deletes a row. A plain insert, `graft delete`, the viewer's supersession, sync and expiry pruning write nothing, and the actor is a string the caller supplies, so the log explains every curation decision and none of the writes that bypass curation.

**[brain-mcp](../../systems/brain-mcp/) logs every byte it writes into its floor, and shows what a log does not do by itself.** Its manifest is a JSONL file opened `O_APPEND` by its only writer, and every write has a line: each captured chunk with its byte range and sha256, each blob with its whole-file hash, each redaction with the old span's hash and a reason (`brain_mcp/recorder/manifest.py:19-29`, `visit.py:134-151`, `cli.py:246-247`). The receipt replays it, re-hashing a deleted session's floor copy chunk by chunk, so a tampered copy reports unverified. The gap sits downstream of the log. The redaction event is recorded and nothing consults it, so the DuckDB index keeps the redacted text and search returns it; a test that searches for the removed value is what this pattern's audit would have needed beside it.

**[Binder](../../systems/binder/) builds the log this pattern asks for and then gives undo the right to delete from it.** Each transaction carries the old and new value of every field it touches, is SHA-256-chained to its predecessor, is inserted in the same `immediate` SQLite transaction as the change, and is mirrored to a JSONL journal whose verifier recomputes every hash (`packages/repo/src/transaction-applier.ts:67-88`, `packages/cli/src/plugins/journal/integrity.ts:28-100`). `rollbackTransaction` applies the inverses and then deletes the reverted range from the table, and the journal plugin trims the same lines (`transaction-applier.ts:141-150`, `packages/cli/src/plugins/journal/handlers.ts:54-68`). Three CLI commands reach it — `undo`, `transaction rollback` and `squash`, the last of which also rewrites authors. **An inverse appended as a new transaction would keep the same undo and the history; a delete keeps the undo and loses the history.**

**[HiveMind (projectmentor)](../../systems/hive-mind/) has no audit table because the log is the store.** Every fact, retraction, link, decision, idea and governance act is a JSONL line carrying a per-device sequence number, the previous entry's hash and an Ed25519 signature, appended under a lock to a file opened only in append mode (`hivemind/parts/02_store_journal.py:969-1010`, `:782-795`). SQLite is a projection that `rebuild_db` empties and replays, so coverage holds by construction: a mutation that is not a journal line is gone after the next rebuild. The one store write outside it is an `access_count` bump that no projection reads. The cost sits on the other side of the retention question. An owner's forget is itself a journal line, so the forgotten text is retained, signed and replicated to every device for good.

**[Vellis](../../systems/vellis/) keeps only the log on disk and rebuilds the graph from it at every start.** Each mutating controller call inserts a request row holding the resolved batch before validation, then an error or response row under the same transaction id, and startup replays the requests that have a success response into an empty in-memory graph (`components/rtg/controller/implementation.py:277-344`, `:914-1053`). Coverage therefore holds for every call that records. Two do not, and both are reachable from the agent's tool surface: a restore with `ledger_mode: "skip"` writes no row (`:806-856`), and a write whose three insert attempts fail is applied anyway and queued to a JSON file until `rtg_flush_ledger_failures` runs (`:2094-2133`). As in HiveMind, the log keeps what it was given: a deleted fact stays in its request row, and no tool compacts the table.

**[Hyperconsciousness](../../systems/hyperconsciousness/) makes the log the store and signs every record of it.** Each record carries a gapless per-author sequence and the BLAKE3 of its predecessor in a header that is both the cipher's associated data and part of the signed bytes. Two records at one sequence freeze that author's log for a person to resolve (`src/record.rs:5-24`, `src/log.rs:627-648`). An agent write names its grant and grantee, a retraction is another record, and the only truncation in the log trims an unacknowledged torn tail (`src/log.rs:339-370`). The retention cost is starker than [HiveMind](../../systems/hive-mind/)'s: nothing removes a record, and ordinary notes have no forget verb at all.

**[ken](../../systems/ken/) logs one of its two stores.** The premise store's `Memory.record` replaces or retracts a source bundle and appends an `events` row with the context, source, action and payload inside the same `BEGIN IMMEDIATE` transaction, and nothing in the tree reads, updates or deletes that table (`src/ken/reasoning/store.py:27-29`, `:62-81`). A retract row carries an empty payload, so the retracted content lives on in the earlier insert or replace row. The findings store beside it in `ken.db` overwrites a topic in place and deletes on `forget` with no record (`src/ken/memory.py:82-93`, `:166-167`), so the mark covers premises and not the notes the hooks inject.

**[Apache Maka](../../systems/maka/) logs one of its three stores in full.** The personal assistant's index network inserts a `commits` row carrying the document key, the full new text, the cited refs and the revision inside the same transaction as each `MemoryIndexWrite` or `MemoryIndexEdit`, and no statement in the tree updates or deletes one (`packages/runtime-host/src/assistant/memory-network/corpus.ts:478-511`). The fact store beside it keeps an idempotency receipt per operation with outcomes and no content, and its correction verbs have no production caller.

**[Monomem](../../systems/monomem/) keeps three mutation logs, and none is both complete and kept.** `change_log` is written by triggers inside every writing transaction, so no path skips it, and a retention purge deletes its rows after 90 days (`src/store.ts:2309-2343`, `:5589-5600`). `audit.log` gets a line from every create, update, delete, supersede and quarantine decision, rotates past 5 MB and removes its sixth file (`src/security.ts:507-575`). `supersede_log` is never deleted from and records only replacements and their undos. **A change feed and an audit trail want different retention, and one table cannot serve both.**

**[OmniMem](../../systems/omnimem/) builds the log and gives it a lifetime.** The `audit` table takes one row per state change, delete, suppression, trust verdict, resolution and skill write, inserted in the change's own transaction with an actor set per entry point and the MCP client's name, and `forget` scrubs the forgotten text from earlier rows while keeping them (`crates/omnimem-store/src/audit.rs:1-23`, `:401-450`, `:573-630`). The default level is `lifecycle`, and `writes` and `full` add the rest. The default retention deletes every row older than ninety days, at startup and on each maintenance pass (`audit.rs:822-831`), so the report withholds the mark; `AUDIT_RETENTION_DAYS=0` keeps the whole log.

**[Luna](../../systems/luna-local-agent/) writes the log in the change's own transaction, erases a forget's words from it, and caps it.** Every writer in its fact store inserts a `fact_events` row — added, confirmed, dated, replaced, retired, restored, corrected, edited, forgotten, imported or unforgotten — with the fact's words then and an actor from a context variable each entry point sets: her tools, the extractor, the tidy pass, the memory page, the import and a forget's sweep (`mind/factstore.py:159-176`). A forget empties the words on every row about the deleted ids and appends a dated `forgotten` row with none, and the sweep empties any other row whose sentence is the fact again (`:179-215`, `:806-811`). That is the erasure this page asks for. `_trim_events` deletes rows past the newest 50,000 on each add and replace, and a committed test asserts the trim (`:218-219`), so the report withholds the mark; the log also covers the owner's facts and no other store.

**[Bot Board](../../systems/bot-board/) makes the store its own log.** `knowledge_docs` has no current-value table: a document is the row with the highest revision for its path, and both mutations only insert — a write at `MAX(revision)+1` behind a compare-and-set, a delete as a revision with `deleted = 1` and an empty body — with `author_id` taken from the token and a reason and sources on every row (`app/workspaces.py:53-66`, `:717-719`, `:760-791`). No path in the tree updates a row, so the log cannot be skipped. What it cannot do is forget: a deleted document's earlier bodies stay readable through `/history` and `?revision=N`, and the only removal is deleting the whole workspace, which drops its knowledge rows and the separate `workspace_audit` rows with no receipt (`:568-589`).

**[Graphicle](../../systems/graphicle/) keeps its strict log for deletions.** `am_deletion_receipts` takes one receipt per `memory.delete`, `source.forget`, connector delete, project delete and session forget, each with the requesting credential, a sequence and the previous receipt's digest. `deletion.verify` recomputes the chain, and nothing outside a tamper test updates or deletes a row (`crates/graphicle/src/deletion.rs:1880-1930`, `crates/graphicle/tests/it/deletion.rs:276-283`). A receipt names deleted documents by one-way hash, so it proves a deletion without keeping what was deleted. Saves and reviews go to `repo_memory_revisions` instead, and two paths rewrite its latest row's `data` in place (`crates/graphicle/src/claims.rs:237`, `crates/graphicle/src/workflows.rs:423`). **A deletion log can be the strict one when the save journal is not.**

**[obsidian-second-brain](../../systems/obsidian-second-brain/) appends the log line and leaves the log inside the tool's reach.** Every MCP save, update, replace and move appends one dated `action | description` line to `Logs/<day>.md` or `log.md` (`integrations/obsidian-mcp-server/vault_ops.py:794-809`, `:880-895`). To the same server the log is an ordinary vault note: `obsidian_replace_text` accepts it, and an edit to a bookkeeping surface skips bookkeeping, so rewriting the log leaves no line (`:50`, `:788-791`). Writes made with the agent's own file tools, which is how the commands write, are logged only when the model follows the prompt. The report withholds the mark.

**[CROW (llm-wiki-v2)](../../systems/llm-wiki-v2/) writes every mutation line in code and empties the file on reset.** Created, Merged and Revised lines name the source and model, and move, delete, folder and purge operations each append one. An append never rewrites the file, and a purge overwrites the lines it touches with `[purged]` at the same length and appends a receipt (`src/llmw2/bundle/store.py:1531-1550`, `src/llmw2/bundle/logfile.py:22-25`). `WikiStore.clear` rewrites `log.md` to its title, and `rebuild`, an MCP tool the agent holds, calls it; the project's test asserts *"a rebuild empties the log, then files again"* (`src/llmw2/bundle/store.py:1881-1904`, `tests/wiki/test_author.py:99-111`). The report withholds the mark.

**[Mnemosyne (28naem-del)](../../systems/mnemosyne-28naem-del/) keeps two logs, and only the narrower one survives erasure.** Every store, correction, promotion and dependency review appends to `local_ledger` in its own transaction, and those entries carry `memory_id` with `ON DELETE CASCADE`, so `forget()` removes them and leaves one erasure entry holding a count (`src/local/ledger.ts:23-58`). Consolidation receipts are appended with no `memory_id`, carry hashes rather than text, are ed25519-signed and chained by `prevDigest`, and `verifyConsolidationChain` with a retained head catches a deleted tail (`src/consolidation/gate.ts:325-336`, `:556-596`). The report rests the mark on that chain.

**[ZizkaDB](../../systems/zizkadb/) makes the memory table its own log and chains the deletions into it.** No path rewrites an event's content in `events`, and a correction is a new event naming the old one. Each insert checksums the row's content and audit fields and links it to the agent's previous chain hash under the agent row lock (`core/services/event_write.py:322-390`). Forget and retention move each deleted row's link and checksum into `event_tombstones` with a reason and a time, and seal the batch with a receipt digest, so `verify_chain` walks across an erasure (`core/services/audit_chain.py:150-218`). The chain is unkeyed, a tombstone names no actor, and deleting an agent or an account removes its tombstones with it.

**[Attested Memory](../../systems/attested-memory/) signs every entry and checks the ledger against the chain root the writer kept.** The ledger chains receipts per memory, each carrying its event hash, the previous root and Ed25519 and ML-DSA-65 signatures over the new root (`provenance-ledger/src/provenance_ledger/store.py:134-220`). `verify` requires the ledger's own key and a newest receipt equal to the `receipt_heads` row, which is not rebuilt after a one-time backfill (`:110-132`, `:269-322`); a database writer who deletes receipts and moves the head with them passes it. The market keeps the receipt id and root each append returned, and `reconcile_provenance --check` requires that receipt to be in the chain with that root and the chain to verify from genesis (`memory-market/src/memory_market/reconcile_provenance.py:66-124`, `provenance-ledger/src/provenance_ledger/store.py:324-350`), with tests against a real ledger. The bundled compose keeps both stores in one database, so a suffix removed with its head is caught only by `--check --against` heads exported and kept elsewhere. The log covers creation through either write path, verification and settled payments; grants and revocations append nothing to it, and the owner's go to a separate market table.


[Willder](../../systems/willder/) makes append-only a property of the table
and splits one mutation into three rows. `check()` writes the authorization
before any store is touched; `recordAppliedChange` writes
`memory.write.applied` or `memory.delete.applied` in the transaction that
writes the change-feed event, so a failed ingest leaves an authorization and no
applied row; `recordWriteEffect` records the partition the mutation ran against,
which differs from the authorized scope whenever the caller passed none
(`services/access/check.ts:1058-1140`, `:1409-1429`). A `BEFORE UPDATE OR
DELETE` trigger and a `BEFORE TRUNCATE` trigger refuse every role but a
superuser, with the cascade of a deleted org as the one exception, and an
insert trigger sets each row's position and SHA-256 in a per-org chain under a
row lock (`prisma/migrations/20261006160000_audit_log_tamper_evident/migration.sql:120-183`).
An ESLint rule allows one writer of the table. Two costs. The row holds ids and
scopes and not the text written. And a read's target is the query text itself
(`services/memory/guarded-store.ts:603-607`), so a name typed into a search
outlives a person erasure in a table the erasure cannot change.

[Engram](../../systems/engram/) has the record on its sync server and not in the local store. Each mutation pushed for an enrolled project is one row in `cloud_mutations` — sequence, project, entity, key, op, full payload, timestamp — and nothing outside a migration updates or deletes a row; peers pull it by sequence and the dashboard folds its read model from it. The local journal that feeds it is skipped for unenrolled projects, so a local-only install has version history for overwritten text and no mutation record. The row has no actor, and a payload pushed before a hard delete stays in the journal.

[Rakho](../../systems/rakho/) appends one `mutations` row per keep, redact, skip, forget and orphan, and nothing in the tree updates or deletes one (`src/rakho/storage.py:69-78`, `:458-499`). `forget` deletes the memories and leaves the refusal rows and the log, then adds a `forget` event holding counts and the filter, so a forgotten actor and one that never wrote are distinguishable. Three limits: the row is inserted after the data change has committed, the forget event names no ids, and a forget by id or session with no actor is logged under the actor `unknown`, which no actor's audit returns (`src/rakho/store.py:194`).

[Spookling Memory](../../systems/spookling-memory/) makes the audit the store's only history. Every triage, slow-path ruling, event decision, compaction and reset enters the decision table before it applies and is appended to `judgements.jsonl` with `fsync` when the pass ends, and the fact table is rebuilt from those records alone (`server/spookling_memory/core/sleep.py:183-185`, `:287-299`, `server/spookling_memory/store.py:189-193`). A record carries the source turn's hash, the raw tag, the verbatim spans, the route, the writer and the facts the tagger was shown. Two limits: the file is append-only by file handle, and `load()` hash-checks each turn but not each decision, so a hand-edited ruling replays as written; and there is no purge, so a secret in a shape the masker misses stays in the turn log.

[Persistent Mind Model](../../systems/persistent-mind-model/) is the case where the log is not beside the memory but is the memory, so the pattern's dashed edge runs the other way by design: every projection, the identity line and retrieval itself are read back out of the `events` table. Each row carries `prev_hash` and a sha256 over kind, content, meta and `prev_hash`, and a `BEFORE INSERT` trigger refuses any writer without a live fenced lease (`pmm/core/event_log.py:434-451`, `:1001-1021`). Two things fall short of tamper-evidence. No trigger guards `UPDATE` or `DELETE`, and the only chain reader, `ledger_metrics`, counts `prev_hash` discontinuities without recomputing a digest, so an edited `content` reads as intact; its tests assert `broken_links == 0` only on clean ledgers. And there is no erasure at all: no code path removes or redacts an event, so the deletion obligation this page names is not met.

[Renor Engine](../../systems/renor-engine/) is the same inversion in plain text. Every `store`, `supersede`, `retire` and `restore` is appended to `System/Memory Events Ledger.md` as a Markdown block naming the event it closed, the scope, the source, the user's statement and the authenticated writer, before SQLite is written, and the facts tables are replayed from the file at startup and on rebuild (`src/memory/lifecycle.ts:462-477`, `:1826-1827`). Every check that can refuse a write runs before the append, so a refused write leaves the bytes identical. Erasure is the one rewrite: it replaces a retired fact's event and its retire and restore events with one event holding the original digest and the ids it closed, and only the hosted dashboard reaches it (`:1860-1951`). Notes are outside the ledger, and the file sits in a folder anyone with access can edit.

[Praxis](../../systems/praxis/) records every SkillGraph mutation as a change set whose items hold the object's whole row as `before_json` and `after_json`. Apply, promote, deprecate, rollback and dedupe merge each open their own set, items are `INSERT OR IGNORE`, and no code deletes one (`src/praxis/commands/graph_audit.py:161-258`, `:308-374`). The log is also the undo: `rollback_change_set` compares each item's `after_json` with the current row and refuses without `--force` when an object moved since, then writes the rollback as a change set of its own (`:385-458`). Three limits. `praxis init-graph` re-upserts the seed graph through the same writer with no change set; rollback and conflict scans update the set header's status and metadata in place; and the chunk index the agent searches sits outside the log. A client delete does not reach the items either, so a client's evidence that was ingested into the graph keeps its node text there.

**[Tobs (DeepSeekBot)](../../systems/deepseekbot/) records what the Host observed and refuses to guess who wrote it.** Its memory is a Git repository the model edits freely, and beside it the Host's SQLite store keeps two insert-only tables: `memory_accepted_commits`, one row per new HEAD with actor kind, actor id and the Source Event or Human edit that caused it, and `memory_recovery_checkpoints`, one row per changed state with branch, HEAD, index-tree and working-tree hashes kept alive under hidden refs. A turn's commit is attributed to `botharness-host`, not the model. Coverage is the weak side: a capture failure is a warning while the mutation stands, a turn records only the HEAD it ended on, the hidden refs sit in a repository the model's Shell can rewrite, and erasing a Bot leaves rows naming content that no longer exists.

[VeritasGraph](../../systems/veritasgraph/) puts the audit row inside the write. `record_audit` joins the SQLite transaction of every ingest, import, clear, snapshot, restore, merge and compile write, so a change and its record commit or roll back together, and the only SQL touching `audit_event` is its INSERT (`veritasgraph/governance.py:41-60`, `studio_api/graphrag_engine.py:860-871`, `:1278-1283`). Each row's hash covers the previous one, and `GET /graphrag/audit/verify` recomputes the chain and names the row where it breaks. Three limits. The hash takes no key and the head is exported nowhere, so an operator who rewrites a row can rewrite every later hash. A row holds ids and counts, not the values a merge or an overwrite import replaced; the snapshot taken first holds those. And no committed test calls `record_audit` or `verify_audit`.

[DataMind](../../systems/datamind/) keeps two records of every memory call, and the one with the text outlives deletion. A hook appends each call through its data plane to `audit.jsonl` with the redacted arguments and an unkeyed, truncated SHA-256 chain, and a receipt ledger appends each write's outcome, stored, unchanged or failed, to a SQLite table written with `INSERT OR IGNORE` (`datamind/capabilities/hooks/audit.py:156-205`, `datamind/capabilities/ingest/ledger.py:162-174`). The audit record of a save holds the content and not the new id; the receipt holds the id and only a hash of the content. A hard `memory_forget` deletes the row and leaves the text in the audit file. Each MCP call builds a new hook that reads the file's last hash with no file lock, so two concurrent MCP processes on one profile can append two records naming one predecessor.

[Cartographer](../../systems/cartographer/) writes the record at the dispatch seam rather than in the store. Every MCP tool call appends an attempt before the handler and a completion after it to an `O_APPEND` JSONL file, each entry hashing its predecessor and signed with an Ed25519 key; the completion carries the commit sha, rotated segments leave a signed checkpoint, `required` mode refuses a call whose attempt cannot be written, and `audit verify` takes the public key from the operator (`internal/mcpserver/audit.go:252-317`, `internal/audit/audit.go:576`, `:1237`). Three limits. An entry holds ids and the sha, never content. `concept_batch` has no resource entry, so a batch names no concept. And the background auto-repair calls the wrapped handler directly and leaves no pair (`internal/mcpserver/autorepair.go:767-773`).

[obsidian-mcp (Kuminov)](../../systems/obsidian-mcp-kuminov/) is the near-miss that records changes it did not make, and then deletes the record. Its memory is a vault that a person and several agents edit, so `note_events` takes two sources: each write tool appends the kind, path, content hash, tool and API key or OAuth client after its publication, and each index pass appends what it finds that no tool recorded, rendered `human/sync`, suppressing a repeat of the latest tool event at the same path and hash (`src/services/change_feed.py:201-351`, `src/mcp_server/tools.py:1029-1044`). Seqs are per user under an advisory lock, so a stored `ev:<n>` cursor is exact. It is not append-only, and the mark is withheld: default retention deletes events older than 90 days or beyond 100,000 per user, a vault-root reassignment deletes the user's events, and a user deletion purges them (`src/services/change_feed.py:482-589`). An event holds a hash, never content, and a tool's own event is best-effort.

[Mnemosyne Hermes](../../systems/mnemosyne-hermes/) shows the per-handler version of the same gap. Its `audit_log` table sits in the engine's own SQLite file, stores ids and allowlisted metadata, and fails reads loudly; writes are *"best-effort so audit trouble never breaks memory mutations"*, and the wrapper swallows every exception (`hermes_memory_provider/audit.py:67-73`, `__init__.py:2286-2295`). The call is made per tool handler. Remember, update, validate, invalidate, forget and import emit one; turn capture, batch writes, approved writes, triples, mirror retirement and the nightly cron consolidation do not. The paths that skip it are the automatic ones. The mark is withheld.

[MemOS (Markgatcha)](../../systems/memos-markgatcha/) hashes the whole node and then verifies it through the read path. Each store, import, update and forget appends the operation, node id and a SHA-256 over content, summary, tags, namespace, canonical metadata, provenance, validity and TTL, chained to the previous entry and assigned its seq inside one `BEGIN IMMEDIATE` transaction, and `memos log verify --expect` checks the tip against a value kept outside the database (`src/tamper-log.ts:72-104`, `src/storage/sqlite.ts:1482-1529`). Three limits. The deep check lists live nodes with `queryNodes({ limit: 100_000 })`, which applies recall's defaults, so every quarantined or superseded memory reports as `deleted_without_log` (`src/tamper-log.ts:346`, `:363-370`). The TTL sweep, eviction and the session-end archive move change rows with no entry. And `quarantined` and `trust_score` are outside the hash, so a direct release from quarantine verifies clean.

[Entroly](../../systems/entroly/) records every write of a belief and none of the rewrites that change whether it is believed. `BeliefLedger.record` appends a hash-chained JSONL record per Python `write_belief`, including an update refused as weaker, and redaction deletes bodies and appends a chained record rather than editing history (`entroly/vault_time.py:530-617`, `:694-783`). Marking a belief stale, retracting it as ungrounded and moving its confidence after an outcome or a verification all rewrite the file in place with no record (`entroly/vault.py:945-1021`, `:1109-1236`, `:1239-1273`, `entroly/coupling.py:353-457`). On a default install the Rust compile and refresh paths write belief files with no record either (`entroly-core/src/cogops.rs:669-699`, `:1955-2002`). Redaction leaves the current belief file in place.

[Engrava](../../systems/engrava/) journals every mutation path it has and leaves the switch on the connection. With `journal_enabled`, each thought and edge insert, update and delete, the dedup bump, TTL expiry, the hygiene archive and GC, the retirement of a REFLECTION a delete fed, and the CLI's `gc` append a row with full before and after JSON and a SHA-256 over every column but the hash, inside the savepoint that makes the change, so a failed append unwinds the write (`src/engrava/infrastructure/sqlite/journal_writer.py:424-580`, `src/engrava/infrastructure/sqlite/engrava_core.py:7342-7351`, `src/engrava/cli/main.py:4337-4358`). The flag is a constructor argument and nothing stores it in the database, so a handle opened without it mutates a journalled file and the chain verifies (`src/engrava/infrastructure/sqlite/engrava_core.py:1876`, `:2027-2029`). The hash binds `created_at` and `entry_id`, so a backdated chain fails verification; the tests pin tail truncation as undetected and a `since` window as trusting the stored stamp (`tests/test_journal_verification.py:192-264`).

[MemForge](../../systems/memforge/) chains per memory and then archives the start of the chain. Consolidation, model revisions, cold restores and bootstrap append to `audit_chain` with the old and new text, a content HMAC and the previous record's chain hash for the same target, and a trigger refuses `DELETE` unless a session flag is set (`src/audit.ts:107-165`, `schema/schema.sql:966-981`). `archiveExpired` sets that flag and moves closed records older than 90 days to `cold_audit` with hashes only, while `verify` still requires an empty `previous_hash` at the first surviving record (`src/audit.ts:189-264`, `:347-386`). Hot-tier writes, supersession hints, validity changes and the Anthropic pull write nothing, and evictions are a count at target 0. **A retention job has to leave the chain verifiable, and the before-text is what a retention job most wants to drop.**

[Fist KB](../../systems/fist-kbskill/) binds its journal to the commit rather than chaining it. Each write appends one entry naming its revision, writer and operations, and every replacing operation first appends a numbered history entry holding the value it replaced, which `restore` can put back (`src/fist_kb/_engine/kb_write.py:348-378`, `:756-774`). The journal is rewritten whole on every commit, and `core.json`, replaced last, records its SHA-256, so every read and write refuses a journal edited outside the tool (`src/fist_kb/_engine/kb_store.py:244-249`, `:634-677`). Two limits. The hash covers one revision and nothing chains them, so a consistent rewrite of journal and core passes; and the writer is the name the caller supplies.

[ARC-Forge](../../systems/arc-forge/) keeps the record out of reach of everything that reads the memory. Each card write, published or failed, appends a row to `cards/cards.jsonl` with the game, the card id, the levels covered and the outcome. The attempt's request, response and text stay in `cards/<game>/Cnn/` beside it, in a directory set to `0700` before any player or reviewer starts. The row follows the publish rather than preceding it, so a process killed between the two leaves a card with no row (`agi3/work/arc_code/review_scheduler.py:726-783`, `:830-848`).

[Instar](../../systems/instar/) uses its journal as the recovery source and replays a subset of it. `SemanticMemory` appends a line for remember, remember-with-evidence, add-evidence, connect, forget with a reason, verify, supersede and import to `semantic.jsonl`, and rebuilds the graph from it when `open` finds corruption (`src/memory/SemanticMemory.ts:853-867`, `:649-757`). Replay handles five of those actions and treats supersede as informational, on the stated ground that its confidence cut has its own entry, which it does not (`:1919`, `:2167-2213`). A rebuild therefore loses every entity written with evidence and restores superseded facts at full confidence, and decay and the unwired GDPR erasure write nothing, so expired and erased rows come back too. The writer's vocabulary and the reader's were composed apart.

[Tiramemsu](../../systems/tiramemsu/) derives its mutation record from the fact table instead of keeping a second one. A statement is inserted once and may be stamped retracted once, with a kind (explicit, cascade, supersede, cardinality), and the `event` view is those two moments for every row; `BEFORE DELETE`, single-retraction and no-replace triggers, plus date guards tying each stamp to the active transaction, hold that for any writer of the SQLite file (`crates/tm-core/src/storage/ddl_v1.sql:72-108`, `crates/tm-core/src/storage/ddl_date_guards.sql:4-19`), and a raw-connection test proves the refusals (`crates/tm-core/tests/never_forget.rs:37-90`). The record cannot drift from the state because it is the state. What it lacks is an actor: who and why are optional statements about the transaction, and the MCP server never writes them.

[Lemory](../../systems/lemory/) records every write, approval, trash, restore and purge with the client's name, in a table that searches and asks fill too, and each insert deletes everything past the newest 1,000 rows (`src/lemory/storage/sqlite_store.py:98-106`, `:1389-1408`). The comment calls it a ring buffer for a dashboard timeline, and that is what it is: on an active vault the write that put a note there is evicted by the reads that followed it. Its opt-in git autocommit covers `save_memory`, `append_note` and console edits, not approvals, belief revisions or anchors (`src/lemory/ingestion/memory.py:31-57`). Mutations need their own uncapped table before a timeline can answer who wrote what.

[wallaby-agent-rules](../../systems/wallaby-agent-rules/) logs every write its CLI makes and treats every other write as a finding. Each event in `.memory/events.jsonl` carries a sequence number, the written file's SHA-256 and a truncated hash of the previous line, and `events verify` reports a broken chain and every logged file whose hash has moved since its last event (`extras/memory-governance/memory_governance.py:2895-2925`, `:2962-2989`). Its store is Markdown people edit by hand, so `events adopt` records such a change as an event rather than leaving a permanent alarm. Two limits: the actor is whatever the caller declares, and the chain is unkeyed, so it shows a careless edit and not a deliberate one.

[presence](../../systems/presence/) builds the chain and points it away from the memory. `audit.append` writes SHA-256-chained lines with a sidecar head that detects a truncated tail, and its producers are an integrity failure, a preset switch, a sealed snapshot's export or restore, and a rotation (`lib/audit.py:89-127`, `lib/presets.py:104-109`). No model or telemetry write is among them. The `zerotrust` and `enterprise-strict` presets set `model.audit_log` and `telemetry.audit_log` to true, no code reads either flag, and the one test that mentions them keeps the README's preset table saying "audit" wherever they are set (`presets/zerotrust.json:8`, `:13`, `tests/test_readme_presets.py:40`, `:51`). A whole-file `model replace` leaves no trace.

[Epicode](../../systems/epicode/) writes its audit entries as memories, so the memory pipeline acts on them. Bulk quarantine, bulk restore and the dry-run confirm route each create an `op_audit`-labelled memory through the ordinary create path, and `GET /v1/operations/audit-log` lists them (`backend/src/bin/cloud/memory.rs:1485-1494`, `:1629-1638`, `:3262-3279`, `:3305-3318`). The create path returns the existing id for identical text, so a second identical operation leaves no entry, and a near-identical one can supersede its predecessor. Entries under 40 characters are candidates for `memory_improve`'s LLM rewrite, and any entry can be purged (`backend/src/engine/gateway.rs:232-249`, `backend/src/engine/scheduler/api.rs:925-997`). Single-memory forget, delete, update and restore, and every background mutation, write nothing.

[symbion](../../systems/symbion/) keeps every version and gives up append-only to keep identifiers stable. A supersede appends the new version under the row's id and rewrites the replaced line under a fresh id, through a whole-file atomic replace (`src/symbion/store.py:1520-1541`, `:1893-1925`). The reason is in the code: cites in commits and chat had named versions since replaced. The chain stays whole and `symbion commit` puts each change in the store's git history, but no record is append-only, and `undo` and `discard` remove uncommitted lines outright. A stable id and an untouched line can both be had by keeping the id map in a second file.

[CheeseDB](../../systems/cheesedb/) has no update verb, so the store is its own mutation record. Lots, memories, scopes and recalls are appended to a hash-chained log, and a removal is a RECALL record carrying target, mode, reason and the cause that showed the item wrong (`internal/ledger/ledger.go:440-501`). Erasure rewrites a segment without the content and keeps every header, structure and chain hash, so the log still says what existed, when, and why it went (`internal/logfile/redact.go:15-31`). There is no actor: the key and signer fields are reserved at zero.

[ContextMemory](../../systems/contextmemory/) names a route `/wiki/audit` and serves the revision table through it. The export lists an app's Global Wiki rows by `UpdatedAt` (`src/ContextMemory.Infrastructure/Persistence/Postgres/PostgresGlobalWikiStore.cs:437-455`). A content change appends a revision, but a metadata-only change, an upsert with `overwrite: true` and the LLM digest rebuild all rewrite the active row in place, and supersession rewrites the old row's `UpdatedAt` (`:104-181`, `src/ContextMemory.Core/GlobalWiki/GlobalWikiService.cs:127-141`). No row names a writer beyond a caller-supplied `sourceId`. The listing answers which revisions exist, not what changed or who changed it.

[Graphium](../../systems/graphium/) records knowledge-page changes per run with page copies and the actor, and leaves the inverse of one recorded verb out. `archive_page` is a recorded operation; `restore_page` clears the same flags with no run and says so in its tool description (`src/mcp/upkeep/tools.ts:609-643`, `:885-899`). A second `set_source_date` in a row adds no revision because the previous activity already has that type (`src/mcp/upkeep/source-date.ts:174-181`), and runs are purged after 365 days (`src/features/knowledge-maintenance/types.ts:10`). Each gap is one line away from the recorder it skips.

[Claude Memory Kit](../../systems/agent-memory-kit/) hands its mutation history to git and gitignores the layers it prunes. Old handoffs are deleted because *"git keeps the past"* (`docs/ARCHITECTURE.md:84`), and promoted or merged cache lines go the same way. The setup skill's default `.gitignore` excludes `.claude/memory/MEMORY.md` and `context/handoffs/*.md` (`plugins/memory-kit/skills/setup/SKILL.md:119-129`), and the kit's own logs record hook runs, not memory changes (`plugins/memory-kit/hooks/session-end.sh:52`). History delegated to version control covers only the files version control is allowed to see.

[kgai](../../systems/kgai/) has no state but its log, so coverage is structural. Every graph mutation is a decision event appended to a per-install NDJSON shard with the previous event's hash as parent, and the Kuzu graph is a projection replay rebuilds, skipping any event whose hash or decision id does not verify (`src/internal/store/store.go:910-947`, `src/internal/engine/engine.go:608-616`). Pulled S3 segments must continue each foreign shard's chain (`src/internal/store/store.go:732-776`). One path rewrites history: sync replaces a copied store's retired shard with the remote's version and re-records the unpushed tail under the new identity, keeping each decision and its date and recording nothing about the replacement (`src/internal/remote/objectsync.go:190-231`). The actor is the install's configured name, and a decision's `author` is whatever the payload says.

[Marrow](../../systems/marrow/) guards a prepend-only log with a prefix check. `HistoryMdIntegrityHook` promises that past entries in `sessions/history.md` *"can never be silently edited, truncated, or overwritten"*, and accepts any patch whose `old_str` is a prefix of the file (`marrow_server/src/tools/utils/history_integrity.py:7-22`, `:58-65`). The whole file is a prefix of itself, so a patch naming it can replace every entry, and the server's own writer passes exactly that shape (`marrow_server/src/tools/session_pipeline.py:157-173`). Every save also copies the old file to `.history` under a name accurate to the second, through `shutil.copy2`, so a second save within that second overwrites the first one's snapshot (`marrow_server/src/tools/utils/filesystem_utils.py:59-74`). **An append-only check has to test that the new content ends with the old, not that the old begins it.**

[Junto Memory](../../systems/junto-memory/) has an insert-only log built for replication and records the creates, not the corrections. `emit_op_log` appends each Chroma write with a per-origin sequence, the actor and the full payload, and nothing in the tree updates or deletes an `op_log` row (`src/shared_memory/op_log.py:161-231`). `memory_change_status` and `memory_verify` emit nothing; the catalogue's `learning.superseded` has a sync applier and no emitter (`src/shared_memory/op_log.py:47`, `src/shared_memory/tools/sync.py:1143`). A failed emission leaves a gap that the docstring says a reconciliation pass backfills, and no such pass is in the tree. **A log peers replay has to carry the retraction, or every peer keeps the retracted value.**

[Mnemo (sattyamjjain)](../../systems/sattyamjjain-mnemo/) chains every mutation and names three of them wrongly. Each `agent_events` append holds a lock per `(chain, agent_id, thread)` across reading the head from a `chain_heads` pointer row and inserting, because timestamp order is not insertion order under concurrency (`crates/mnemo-core/src/storage/duckdb.rs:774-834`, `crates/mnemo-core/src/storage/migrations.rs:241-262`). PostgreSQL refuses UPDATE and DELETE on the table by trigger (`crates/mnemo-postgres/src/migrations.rs:294-320`). But `forget` appends the same `MemoryDelete` for archive, consolidate and decay, which leave the row recallable (`crates/mnemo-core/src/query/forget.rs:205-280`, `:327-358`). The in-process verifier walks non-deleted rows by `created_at`, which the consolidate code says a mid-chain delete breaks (`crates/mnemo-core/src/query/consolidate.rs:320-322`).

[MCP Engram Memory](../../systems/mcp-engram-memory/) keeps two audits, and only the narrow one says what changed. Every MCP call writes to `audit.journal`, numbered from the file under a cross-process lock and fsynced for every mutating or denied record (`src/McpEngramMemory.Core/Services/Governance/Persistence/FileConstitutionAuditStore.cs:6-17`). A record names the tool and principal, not the entry, so it answers who called `delete_memory` and not what was deleted (`src/McpEngramMemory.Core/Models/Constitution/AuditModels.cs:6-41`). The governed knowledge snapshot appends a version, a provenance assertion and an audit record whose operation id names artifact and version (`FileGovernedKnowledgeStore.cs:97-113`). **Dense sequencing proves nothing was removed; only the target in the record proves what was changed.**

[icelake](../../systems/icelake/) writes its history from the paths a person or the extractor drives and not from the ones that run on a timer. `dm_history` gets a row for an extracted creation, a supersession, an invalidation, a `forget` and a source edit (`src/icelake/ingest/executor.py:163-171`, `:248-282`, `src/icelake/api/facts_api.py:438-477`). Expiry, opt-in forgetting and cap pruning set `valid_until` with no row (`src/icelake/adapters/sqlite/store_facts.py:819-883`), and a manual `remember` and every reinforcement write none. Three of the six declared kinds, among them `reinstated`, have no producer, while `forget`'s docstring calls it *"reversible via history"*. **The automatic retirement is the one most in need of a record, and the easiest to leave out.**

[Trellis](../../systems/trellis-ai/) gets coverage from the write path rather than from the log. `SQLiteEventLog._append` is an INSERT and nothing in `src` updates or deletes an `events` row (`src/trellis/stores/sqlite/event_log.py:76-88`, `:168-198`); because the MCP, REST and CLI write paths build executor commands, each governed mutation leaves `mutation.executed` or `mutation.rejected`, and an overwrite adds `document.overwritten` with content digests. The two holes are on its edges. A failed emit is logged and stated on the result while the write stands (`src/trellis/mutate/executor.py:148-187`), and the feedback loop's noise demotion, which withholds documents from every pack, writes through `put_document` with no event at all (`src/trellis/classify/feedback.py:135`). **An audit inherited from a shared write path covers exactly the writes that take that path.**

[TIMPS](../../systems/timps/) chains its writes and its refusals and lets its deletes out. `EngramLog` HMACs each line over the previous hash, keeps a head anchor, rotates segments at 512, and re-derives its tail on every append so engines sharing a backend keep one chain (`packages/memory-core/src/EngramLog.ts:291-322`). `MemoryEngine.store` appends before the semantic commit, and a guard refusal is appended with the rejected content (`packages/memory-core/src/MemoryEngine.ts:885-893`, `:924-932`). The REST and gRPC deletes, `consolidate` and `runCompaction` rewrite `semantic.json` with no line (`packages/memory-core/src/server/routes.ts:123-157`), and the HMAC secret is stored beside the log, so the chain detects corruption rather than an editor with disk access.

[Skalex](../../systems/skalex/) ships the log and leaves its memory outside it. `createCollection(name, { changelog: true })` appends each insert, update and delete with the document, its previous state and an optional session to `_changelog`, and `restore` rebuilds a collection at a timestamp from it (`src/features/changelog.js:33-44`, `:74-113`). `useMemory` creates its collection with the default `changelog: false` (`src/engine/registry.js:80`), so memory writes are logged only if the host pre-creates `_memory_<id>`. Two mutation paths skip the log by design: historical replay, under the comment that it *"must not append its own changes to the archive"*, and the TTL sweep (`src/engine/pipeline.js:104-109`, `src/engine/ttl.js:58-81`). After either, replaying the log no longer reproduces the collection. **An opt-in log needs every mutation path inside it, its own restore included, or the replay it offers stops matching the store.**

[THOR](../../systems/thor-memory-bible-for-ai/) makes the log the only truth and leaves authorship outside the hash. Every create, revise, retraction, resolve, delivery, mark and refusal is an `event` row whose `this_hash` is sha256 over the previous hash and a length-framed quad of kind, entity, parent and canonical body; the projections are written in the same transaction and rebuilt by `verify` (`thor2/core/src/event_store/schema.rs:13-26`, `thor2/core/src/event_store/canonical.rs:13-19`, `:58-71`). The canonical form excludes actor, session and lineage as *"never decision input"* (`canonical.rs:43-54`), while `open_points.rs:241` and `disputes.rs:59` decide on `actor`, so a rewritten actor passes the chain check.

[Agent Memory Engine (ljftwq-dev)](../../systems/ljftwq-dev-agent-memory-engine/) seals the layer that does not change and logs none of the ones that do. Its letters table carries `BEFORE UPDATE` and `BEFORE DELETE` triggers that raise, and tests prove it with raw SQL (`engine/letters.py:60-75`, `tests/test_letters.py:25-46`). A letter is content the agent writes, not a record of a change. The episodic dedup merge overwrites a row's topic, summary and session_id, the decay purge deletes rows, and concept upserts rewrite state lines, all with no record (`engine/remember.py:198-205`, `engine/forget.py:88-91`, `engine/engram.py:131-134`). The one event log, `mood_event`, records a persona's mood (`engine/social.py:196-199`). **Immutability belongs on the record of mutations first, not only on the narrative.**

[ANTmemory](../../systems/antmemory/) has one write function, and that is what makes its log checkable. `Store::apply` opens an IMMEDIATE transaction, dispatches one command and commits, and each branch that changes a record, a goal card, a proposal or a shared value inserts an `events` row with actor, connection, conversation, model and a reason, old and new payload inside it (`crates/am-store/src/lib.rs:187-236`, `:262-278`). No statement in the crates updates or deletes `events` or the record text. The learned-word aggregates are derived: `rebuild_learned` deletes them and replays `learned_evidence`, and a test asserts the rebuild changes neither the event count nor the evidence rows (`crates/am-store/src/lib.rs:994-1008`, `crates/am-store/tests/commands.rs:294-335`). The actor is the client name the connecting process reports, so the log attributes a change to a label. **Route every mutation through one function and the audit property becomes a grep.**


[Mímir (sandro1123)](../../systems/mimir-memory/) puts the append-only rule in SQLite and loses coverage on the paths that skip its helper. `fact_versions` and `memory_events` carry `BEFORE UPDATE` and `BEFORE DELETE` triggers that abort, and each version snapshot stores its predecessor's hash (`mimir_v8/store.py:212-241`, `:888-906`). Create, update, supersede, tombstone and dispute write the event, the version, an audit row and the projector outbox through one helper (`mimir_v8/store.py:2134-2191`). Three writers go around it: the trust-score update rewrites confidence with no event (`mimir_v8/trust.py:141`), the decay archive writes an event and no version, and the tombstone restore raises `current_version` with an event and no version row (`mimir_v8/store.py:1702-1720`). The system's own verifier counts that last gap as a mismatch (`mimir_v8/operations.py:121-126`). **An append-only table proves nothing was rewritten, not that every change was written.**


[Cairn Remembers](../../systems/cairn-remembers/) puts immutability in the database, so the audit only has to cover one column. A `BEFORE UPDATE` trigger on `nodes` refuses any change outside a named set of scheduling columns, a `BEFORE DELETE` trigger refuses every delete, and an identity table defeats `INSERT OR REPLACE` (`cairn/vault.py:599-726`). The one change to whether a node counts is a one-way `void`, and `Vault.void` writes a `void_audit` node with the target and code path in the same transaction, rolling the void back if that write fails (`cairn/vault.py:1480-1503`, `tests/test_void_audit.py:69-88`). The CLI supersede and the backfill reset void without that call and write their own record, a tagged successor and one bulk audit node. Flag, tier and stability changes are unlogged. **When content cannot change, a trigger proves the coverage the audit would otherwise have to claim.**


[afair](../../systems/afair/) puts the rule in triggers and keeps its corrections in the same log. `events` and each entity-layer decision table carry a `BEFORE UPDATE` and a `BEFORE DELETE` trigger that abort, and tests issue the raw statements (`afair/substrate/schema.py:46-56`, `tests/test_substrate.py:314-343`). A correction is an `invalidate` event naming the target hash with a reason, and merges, retractions, edge reviews and edge invalidations are rows with an actor and a reason (`afair/agents/invalidation.py:58-86`, `afair/substrate/entities.py:734-790`). The proposal queues sit outside the rule: they are mutable and pruned past a retention window, and a decision the agent makes through `recall(decide=...)` is recorded as `operator`, the same name the MCP path gives a user's own decision (`afair/agents/pruner.py:151`, `afair/substrate/corrections.py:51-54`).


[AgentNavi](../../systems/agentnavi/) makes its two logs the source of truth and the database the copy. Every task write and every human correction appends a JSON line with an event id and a project snapshot, fsynced by default, before the SQLite transaction opens, and replay by event id rebuilds a deleted database (`src/agentnavi/eventlog.py:113-143`, `src/agentnavi/semantic_overlays.py:96-120`, `tests/test_replay_benchmark_semantics.py:152-186`). Neither file is opened except in append mode. A correction line records what and when and no actor, and `project remove` leaves both logs in place, so the record cannot be pruned short of editing the file (`src/agentnavi/registry.py:104-113`).


[KeenDreams Security Memory](../../systems/keendreams-security/) hash-chains one audit table per client database and lets an admin undo by sequence number. Triggers abort UPDATE and DELETE on `audit_log`, each row hashes the previous, and the admin page verifies both chains on every load (`worker/src/memory/audit.ts:4-17`, `:54-99`, `worker/src/web/admin.ts:368-369`). Each fact records the sequence of the decision that trusted, rejected or superseded it, and `rollbackTo` reverts every decision after a chosen sequence, then appends an entry naming what it reopened and reverted (`worker/src/memory/review.ts:73-116`). The log is the only record of the undone decisions: rollback clears the decision times on the fact rows, and `fact.confirm` stores an empty detail (`worker/src/memory/review.ts:34-39`).


[legends-empire](../../systems/legends-empire/) records one directory per operation and keeps the bytes each one replaced. `apply_bundle` writes `bundle.json`, a journal of every path's original and new SHA-256 with the operation type and approval hash, `backups/` of the prior content, and `changed-paths.json` at commit; a reused operation id with a different bundle is refused, and no product code removes a completed record (`claude_empire/transaction.py:4050-4114`, `:5038-5042`, `:5163-5275`). The journal file is rewritten as the state advances, it names no actor, and an edit made in Obsidian never reaches it. Because no mode deletes a note, every superseded version stays in the backups, which nothing prunes.

**[Ada](../../systems/ada/) separates the record of a mutation from the decision to keep the run.**
A `gravity_change` event names the word, channel and value of each candidate
link added or released. A thermal stop closes that journal but leaves the
previous head in place. To reconstruct the learner that resumed, start
with the receipt selected by `head.json`. Taking the most recent journal
can attribute a discarded change to the live learner.

[Meelin](../../systems/meelin/#7-write-mechanics) shows what a log misses when the duplicate path returns early. Repeating an old statement can reverse a replacement edge and change which note the agent receives. The matching branch in `remember` returns before `memory.created`, and the reversal emits no `memory.updated`. A replay built from those events can disagree with live recall.

## Tests to require

- Mutation and audit event commit or roll back together.
- Distinguish considered, returned, and injected memories.
- Rebuild derived counters from the event stream.
- Deduplicate retried event writes.
- Apply scope authorization to audit queries.
- Exercise retention and true-erasure procedures across events and backups.

## Related patterns

- [Governed write gateway](../governed-write-gateway/)
- [Evidence before belief](../evidence-before-belief/)
- [Rejected-value tombstone](../rejected-value-tombstone/)

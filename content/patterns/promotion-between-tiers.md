---
title: Promotion Between Tiers
eyebrow: Pattern · Lifecycle
description: Storage tiers are common, and so is a computable rule for moving a memory up one. Keeping the rule's inputs apart, capping it by provenance and recording why a memory moved are much rarer — and without them nobody can say what the long-term store is made of.
root: ../..
page_kind: pattern
stance: mixed
---

## Intent

If memory has storage tiers, name the rule that promotes between them, make it
computable, and be able to say why any given record is in the tier it is in.

The page makes two kinds of claim. A computable rule for moving a memory between
storage tiers — working to episodic, short- to mid- to long-term, a live store to
a durable file — is reported practice:
[MemoryOS](../../systems/memoryos/), [MemOS](../../systems/memos/),
[dsh-ai-memory](../../systems/dsh-ai-memory/) and
[cortexgraph](../../systems/cortexgraph/) each ship one. That the rule's inputs
stay separate, that provenance caps it, and that each promotion is recorded with
its reasons is argued, from partial instances named below.

The line with [trust-state machine](../trust-state-machine/) runs between *where
a memory is stored* and *what is believed about it*: a status that decides
whether a memory may be acted on — a corroboration threshold, an outcome-counted
ladder, a provenance cap on a `verified` label — belongs there, and this page is
about the move from one store to another.

## The problem

Tiering is a common structure in agent memory: short-term and long-term, hot
and archival, working and durable, core and recall. It is almost free to
describe, which is why so many systems have it.

What varies is the answer to **what moves a memory up**. The usual shapes:

- **No rule at all.** A summarizer runs every *N* turns and whatever it emits is
  now long-term. The tier boundary is a schedule, not a judgement.
- **A rule inside a prompt.** An LLM is asked to decide what is worth keeping,
  with the criteria in prose that nobody reviews as policy.
- **A rule nobody validated.** A formula with named coefficients, shipped at
  their defaults, with no ablation.

All three produce the same failure, and it is quiet: **the long-term store fills
with whatever the promotion path happened to favour**, and because the path is
unstated nobody can say what that was. Memory does not break; it slowly stops
being about the right things, and the only symptom is answers getting less useful
in ways nobody can attribute.

A second failure follows from the first. If promotion is unexplained, so is its
inverse — a record that never promotes is invisible, and *not* promoting is the
decision with no error message.

## The pattern

```text
tier boundary
   │
   ├─ a written rule, computable from stored fields
   ├─ inputs that are separately meaningful, not one blended score
   ├─ a ceiling: what a record's provenance forbids, regardless of use
   └─ a record of why this one promoted, queryable later
```

```mermaid
%% caption: promotion runs on a written rule over separable stored inputs, capped by provenance and recorded with its reasons; blending the inputs into one score is what makes a promotion unattributable
flowchart TD
    Rec["record in the lower tier"] --> Rule["written rule, computed from stored fields"]
    In["separable inputs:<br/>frequency · recency · importance · corroboration"] --> Rule
    Rule --> Cap{"does provenance justify the climb?"}
    Cap -- "no" --> Stay["stays — capped by its source,<br/>however often it is used"]
    Cap -- "yes" --> Up["promoted to the upper tier"]
    Up --> Why["decision recorded: inputs, rule, actor"]
    In -. "blended into one score" .-> Opaque["cannot attribute<br/>the promotion"]
```

Four requirements:

1. **Write the rule down**, as something a program computes rather than a
   sentence a model interprets. A formula with named coefficients can be
   ablated; a prompt cannot.
2. **Keep the inputs separable.** Frequency, recency, importance and corroboration
   answer different questions, and a single blended scalar cannot say which one
   promoted a record.
3. **Give provenance a veto.** Use should be able to raise a record's standing
   and never past what its source justifies — otherwise a guess that got popular
   becomes canon.
4. **Record the decision**, so "why is this in long-term memory" is a lookup.

## Why it works

It converts a boundary that everything crosses into a decision that can be
examined. Once the rule is computable you can ablate it, once the inputs are
separable you can attribute a promotion, and once provenance caps the ladder the
worst failure — a popular error becoming permanent — is structurally unavailable
rather than merely unlikely.

## Tradeoffs

- **A written rule invites false confidence.** A formula looks principled at a
  glance; unvalidated coefficients are a prompt with extra steps.
- **Separable inputs cost schema.** Four fields where one would do, each needing
  a definition and a writer.
- **A ceiling can be wrong.** If provenance is asserted rather than verified, the
  cap inherits the honesty of whatever set it.
- **Promotion is one-way in most implementations.** Demotion is rarer and harder,
  and a monotonic ladder means an early mistake is permanent unless correction
  lives on a different axis.

## Cost to adopt

**Build:** the fields the rule reads, the rule itself, and a place to record why
a promotion happened.

**Forces elsewhere:** retrieval must respect tiers or they are decoration, and
the background pass that promotes needs the same recoverability as any other —
a promotion pass that dies halfway leaves the boundary in an undefined state.

**Ongoing:** the coefficients are a tuning surface with no natural feedback. If
nothing measures promotion quality, the rule is frozen at whatever its author
guessed.

**Skip it if** you have one tier. Two tiers with no rule is worse than one tier,
because it implies a judgement that is not being made.

## Seen in the atlas

### Read these first

- [Cambium](../../systems/cambium/) — names the inputs that must not qualify a promotion, which is the half most rules leave out.
- [Agent Memory Forest](../../systems/agent-memory-forest/) — a rule computed from one input a person can count by hand.
- [HiveDock](../../systems/hivedock/) — the top tier is gated on a person, and the scheduler holds the key by default.
- [Turbo Quant Memory](../../systems/turbo-quant-memory/) — promotion by copying, with the correction left behind in the lower tier.
- [Lumina](../../systems/lumina/) — a person takes the decision, and the record is live in the lower tier while it waits.

### The computable rule — reported

[MemoryOS](../../systems/memoryos/) writes the rule down, which is the right
instinct and shows the trap: `alpha·N_visit + beta·L_interaction + gamma·R_recency`
with all three coefficients left at 1 and no ablation. Because the terms are
summed, `L_interaction` means **a long conversation scores like a
frequently-revisited one** — verbosity is indistinguishable from importance, and
long-term memory is built from what wins. It also keeps a *second* access counter
for LFU eviction, so the number that decides what is hot and the number that
decides what is deleted can disagree about the same segment.

[MemOS](../../systems/memos/) has the same shape one step further out. On a
timed trigger its scheduler sorts working memories by an importance score
weighting list position, a keyword score and a recording count
`[0.9, 0.05, 0.05]`, and copies the top slice into activation memory as KV-cache
items — one blended scalar, so which input moved a memory is not recoverable.

[cortexgraph](../../systems/cortexgraph/) promotes out of its live store into a
Markdown vault a person reads: a memory above a strength threshold and with
enough use is written out, and `promoted_at` and `promoted_to` are set on the
row.

[dsh-ai-memory](../../systems/dsh-ai-memory/) shows both ways a tier rule fails
without any model involved. Working notes move to episodic after an age, and
episodic notes to an untimed `profile` tier after an age once `access_count`
reaches a minimum of two. Its `chat` preset expires a working note at the same
age it would promote it, and `consolidate` checks the TTL first, so under the
preset the plugin ships an unpinned working note is deleted rather than promoted
— pinned notes skip expiry and can promote — while the type's own doc comment
says to set retention longer than the promote delay. And `access_count` is
incremented for every hit the per-prompt prefetch returns, 128 of them with no
floor, so being injected twice is being accessed twice and the profile tier fills
with whatever lasted a week.

[dsh-layered-memory](../../systems/dsh-layered-memory/) promotes L1 records into L2 scene files on a count, and hands the next tier the wrong set. The per-family counter `newMemoriesSinceL2` accumulates across extractions, but when it reaches five the scene pass receives only the records of the extraction that crossed it, and the counter resets to zero. Records from every turn that stayed under the threshold never reach a scene, nor the persona built from scenes, unless a rebuild runs; the rebuild's own comment names the gap. A count that decides promotion has to travel with the items it counted.

Other systems tier with no rule over stored fields at all.
[Letta](../../systems/letta/)'s core, archival and recall tiers are written by
the agent's own tool calls, so the rule is whatever the model decides — the
rule-inside-a-prompt shape. [LoongFlow](../../systems/loongflow/)'s stm, mtm and
ltm pass material through a `Compressor`. [Mercury](../../systems/mercury-agent/)
is not one of them: its heartbeat moves `active` and `durable` rows unseen for
30 days into a `subconscious` tier ordinary recall does
not search, and recall promotes a row back when fewer than three conscious
matches clear a health threshold — but `last_seen_at` moves on a merge or a
promotion, not on retrieval, so a memory in daily use still demotes.
[Redis Agent Memory Server](../../systems/redis-agent-memory-server/) works the
other end of the lifecycle: its forgetting policy combines TTL, inactivity,
pinning, per-type allowlists and budget pruning, and what it selects is deleted
rather than moved to a lower tier.

[sqlite-memory-mcp](../../systems/sqlite-memory-mcp/) builds a governed promotion from candidate claim to canonical fact and then opens two doors beside it. The governed door, `promote_candidate`, takes its mode from the caller and defaults to `human_confirmed`, so the agent that extracted a claim can promote it by omitting an argument. The ungoverned door runs on every observation write: a regex claim gains 0.1 confidence per matching observation and is inserted into `canonical_facts` as `auto_lazy` at 0.85, three or four sentences in, with no gate consulted. Both land in one table and render identically as FACT in the context pack, so the tier boundary records who promoted a fact without changing how it is read.

[eMEM](../../systems/emem/) computes its tier rule from the wrong clock. Its archival sweep selects `long_term` observations whose event `timestamp` is older than `archive_after_seconds`, while the setting is commented as time spent in `long_term`, and no column records when a row was promoted — so all but the last hour of a long episode is archived on the first sweep after consolidation. The tier DBSCAN rejects has no exit at all: noise points stay `short_term`, which archival never selects, and are re-clustered on every time-window pass for as long as the file exists.

[Roampal Core](../../systems/roampal-core/) computes its tier rule from ratings the consuming model gives. Summaries enter `working` at 0.5 and move to `history` at 0.7 with two uses, and to `patterns` at 0.9 with three uses and five successes counted since promotion; `unknown`, meaning the memory was shown and not used, subtracts 0.05, so retrieval noise drifts a pattern toward demotion. A working row not promoted within 24 hours is deleted, and demotion keeps the original `created_at`, so a demoted pattern past 30 days is deleted at the next history cleanup. The companion paper's headline accuracy was measured with promotion and decay disabled, so its own benchmark does not measure the rule.

[archeus](../../systems/archeus/) promotes a lesson from one project's graph into the user-level CLAUDE.md by recurrence: a reviewed lesson needs two projects and a pending one needs three, with the comment that *"waiting for a manual approval that never comes is why this feature sat empty"* (`claude_sessions/conventions.py:20-26`). The rule is computable and the threshold is provenance-aware, which is the shape this pattern asks for. It also shows the cost: the promoted tier is read by every session on the account, so a lesson nobody approved reaches the widest scope the system has, while the per-project tier it came from still withholds it.

[HeurChain](../../systems/heurchain/) is the tier move with its sign reversed in the name. Records leave the searched set for a vault when `ln(access_count) - d * ln(age + 1)` falls below a threshold, with `d` set per namespace, and the hourly sweep that applies it ships as a dry run that only logs. The single-record endpoint is named `/promote`, is not gated by the dry-run flag, and writes no audit row; its handler computes the same activation and moves the record to the vault when it is below the threshold, which its description states and a committed test asserts. Under the shipped settings a never-retrieved record in the fastest tier qualifies about thirteen minutes after it was stored, so one call to the verb named promote removes the fact from search. The way back is an admin endpoint, or an MCP restore tool the operator has to switch on. The source comments also record why a fixed threshold was abandoned for a rank cut: the activation is unbounded downward, so every threshold eventually archives every record that is never re-read.

[Agent Memory Forest](../../systems/agent-memory-forest/) computes its tier rule from one input a person can count by hand: the distinct local dates on which a subject's own Timeline lines record something. Two days admit an entry on a collection page to a leaf and five give a leaf subject a branch; a branch of an allowed type becomes a tree when three sub-topics each span five days and hold three leaves, and a `standing` line recording the owner's words admits at once. Lines about the agent's own work, reference lines and superseded lines count no day, and no level goes down (`src/memory_forest/levels.py:1-28`, `:78-99`). Each change runs through the move tool as one checked plan and logs its reason, which a test reads back. Retrieval does not respect the tiers it builds: search ranks registry names, then words, across every layer the reader may see.

**[Turbo Quant Memory](../../systems/turbo-quant-memory/) promotes by copying, and the correction stays behind in the tier it was made in.** The move is the agent's: `promote_note` writes the project note into the global store under the same `note_id`, active, with a `promoted_from` record (`src/turbo_memory_mcp/store.py:519-543`). From then on the two are separate records. `deprecate_note` on the project note never reads `promoted_from` (`:545-596`), so a decision superseded in its own project goes on being served to every project's `global` and `hybrid` search, and the tests use exactly that to make global-only notes (`tests/test_recent_context.py:177-211`). `write_global_note` checks nothing before writing (`:387-420`), so promoting the original again rewrites a retired global copy as active and drops its reason and replacement pointer. A promotion that makes a second record needs the retirement to follow the link back, or a check on write that refuses to overwrite a retired copy.

**[HiveDock](../../systems/hivedock/) gates its top tier on a person, and its scheduler holds the key by default.** Extracted records are live in L1, L2 is a map-reduce written published, and L3, the profile injected on every prompt, is written as a draft that only `publish_memory_layer_document` may make current, which its own docstring says (`src-tauri/src/telemetry_store/memory_store.rs:795-843`). The L2/L3 scheduler calls `draft_l3` and then publishes the result in the same function, and its setting defaults to enabled (`src-tauri/src/memory_ingest/layers.rs:584`, `:763-790`). The draft state and its filter are real, and on default settings the review step is a no-op. A promotion gate needs its unattended path to produce the draft and stop.

**[SwarmVault](../../systems/swarmvault/) has two promotion rules, and the one without gates runs first.** A five-gate scorer on distinct sources, confidence, agreement, graph degree and age ships disabled (`packages/engine/src/candidate-promotion.ts:3-12`, `:48-84`). Compile applies its own rule regardless: a candidate whose source ids overlap its previous ones by a Jaccard of 0.5 is promoted, and a pending candidate forces that compile to run (`packages/engine/src/vault.ts:884-886`, `:5392`). One unchanged source seen twice scores 1.0, and the committed test promotes on exactly that (`packages/engine/test/compounding.test.ts:378-439`). Repetition of the same evidence is not corroboration; a promotion rule needs a count of distinct sources at least.

### Separate inputs, a ceiling, a recorded decision — argued

No system cited here has all three on a storage-tier move; each has part.

**Separate inputs.** [NOOA Memory](../../systems/nooa-memory/) keeps
`importance`, `salience`, `confidence` and a spaced-repetition `strength`
apart, and retrieval moves only the last. Its paper adds the detail that closes
the loop: "injected memories are not reinforced, so what the harness surfaces
does not distort the usage signal" — the fix for dsh-ai-memory's prefetch.

**A ceiling.** [Core Memory](../../systems/core-memory/)'s 1.x line, read at
[`b3857ff5c771d8c2b17ed2d19326de1fac19dbfd`](https://github.com/JohnnyFiv3r/Core-Memory/commit/b3857ff5c771d8c2b17ed2d19326de1fac19dbfd)
and frozen on its `v1.x` branch, caps a ladder by its source. Grounding —
`observed`, `extracted`, `inferred`, `speculative` — bounds the C/B/A
`confidence_class` a bead can reach: a speculative bead "cannot reach canonical
status", explicitly "not via recall, not even via promotion", and committed
cases assert it across an index rebuild. The ladder it caps ranks and sets
assembly depth rather than moving a bead between stores, so this is the
ceiling shown on a confidence ladder; a status cap of the same kind is on
[trust-state machine](../trust-state-machine/). The 2.0 rewrite dropped the
ladder with promotion.

**A recorded decision.** [CSM](../../systems/csm/) promotes from a candidate
queue into durable memory through five gates — confidence, reinforcement,
zero contradictions, evidence references and distinct source sessions — and
every decision carries a `thresholdChecks` object with actual against required
for each, so a promotion report explains its own refusals. It ships disabled
and dry-run by default, and `minSessions` defaults to 1, which makes the
session-diversity gate a no-op until an operator raises it.
[OmniIntelligence](../../systems/omniintelligence/) records the same thing on a
status ladder: every transition writes a row with a `gate_snapshot` of the gate
conditions at transition time, under a foreign key that refuses deletion.

[Cambium](../../systems/cambium/) names the inputs that must not qualify. Its
status standard says *"A status MUST NOT be upgraded directly because the file
exists, its length reaches a threshold, or automated checks pass"*, and its
deterministic scripts emit only `fail` and `candidate`, so the tooling can
nominate work and has no outcome that promotes. It governs status axes on wiki
pages rather than storage tiers, and nothing in the repository enforces the
prohibition; the list of cheap signals — an age, a size, a passing check —
applies to a storage-tier rule unchanged.

The measured warning comes from NOOA Memory's paper, and it applies to whatever
promotion produces: reflection records are "22% of rows yet ~1% of both read
channels". A fifth of that store is distilled material that retrieval almost
never surfaces. Promotion succeeded; usefulness did not follow.

[Mind](../../systems/mind/) ships the simplest computable rule on this page and records none of its reasons. Tier 1 holds 25 and tier 2 holds 50 non-pinned memories per space; every non-pinned `memory_read` promotes the memory one tier, and a write or promotion into a full tier demotes the unpinned row with the oldest `COALESCE(last_accessed_at, created_at)` (`src/store/repositories/memory-repository.ts:126-169`, `:571-590`). Nothing is ever evicted to deletion, and tier never enters the search score. The one input is a read, which also serves inspection, so the protocol has to tell the model to pass `noPromote: true` when it only looks; no row records why a memory moved, and access promotion leaves `changed_at` untouched.

[DNA Memory](../../systems/dna-memory/) has the two tiers, and the move between them is a format check. Proposals from agent-emitted markers and from regex classification of transcript lines wait in `candidate_events` as `pending`, and the README, the value metrics and the client guide all call them reviewable. The daily maintenance job that drains the queue promotes every pending proposal whose type is known, whose summary is non-empty and which matches none of three credential patterns. No operation lets a person admit or refuse one, and the guide lists the daily job among its scheduler labels. The test covering the move is named for reviewed proposals and queues one that nobody reviewed. Confidence, importance and source refs travel with each promoted memory, and none of them gates the move, so the long-term store is whatever the extractor matched.

[culi](../../systems/culi/) promotes on a count the producer keeps. A mined lesson or rule is a `candidate` that no injection path reads, and the miner's own dedup verdict on a later session raises its observation count; at `confirm_at`, default 2, the card confirms and retires whatever it names as superseded (`internal/learn/mine/cards.go:126-165`). The card records the count and not which sessions produced it. A rule the model rates at 0.8 or more with non-empty evidence skips the count and joins the session-start baseline at once, on two fields the model fills (`:28-35`). The review screen calls itself optional and decides sooner.

[Hivemind (Lesur)](../../systems/hivemind-lesur/) promotes notes into a Markdown bank by model judgement and makes the model account for the move. Each note in a consolidation batch must be cited by a section edit or listed in `discarded_notes` with one of four closed reasons; a plan that leaves one out is corrected once and then refused, and only accounted notes are deleted. The accounting does not reach the bank: a bank line carries no reference to the note it came from, the note is deleted, and a discard survives as a log line with its reason. The next tier is a full-space snapshot taken before compaction, which a worker indexes into a long-memory archive that `long_query` interleaves with current results, so a line the bank retired is still served one tier further out, labelled only by its capture time.

[STUAIM](../../systems/stuaim/) builds both tiers and no move between them. A verified closeout compiles into a candidate carrying exactly the registry's fields and `state: "current"`, written under `.icm/workspace/wiki/memory-candidates/` as `project_local_candidate` (`adapters/pi/project-workflow/memory_claim_candidate.py:76-101`). The registry it is shaped for is created empty with its hash pinned in `home.json`, and the home's doctor reports any change as made *"without reviewed promotion"* (`harness/home.py:382`, `:417`, `:849-851`). No command reads the candidates or re-pins the hash, so promotion is a person editing two files, and the planning gate meanwhile accepts the empty registry's abstention as a memory search.

[agent-memory (MongoDB partners)](../../systems/mongodb-agent-memory/) has a promotion rule with no input. `_promote_to_ltm` moves short-term documents with importance of at least 0.6, two accesses and an age over an hour (`agent_memory/services/consolidation.py:133-180`); `store_stm` writes every short-term document at 0.5 and nothing in the library rescores one, so the only producer of a qualifying document is the demo seed, which sets importance and access count directly (`examples/memory-ui/demo/seed.py:282-292`). Long-term memory is filled another way: every human message of 31 characters or more is written as a long-term candidate at store time, a length rule standing in for the promotion decision. The test pinning that promotion re-stamps the expiry runs on fixtures with importance 0.9.

[Daemonkey](../../systems/daemonkey-agent/) demotes by age and promotes by use, and every write wipes the use counter. When a core profile cell exceeds its token cap, the write moves the oldest dated entries to a sunk section that is indexed and never injected; undated entries count as principles and never move (`agent_tools/update_bro_note.py:913-960`, `workers/memory_reaper.py:499-561`). Every six hours, sunk entries whose chunk search has returned three times move back into the core (`workers/scheduler.py:445-468`, `workers/memory_reaper.py:633-704`). The count lives on the index chunk, which `incremental_update` deletes and recreates after every profile write (`workers/memory_index.py:954-1027`). It therefore measures recalls since the last write, and an entry inherits the hits of the 2,000-character chunk it shares (`workers/memory_reaper.py:581-619`). The weekly LLM summary enters by the same door: staged as sunk, promoted only once recalled (`workers/state_condenser.py:477-560`).

[Lumina](../../systems/lumina/) records the decision and makes a person take it. A model's request through `palace_remember` or `palace_hall` for layer 0 or 1, the layers injected into every owner turn, is written at layer 2 and staged as a pointer; the generic approval refuses that kind (`tools/palace.py:1715-1757`, `tools/pending_actions.py:93-105`, `:159-166`). The Settings dialog renders the record from a live read, and its Approve click mints a single-use, 120-second approval bound to a digest of every field shown. The executor re-reads inside the write transaction, refuses on any change, moves the record without touching its lower-trust bit, and writes a receipt keyed on the approval (`core/palace_promotion.py:391-491`). The tier rule is a person, and it falls short of a review gate: the record sits in the lower tier, searchable and injectable, while it waits, so the click decides permanence rather than use.

[Aikito](../../systems/aikito/) has the two tiers as directories and the rule as prose. `inbox/` holds notes from Chat Distiller or a person that the docs say agents *"must not treat ... as established project constraints or durable memory"*, and `memory/notes` holds what has *"earned long-term trust"* (`docs/inbox.md:10-11`). No command moves a note between them and no read path consults which directory a note came from. The agent writes `notes/` directly whether or not anything passed through the inbox, so the tier separates material by where it was put rather than by what checked it. The inbox is also absent from the workspace `.gitignore` template that the docs say ignores it (`src/aikito/templates/gitignore:1-8`).

[COORD-Harness](../../systems/coord-harness/) fills the lower tier on a fenced schedule and has no move out of it. At session close-out, each current ruling the agent marked `memory_candidate` becomes a `proposed` row in `memory_proposals`, after a near-duplicate check against the accepted-memory mirror (`src/coordharness/coord/coord_db.py:12196-12250`, `src/coordharness/knowledge/proposal_producer.py:88-137`, `:180-196`). `review_proposal` and `promote_proposal_to_fact` hold the move to the fact ledger, and neither has a caller on the CLI, the MCP server or the board (`src/coordharness/knowledge/memory_proposals.py:343-427`). Meanwhile `knowledge_search` serves the `proposed` rows, so the unreviewed tier is the one agents read (`src/coordharness/knowledge/context_federator.py:745-756`).

[Claude Memory Kit](../../systems/agent-memory-kit/) has a rule a person can check by eye and a gate the agent holds. A hot-cache pattern becomes a candidate for a knowledge article or a rule when its dated lines show it on three or more distinct dates, and the close-session skill tells the agent to ask in the chat before writing (`plugins/memory-kit/skills/close-session/SKILL.md:33-47`). The agent that asks also writes, with the Edit tool the skill pre-approves for `knowledge/**` (`:4`). The promoted lines are then deleted from a cache the default gitignore keeps out of git (`plugins/memory-kit/skills/setup/SKILL.md:119-129`), so nothing records which yes admitted which rule.

[Agent Memory Bridge](../../systems/agent-memory-bridge/) builds the lower tier, refuses every shortcut out of it, and ships no way out. Audits and a lifecycle hook stage `needs_review` candidates with `is_learning_candidate = 1`, hidden from every read unless a tag filter asks; `revise` and `promote` refuse them (`src/agent_mem_bridge/revisions.py:187-209`, `src/agent_mem_bridge/promotion.py:51-54`). A review receipt records `durable_mutation_performed_by_review: false`, its only writer outside tests seeds a benchmark fixture, and the workflow's accepted path is to `store` the record again — the tool the agent already holds, which writes straight into recall (`src/agent_mem_bridge/learning_candidates.py:209`, `src/agent_mem_bridge/review_queue.py:389-406`, `src/agent_mem_bridge/review_workflow.py:174`).

[SophiaGraph](../../systems/sophiagraph/) puts the rule in the helper and leaves the door beside it open. A candidate waits in a table no list, search or retrieval reads, and `apply_candidate_promotion_plan` refuses one that is not `approved` or whose evidence refs it does not carry (`src/sophiagraph/candidate_review.py:251-287`). The store's own `promote_candidate`, which the plan calls, reads no status, and the package's OpenMinion contract test stages a `proposed` candidate and promotes it with that method (`src/sophiagraph/storage/sqlite/__init__.py:1053-1083`, `tests/test_openminion_submission_contract.py:18-54`). `put_candidate` accepts a candidate already `approved`, the reviewer is a string or the HTTP principal that also holds the record `PUT`, and the MCP tools write records without touching the table. A promotion is recorded as an audit event only when the caller passes a recorder; the default discards it.

[Cairntir](../../systems/cairntir/) has two promotion ladders with opposite gates. Evaluated procedures move to `promoted` only when an `operator_approval` callback returns exactly `True` for the revision and evaluation hashes shown, re-checked inside the write transaction (`src/cairntir/procedures.py:1182-1214`); every `ProcedureBook` built under `src/` passes no callback, and no CLI command or MCP tool reaches `promote`. Discoveries, the ladder the agent sees, take any state at creation through `cairntir_discover`, and a promoted one is written to the ESSENTIAL layer that every session loads (`src/cairntir/learning.py:155`). A later rejection appends a leaf and leaves that ancestor in place. **A demotion that appends has to move what the promotion moved.**

[Continuity Plane](../../systems/continuity-plane/) sends an imported record back down the tiers when its source changes. A consented Claude or Codex note is re-read at every controller start and written as a `candidate` lesson unless its content hash matches the stored one, so an approved note returns to review after any edit (`continuity_plane/controller_memory.py:468-537`, `:540-563`). The same rule erases a revocation: an edited revoked note becomes a candidate again. Promotion is `memory adopt`, a CLI verb that takes a reason and no actor (`:151-177`), and a second, ungated tier sits in the repository, where `memory share` exports approved records that the start packet injects without reading any status (`continuity_plane/controller_session.py:13-50`).

[Meelin](../../systems/meelin/#9-reliability-safety-and-trust) counts a preference differently depending on how it entered the prompt. A preference added by the project-rule pass earns no hit. The same preference can enter the initial ranking without a word match and earn a hit there. At 3 hits an eligible preference can be copied into global memory. Test the promotion counter with unrelated requests as well as deliberate searches.

## Tests to require

- State the rule, then compute it by hand for ten promoted records and ten that
  were not. If you cannot, it is not a rule.
- Ablate each term. If removing one does not change which records promote, it is
  not doing work.
- Feed the system a long, low-value exchange and a short, decisive one, and
  check which promotes.
- Assert a low-provenance record cannot reach the top tier by any amount of
  retrieval.
- Measure what fraction of promoted records are ever read back. If the top tier
  is not being retrieved, promotion is a cost with no return.
- Kill the promotion pass halfway and assert the tier boundary is still
  well-defined.
- Check that retrieval actually respects the tiers, rather than ranking across
  all of them and rendering the boundary decorative.

## Related patterns

- [Decay and reinforcement](../decay-and-reinforcement/)
- [Trust-state machine](../trust-state-machine/)
- [Evidence before belief](../evidence-before-belief/)
- [Gate the expensive path](../gate-the-expensive-path/)

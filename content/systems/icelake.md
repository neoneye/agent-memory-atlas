---
title: "icelake"
eyebrow: "Discord bot memory whose recall is gated by who can read the reply"
description: "A Python library that extracts facts about Discord members from chat and serves each one only into replies everyone reading could already see."
root: ../..
page_kind: system
source_name: "nulzo/icelake"
source_url: https://github.com/nulzo/icelake
archive_name: "nulzo--icelake"
revision: 58f63701a187daa20e3847dc1be61956ce600d07
revision_url: https://github.com/nulzo/icelake/commit/58f63701a187daa20e3847dc1be61956ce600d07
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with pyproject.toml; no rider"
size: "21,610 lines of Python in 108 files under src/icelake; the memory core is ingest/ (pipeline 1,093 lines, reconcile 312, executor 327), retrieval/, permissions.py, governance.py and the SQLite adapter (store_facts.py 955, connection.py 430)"
activity: "111 commits from 24 August to 6 November 2026, 96 by nulzo and 15 by github-actions[bot]; version 0.7.11"
tests: "714 test functions in 65 files under tests/ (16,118 lines), plus 15 golden scenarios in evals/golden replayed through the pipeline with a scripted LLM"
capabilities: "scope_enforced, audit_log, negative_eval"
capability_evidence:
  scope_enforced: "the fact store on every recall arm, keyed on guild and gated by source channel | src/icelake/retrieval/service.py:98-101, :145-151, :206-227, src/icelake/permissions.py:64-70, :92-130, src/icelake/adapters/sqlite/vectors.py:97-106, src/icelake/adapters/sqlite/store_facts.py:422-423 | RecallService keeps a fact only when its guild_id matches the query, it is active and valid now, and no participant is opted out or purged since it was stamped; with an audience (required by default) every source channel the fact cites must be readable by everyone who can read the reply channel, checked live through Discord, failing closed, and graph hops and summaries are dropped. Limit: the raw facts.search and facts.list_for_subject administration reads apply consent and the guild but not the audience | tests/unit/test_audience.py:172-184"
  audit_log: "dm_history, one row per fact lineage event | src/icelake/adapters/sqlite/connection.py:90-98, src/icelake/adapters/sqlite/store_facts.py:461-477, src/icelake/ingest/executor.py:163-171, :248-256, :274-282, src/icelake/api/facts_api.py:438-447, :469-477, src/icelake/api/sources.py:71-80 | append_history inserts kind, time, detail and fact version and nothing updates a row; extracted creation, supersession by extraction or correction, invalidation by extraction, admin forget and source edit or deletion write it. Limits: a manual remember, every reinforcement and the maintenance sweep's expiry, forgetting and cap pruning write no row, three of the six declared kinds have no producer, and a purge deletes the purged facts' rows | tests/unit/test_privacy_purge.py:28-47"
  negative_eval: "the audience gate on the recall read path | src/icelake/permissions.py:92-130 | four facts with known, other, mixed and missing source channels; the gate must return exactly the one cited only in the reply channel, so the private, the mixed and the uncited fact are asserted absent from a populated result | tests/unit/test_audience.py:26-37"
stack_storage: "sqlite, mongo, memory"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A short third-person fact about one Discord member or about the whole server, with category, confidence, tier, attribution (self, third party, manual), cited source messages snapshotted at ingest, linked users and entities; plus per-member and server digests and a relation graph"
  storage: "SQLite in WAL mode, MongoDB, or an in-memory reference store; facts, an FTS5 index, a brute-force vector table, links, relations, entities, aliases, summaries, a history table, consent and erasure-generation tables, the message queue and cursors"
  retrieval: "Up to six channels fused by reciprocal rank (vector, keyword FTS5, subject links, baseline by strength, graph hop, entity), hybrid rerank with an Ebbinghaus strength term, optional cross-encoder; then guild, validity, consent and erasure-generation checks and the source-channel audience gate; zero LLM calls"
  write: "observe queues each message; background workers batch per member and per channel (10 messages or 300 seconds), an LLM extracts candidate facts over roster tokens, deterministic gates reject noise, and an LLM reconciles collisions as add, update, invalidate or noop"
  update_delete: "Correction supersedes with a new fact and keeps the old one; forget and source deletion set valid_until; expiry, opt-in forgetting and caps retire rows in a maintenance sweep; purge hard-deletes a member's facts, history, vectors and edges and bumps an erasure generation that fences any in-flight write"
  scoping: "guild_id on every row and every read; subject_id per member or null for the server; facts partitioned by source channel for extraction, reconciliation and disclosure; opt-out and erasure generations per member"
  integration: "A Python library: DiscordMemory with observe, prompt_context, recall and cite, facts, identity, graph and admin namespaces; a discord.py cog with /memory me, remember and a two-step forget"
  background: "Ingest workers with leases and dead letters, vector projection jobs with retry, digest regeneration after a fact-count threshold, an hourly per-guild maintenance sweep"
  trust: "Facts are active, superseded or invalidated by two columns; confidence is a float used at extraction; third-party facts are labelled in the prompt block; no status withholds a fact as unverified"
  strengths: "Disclosure decided per fact from every channel it cites, against a live Discord ACL for the whole audience, failing closed; digests rejected at read time when any source fact changed; an erasure generation that fences writers already in flight; a batch with an unresolved conflict is retried rather than added"
  risks: "valid_from is always the write time; a forgotten value is re-learned from the next message; history skips manual writes, reinforcement and every maintenance retirement; a correction in one channel leaves the other channel's value live; a manual fact with no source message never reaches a reply under the default config"
---

## 1. Executive Summary

icelake is a Python library that gives a Discord bot persistent memory. It
reads every message, has an LLM extract short facts about the members keyed
on their Discord IDs, and returns a labelled block for the reply prompt.
The notable part is disclosure. A fact reaches a reply only if every channel
it was learned in is readable by everyone who can read the reply, checked live
against Discord on each call and failing closed. The weak part is time and
correction: `valid_from` is always the write time, a forgotten value is
re-learned from the next message that states it, and a correction in one
channel leaves the same fact live in another.

The rest is careful work for a repository whose first commit is dated 24 August 2026. Profile
digests are bound to SHA-256 fingerprints of their source facts and rejected
at read time when any source changes. A purge bumps a per-member erasure
generation that fences out any fact an in-flight worker stamped earlier.
Reconciliation refuses to commit a batch whose collisions the model did not
resolve. There is no paper; the README's model table has no committed run
output.

## 2. Mental Model

A memory is a fact: one sentence about one member, or about the server, with
the Discord messages it came from attached as citations. Facts are written by
an extraction model reading batches of chat, or by a person through
`facts.remember`, `facts.update` and the `/memory remember` command. The
system treats an active fact as true. There is no candidate state: the
`confidence` float is a threshold at extraction (0.55 by default) and is not
read on recall.

A fact has three lifecycle states, derived from two columns
(`src/icelake/models/facts.py:162-164`). It is active, superseded
(`superseded_by_id` set, with a successor), or invalidated (`valid_until` set,
with none). It moves when:

- reconciliation decides a new candidate updates or contradicts it
  (`src/icelake/ingest/pipeline.py:888-930`);
- a person corrects or forgets it (`src/icelake/api/facts_api.py:352-478`);
- a cited Discord message is edited or deleted
  (`src/icelake/api/sources.py:44-82`);
- the hourly sweep finds it expired, below the opt-in retention floor, or over
  the per-member cap (`src/icelake/lifecycle/maintenance.py:99-122`).

A fact dies outright only through purge, which deletes the member's facts
and their history (`src/icelake/adapters/sqlite/store_facts.py:661-737`). The
model docstring calls validity *"bitemporal-lite"*, with
`valid_from`/`valid_until` as world time (`src/icelake/models/facts.py:120-122`).
Every producer sets `valid_from` to the write time, so both clocks are record
time (section 5).

Who may say what about whom is decided by identity, not text. The extraction
model sees roster tokens, not names. A fact about bob that alice stated is
stored on bob with alice as speaker and rendered `[reported by alice]`
(`src/icelake/ingest/executor.py:87-105`,
`src/icelake/retrieval/injection.py:125-131`).

```mermaid
%% caption: icelake partitions every fact by the channels it was learned in; recall serves a fact only into a reply whose whole audience can read those channels, while the write and correction side has no value-level memory of what was retired
flowchart TD
  msg["Discord message<br/>observe()"]
  msg --> q["Queue per member,<br/>batched per channel"]
  q --> ext["LLM extraction<br/>over roster tokens"]
  ext --> gates["Deterministic gates<br/>noise, ids, questions"]
  gates --> rec{"Reconcile against<br/>same member, same<br/>channel, active only"}
  rec -->|"no judgment"| retry["Batch retried<br/>nothing committed"]
  rec -->|"add / update /<br/>invalidate / noop"| fact["dm_facts row<br/>citations, generations"]
  fact --> hist["dm_history<br/>created, superseded,<br/>invalidated"]
  fact ~~~ sweep
  sweep["Hourly sweep:<br/>expire, forget, cap"]
  sweep -->|"valid_until, no<br/>history row"| fact
  purge["Purge: delete facts<br/>and history,<br/>bump generation"]
  purge -->|"fences stamped<br/>in-flight writes"| fact
  fact --> read["recall channels<br/>guild predicate"]
  read --> elig["Active, valid now,<br/>consent, generation"]
  elig --> aud{"Every source channel<br/>readable by everyone<br/>in the reply channel?"}
  aud -->|"no or unknown"| drop["Dropped<br/>fails closed"]
  aud -->|"yes"| block["Prompt block<br/>no digests, no hops"]
```

## 3. Architecture

icelake is a library, `pip install icelake`, Python 3.12 or newer. The one
class a host uses is `DiscordMemory` (`src/icelake/api/client.py:244-376`). It
composes a store, a queue, a vector index, an embedder, chat models, a meter,
the ingest pipeline, a maintenance service and the API namespaces. Ports in
`src/icelake/ports/` define the store, queue, vector and LLM interfaces; three
adapter sets implement them (SQLite, MongoDB, in-memory). The discord.py glue
is one optional module (`src/icelake/integrations/discord_py.py`).

Persistence on SQLite is one database file. It holds the fact table, an FTS5
index, a vector table scanned by brute force in batches of up to 512, the
message queue with leases, and the tables for links, relations, entities,
aliases, summaries, history, consent and cursors
(`src/icelake/adapters/sqlite/connection.py:18-199`,
`src/icelake/adapters/sqlite/vectors.py:97-121`). One connection serialises
writes behind a task lock with `synchronous=FULL`
(`src/icelake/adapters/sqlite/connection.py:235-253`). MongoDB needs a replica
set for transactions, which CI starts in Docker.

Background work runs in-process: two worker tasks poll the queue, process
leased batches, retry vector projections and run the hourly sweep per guild.

### Deployment and ergonomics

Nothing has to run besides the bot process and a chat-model endpoint. The
default embedder is a 256-dimension hashing embedder, so the vector arm needs
no model (`src/icelake/config.py:213-216`). Storing a fact by hand needs no
key; extraction needs one. The SQLite file is inspectable with any client, and
`python -m icelake.visualizer` exports a guild's relation graph as an HTML explorer (`src/icelake/visualizer/__main__.py:1-8`). Backups use
SQLite's online backup with an integrity check
(`src/icelake/adapters/sqlite/connection.py:300-319`).

The channel authorizer is the operational cost. Each pass through the gate
fetches the guild, the reply channel and two members over REST, and may page
up to 10,000 members to prove who can read a private channel
(`src/icelake/integrations/discord_permissions.py:25-90`). A `prompt_context`
call can pass through the gate five times: twice per recall, two recalls, and
once for names. Each pass has a 3-second timeout.

## 4. Essential Implementation Paths

- **Capture.** `DiscordMemory.observe` gates and queues the message
  (`src/icelake/api/client.py:461-556`). Workers claim batches per guild and
  member key, and `_process_claimed` splits each batch by channel
  (`src/icelake/ingest/pipeline.py:428-438`).
- **Extraction.** `_process_channel` checks consent, the noise gate and the
  budget, builds a roster, and builds the existing-memory context from the same
  channel only (`src/icelake/ingest/pipeline.py:456-520`,
  `src/icelake/ingest/context_builder.py:70-76`). `FactExtractor` calls the
  model and runs the gates in `src/icelake/ingest/gates.py`.
- **Reconciliation.** `Reconciler.build_plan` reinforces an exact active
  duplicate from the same channel, otherwise gathers vector neighbours with the
  same subject and source channel above 0.85, or above 0.35 for the same
  category or a state-change verb (`src/icelake/ingest/reconcile.py:107-245`).
  `resolve_collisions` sends all collisions in one call with neighbour ids
  remapped to small integers, and drops decisions naming unknown targets
  (`:247-312`).
- **Commit.** `_commit_candidates` refuses the batch when any collision lacks a
  decision, rechecks erasure generations and source revisions, and fails if a
  planned target's version moved (`src/icelake/ingest/pipeline.py:772-821`).
  `FactCommitter` writes the fact, a projection job, graph links and a history
  row in one transaction (`src/icelake/ingest/executor.py:70-284`).
- **Retrieval.** `RecallService.recall` runs the channels concurrently with a
  per-channel timeout, fuses by reciprocal rank, filters, reranks and
  materialises (`src/icelake/retrieval/service.py:76-204`).
- **Context assembly.** `prompt_context` resolves subjects, runs a subject
  recall and a server recall, and builds sections with `InjectionBuilder`
  under a token budget (`src/icelake/api/client.py:673-855`,
  `src/icelake/retrieval/injection.py:50-146`).
- **Correction and forgetting.** `FactsApi.update`, `forget` and
  `invalidate_source` (`src/icelake/api/facts_api.py:352-478`,
  `src/icelake/api/sources.py:44-82`); `MaintenanceService._sweep`
  (`src/icelake/lifecycle/maintenance.py:99-122`); `purge_user_data`
  (`src/icelake/adapters/sqlite/store_facts.py:661-737`).
- **Tests.** `tests/unit/test_audience.py`, `tests/unit/test_privacy_purge.py`,
  `tests/unit/test_reconcile.py`, `tests/integration/test_adversarial.py`,
  `tests/integration/test_store_conformance.py`, and the golden runner
  (`evals/golden_runner.py`).

## 5. Memory Data Model

```text
dm_facts    seq, id, guild_id, subject_id (null = server), text, text_normalized,
            category, confidence, tier, scope, attribution{type, speaker_id, actor_id},
            occurrences, strength, last_reinforced_at,
            created_at, updated_at, observed_at, valid_from, valid_until,
            supersedes_id, superseded_by_id, citations[], related_user_ids[],
            entity_slugs[], tags[], expires_at, version, governance{user: generation}
dm_history  seq, guild_id, fact_id, at, kind, detail, fact_version
dm_governance guild_id, user_id, opted_out, generation
dm_summaries guild_id, subject_key, text, provenance{schema_version, sources[{fact_id, sha256}]}
```

(`src/icelake/adapters/sqlite/connection.py:50-176`.)

**Scope** is the guild on every row, the member as `subject_id`, and the
source channel through the citations. The channel is not a column: it is
derived from every cited message, and a fact with no citations, or one citing
another guild, has no channel and is never disclosed under an audience
(`src/icelake/permissions.py:64-70`).

**Temporal fields** exist and are all record time. `commit_add` and
`_remember` set `valid_from=now` (`src/icelake/ingest/executor.py:111`,
`src/icelake/api/facts_api.py:294`), and every retirement sets `valid_until`
to the time of the event. `as_of` recall filters on those two columns
(`src/icelake/adapters/sqlite/store_facts.py:424-429`), so it answers what
the store believed then, not what was true then. The one world-time signal is
the tier's TTL: *"tomorrow"* or *"this week"* in a fact's text sets
`expires_at` a few days out (`src/icelake/lifecycle/tiers.py:25-37`, `:72`).

**Tiers.** Manual facts are `CORE` and never expire. Durable categories
default to `LONG_TERM`, which has no expiry by default. Everything else is
`MID_TERM`, expiring after 365 days (`src/icelake/config.py:301-303`).

**History.** `FactHistoryKind` declares six kinds: created, reinforced,
superseded, invalidated, reinstated, relabelled
(`src/icelake/models/facts.py:77-85`). Only created, superseded and
invalidated are ever written (Recorded searches).

## 6. Retrieval Mechanics

Six channels feed reciprocal-rank fusion (`k`, pool size configurable):
vector, FTS5 keyword, subject links, a strength baseline, a graph hop, and
entity name matching. A hybrid rerank weights semantic, lexical, entity and a
strength term. That term is Ebbinghaus retention over a 90-day stability times
log strength (`src/icelake/retrieval/service.py:273-289`). An optional
cross-encoder reranks the top of the pool and degrades to hybrid order on
failure (`:229-271`).

`prompt_context` turns mentions and the reply target into pair queries. Facts
linked to both people of each pair are intersected, so shared interests surface
in one call (`:395-431`). Graph hops are removed whenever an audience is
present, because *"Relation aggregates are not audience-partitioned"*
(`:98-101`). Under the default configuration, every reply-path recall has an
audience, so the graph-hop channel runs only for explicit audience-free
reads.

Filtering happens twice, on the fused pool and again at materialisation:
guild, server-only scope, validity at now or `as_of`, bot guard, opt-out and
the audience gate (`:145-157`, `:206-227`, `:475-479`). The store's own reads
drop any fact whose participant's erasure generation has advanced past the one
stamped on it (`src/icelake/governance.py:58-63`,
`src/icelake/adapters/sqlite/store_facts.py:159`, `:181`). Digests are skipped
under an audience, because a digest mixes channels
(`src/icelake/api/client.py:771-816`).

The vector arm is a full scan of the guild's vectors per query. The scope
predicate sits before the cap, as its comment says, so a quiet member is not
starved on a busy server (`src/icelake/adapters/sqlite/vectors.py:97-121`).
Cost grows with the guild.

Injection is bounded by a token budget of 2,400 by default, at four characters
a token. Facts render as plain prose with no citation tags; citations are bound
as data and woven into the reply afterwards by `cite`.

## 7. Write Mechanics

`observe` returns at once. A batch closes at 10 messages or 300 seconds
(`src/icelake/config.py:260-264`), so a fact is retrievable up to about five
minutes after the message, plus extraction time. `extract_now` and `flush`
skip the wait.

Extraction is one LLM call per channel batch, with up to 12 candidates; a
reconcile call follows only when a candidate collides. Exact duplicates
reinforce without a model. Model output is constrained: subjects and speakers
must be roster tokens, a third-party speaker must be an author of the cited
messages (`src/icelake/ingest/pipeline.py:547-551`), and gates refuse Discord
IDs, URLs, questions, refusals and model meta-text.

**Reconciliation never invents a judgment.** When any collision comes back
without a decision, the batch raises and stays in dead letters for retry
(`src/icelake/ingest/pipeline.py:772-775`). A `noop` or terminal decision
naming an id the model was not shown is dropped
(`src/icelake/ingest/reconcile.py:299-309`). The neighbour set is the same
member and the same source channel
(`src/icelake/ingest/reconcile.py:225-232`). The model is shown neighbour text
only, as `- [n] text`, with no speaker or attribution (`:266-273`). Nothing
between the decision and `commit_invalidate` compares who said the candidate
with who said the target (`src/icelake/ingest/pipeline.py:922-930`), so a
member's report about bob can retire bob's own statement in that channel.

Two writes are not reconciled at all. A manual `remember` reinforces only an
exact duplicate with the same source channels, and otherwise inserts a new
`CORE` fact (`src/icelake/api/facts_api.py:242-325`). A correction in one
channel does not see the other channel's copy. If bob says he lives in Omaha
in `#general` and Seattle in `#random`, both stay active.

**Forgetting has no memory of the value.** `find_duplicate` and the neighbour
search read active rows only
(`src/icelake/adapters/sqlite/store_facts.py:190-195`), so a value a person
forgot is a direct add the next time someone states it.

The maintenance sweep runs at most hourly per guild, in one transaction under
the commit fence. It is a scan of the guild's active facts, bounded by the
caps of 300 per member and 500 for the server.

## 8. Agent Integration

There is no agent loop and no tool registry. The host bot calls
`prompt_context` (or `prompt_from_message`) before generating, pastes the
block into its system prompt, and optionally calls `cite` on the reply. The
model has no verb over memory unless the host builds one;
`examples/name_lookup_tool.py` shows a tool schema for "what do you know about
X", and `examples/omni_style_bot.py` routes to `/memory` commands.

The discord.py cog gives members three commands
(`src/icelake/integrations/discord_py.py:178-257`). `/memory me` lists what is
stored about the caller. `/memory remember` writes a `CORE` fact. `/memory
forget` previews a purge and executes it only when the same user presses the
confirm button within 60 seconds.

A `/memory remember` fact has no source message, so under the default
`access.require_audience=True` it never passes the audience gate and never
reaches a reply. The cog shows it back only to its author in `/memory me`
(`src/icelake/integrations/discord_py.py:198-207`). The changelog for 0.7.9
records manual self-name preferences kept *"without fabricating Discord
citations"*.

## 9. Reliability, Safety, and Trust

**Disclosure is the strongest part.** `Audience` is the reply destination,
constructed from transport metadata (`src/icelake/permissions.py:40-48`). The
gate allows a fact only when every cited channel is allowed, and turns an
authorizer error or timeout into `UNAVAILABLE` rather than an empty result
(`:92-130`). The Discord authorizer requires the requester and the bot to read
the reply channel. For a source channel other than the reply channel, it
requires that every member who can see the reply channel can read the
source's history (`src/icelake/integrations/discord_permissions.py:25-75`).
A private-channel fact therefore cannot surface in a public reply, even to a
requester who can read both. Revocation is rechecked at materialisation, and a
test asserts private text never reaches the reranker
(`tests/unit/test_audience.py:62-92`).

The boundary has edges. `facts.search`, `facts.list_for_subject` and `get_all`
apply consent and the guild but not the audience
(`src/icelake/api/facts_api.py:327-343`, `:501-548`). `visible_facts` documents that
*"raw administration APIs are not suitable for public replies"*
(`src/icelake/api/client.py:933-936`). `examples/name_lookup_tool.py` answers
its lookup tool from those raw reads with `require_audience` off (`:102`,
`:113-118`, `:184`). The full bot example uses `recall` with an audience
instead (`examples/omni_style_bot.py:294-345`).

**Erasure fences writers already in flight.** Each fact stamps the erasure
generation of every participant at write time. Purge bumps the member's
generation before deleting, and every store read drops a fact stamped with an
older one (`src/icelake/governance.py:1-9`, `:58-63`). The commit path
rechecks generations after reconciliation and drops the batch's mutations if
any moved (`src/icelake/ingest/pipeline.py:784-791`). Purge reaches facts
where the member is subject, speaker, actor, related user or cited author,
with their vectors, edges and aliases
(`src/icelake/adapters/sqlite/store_facts.py:661-737`).

**Digests cannot outlive their sources.** `summary_source` hashes the
fields that decide a fact's meaning and visibility. `summary_is_valid` rejects
a digest if any source is missing, retired, expired, changed or has an
opted-out participant, and `get_summary` calls it on every read
(`src/icelake/consolidation/validity.py:20-96`,
`src/icelake/adapters/sqlite/store_facts.py:555-578`).

**The history is partial.** `dm_history` records extracted creation,
supersession and invalidation by extraction, correction, forget and source
edit. A manual `remember` writes no `created` row (`_remember`,
`src/icelake/api/facts_api.py:221-325`). No reinforcement writes a row.
Expiry, opt-in forgetting and cap pruning set `valid_until` with
no row (`src/icelake/adapters/sqlite/store_facts.py:819-883`). So "why is
this fact gone" has no answer for the commonest retirement. `forget`'s
docstring says *"reversible via history"*
(`src/icelake/api/facts_api.py:463`), and no reinstate path exists. The
0.7.9 changelog says history *"distinguishes identity label repairs from
factual reinforcement"*; neither kind has a producer at this commit. Purge
deletes the purged facts' history, deliberately and under test
(`tests/unit/test_privacy_purge.py:42-47`).

**Concurrency** is handled by a guild commit fence cursor written in each
transaction, leases with heartbeats, version checks on planned targets, and
idempotency receipts for manual commands
(`src/icelake/api/facts_api.py:142-208`).

No `SECURITY.md` is in the tree.

## 10. Tests, Evals, and Benchmarks

The suite holds 714 test functions in 65 files. CI runs lint, mypy and the
tests on Python 3.12 and 3.13 against a disposable MongoDB replica set. I ran
none of it.

What it pins well: the audience gate with known, foreign, mixed and missing
source channels (`tests/unit/test_audience.py:26-37`); the guild boundary with
the authorizer off (`:172-184`); purge across facts, history and summaries
(`tests/unit/test_privacy_purge.py`); reconciliation dropping unknown targets
(`tests/unit/test_reconcile.py:193-245`); and store conformance across the
three adapters. The negative retrieval case at `test_audience.py:26-37`
asserts an exact list against a populated set, so an over-eager filter fails
it.

The shared fixture turns the audience requirement off for every client built
through it (`tests/conftest.py:148`). Most recall tests therefore exercise the
audience-free path, which the default configuration refuses. Some negatives
can pass on an empty result. The opt-out check asserts `all(...)` over a recall
that may return nothing (`tests/integration/test_adversarial.py:263`). The
forget check in `test_update_and_forget_flow` lists active facts only and then
asserts the forgotten one is absent or active
(`tests/integration/test_api_groups.py:68-69`), which no outcome fails.

The golden scenarios in `evals/golden/` script the LLM's output, so they test
gates, attribution and the pipeline, not a model. Their `forbidden_facts`
assert what must not be stored, a write-side negative.

The README ranks twelve extraction models by a run of
`examples/e2e_simulation.py` on 29 and 30 August 2026. No run output is
committed; the table is the only record. No paper exists.

Missing tests I would want: a re-extraction after `forget`; a correction in
one channel with the same fact in another; a third-party candidate against a
self-stated fact; a history row after a maintenance retirement.

## 11. For Your Own Build

### Steal

- **Derive disclosure from evidence, not from the fact.** Let every source a
  fact cites constrain where it may be shown, and require that the whole
  destination audience can read all of them.
- **Fail closed and say so.** Distinguish "access unavailable" from "nothing
  stored" in the result, so a permission outage never reads as an empty memory.
- **Fingerprint a digest's sources and revalidate on read.** A summary then
  cannot outlive a correction, a deletion or an opt-out.
- **Stamp erasure generations on writes.** A purge that bumps a counter fences
  every row a worker already had in flight, with no cross-document
  transaction.
- **Refuse to commit an unresolved conflict.** Retry the batch rather than
  defaulting to add.

### Avoid

- **A validity column every writer fills with now.** Either take the world
  time from the source or name the column for what it is.
- **Forgetting that only reads active rows.** A retired value with no
  value-keyed record comes back with the next message that says it.
- **History written by some retirement paths and not others.** The silent
  path is usually the automatic one, which is the one nobody can explain later.
- **Reconciling without attribution.** If the model cannot see who said the
  existing fact, it cannot weigh a report against a self-statement.

### Fit

This suits a single Discord bot in a community with private channels, where
the failure that hurts is the bot repeating something from a channel the
listener cannot see. It costs Discord REST calls on every turn and a model
call per channel batch, and it runs in one process on SQLite. It is the wrong
base for memory that has to be corrected reliably, audited end to end, or
reasoned about in world time. Adopters outside Discord would replace the
authorizer and keep the gate.

## 12. Open Questions

- Is the per-channel partition of reconciliation meant to keep contradictory
  facts alive across channels, or is cross-channel correction planned?
- Will maintenance retirements and manual writes get history rows, and will
  the three unproduced kinds get writers or be removed?
- How does the authorizer's REST cost behave on a large guild with private
  channels, where it pages members on each gate pass?
- What did the README's model runs score with the audience gate on? Did the
  e2e harness run with `require_audience` off, as the test fixture does?

## Appendix: File Index

- **Storage/schema:** `src/icelake/models/facts.py`,
  `src/icelake/adapters/sqlite/connection.py`,
  `src/icelake/adapters/sqlite/store_facts.py`,
  `src/icelake/adapters/sqlite/vectors.py`.
- **Write path:** `src/icelake/api/client.py` (`observe`),
  `src/icelake/ingest/pipeline.py`, `src/icelake/ingest/reconcile.py`,
  `src/icelake/ingest/executor.py`, `src/icelake/ingest/gates.py`,
  `src/icelake/ingest/context_builder.py`, `src/icelake/prompts/extraction.py`.
- **Retrieval and context:** `src/icelake/retrieval/service.py`,
  `src/icelake/retrieval/injection.py`, `src/icelake/permissions.py`,
  `src/icelake/integrations/discord_permissions.py`.
- **Correction, erasure, lifecycle:** `src/icelake/api/facts_api.py`,
  `src/icelake/api/sources.py`, `src/icelake/governance.py`,
  `src/icelake/lifecycle/`, `src/icelake/consolidation/`.
- **Integration:** `src/icelake/integrations/discord_py.py`,
  `examples/omni_style_bot.py`, `examples/name_lookup_tool.py`.
- **Tests/evals:** `tests/unit/test_audience.py`,
  `tests/unit/test_privacy_purge.py`, `tests/integration/test_adversarial.py`,
  `tests/integration/test_api_groups.py`, `tests/conftest.py`,
  `evals/golden_runner.py`.
- **Not read:** the MongoDB adapter beyond its history and purge lines, the
  in-memory store, identity resolution and aliases, graph writes and
  traversal, citation verification and weaving, the visualizer, and most of
  the tests.

### Recorded searches

Run from the tree root at the pinned revision. Each pattern was first run
against a term it ought to match.

- `git grep -n -E 'FactHistoryKind\.[A-Z]+' -- src` — producers of
  `CREATED`, `SUPERSEDED` and `INVALIDATED` only; control: the same pattern
  over `tests` matches `FactHistoryKind.CREATED`.
- `git grep -n -i -E 'relabel|reinstat'` — the two enum members in
  `src/icelake/models/facts.py:84-85` and nothing else.
- `git grep -n -i -E 'def (reinstate|restore|undo|unforget|revive)' -- src` —
  only the two backup `restore` functions.
- `git grep -n -E 'valid_from|valid_until' -- src`, excluding the adapters —
  every assignment of `valid_from` is `now`
  (`executor.py:111`, `facts_api.py:294`, `graph/writes.py:229`).
- `git grep -n -i -E 'tombstone|rejected|blocklist|denylist|suppress' -- src`
  — HTTP and queue rejections only; no value-keyed record.
- `git grep -n 'append_history' -- src` — three adapters, the port, and
  callers in `facts_api.py`, `sources.py` and `executor.py`; none in
  `store_facts.py`'s sweep, prune or forgetting methods.
- `git grep -n -i -E 'approv|review|quarantin' -- src` — no approval or
  review state.
- `git grep -n -i -E 'attribution|speaker' -- src/icelake/ingest/reconcile.py`
  — used to build the candidate's name aspects only.
- `git ls-files | grep -i -E 'result|\.json$|\.jsonl$|\.csv$|runs/'` — no
  match; control `git ls-files | grep -c -i 'bench'` returns 1.
- `git grep -c -E '^[[:space:]]*(async )?def test_' -- tests` — 714 in total.
- `git grep -n -i -E 'arxiv|bibtex|doi\.org|CITATION' -- README.md CHANGELOG.md`
  — citation-feature lines only; no paper.

## History

**2026-12-15** — [`58f63701a187daa20e3847dc1be61956ce600d07`](https://github.com/nulzo/icelake/commit/58f63701a187daa20e3847dc1be61956ce600d07) — first report, at the 0.7.11 fix commit *recover memory retrieval from transient network failures*, dated 6 November 2026. Three marks: `scope_enforced`, `audit_log` with its gaps ([section 9](#9-reliability-safety-and-trust)), and `negative_eval`. Screened before reading: no auto-run surface, one build-time execution point (`tests/conftest.py`), `uv.lock` present, no unpinned surface. Read with `git grep` and `sed`; nothing installed, built or run.

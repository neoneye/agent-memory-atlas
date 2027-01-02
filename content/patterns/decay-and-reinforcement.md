---
title: Decay and Reinforcement
eyebrow: Pattern · Lifecycle
description: Let reachability weaken or strengthen over time without silently turning use, age, or popularity into truth.
root: ../..
page_kind: pattern
stance: reporting
---

## Intent

Keep stale or low-value memory from dominating recall while allowing useful
memory to remain reachable through repeated, evidenced use.

## The problem

An append-only memory corpus grows without bound. Pure recency ranking buries
durable facts; pure similarity keeps obsolete facts permanently competitive;
hard TTL deletes knowledge on an arbitrary date. Naive reinforcement creates a
different failure: frequently retrieved errors become stronger merely because
the system keeps seeing them.

## The pattern

Separate lifecycle strength from truth and relevance:

```mermaid
%% caption: three quantities kept apart — epistemic confidence, retrieval strength and retention policy — with time and use moving only the second
flowchart LR
    A["Memory + evidence"] --> B["Epistemic confidence / trust"]
    A --> C["Retrieval strength"]
    A --> D["Validity and retention policy"]
    E["Time passes"] --> C
    F["Useful evidenced recall"] --> C
    G["Correction or supersession"] --> B
    G --> D
    B --> H["Recall policy"]
    C --> H
    D --> H
```

Decay only the dimension it is meant to control:

- **Retrieval-strength decay** lowers default reachability.
- **Validity expiry** marks a fact stale or out of date.
- **Retention expiry** authorizes deletion after policy checks.
- **Epistemic confidence** changes only when evidence changes.

Reinforcement should require a meaningful signal: successful task use,
independent corroboration, explicit pinning, or operator feedback. Mere
retrieval is at most a usefulness signal.

Protect verified, pinned, legally retained, and correction/tombstone records
from ordinary pruning. Keep a reactivation path and enough audit history to
explain why strength changed.

**Say which kind of forgetting each step performs.** Memory research separates
a trace that is gone from one that is intact but no longer found, and the
distinction maps onto code exactly: a filter on reads is a retrieval failure,
and a delete is forgetting. The two need different guarantees. A retrieval
failure should be reversible and readable by id; forgetting should be a
deliberate act with a record. [Counterparts](../../systems/counterparts/) keeps
them apart. The nightly prune can archive a memory after 14 lived days under
strength 0.02. Repeating its exact words in a live session can restore the
same id, dates and links. `whyNotBroughtBack` rules out corrections and
denied ids. A chat deletion appends a hold to `removal_record` and becomes
eligible for erasure after 24 hours. Saying the words again can create a
different id. [roampal-core](../../systems/roampal-core/) shows the
collapse. `delete_memory` sets `status=archived`, `restore()` has no caller
outside tests, and `cleanup_archived()` hard-deletes every archived row on the
first access to the profile after a server start. An archive that reads as
retrieval failure becomes forgetting at the next restart.

## Why it works

The corpus can forget operationally without pretending old means false.
Durable truths remain recoverable, temporary details fade, and popularity
cannot silently promote a claim into verified knowledge. The separate
dimensions also make ranking and deletion policies testable.

## Tradeoffs

Decay rates are domain policy, not universal constants. A short half-life is
useful for transient tool state and harmful for stable preferences or safety
constraints. Reinforcement creates feedback loops if the same ranker controls
both exposure and strength. Soft decay still consumes storage; hard pruning
loses reversibility and may violate audit or correction requirements.

For small bounded corpora, explicit archive and review may be simpler and safer
than continuous scoring.

## Cost to adopt

**Build:** a strength field separate from confidence, a decay function, and
bounded reinforcement with a recorded reason.

**Forces elsewhere:** ranking becomes time-dependent, so results are no longer
reproducible across runs and any benchmark must pin a clock. Reinforcement
driven by retrieval creates a feedback loop that needs an explicit damper.

**Ongoing:** decay rates are per memory kind, and getting them wrong is
invisible — memory that faded too fast produces no error, just a worse answer.

**Skip it if** your store is small. Decay solves a crowding problem you may not
have.

## Seen in the atlas

### Read these first

- [Daimon](../../systems/daimon/) — per-type linear decay with an escalating boost for overdue open questions, applied to proactive recall and lidded by trust class.
- [Helm](../../systems/helm/) — retrieval only slows loss, `log1p(access_count)` subtracted from stale weeks, and only never-corroborated rows decay at all.
- [NOOA Memory](../../systems/nooa-memory/) — retrieval bumps a `strength` counter that slows Ebbinghaus decay and leaves `confidence` untouched, and injected memories are not reinforced.
- [Graphify](../../systems/graphify/) — a 30-day half-life on outcomes decides a contested verdict, while the corroboration band comes from a count of distinct results.
- [memory-lancedb-pro](../../systems/memory-lancedb-pro/) — three injections never confirmed as used suppress a memory from auto-recall for thirty minutes, a negative signal fed only by the automatic path.

### Every instance

**[Daimon](../../systems/daimon/) applies its decay, and every factor can be
read off the scoring file.** Proactive recall multiplies
FTS5 relevance by `effective_weight`, which is `importance/10 × tiered recency ×
per-type linear decay`, with rates from 0.005 a day for a strong belief to 0.05
for an active topic (`plugin/daimon_briefing/scoring.py`). One type is exempt
from the usual conclusion: an open question past its fourteen-day expected
lifespan gets an **escalating** boost, `1 + overdue_days**1.5 / 100`, capped at
3.0. For an open loop, staleness means *unresolved*, not *irrelevant*, and
burying it is exactly wrong. Any system with a per-type decay table should ask
which of its types this applies to; most have at least one.

Three smaller guards in the same file generalize. A `first_seen` stamp more than
300 seconds in the future — further than ordinary clock skew explains — is
treated as *neutral* rather than maximally fresh, so a teammate's mis-stamped
item cannot outrank local work — a bug that only exists once memory crosses
machines. Decay is floored at 0.1 rather than allowed to reach zero, so ordering
may bury an item but arithmetic never erases it. And the finished weight is
lidded by trust class after every accumulation term — 0.7 for an inferred item,
3.0 for a verified verbatim quote — so no combination of importance, recency and
escalation lifts an inferred claim into the band a verified one occupies.

[Mnemopi](../../systems/mnemopi/) shows the design this page would ask for and
then does not run it. `weibull.ts` gives each of fourteen memory types a Weibull
`k` (shape) and `eta` (scale, in hours) — `profile` at k=0.3/eta=8760,
`preference` at 0.4/4380, `fact` at 0.8/720, `observation` at 0.9/480 — and a
`k` below 1 is the heavy tail a single rate cannot express: a profile fact that
fades slowly *and keeps fading slowly*. It is the instrument the
[Helm](../../systems/helm/) report asks for when it says a preference should not
fall down the ranking for being old while an event should. But at the pinned
commit the table's only importer is a test. Recall ages every type alike:
`scoreCandidate` in `beam/recall.ts` multiplies the base score by
`0.7 + 0.3 · exp(−age / 72 h)`, and the polyphonic temporal voice scores
`exp(−age_days / 7) × importance`; neither reads the memory's type. Twenty-eight
hand-set parameters, one of them — `commitment` at k=1.0, exactly exponential —
wrong on its own terms, and none of them reaches a ranking. Before crediting a
system with per-type decay, find the read path that calls the curve.

[Redis Agent Memory Server](../../systems/redis-agent-memory-server/) has a
composite retention policy worth copying and ships it switched off.
`select_ids_for_forgetting` combines TTL and inactivity so a recently-used memory
survives its nominal age **unless** it exceeds a hard-age multiple (default
12×), honours pinning and per-type allowlists, and prunes to a budget using a
recency composite with **two half-lives** — 7 days on last access, 30 on
creation. Separating "recently used" decay from "recently learned" decay is the
refinement to take from it. The periodic job that runs it returns without
scanning unless `forgetting_enabled` is set, and that setting defaults to
`False`, with the age, inactivity and budget thresholds all defaulting to `None`
(`V0/agent_memory_server/config.py:485-490`).

[Mercury](../../systems/mercury-agent/) makes the same distinction in the schema
rather than the policy: `confidence`, `importance`, and `durability` are three
independent fields. How much a memory matters and how long it should last are
different questions, and one column cannot answer both. Mercury also demotes on
a clock: the heartbeat's `prune` moves every `active` or `durable` memory whose
`last_seen_at` is more than 30 days old into a `subconscious` scope that ordinary
recall does not search, and recall promotes one back when too few conscious
matches clear a health threshold. The clock is not use — retrieval stamps
`last_used_at`, and only a merge or a promotion resets `last_seen_at` — so a
memory recalled every day still demotes on schedule.

[OpenViking](../../systems/openviking/) computes hotness as
`sigmoid(log1p(active_count)) * exp(-ln2 · age / half_life)` and states plainly
that it blends into *search ranking*. It never touches correctness — the right
side of the line. Its remaining risk is the one this pattern names: `active_count`
increments on retrieval, so frequency is self-reinforcing, and a uniform 7-day
half-life applies to every memory kind.

[Holographic](../../systems/holographic/) is the counterexample, and it is worth
studying because each piece looks reasonable alone. `fact_feedback` moves a single
`trust_score` by +0.05 or −0.10; that same score is multiplied into relevance
*and* gates retrieval at a `min_trust` floor of 0.3. From a default of 0.5, three
unhelpful ratings put a fact below every default retrieval path, with no
tombstone, no record that suppression occurred, and nothing that surfaces the
fact for the rating that would bring it back. Feedback became suppression
because reachability and belief were the same number.

[Helix AGI](../../systems/helix-agi/) documents finding this loop and cutting it. A belief's mass
originally included its relation count; related beliefs get co-injected, and
co-injection creates more relations, so the comment in `memory/belief_store.py`
records the cycle it produced — *"relations → mass ↑ → gravity ↑ → co-injection →
more relations"* — and the fix, which is to leave cluster gravity to emerge from
spatial density instead of inflating an individual score. The general lesson is
narrow and reusable: **a reinforcement signal that is itself caused by
reachability is a feedback loop, not a measurement**, and the way to find one is
to ask which of your inputs the previous ranking already decided.

[Verel](../../systems/verel/) is the reference for the separation itself.
The safest implementation shape is to keep reinforcement as append-only events
and derive the score, so a rule can be changed and recomputed rather than baked
irreversibly into a column. [Atomic Agent](../../systems/atomic-agent/) writes
the events and stops short of the derivation: `applyVote` stores the clamped new
score in the target row's `vote_score` column in the same transaction that
inserts the `vote_events` row, the consolidator multiplies every stored score by
a decay factor in place, and `vote_events` is a feedback log FIFO-capped at
`eventLogMaxRows`, 50,000 by default (`src/memory/voting/vote-store.ts`). The
score cannot be rebuilt from the log.

[Memora](../../systems/memora/) sits on the correct side of the line and still
shows the hazard: `calculate_importance(created_at, base_importance,
access_count)` is a ranking signal rather than a confidence, but retrieval
increments `access_count`, which raises the score, which makes future retrieval
more likely — the self-amplifying loop with no counterweight visible.

[LoongFlow](../../systems/loongflow/) wires a feedback controller to
reinforcement collapse and gives it the wrong sign. Its evolutionary memory
samples parents from a Boltzmann distribution, `exp((score − max) / T)`, at a
temperature set from the population's measured diversity — and the target
temperature is `base_temp × 2 × diversity`, clamped to `[0.5, 2.0]` and blended
80/20 with the current value (`evolution/boltzmann.py:80-87`). A population
converging on the same few solutions therefore gets a *lower* temperature and
greedier selection, which converges it further; only the clamp and a 0.2 chance
per call of a uniformly random pick keep variety in. It is a narrow instance —
recall there feeds a search loop, not belief — and the transferable point is the
test nobody wrote: a controller meant to loosen selection as diversity falls
needs an assertion on its direction, and here no test exercises the diversity
function at all.

[NOOA Memory](../../systems/nooa-memory/) closes the reinforcement loop rather than noting it. Retrieval bumps a `strength` counter
that slows Ebbinghaus decay and leaves `confidence` untouched — rehearsal is not
belief — and its paper adds the part that matters: "**injected memories are not
reinforced, so what the harness surfaces does not distort the usage signal**".
Spontaneous injection runs at a fixed cadence of about one per turn and does not
count as use. A system whose ranker reinforces whatever the ranker chose to show
is measuring its own decisions and calling it usage; separating deliberate reads
from injections is the cheap fix, and it is a one-line distinction at the call
site.

[Helm](../../systems/helm/) keeps the two signals apart correctly and then
damages a third. Retrieval cannot raise confidence — it only slows loss:
`log1p(access_count)` is subtracted from the count of stale weeks before the
`0.9^weeks` multiplier applies, so a fact the agent keeps reaching for holds what
it has and gains nothing. Only never-corroborated rows decay at all, and rows
sourced from the persona document are exempt outright. That is the separation
this page asks for, at the cost of one logarithm.

The flaw is in the bookkeeping. The same pass advances `last_seen` by the stale
weeks it just consumed, purely so the next nightly run does not re-apply an
identical step. It works, and it means `last_seen` no longer records when the
fact was last seen — including for the `unsure` query that orders the
weakly-evidenced list by exactly that column. If a decay pass needs to remember
what it has already done, give it `last_decayed` and leave the observation
timestamp alone.

Helm also shows the reinforcement signal being collected where nobody would look
for it: `access_count` is incremented inside the recall verb, so the background
loop that calls recall to score whether its own thought is worth interrupting the
owner about reinforces every fact it touches on the way past. A read that writes
should be documented as one — Helm's tool registry declares
`"side_effects": "none"` for it.

[Graphify](../../systems/graphify/) uses decay for something most instances here
do not: **deciding a contradiction.** Each outcome contributes `sign × weight`
where the sign is `+1` for `useful` and `−1` for `dead_end` or `corrected`, and
the weight halves every 30 days. A source carrying both signs is classified
`contested` by the presence of both — the classification is not a vote — and only
then does the accumulated score decide whether it reads as "useful", "dead end"
or "even". So a fresh dead end outweighs a months-old success without any
conflict-resolution logic existing at all: the half-life *is* the resolution
rule.

The reason it stays honest is that decay here never touches the corroboration band.
A decayed score cannot demote `preferred` to `tentative`, because that
classification comes from a count of distinct results, not from the score. Age
changes which contested source sorts first; it cannot make a corroborated source
uncorroborated. That is the separation this pattern keeps asking for, achieved by
computing the two things from different columns rather than by discipline.

One implementation detail worth stealing outright: the score is rounded to nine
digits before comparison, with a comment explaining that C's `pow` can differ in
the last ULP across platforms and that the rounding is what keeps sort order and
the contested verdict stable. A decay function whose output feeds a *classification*
needs to be deterministic across machines in a way one that only feeds a ranking
does not.

[memory-lancedb-pro](../../systems/memory-lancedb-pro/) adds the signal this
pattern usually lacks: a *negative* one that is not just the absence of a
positive. `computeTier1Patch` counts injections that were never confirmed as
used; three of them suppress the memory from auto-recall for thirty minutes, and
twenty-four hours without an injection resets the counter on the stated reasoning
that "this memory is being needed again". The threshold is deliberately not
configurable and the comment explains the distinction — three strikes is "a
behavioral design choice that should hold across deployments" while the windows
around it are operational tuning. Only the automatic injection path feeds the
counters, so a memory the user fetches deliberately never accrues strikes.

[ClawMem](../../systems/clawmem/) is the cautionary instance, and the measurement
is committed. Its composite score blended recency decay, content-type half-lives,
co-activation reinforcement, confidence, quality and revision count — and an
offline eval against hand-labelled gold found raw cosine ranking 16 of 19 judged
targets first (MRR 0.912) where the composite managed 1 of 19 (0.307), with the
composite's own `minScore` filtering 14 of 19 out. The project's response was to
demote every metadata signal to an exact-tie-break on the direct routes. The
generalisable argument is in the file header: a decay-and-reinforcement blend is
only safe where its terms are smaller than the margin separating a right answer
from a wrong one.

**The mirror of that rule is a decay signal, and it comes from a paper rather
than a repository.** *Weighted Memory Tree*
([arXiv:2608.20631](https://arxiv.org/abs/2608.20631), 21 August 2026) revises a
node's retention score from two events. One is the recorded execution outcome of
an action, `ω ∈ {success, failure}` — outcome, not similarity. The other is
**selection-based decay**: a memory that was *eligible for the prompt and not
chosen* decays, while a chosen one has its missed-selection count reset.

Set that beside NOOA's rule above and the selection event becomes two-sided.
NOOA says do not let the ranker reinforce what the ranker chose to show. This
says the ranker's *rejections* are the signal you were missing — a memory that
kept being considered and passed over has been measured against its competition
on live queries, which is a stronger statement about its worth than any decay
constant fitted to the clock. Wall-clock decay asks how old a memory is;
missed-selection decay asks how often it lost.

Two caveats belong with it. The signal is only as good as the candidate set: a
memory that never becomes eligible never decays by this route, so it needs a
floor from somewhere else. And it inherits the failure NOOA names in the other
direction — if the eligibility filter is itself the ranker, the system is again
grading its own decisions, and *not-selected* has to mean *lost a comparison*
rather than *was never a candidate*.

**This is a design to borrow, not a result to cite.** The paper releases no code
and no data, so nothing here was checked against an implementation; its reported
gains are recorded on the [benchmarks page](../../benchmarks/) as unverifiable.
Its folding is worth the same note: completed branches fold into summaries while
the system retains *"access to folded context"*, and resumed branches reopen, so
the compaction is reversible by construction — the property the corpus usually
finds missing on the *other* side of a fold.

[openvurp](../../systems/openvurp/) shows the clock-plus-recall rule with one
constant set where it cannot do its job. A row fades only if it is older than
45 days, unrecalled for 45 days, **and** recalled fewer than twice in its life;
every `search` that returns a row bumps its `access_count`, and retrieval runs
on every turn. So two incidental appearances in a top-five — not two uses —
make a memory permanent, and a memory that was wrong twice can never fade. The
same store exempts the `lesson`, `identity` and `pact` categories by name, and
the fade itself is wired to the platform's store alone, so the per-agent stores
it was built for never run it. Archive on fade is done right: every removed row
is appended to `.faded/faded.jsonl` with a timestamp before the delete.

**[Claude Self-Reflect](../../systems/claude-self-reflect/) reinforces on one clock and ages on two.** Its base curve is conservative by construction — `score * ((1 - 0.3) + 0.3 * 2^(-age_days / 90))`, so at most 30% of a search score is time-dependent and a year-old perfect match still scores above 0.7. Reinforcement moves the half-life rather than the score: `effective_half_life = base * 2^reinforcement`, where reinforcement is a sum of session outcomes, each weighted by a 30-day half-life, clamped to ±2, swinging the half-life between roughly 22 and 360 days. The second axis is the unusual one: an hourly pass labels each conversation `shipped` or `unreleased` with a `releases_behind` count walked from git tags, and retrieval multiplies effective age by 25% per release behind, floored at a quarter of the half-life — so a memory ages by how much has shipped since, not only by how long ago it was. Git is consulted only by the refresh; the read path does an indexed lookup and fails open to neutral.

**[Membrane](../../systems/membrane/) is where the sweep and the marker collide.** Its decay is exponential per type — one hour for episodic, thirty days for a captured semantic observation, one day for the facts capture and consolidation derive — with a reinforcement gain field, a pinned flag and a three-value deletion policy, and the shape is right. The gain is zero on every record the tree creates, so reinforcing resets the decay clock and restores no salience. But the decay pass computes elapsed time from a timestamp only reinforcement advances, and applies the result to the *already decayed* stored salience, so after repeated sweeps the exponent grows with the square of the sweep count; at the shipped defaults an episodic record sits at 0.00098 after four hourly sweeps instead of 0.0625, and the half-life constant stops meaning what it says. No test applies the decay pass twice to the same record, which is why the suite reports green. The second collision is worse: retraction marks a record by setting salience to zero, and the prune pass deletes any unpinned auto-prune record at or below its floor — default zero — so the retraction marker is also the deletion trigger, and the audit rows cascade away with the record. If you drive pruning off a numeric floor, retraction has to set something else.

**[mini-AGI](../../systems/mini-agi/) decays weights rather than records, and its
finding is about which signal to decay on.** An expert is deleted when the router
has not chosen it inside a trailing survival window — not when its gate is low,
and the source says why the obvious field is the wrong one: *"The gate is not
merely uninformative about whether an expert will be wanted again, it is
anti-predictive: the smallest gates belong to the busiest experts. One that
behaves as a sink - chosen constantly, contributing little per character - reads
as dead on a gate test, while a high-gate expert nothing has asked for in
hundreds of thousands of texts reads as alive."* That is the strength-versus-
importance confusion this page separates, found empirically in a system that then
removed the term. It also meets the checklist item about not reinforcing what the
system chose to inject: training forwards give an under-used expert an
exploration bonus, and the prune clock counts only what the router would have
admitted without it, so a forced trial never resets the clock. A newborn is
exempt for a full survival window, so it cannot be judged before it has
competed. The limit is the one this atlas draws everywhere for weights —
staleness here is a fact about routing, not about truth, so a rare memory and a
dead one are the same signal, and `prune()`'s docstring says so: *"an expert
which is genuinely rare rather than dead is deleted, and deletion is
permanent."*

[Living Mind Cortex](../../systems/living-mind-cortex/) inverts the pattern. Each memory is also a node in a RAM-only heat-equation substrate that recall reheats and every tick cools, and a node that stays below the freeze temperature for eight ticks is written back to Postgres as a new `semantic` row at importance 0.90, tagged `identity` (`cortex/engine.py:482-541`). The service never wires edges between nodes, so heat never diffuses and neglect alone decides promotion: the runtime's 30-second heartbeat lines become permanent identity memories that the only prune exempts. Reinforcement lives in a recall side effect that lowers confidence 5 percent per read, so the most-used rows are the least trusted.

**[ZenBrain](../../systems/zenbrain/) ships the decay functions and applies none of them to what it stores.** `@zensation/algorithms` exports FSRS retrievability, Ebbinghaus curves, Hebbian strengthening and decay, and emotion-weighted decay multipliers, each a pure function over state the caller holds. The `MemoryCoordinator` stores facts with FSRS difficulty, stability and next-review time and reads them only to fill a spaced-repetition queue; recall ranks by cosine or lexical score alone, and `consolidate()` reports `pruned` as a constant 0 (`packages/core/src/coordinator.ts:403-444`). The one decay that runs is `exp(-0.05 × minutes)` on an in-process working memory that dies with the process. A library of decay arithmetic is not a decaying store: the question to ask of any design here is which read path multiplies by the curve.

**[Cortex Hub](../../systems/cortex-hub/) shows what reinforcement does when its credit is not attributed.** A quality-gate result from any agent increments completion or fallback on the ten active knowledge documents whose `updated_at` falls in the last hour, across every project (`apps/dashboard-api/src/routes/knowledge.ts:999-1023`), and every search sets `updated_at` on each over-fetched candidate, so the credited set is whatever anyone searched. The same search bumps the timestamp the ranker reads for recency, so exposure refreshes its own recency term. The counters then decide a ranking term, a `deprecated` flag that hides a document from the session brief, and which documents an LLM rewrites.

**[Kimetsu](../../systems/kimetsu/) binds reinforcement to the revision the model was shown.** A cited memory gains a full point of usefulness after a successful run and a retrieved-but-uncited one a tenth, decayed on a half-life from `last_useful_at`. The citation event carries the claim revision or exposure id, and `apply_memory_cited` credits nothing when that revision is no longer current (`projector.rs:375-420`). A text correction freezes the old revision's counts in `memory_revisions` and resets the live row's confidence, use count, citations and query routes, so a rewritten claim starts without the old one's reputation (`projector.rs:2748-2828`).

**[Engram MCP (edg-l)](../../systems/engram-mcp/) decays on a clock of project activity rather than the calendar.** `elapsed` is the number of distinct days on which the memory's project received a store after the memory was last accessed, derived from `created_at` in the `UPDATE` itself rather than kept as a counter (`src/db/memories.rs:826-860`; `src/db/activity.rs`). Rows tagged `hook` do not advance it, so a session of automatic capture ages nothing, and a project nobody stores into does not decay however long it sits. The ranking scorers read the same store-day axis, and the usage boost is capped at 0.1 under a 1.0 ceiling, the value a pinned memory holds (`src/decay.rs:18-69`).

**[Tigerless agent-memory](../../systems/tigerless-agent-memory/) keeps the evidence for forgetting in the cache it tells users to delete.** Each sleep adds 0.5 to a memory's weight per read since the last sleep, at most three, and subtracts 0.1 after 30 days without access. Weight multiplies the recall score and admits a memory to the injected `MEMORY.md` index at 0.75 (`manage.py:371-391`, `memory_md.py:10-31`). A memory at the 0.05 floor with no lifetime hits becomes a delete proposal the host model may accept, three per pass (`manage.py:609-623`). Reads and hits live in `access_log` inside `index.db`, whose docstring calls every table a cache, and `mem rebuild` drops the file. **Usage that decides removal is state; keep it beside the truth, not in the projection.**

**[dsh-auto-memory](../../systems/dsh-auto-memory/) forgets by hiding, and one read is a permanent pardon.** With `staleAfterDays` set, a memory never read and not updated within the window drops out of the injected index while its file stays listable. A single `memory_read` revives it, and `isStale` exempts any memory with a non-zero read count from then on (`src/store.ts:222-229`). Pinned memories never go stale. The setting defaults to 0, and the eviction suite asserts that the stale zero-read memory is the only one hidden among four classes, with every file kept.

**[Cortex (gambletan)](../../systems/gambletan-cortex/) decays on last access and never records an access.** Episode half-life is 72 hours plus 144 times base salience, and consolidation archives an episode below 0.05 effective salience (`cortex-core/src/episode.rs:153-221`, `cortex-core/src/consolidation.rs:288-318`). `EpisodeStore::touch`, which would refresh `last_accessed` and raise `access_boost`, has no caller outside a test, and retrieval writes nothing back. A default episode therefore leaves recall about 478 hours after ingest, however often it was returned. **Reinforcement needs a writer on the read path, or decay is a retention timer.**

**[Elephantasm](../../systems/elephantasm-core/) has two decays that read different clocks.** The Dreamer's stored `decay_score` reads creation time, with `access_count=0` marked TODO, and moves a memory to `DECAYING` above 0.7 at importance below 0.3, about 52 days at the 30-day half-life (`app/services/dreamer/light_sleep.py:112-207`). The pack compiler recomputes decay from `updated_at` as last access (`app/services/memory_pack_compiler.py:436`), and the Dreamer's own decay writes refresh `updated_at` through the ORM's `onupdate`. The curator touching a row therefore reads as use at retrieval. Its `DECAYING` to `ARCHIVED` branch never fires, because the gatherer loads `ACTIVE` rows only (`app/services/dreamer/gather.py:101`). **Use one clock for decay, and let only a read move it.**

**[Hermes Fleet Memory](../../systems/hermes-fleet-memory/) lets a near-duplicate write decide another card's lifetime.** Episodic cards expire 90 days after their last write unless pinned, and a cron cleaner archives and deletes them (`server/cleaner.py:58-111`). A write within 0.95 cosine of an existing episodic card overwrites it, and the payload's `pinned` and `expires_at` come from the new write (`client/fleet_memory.py:584`, `:649`, `:657`). Repetition therefore extends a note's life, and an unpinned repetition of a pinned note returns it to the 90-day clock. **Reinforcement should only lengthen a life; an exemption a person set belongs to the record, not to the latest write.**

**[llm-harness-memory](../../systems/llm-harness-memory/) reinforces the path, not only the page, and cascades its deletion over edges it guessed.** A fetch credits the page +5 and each TOC up its first `parent::` chain +5, so an index node survives while anything reached through it is used. Every page and line loses one point on each day that has a session, so a month away costs one point, and anything at zero is deleted unprompted (`memory-index:1179-1311`). A dead TOC takes every `part-of` child, and `part-of` is also typed from words such as "parent" or "under " in an ordinary line, so the credit path and the deletion path walk different graphs.

**[Immune](../../systems/immune/) pauses its clock with a global offset, and one reader ignores the pause.** A rule is hot while it is critical, seen three times or seen in the last 30 days, and heat adds a 90-day recency term (`immune-adapter.js:295-301`, `:490-502`). `freeze` and `unfreeze` add the frozen days to one total that `daysDiffAdjusted` subtracts from every item's age (`:137-150`), so a rule first seen after a 60-day freeze reads as zero days old for 60 days. The prompt hook decides hot from raw dates (`immune-inject.js:20-32`). Reinforcement is the scan model reporting a match. **Subtract a pause only from the intervals it covers, and give every reader the same clock.**

**[Friday](../../systems/friday/) decays from creation on every pass, and one copy of the pass forgets what revoked means.** The Compose gateway multiplies a fact's stored energy by the factor for the whole time since `last_recalled_at` (`layers/decay.py:147-158`). The only later writer of that timestamp, `record_memory_recall`, has no caller, so two passes in one day apply the fact's age twice (`:62-95`). The pass skips `superseded` and `archived` by status, so a revoked fact is decayed and rewritten to `active` (`:136-167`). The opt-in copy starts from `decay_applied_at` and skips the superseded flag, and a test pins two passes to one result (`storage/local.py:252-279`, `tests/test_storage.py:82-86`). **Decay from the last application, and let the correction state decide what decay may touch.**

**[Mnemos (Riley-Coyote)](../../systems/mnemos-mcp/) decays on the days the agent lived and exempts what it was told to obey.** Accessibility fades on a clock that counts only days with any activity, so a month without a session costs nothing (`mnemos/consolidation/lived.py:1-14`). Below 0.05 a memory goes dormant, and below 0.01 it is archived with a reason recall may reopen, unlike a correction's (`mnemos/consolidation/decay.py:184-185`, `mnemos/store/sqlite_store.py:210-215`). Recall reinforces a returned memory once per session, and the pass never reads a memory marked standing, because a rule that is followed is not recalled. The active sweep takes 10,000 rows, most accessible first, so past that the memories nearest dormancy are the ones skipped (`decay.py:51`, `:118-122`). **Run decay on the agent's time, exempt the rules it obeys, and start a capped sweep from the end that should move.**

**[clm-mem](../../systems/clm-mem/) separates freshness from value when several chats touch one fact.** Effective importance halves every `decay_half_life` turns since the later of two stamps, own-chat access and cross-chat access, and a long-term block below the threshold is demoted to short-term, where FIFO eviction can reach it (`shatterling/engine/harness.py:274-283`, `:350-366`). Reheating has three scopes. `global` lets any chat raise a fact's importance; `chat` lets only the chat that produced it raise it, while another chat's touch refreshes freshness only; `fresh` refreshes both stamps everywhere and raises nothing (`:297-348`). A touch is a slot value or a versioned identifier such as `Nova-7` reappearing in a user message, and each scope has a test (`tests/test_forgetting.py:50-182`). Decay is off by default. **When a store is shared, let other readers keep a fact alive without letting them make it more important.**

**[QualityLayer](../../systems/qualitylayer/) decays on repository change instead of on a clock.** A lesson stores the commit it was last checked at and the files it is about; nothing ages while those files are untouched. Commits that touch them label the lesson changed, a confirm at HEAD resets the check point, and the lesson retires when its first unreviewed change is more than 90 days old or every file is gone (`qualitylayer/src/core/memory/source-observation.ts:99-123`). Retrieval does not reinforce. The rule latches: a marker set at the first automatic retirement is never cleared, so a restored lesson is exempt from then on.

**[EvoMemNav](../../systems/evomemnav/) decays in units of work and reinforces from its own verdicts, and the second undoes the first.** Its per-scene store of navigation priors multiplies every count by 0.9 at the end of each subtask and deletes a record below 0.3 support, so a prior touched once is gone at the twelfth later subtask, a lifetime set by how much the agent has done rather than by a clock (`evomemnav/experience/memory.py:183-209`). Reinforcement is a `STOP` from the agent's own VLM verification, counted as an acceptance at that grid cell whether or not the stop was correct (`memory.py:280`), and the counts go back into the next verification prompt as prior evidence. Decay therefore only slows a self-confirming loop: the one corrective, deleting an anchor record once both decayed counts reach 2, needs at least three stops at the same cell under the same goal key, and a deleted record restarts at zero rather than remembering it was contradicted.

**[LUCID](../../systems/lucid/) ships a simulation of reinforcement driven by a self-grade.** `reuse_loop.py` issues every question of a self-graded SimpleQA bank as a query each epoch, reuses the top two candidates above a similarity percentile by stored score `Q`, and moves `Q` toward the memory's own self-grade by `Q ← Q + 0.1 (r − Q)` on each reuse (`factual_bank/reuse_loop.py:52-71`). It then prints `Cov(b, n | U=0)`, the covariance between a wrong memory's inflation and its reuse count, which is the feedback loop the Tradeoffs section names, stated as a number (`:127-137`). The agent in the same repository keeps the stored score out of ranking and shows it to the planner as a label, so the reinforcement path is a measurement, not a design. No output is committed, so the paper's covariance does not recompute from the tree.

**[Mimir's Memory Hub](../../systems/mimirs-memory-hub/) makes every read three writes.** Vividness is importance times `exp(-age / stability)` with floors for flashbulb, anchored, cherished, semantic and importance-8-plus memories, computed at read time so a test moves it by patching the clock (`vividmimir/models.py:197-247`). Each recall then touches what it returned: a touch at least `MIN_SPACING_DAYS` after the previous one multiplies stability, a query classified as factual adds importance, and the emotion vector moves 5% toward the current mood (`vividmimir/models.py:142-188`). `resonate` lowers the stability of every unreturned memory sharing 70% of the returned words, and with probability 0.05 adds a random memory (`vividmimir/recall_mixin.py:578-603`). The reinforcement is spacing-gated, which keeps a burst of questions from inflating it. Reinforcement and interference both key on what the ranker returned, and nothing separates that from whether the memory is true. **A decay model whose reads write needs a read path that does not, for the UI and for tests; this one has it as `recall(touch=False)` and the context block does not use it.**

**[GURU](../../systems/guru-unus-lumen/) runs the whole biological cycle and lets none of it reach a result.** Each memory carries a layer, a strength and an access count; search adds 0.1 to every hit, a daily and a 12-hour consolidation halve buffer strength hourly and episodic strength monthly, promote on access counts, and archive entries below 0.01 that nobody touched for 90 days (`cerebrum-decay/src/lib.rs`). `handle_search` ranks on BM25 and signature distance, and its only decay call is the strengthening `access`, so an entry decay has archived is still returned because its tree row stays active. A repeat save of the same text also resets the decay record to a fresh buffer entry, undoing earned promotion. The case to cite when decay exists to be shown rather than used: wire the state into the ranker or the filter, or do not pay for the pass.

**[MemoHood](../../systems/memohood/) reinforces on every recall and every near-duplicate, and only an operator ever decays.** Confidence is `1.0 * exp(-age / halflife)` from `last_seen_at` with half-lives per kind, recomputed from the fixed base on each run because, as the comment records, reusing the stored value compounded the decay (`consolidate.py:121-160`). Pinned rows are exempt, and below 0.05 a row is invalidated rather than deleted. Every capture shown in a recall block has `last_seen_at` touched (`provider.py:217-227`), and with the default gate passing every turn that is every recall; a new turn at cosine 0.95 or more to a capture touches it too, as a duplicate, with no model call (`capture.py:467-476`). The decay pass runs only from `hermes memohood consolidate`, which nothing schedules.

**[Lucid Memory](../../systems/lucid-memory/) decays a strength nothing ranks on, and reinforces whatever its hook injects.** Ranking uses an ACT-R base level `ln Σ t^-d` over an access-history row written for every returned memory, and the Claude Code hook recalls on every prompt, so each injection raises the same memories' next rank (`packages/lucid-server/src/retrieval.ts:930-940`). The five-minute pass multiplies the encoding strength of recently accessed memories by 1.1 and of stale ones by 0.98 (`packages/lucid-server/src/consolidation.ts:45-120`), and that strength reaches recall only as a probability written onto each candidate and read by no caller (`retrieval.ts:881-904`); its one effect is on the threshold at which a new write overwrites an old memory. A near-identical write counts as a use: the new text is dropped and the old row gets an access (`retrieval.ts:1270-1278`). **Before scheduling a decay pass, find the read it changes.**

**[agent-memory (MongoDB partners)](../../systems/mongodb-agent-memory/) sets its forgetting threshold at its scorer's floor.** The consolidation pass soft-deletes long-term memories with importance `< 0.1` (`agent_memory/services/consolidation.py:113-131`), and the LLM parser returns at least 0.1 while the local scorer clamps to `MIN_IMPORTANCE = 0.1` (`agent_memory/providers/base.py:51`, `agent_memory/services/importance.py:48`), so at the defaults nothing scored is forgotten and memories leave by a 90-day expiry stamped at creation that reinforcement does not move. Reinforcement is a near-duplicate write: above `vectorSearchScore` 0.85 the older memory's importance is multiplied by 1.1 and the newer is retired (`agent_memory/services/memory.py:591-619`), and that score is Atlas's `(1 + cosine) / 2`, so the threshold is raw cosine 0.70. **Test a decay threshold against the scorer's real output range, and a similarity threshold against the engine's real score.**

**[Butterfly](../../systems/butterfly/) reinforces a rule set by the turn's outcome, and its forgetting does not hold.** Every active rule gains 0.1 after a reply scoring 0.65 or more on four checks and loses 0.05 after one below it, whatever the reply was about, so strength measures the conversation while the rule was stored (`butterfly/agent.py:129-146`). The twelve strongest reach every system prompt, and strength sets only the label beside each, *Always*, *Usually* or *When possible* (`butterfly/prompts.py:14-42`). A rule at or below 0.2 is deleted (`butterfly/constraints.py:75-83`, `:127-142`). Deduplication compares a new rule only with the rules still stored, so the next failed turn whose critique repeats it adds it back at 1.0, and the test that sustained failure empties the set uses a critique that cannot produce a rule (`tests/test_agent_api.py:130-135`). **Decay that deletes needs the deleted value kept where the writer checks, or the next write undoes it.**

**[skillmem](../../systems/skillmem/) lets nothing the agent says raise a skill's strength, and lets it claim two signals that do.** Strength moves only through `reinforce`, whose table gives `self_report` zero, `test_passed`, `diff_accepted` and `user_confirmed` +0.15 up to 2.0, and `failure` a multiplier of 0.7 down to 0.05 (`skillmem/storage.py:2501-2593`). Over MCP, `test_passed` counts only if a PostToolUse hook touched a witness file after a lone test runner exited cleanly in the last ten minutes, and is recorded as `self_report` otherwise (`skillmem/hooks.py:892-936`, `skillmem/mcp_server.py:294-318`); the other two are the agent's claim, unchecked. Decay multiplies by 0.85 per fourteen idle days, and a skill idle for ninety days at the floor is archived, out of every ranked read; pinned skills and anything the owner approved sit out both (`skillmem/storage.py:2644-2747`). Recall itself refreshes recency only. **A witness the harness writes is the cheapest outside signal, and one witness file for every skill means any passing test backs any claim.**

**[Artel](../../systems/artel/) sets its decay rate from a measured regret and lets every search hit vote.** A read of a note already below 0.85 confidence logs a `decay_regret_events` row, deduplicated per reader per ten minutes, and a PI controller with a deadband and a leak turns the per-cycle count into a decay rate between 0.6 and 0.99 for `memory` notes unedited for seven days and not warm by read heat (`artel/server/routes/memory.py:139-164`, `artel/archivist/control.py:26-60`, `artel/archivist/synthesis.py:233-295`, `:1452-1509`). Every hit a non-archivist search returns gains `0.2 * (1 - c)`, a trail deposit and a distinct reader, and the Claude Code hook fetches six to inject one or two (`artel/server/routes/memory.py:451-483`, `scripts/_artel_hooks.py:304-323`). Two distinct readers and 0.6 confidence promote a note to `doc`, which decay never reads again (`artel/archivist/synthesis.py:1667-1711`). **A controller on regret events can find a setpoint; reinforcement on fetches the agent never saw feeds the ranker its own output, and a promotion out of decay makes that permanent.**

**[Concilium](../../systems/concilium/) reinforces what it injected and has nothing that decays.** `load_agent` orders an agent's live memories by `importance DESC, COALESCE(last_used_at, updated_at) DESC`, takes fifteen and sets `last_used_at = now()` on all fifteen, and `recall` stamps every row it returns the same way (`src/mcp_rag_api/core/memory.py:33-61`, `:80-97`). Within an importance tier the rows served at session start are therefore the most recently used at the next one, so the same fifteen return until a newer memory is written at equal or higher importance; one written at importance 3 beside fifteen at 4 or 5 never reaches session start. The architecture note describes a periodic job that demotes unused memories (`PLANO.md:360`); the only periodic memory job deletes expired rows (`:298-304`). **A use signal written by the injector measures what was injected, and ranking on it freezes the selection.**

**[remindb](../../systems/remindb/) reinforces every listed search hit and ranks a node read yesterday below one never read.** A tick every five minutes multiplies each unpinned node's temperature by `exp(-0.05 per hour)`, and a search, fetch or relation walk adds 0.15 to everything it lists (`pkg/store/queries.go:351-352`, `pkg/mcp/tools/deps.go:96-109`). Ranking multiplies BM25 by `0.3 + 0.7 x temperature` and by `1 / (1 + hours since last access / 24)`, which is 1.0 for a node never accessed (`pkg/query/rank.go:46-62`), so a day after one read the read node weighs about 0.22 and an unread one about 0.41. Decay advances only while a `serve` process runs, and each process on the shared file runs its own tick. **A recency term needs a value for never that is not its maximum.**

**[Kairn](../../systems/kairn/) calibrates its half-lives on a real access tail, reinforces only what it delivered, and lets each surface choose its own forgetting point.** Relevance is `exp(-decay_rate × days)` from creation, with half-lives per type set on 13 June 2026 at about 1.5 to 2 times the observed p99 re-access interval of a 6,483-row store, and halved or quartered for medium and low confidence (`src/kairn/core/experience.py:31-69`). Reinforcement never touches the score: access counts are incremented only on rows that survived the result allocation, and five promote an experience to a permanent node (`src/kairn/core/intelligence.py:867-885`, `src/kairn/schema/triggers.sql:53-58`). Forgetting is a gate per surface. Context and crossref drop experiences below 0.1 and the session prompt below 0.3 while recall keeps them, and `kn_prune` hard-deletes below its threshold across the whole store (`src/kairn/core/intelligence.py:970`, `:1247`, `src/kairn/server.py:1316`).

**[JoeBro](../../systems/joebro/) delivers mostly through a brief that does not reinforce, so the facts it serves every session fade like unused ones.** Strength moves a quarter of the way to 1.0 on each recall and halves every 30 days from the last one; a pin freezes it (`JoeBro/Backend/jb_sharedmem.py:180-185`, `:239-242`). The session-start brief ranks by that strength and deliberately leaves it alone (`:371-396`), and a nightly pass merges weak facts of one topic at Jaccard 0.4 into the strongest, keeping only its text, and archives those below 0.12 (`:400-437`). A fact written at 0.5 and read only in the brief falls below 0.12 after about 62 days and is archived, however often an agent acted on it. **If the brief is the main delivery path, a decay that counts only pulls retires what the brief serves.**

**[librocat](../../systems/librocat/) reinforces an answer per question and forgets to ask whether it was retired.** Each search is logged under its folded words, the first result the asker opens within ten minutes becomes its answer, and the next search with those words moves the most-voted answer to first (`apps/web/convex/reference.ts:93-160`). The step runs after deprecated hits were sunk and reads no status, so a superseded concept left in the list is lifted above its replacement; Ask Libro, the paid question path beside it, drops deprecated candidates, and being first it is the one opened next. Votes are the last 50 askings and are pruned at 90 days. Its other usage signal counts `get_concept` only, so a concept whose description answers from the search result is proposed for retirement as never retrieved (`apps/web/convex/mcp.ts:429`, `apps/web/convex/libro.ts:181-192`).

**[witness](../../systems/witness/) decays on evidence elapsed, not on time, and steps from the value it showed the model.** A facet version stores its confidence with the lens's observation sequence at its last confirmation; a read halves it every 3,000 observations of that lens since, to a floor of 0.1 (`internal/store/types.go:123-199`), so an idle month costs nothing and an unmentioned facet fades only while the subject keeps producing evidence. A review sends the decayed value as `current_confidence` and moves from it toward the model's number by at most 0.1 in either direction (`internal/distill/reviewer.go:387-393`, `:641`). Stepping from the stored value instead let an agreeing model snap a decayed 0.4 back toward its stored 0.9, which the comment there records. A confirmation restarts the clock, and absence never closes a version.

**[The Vault](../../systems/the-vault/) sweeps on the last read, and lets reads make a memory immortal.** An hourly pass in the task executor moves an unpromoted row with under three counted reads from `active` to `stale` after 30 idle days, to `archived`, and to `pending_delete` after 60, one stage per pass. Its comment promises a fresh wait between stages; the predicates read `last_accessed_at || updated_at || created_at` and a transition bumps only `updated_at`, so a row once read and then left for 60 days crosses all three stages on three consecutive passes, while a row never read waits the documented time (`packages/core/src/services/agent-duties.service.ts:353-475`). The committed case rewinds both fields together and cannot see it (`packages/core/src/task-system.test.ts:588-686`). Reinforcement runs the other way with no ceiling: ten counted reads or three inbound links promote a row, and a promoted row is never swept and is refused by deletion (`agent-duties.service.ts:481-521`, `packages/core/src/services/retrieve.service.ts:819-828`). Reads measure reachability, so the rows recall already favours become the ones nothing can retire.

**[CogniRepo](../../systems/cognirepo/) decays on an age no writer records.** `cognirepo prune` scores each FAISS row as `importance * exp(-0.1 * days)` and reads the age from `timestamp`, `created_at` or `time`, counting zero days when all are absent (`ops/cron/prune_memory.py:83-106`). The vector writers store `text`, `importance`, `source` and `behaviour_score` and nothing else (`core/vector_db/local_vector_db.py:293-298`), so the decay factor is always 1 and prune is an importance floor of 0.15. The scheduler that would run it, with a cleanup of suppressed rows, has no caller outside tests (`ops/cron/scheduler.py:182`).

**[claude-mem-sync](../../systems/claude-mem-sync/) logs reinforcement it never uses and sets its prune below its own floor.** A PostToolUse hook appends an `access_log` row for every id in a claude-mem search response, and the README calls access-weighted eviction recommended; the only `mode: "hook"` scoring computes what the dashboard shows, while the CI merge and `maintain` both score in passive mode (`src/core/dashboard-server.ts:228-236`, `src/commands/ci-merge.ts:62-82`, `src/commands/maintain.ts:68-73`). With no diffusion term `calculateScore` substitutes 0.5, so at the default weights of 0.3, 0.2 and 0.5 and the lowest type weight of 0.3 no row scores under 0.34, and the prune threshold is 0.3 (`src/core/scoring.ts:43-45`, `src/core/constants.ts:32`). **A reinforcement signal needs a consumer that deletes, and a threshold needs a test that it can fire.**

**[Forge](../../systems/syrokomskyi-forge/) journals its reinforcement durably and credits it to the whole result set.** `trajectory.outcome.record` takes a recall id and adds one helped or hurt to every unit that recall returned, appending the label to `outcomes.jsonl`; each rebuild replays the journal onto freshly extracted units, and a per-producer trust of `helped / (helped + hurt)`, 0.5 when unlabelled, joins half the unit's net utility in the score (`os/trajectory/handlers/outcome-record.ts:170-190`, `trajectory-index.ts:452-485`, `trajectory-recall.ts:166-224`). With the default `k` of 5, a task that used one unit reinforces four it ignored. Its knowledge entries decay by elapsed confirmation instead: an L2 principle unconfirmed for 90 days is marked `stale` in place (`src/knowledge/compact.ts:159-175`), and the context index the slate is built from does not read the status, so the stale principle still ranks at the highest kind weight with the confirmations it earned before. **A label must name the item used, and a stale mark needs a reader that excludes.**

**[External Brain](../../systems/externalbrain/) sets the half-life by measured effectiveness, and one reader and one pass ignore the result.** `decayScore` follows the days since last use on a 90-day half-life, halved for a rule with five or more outcomes and effectiveness under 0.3 and doubled at 0.7 or more; rules tagged `decision` are exempt (`packages/core/src/evolution.ts:26-37`, `:80-139`). Outcomes come from the session's injection ledger and the agent's `knowledgeUsed` at close (`packages/core/src/knowledge-stats.ts:77-103`). Injection drops a rule below 0.3; the Oracle's query has no decay predicate, so it cites rules injection no longer serves (`packages/core/src/kra.ts:221`, `packages/core/src/oracle.ts:169-172`). The nightly merge soft-deletes the younger of two near-duplicates without checking the decision exemption (`packages/core/src/evolution.ts:142-221`). A `flagged:low-effectiveness` tag is written for review, and nothing reads it. **An exemption has to be honoured by every pass that can remove a row.**

**[Akashic Aurora](../../systems/akashic-aurora/) removed an exposure decay after measuring that it sank the right answer, and keeps reinforcement on a name rather than a text.** Its old multiplier was `0.5 + 1/(surfaced+2)` for every unjudged lesson, so the lesson matching a recurring situation was shown most and ranked lowest; the replacement is 1.0 until a lesson is judged and moves only on `useful`, `noise` and the automatic `helped` from a FAIL then SUCCESS on the same target (`core/recall/at_action.py:739-840`, `:1329-1372`). A lesson shown ten times with no credit after ten days is benched and returns on any credit, probed by age so a benched lesson can still earn it (`core/recall/curator.py:32-33`, `core/recall/at_action.py:352-376`). The counters live beside the lesson under its name, and a re-record with new text keeps them (`core/learning/learning_store.py:767`). **Reinforcement earned by one text should not transfer to its replacement unchecked.**

**[Gnosys](../../systems/gnosys/) decays from the stored value against an anchor that does not move, so reinforcement speeds the decay.** Dream's sweep multiplies the stored confidence by `e^(-0.005 × days since last_reinforced)` and writes it back with a new `modified`, leaving `last_reinforced` as it was (`src/lib/dream.ts:797-823`, `src/lib/dbWrite.ts:200-210`). A memory never reinforced counts from `modified`, so its decay is incremental; a reinforced one has the whole elapsed exponent applied again on every run, and the sandbox scheduler starts a run after each ten idle minutes (`src/lib/dream.ts:1428-1463`). No committed test runs the sweep twice on one memory. **Decay from a base value, or move the anchor when you write the decayed one.**

**[nautilus-compass](../../systems/nautilus-compass/) writes reinforcement into the memory file on every recall and reads it nowhere on that path.** MCP `recall` rewrites up to 20 returned files to add one to `reinforce_count` in their frontmatter, Claude Code's own memory files included (`mcp_server.py:293-309`, `recall.py:1003-1060`). The daemon's parser returns neither `tier` nor `reinforce_count`, and the tier weight is off by default (`daemon.py:996-1034`, `:333`). The rewrite changes mtime, and the local daemon's vector cache is keyed on mtime, so each recalled card is re-embedded on the next scan (`daemon.py:1212`); the cloud daemon added a content-hash check for exactly that cost.

**[Agent Memory Engine (ljftwq-dev)](../../systems/ljftwq-dev-agent-memory-engine/) types its decay and reinforces everything it returns.** Strength is `exp(-days since last recall / tau)`, with tau starting at 7, 30, 90, 180 or 365 days by kind, and `error` and `capability` rows are never purged (`engine/remember.py:101-108`, `engine/forget.py:31`, `:88-95`). Recall drops rows under 0.05, about 21 days for an unrecalled episode, while the row stays a merge target (`engine/recall.py:175-176`). `/recall` treats a missing `update` as true, the MCP tool sends it, and the dashboard's query box omits it, so every returned row has its clock reset and tau multiplied by 1.5 (`engine/server.py:335`, `engine/mcp_server.py:117`, `engine/recall.py:233-242`). Ten returns take an episode from 7 days to about 404. **Purge protection by type is cheap and right; reinforcement on return lets the injector, and a person testing a query, choose what survives.**

**[Gemdex](../../systems/gemdex/) reinforces on the agent's own report and keys the credit to an id that outlives its text.** `report_outcome` adds one to `workedCount`, `failedCount` or `staleCount` in `~/.gemdex/stats.json`, and with `GEMDEX_TRUST_RANKING=true` recall multiplies each score by a factor clamped to 0.6 to 1.4 (`packages/core/src/stats/memory-stats-store.ts:83-94`, `packages/mcp/src/handlers.ts:169-174`). The flag is off by default, so the counts are a display line. `update_memory` replaces the text under the same id and leaves the counters alone, so a memory fixed after three failures keeps its warning and its penalty. Only the MCP delete clears them; the app's delete and the hygiene apply do not (`packages/core/src/http/http-api.ts:422-429`).

**[ANTmemory](../../systems/antmemory/) reinforces a pair, the record and the search word that led to it, and keeps being opened apart from being useful.** A read linked to a search adds 0.3 to a `recall` class for that search's words; citations, files followed after the read and closed cards feed a `useful` class (`crates/am-tools/src/tools/reading.rs:55-72`, `crates/am-store/src/lib.rs:939-950`). A positive is the maximum seen in one conversation and conversations are summed, the classes cap at 1.0 and 3.0, and the ranking bonus takes the largest matching word and halves every 90 days from the last positive (`crates/am-store/src/lib.rs:953-991`, `crates/am-tools/src/useful.rs:54-75`). A `not_relevant` verdict subtracts 1.0, and a pair at or below zero stops matching (`crates/am-store/src/query.rs:857-867`). A correction carries the evidence to its successor at half weight (`crates/am-store/src/lib.rs:462-468`). The header calls the weights provisional. **Credit the query that found the record, not the record alone, and count a conversation once.**


**[Cairn Remembers](../../systems/cairn-remembers/) grows stability at most once per node, session and kind of evidence, and damps injection by lifetime exposure.** A node printed in the session's compiled protocol multiplies its stability by 1.6, and a hook-shown node whose gist shares two terms with the session's work by 1.3, both capped at 365 days (`cairn/compile.py:428-440`, `:500-509`). Each credit is gated on a fresh insert into `node_use_events`, which is unique on node, session and evidence type, so a recompile cannot compound it (`cairn/vault.py:499-506`, `:1720-1752`). The heartbeat ranks by days since last shown over stability times importance, divided by one plus a twenty-fifth of all showings, so an early node cannot hold the slots (`cairn/inject.py:296-313`). Both credits are proxies, and the code says neither proves model use. **Make the credit idempotent per session before tuning its factor.**

**[Ada](../../systems/ada/) limits what an observed outcome can reinforce.**
A listener reproducing a drawing can confirm individual word links.
For each node, word and route, only an origin beyond the last counted
pulse gets a vote. The bonus uses the positive excess of matches over
mismatches divided by the number of votes plus 2. Equal wins and losses
give the same bonus as no observations. The underlying association
survives either way (`core/concepts.py`, `core/turns.py`).

## Implementation checklist

- Store retrieval strength separately from confidence and trust.
- Assign decay policy by memory kind, scope, and validity, not one global rate.
- Record the reason and actor for every reinforcement.
- Do not reinforce a memory the system itself chose to inject.
- Consider decaying one that was eligible and repeatedly not chosen, and be sure *not chosen* means it lost a comparison rather than never entering one.
- Bound reinforcement and prevent one retrieval loop from self-amplifying.
- Protect rejected-value tombstones and correction history from decay.
- Mark stale before deleting when reversibility matters.
- If eviction cascades through a hierarchy, walk only the edges the credit path also walks, and only edges someone authored.
- Expose last-evaluated time and effective strength to operators.

## Tests to require

- Stable facts remain reachable after long simulated time.
- Expired transient state stops entering normal context.
- Repeated retrieval cannot increase epistemic confidence.
- Reinforcement saturates and cannot form an unbounded feedback loop.
- Pinned, verified, rejected, and audit records survive ordinary pruning.
- Clock jumps, backfills, and timestamp errors fail safely.
- Rebuilds reproduce effective strength from durable state or audit events.

## Related patterns

- [Trust-state machine](../trust-state-machine/)
- [Bi-temporal fact validity](../bi-temporal-fact-validity/)
- [Rejected-value tombstone](../rejected-value-tombstone/)
- [Append-only memory audit](../append-only-memory-audit/)

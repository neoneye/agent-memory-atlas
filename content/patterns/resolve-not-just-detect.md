---
title: Resolve, Don't Just Detect
eyebrow: Pattern · Conflict
description: Give contradiction detection somewhere to go — a disposition, an actor, and a record — or the status field you added becomes a queue nobody drains.
root: ../..
page_kind: pattern
stance: advocacy
---

## Intent

Every contradiction a memory system finds must end in a **disposition**: a named
outcome, chosen by someone, recorded where the write path can see it. Detection
without a disposition adds a status field and a growing backlog.

## The problem

Contradiction detection is the easy half and the half everyone builds. Across the
systems reviewed here, the same shape recurs: a detector runs, a memory gets a
flag, and nothing in the codebase says what clears it.

The failure is not that the flag is wrong. It is that a flagged memory is still
*retrievable* and now also *ambiguous* — the system knows two things disagree and
still hands both to the model, which is strictly worse than not knowing, because
the cost of detection was paid and none of the benefit collected.

Three specific traps:

- **A binary resolver forces wrong answers.** "I work at Acme" and "I work at
  Globex" conflict only if you assume one employer. Systems that can only
  supersede or reject cannot say *both are true*, so someone eventually resolves
  a non-conflict incorrectly, or leaves it forever.
- **A blocking queue makes memory useless.** Quarantining every flagged memory
  until a human clears it means the store degrades whenever nobody is looking.
- **A resolution that deletes gets undone.** If the pipeline that produced the
  contradiction runs again — nightly extraction, re-ingestion, re-clustering —
  and the resolution left no trace it can consult, the next pass recreates what
  was just decided against.

## The pattern

```text
detect ──▶ typed finding ──▶ queue (non-blocking) ──▶ disposition ──▶ record
             contradiction        pending items          keep_old        so the
             update               stay retrievable       keep_new        write path
             duplicate                                   keep_both       can consult
             conflict                                    remove_both     it later
                                                         manual(content)
```

Five requirements:

1. **Type the finding.** "Contradiction", "update", "duplicate" and "semantic
   conflict" deserve different dispositions; collapsing them into one flag
   discards the information the detector just produced.
2. **Offer a non-binary disposition set**, including *both are valid* and *a
   human writes the replacement*.
3. **Keep pending findings retrievable.** The flag is a signal, not a gate. Only
   a disposition removes.
4. **Name the actor and the reason.** A resolution with neither is
   indistinguishable from a bug.
5. **Record it where the write path looks.** Otherwise the next extraction pass
   undoes it — see [rejected-value tombstone](../rejected-value-tombstone/).

Keep the detector's *recommendation* vocabulary narrower than the resolver's
*action* vocabulary, so the model's framing does not bound the operator's
options.

```mermaid
%% caption: a detected conflict becomes a typed finding in a queue that stays retrievable while pending, and every disposition writes something the next extraction consults
flowchart TD
    D["detector"] --> F["typed finding:<br/>old id, new id,<br/>description"]
    F --> Q["queue — pending<br/>stays retrievable"]
    Q --> R{"disposition"}
    R --> S["keep_old/new:<br/>supersede"]
    R --> B["keep_both:<br/>both stay"]
    R --> T["remove_both:<br/>tombstone"]
    R --> H["manual:<br/>human writes"]
    S --> W["write path consults<br/>on next extraction"]
    T --> W
```

## Why it works

It converts a standing ambiguity into a decision with an owner. Retrieval stops
handing the model two conflicting memories and hoping; the store gains a record
of *why* it believes what it believes; and the detector's precision becomes
measurable, because kept-versus-dismissed is now data.

The `keep_both` option carries more weight than it looks. Most detected
"contradictions" are two true statements about different times, scopes, or
aspects, and a resolver that cannot express that will either corrupt the store or
stall.

## Tradeoffs

- **It needs a human, or a policy that stands in for one.** A queue with no
  drain rate is a slower version of the original problem.
- **The detector's false-negative rate stays invisible.** Nothing that never
  reaches the queue can be counted, and no system here measures this.
- **Dispositions can be wrong**, and unless the finding and its resolution are
  both retained, a bad resolution is unreviewable.
- **It is only as durable as its record.** A carefully reasoned `remove_both`
  that leaves no tombstone is undone by the next scheduled extraction.

## Cost to adopt

**Build:** a typed finding record, a queue with a non-blocking read semantic, a
disposition enum, and one surface — CLI or UI — where a person acts on it.

**Forces elsewhere:** retrieval must know what a pending finding means, and the
write path must consult resolutions or they decay. Bounding the detection scan
matters too: comparing everything against everything re-surfaces settled pairs
forever.

**Ongoing:** somebody has to drain the queue, and the detector needs its
precision watched or the queue fills with noise and stops being read.

**Skip it if** nothing automatically writes memory. A store only a human edits
resolves conflicts at the keyboard.

## Seen in the atlas

### Read these first

- [Memanto](../../systems/memanto/) — typed findings and the full non-binary disposition set, `keep_both` and a person-written `manual` replacement included; `remove_both` deletes without a tombstone, so it misses requirement 5.
- [Daimon](../../systems/daimon/) — the disposition offered inside the briefing where the stale claim is read, a content-keyed tombstone on `forget`, and a human verdict that silences re-detection.
- [breadcrumbs](../../systems/breadcrumbs/) — a check that a supersession reaches the read path, which reports `unexercised` rather than clean when nothing could have failed.
- [Ouroboros](../../systems/ouroboros-agent-os/) — a deterministic, model-free disposition ladder that writes the loser's reason where the next write sees it.
- [MateClaw](../../systems/mateclaw/) — the near-miss: a queue, an authenticated actor and a recorded verdict, and no read path that acts on it.

### Every instance

[AgenticOS](../../systems/agenticos/#7-write-mechanics) preserves a repeat that looks redundant. When a source reports A on days 1 and 10, the second report moves `confirmed_at` without creating another claim. A late B dated day 5 enters dispute and cannot close A. In the shared conflict editor, `resolve_shared_conflict` also locks the candidates and checks the submitted set of IDs before accepting a choice.

[Memanto](../../systems/memanto/) types the finding and offers a non-binary
disposition set. A scheduled local LLM pass writes a dated JSON report typed as
`contradiction | update | duplicate | conflict` with old and new ids, and a
person resolves each entry through the CLI or web UI as `keep_old`, `keep_new`,
`keep_both`, `remove_both`, `manual` with content they write themselves — a
model validator refuses `manual` without it — or `expire_old`, `expire_new`,
`expire_both`, which retire the losing memory reversibly where the others
delete it. The detection prompt requires at
least one side to be new, keeping the pass linear and stopping the queue
refilling with pairs someone already dismissed. What it lacks is requirement 5:
`remove_both` deletes permanently and leaves no tombstone, so the next night's
extraction may restore it.

[Core Memory](../../systems/core-memory/) keeps a detected contradiction open
instead of settling it by recency. A judge model's `!contradicts` arrow ends
neither statement, recall marks both `disputed`, and the judge is shown open
disputes first in every later window until a statement replaces one side. The
typed arrows meet requirement 1 and the open dispute requirement 3. A
disposition that ends a statement, `repl` or `withdraws`, is written only when a
second read without the first answer gives it again, and its actor is the judge
call rather than a person with a reason, so requirement 4 holds only as
provenance. It misses requirement 5: a withdrawn value restated in a new
message is a new current bead unless the judge relates it again.

[Daimon](../../systems/daimon/) solves requirement 5, which Memanto misses, while
placing the decision somewhere neither of the others does: **inside the artifact the user is already reading**. A
detected supersession renders in the next briefing as a flagged item with the
confirm and reject commands printed beside it, so the disposition is chosen at
the moment the stale claim is encountered rather than in a queue nobody opens.
Confirming appends a resolution that withholds the item from later briefings while search ranks it down; the
`forget` path appends a content-keyed tombstone, which is the trace Memanto's
`remove_both` lacks.

[breadcrumbs](../../systems/breadcrumbs/) contributes the requirement none of
the three above states, and it is the one that goes wrong after everything above
is built correctly: **the resolution has to reach the read path, and something has
to check that it did.** Its supersession is ordinary — a newer JSONL line names
the older one through `obsoleted_by` — and its schema doc tells adopters their
boot matcher *should* exclude a superseded entry from current knowledge. What is
unusual is `run_forbidden_check()` in `templates/ledger-tools/retrieval_exam.py`,
which replays a configurable model of that matcher against simulated
session-start conditions and names any superseded entry that still wins an
injection slot, naming the probe that surfaced it, with `--fail-on-forbidden`
turning a hit into a red exit. The docstring is the argument: *"Correction that
stops at the ledger row and never reaches the retrieval lane is not correction;
the descent has to complete."* A store can fail exactly that way on its main
retrieval path with no test that would catch it.

The check is also careful about its own negative result: when every superseded
entry is unreachable it reports `unexercised` rather than clean, because a lane
that never had the chance to make the mistake proves nothing. Other suites here
defend against a vacuous pass by designing the fixture so it cannot pass
vacuously; this one puts the distinction in the verdict vocabulary, where a
later fixture edit cannot quietly remove it.

Three rules make Daimon's briefing surface safe, and all three are transferable. A machine
suggestion is **live by construction** — the liveness fold refuses to let a
`supersede-candidate` suppress anything, so a wrong guess costs a line of noise
and never a memory. **Rejecting a guess needs no evidence, re-opening a resolved
item does**, because overruling a machine suggestion is not the same act as
vouching for a claim, and the code refuses the second without either a live code
anchor or an explicit `--evidence` string. And a human verdict **silences
re-detection permanently**, so the queue cannot refill with something a person
has already answered.

The absence is the more common finding, reached independently in several
reports. [Gini](../../systems/gini-agent/) declares `rejected` and `conflicted`
as states that no native code path writes, so there is nothing to resolve.
[Magic Context](../../systems/magic-context/)'s `flagged` "marks a problem
without an operator surface". [OpenViking](../../systems/openviking/) has merge
operations but "no operator-facing review queue for contradictions".
[Holographic](../../systems/holographic/) surfaces contradictions as an ordinary
query and only reports them.

[MateClaw](../../systems/mateclaw/) stops one step later: it has the queue and
the actor without the effect. A `ContradictionDetector` fills a queue of
unresolved contradictions, and `POST /contradictions/{id}/resolve`, gated on a
workspace `member` role, records `KEEP_A`, `KEEP_B`, `MERGE` or `IGNORE` with
`resolvedAt` and a `resolvedBy` read from the authenticated principal. No code
path reads the verdict to retire, merge or down-trust a fact, so recall returns
both sides before the verdict and after it — a disposition with an owner and a
record, and no consequence.

[Nova AI](../../systems/nova-ai/) answers detection without a queue.
`find_contradictions` checks a word's `is_a` parents against three hardcoded
incompatible category groups and returns a reason per conflict, and
`modules/knowledge/contradiction_checker.py` calls it from a periodic sweep on
the background loop, raising each conflict with the user with a concrete
`weerleg:` proposal, so the refusal is one typed line away. A
`contradiction_state.json` keyed on the word plus its sorted conflict list
remembers what has already been raised, so an unresolved conflict is mentioned
once rather than every cycle — the bounded scan this page's *Cost to adopt*
asks for. The disposition is the refutation itself: `weerleg` sets
`status = "rejected"` with the old status in the concept's audit log (the
`reason` parameter has no caller that fills it), reasoning
filters it out, and `add_sense` refuses to re-add a refuted definition, which is
requirement 5 met by the
[rejected-value tombstone](../rejected-value-tombstone/) rather than by a
separate resolution record.

[Memora](../../systems/memora/) sits between the two groups: it classifies pairs
into a defined vocabulary including `contradicts` as an edge between two named
memories, and its correction pass defaults to a dry run, though `dry_run` is a
parameter on an MCP tool the model calls — and the dispositions available are
supersede or nothing.

[AIMAOS](../../systems/aimaos/) resolves rather than flags, and shows that
resolution alone is not the whole of the pattern either. Its detector is
deterministic and unusually cheap — a phrasing-skeleton match where the value
tokens swap — and the disposition is fixed: the newer statement wins, the
evidence trail restarts, and the replaced wording is kept on the row. Nobody
chooses, nothing records that a conflict occurred beyond the overwritten field,
and no write path consults the outcome. So the same value can be re-asserted and
win the reverse decision immediately. **A disposition that is always the same one
and is never written where a later write can see it leaves the store in the state
this page's first group ends in** — ambiguity resolved, and nothing durable to
show for it.

[Ouroboros](../../systems/ouroboros-agent-os/) is the version where the
disposition ladder is complete, and it is worth reading even though its subject
is a specification rather than a knowledge store. `resolve_conflict` on a
same-key contradiction returns one of five outcomes: identical normalized values
are `SAME_VALUE` and not a conflict at all; a blocked entry is a human-decision
surface in both directions; otherwise a **fixed ten-entry source-priority
ladder** decides, then confidence, and `CONFLICTING` is returned only on an exact
tie of both. No model is consulted anywhere in that function. The outcome is then
written where the next write can see it — the loser's status becomes `WEAK` and
its `rationale` field gains a sentence naming the reason, so the store carries
both the surviving value and why the other one lost. The residual decision
is the exact-tie case, which the ladder is designed to make rare, and it blocks
the interview driver rather than sitting in a queue — an interview
`ouroboros_pm_interview` answers from its parameters as readily as a person at a terminal. Two properties this page
argues for and rarely finds together: **the automatic disposition is
deterministic and free**, so it does not degrade when nobody is looking, and **a
blocker is retirable** — an earlier transient block is cleared by a later
non-blocked same-key answer rather than needing a human to remember it exists.

**[Claude Self-Reflect](../../systems/claude-self-reflect/) has four of the five requirements and deliberately declines the fifth.** Its `csr_resolve` tool writes `resolved`, `still_open` or `regressed` into an append-only `resolution_ledger` with mandatory cited evidence, latest row wins, and a later `regressed` row re-opens a settled chunk — a named disposition, an actor, a reason and a durable record. The schema comment even reasons about who may write: task-derived candidates land in `resolution_proposals`, invisible to search and annotation, because *"automatic writes to `resolution_ledger` would be indistinguishable from human verdicts at read time"*. Two gaps follow. The `source` column that would record that distinction has one production writer, passing the literal `"agent"`. And the disposition never removes anything: resolved chunks are sorted to the tail of the page and annotated, so the verdict is advice to the reading model rather than a state that withholds a memory.

[Resonant Mind](../../systems/resonant-mind/) resolves at write time with one fixed disposition. Each `mind_write` observation looks up same-entity neighbours, discards candidates between 0.80 and 0.85 cosine unreported, and retires anything at 0.85 or more as keep-new by setting `valid_until` and `superseded_by`, with no type, no actor, no reason, and a reply that names neither row. The disposition then reaches two of seven read paths: `mind_search` and `graph_look` hide the retired row, while the dream pools, the wake ritual's orphan pick and the HTTP search return it. It misses requirements 1, 2 and 4 by construction, and shows a failure the list does not name: a disposition stored as a per-query predicate holds only on the queries that remember to apply it.

[Kagura Memory Cloud](../../systems/kagura-memory-cloud/) gives a detected supersession a disposition and keeps the queue from refilling. At embedding time the nearest same-context memory at cosine 0.85 or more is stored in a server-only `supersede_candidate` column and surfaced on recall until the agent accepts it with a `supersedes` edge, which requires owning both memories, or rejects it with `update_memory(dismiss_supersede_candidate=true)`. The rejection records the similarity it was made at, and the detector re-proposes the pair only when a recomputed score moves by 0.02, so a mechanical reindex stays suppressed while a content edit earns a new judgement. The rejection records no reason. With `SUPERSEDE_VERIFY_MODE=llm`, off by default, an LLM judge labels each pair `supersedes`, `parallel` or `unclear` with a confidence and a reason; a `parallel` pair is not surfaced, and a verified one folds the earlier version out of recall without writing an edge.

[Octop Memory](../../systems/octop-memory/) is the counterexample for having a disposition in three places. Its rule-only promotion worker parks a candidate whose negation polarity flips against a live atom as `conflict`, and three surfaces resolve the queue: the JSON-RPC approve supersedes the contradicted atom, the CLI approve writes the new atom and leaves the old one live, and the source dashboard's approve sets the status column and writes no atom at all. A separate fallback pass promotes anything left in `needs_review` for seven days, including values it re-queued because they had been rejected twice. One resolver function called by every surface would have closed all three gaps.

[Dynamics-memory](../../systems/dynamics-memory/) meets requirements 1 and 3
and shows a disposition that does not reach the read path. Near-duplicates at
write and suppressed pairs at read enter a tension backlog that an LLM judge
resolves after 20 turns as `synonym`, `update`, `contradiction` or `collision`;
until then the rival is injected beside the selected memory as a conflict line.
But an `update` only moves the loser to an archive pool that retrieval still
scores at a penalty, every contradiction becomes an aggregate flagged
`pending_review` that no code path clears, no verdict records an actor or a
reason, and a re-extracted old value is compared only with visible rows, so it
returns as a new candidate. [breadcrumbs](../../systems/breadcrumbs/)'s
forbidden-item check is the test that would catch the first of these.

[Membrick](../../systems/lint-ai/) detects conflicts automatically and resolves
them only by exclusion. At every refresh a regex claim chain marks a document
`Conflicted` when a later claim on the same subject disagrees without a
correction cue or a same-source date, and whenever an inferred replacement hits
a document holding more than that one claim. The status is recomputed from
content, so no actor can resolve it; it clears only when a later document or an
explicit `supersedes_id`, which the agent can attach through `enrich_doc`,
changes the chain. MCP search returns it per hit, and the hook that injects
memories automatically drops every conflicted hit, so a captured turn's
unchanged claims leave automatic recall with the disputed one.

[CTX Cognitive Version Control](../../systems/ctx-open/) shows detection with the disposition decided before anyone looks. Its branch merge compares every entity present on both sides, records a `DivergentChange` for each difference, and then keeps the incoming copy of every shared id and saves the merged working context before returning the list, whose summary calls the conflicts *"requiring review"*. There is no keep-current, keep-both or refuse outcome, and goals are merged without a conflict check at all. The comparison is C# record equality over list-valued fields, so after a round-trip to disk it should also flag entities that did not change — a queue that is both pre-drained and over-filled.

[Counterparts](../../systems/counterparts/) meets requirements 1, 3 and 4 and misses 5. A pair a dream flags or a write notices stays live with an *"Unsettled — may be out of date"* label, and a settle picks `changed`, `corrected` or `open`, each with its own effect on the losing memory, an actor, a reason and an exact undo on the `contradiction_settles` trail. What the settle does not do is reach the write path: a `corrected` memory is archived by id, so the same claim written again in other words mints a new live row, and the write-time neighbour check leaves archived rows out.

[Minta](../../systems/minta/) is the counterexample where detection and resolution were both written and the edge between them was not. Its lifecycle scanner finds stale, redundant and conflicting objects, and `findings_to_inbox_items` hands each one to the inbox as its suggestion sentence alone, dropping the object id, so confirming a finding stores the sentence as a new `lesson_learned` memory and leaves the stale object active. The resolver that would have acted, `resolve_and_persist`, marks the loser `stale` and records the winner, and nothing in the tree calls it. A detector whose output cannot name its target can only ever add notes about the store.

[Agent Memory Engine](../../systems/agent-memory-engine/) detects and never disposes. `ConflictService` flags a conflict on a confidence gap of more than 0.15 or on five keyword pairs such as `must`/`may`, and `PromotionService` then sets the *existing* node to `needs_review` and records the candidate with the same status. No MCP tool, CLI command or HTTP route lists, approves or rejects either. `_fill_bucket` does not skip the status, so the flagged memory keeps reaching the agent — labelled `non-authoritative` in its trace provenance — while the README lists it as excluded; the problem statement above, verbatim.

[Marvis](../../systems/marvis/) is the case where the disposition exists and has
no hand to carry it out. Write-time and nightly passes would file a
`supersede_candidate` into an approval queue, and the queue has a proper
lifecycle — pending, approved, rejected, applied, reverted — with an append-only
state table. Approval returns guidance reading "manual Edit" and a target path
the proposal never sets, and nothing on the approval path calls the one function
that retires the old learning, so an approved supersession changes nothing a
reader sees.

[MGI-Mind](../../systems/mgi-mind/) resolves every contradiction automatically, and shows what happens when the resolver's strongest input has no live producer. A fact on a `Single` or `TemporalSingle` predicate duels the most entrenched visible row and ends `active`, `contested` or `quarantine_candidate`, with the loser retired `stale` or `superseded` under a cross-process lock. Entrenchment's dependants term is written only by a migration command, so on the live path the disposition is decided by age and repetition, and a rival asserted once loses while under about four months old. It meets requirement 5 for one disposition in full: an explicit invalidate is read by every fact write, case and whitespace variants included, and refuses the value until a restore. A duel loss is consulted for 24 hours: a re-added loser lands `contested` beside the winner, and one first re-added later duels again and can win the rematch. A `contested` write is the one disposition the resolver hands on: it carries `review = pending`, no duel runs on its axis until a person accepts or rejects it, and a rejected triple is refused on re-add.

[IHMT](../../systems/ihmt-memory/) disposes of a contradiction on the wrong record. Thirteen regexes put six attributes on a dated timeline, and a newer value demotes the older fact to `HISTORICAL`, closes its validity interval, and writes a persisted notice into the old fact's source leaf. The leaf itself stays `ACTIVE` and the navigator never reads the fact timeline, so the old and new statements rank on their words alone. A question about the current value then returns `AMBIGUOUS` between them, which the project's roadmap records. **A disposition that lands on the derived fact and not on the text the reader retrieves is a label, not a resolution.**

[Harness Evolution as Learning](../../systems/harness-evolution/) shows the disposition being chosen by list position. Its ACE-style updater detects near-duplicate bullets by character-trigram cosine above 0.85 and always keeps the earlier one, so when a newer bullet negates an older one — *"Text messages should not end with my first name."* scores 0.931 against the positive form — the correction is the one discarded, and the history still records the add as applied. The TEPA baseline in the same repository resolves the same situation the other way: one active precedent per attribute key, the newer write revokes the older, and the revoked entry stays archived with `revoked_at` and `revoked_by`.

[Graft](../../systems/graft/) wires detection to resolution and then lets one disposition fall out of both. A scan caches candidates with deterministic ids, `maintain resolve` applies one verb per candidate with the transition, a dismissal keyed on an evidence digest and an audit row in one transaction, and `restore` inverts every verb. Two edges are missing. The highest-priority kind, `contradiction`, reads `CONTRADICTS` edges that only a test fixture writes. And `stale`, the disposition the skill recommends when the agent is unsure, leaves the note in every search while every scan selects `state = 0`, so a stale note is never offered for resolution again.

[Sol0mon](../../systems/sol0mon/) gives every disputed claim a verdict and loses the disposition between two stores. A verifier model grades each dispute `RESOLVED`, `UNRESOLVED` or `EQUIVALENT`, with a finding and the rejected options, and only resolved claims become a build's immutable constraints. A follow-up question reopens the decisions it touches by `normalized_key`, but a build-registered workspace stores its decisions under `dispute_key`, so a contradicted decision stays settled. The human channel fails requirement 4 from the other side: an unsettled question blocks the build in a SQLite queue whose only resolver is a Python function no shipped command calls, and the chosen option is never read. Nothing records which value a re-debate replaced.

[ActiveMemoryIndex](../../systems/active-memory-index/) resolves an explicit correction and attaches the disposition to rows, not to the value. Add stores an update only when the user's quoted statement is a substring of a user turn. On the first Search that needs it, a verifier judges the 20 nearest earlier memories and stores a verdict per `(update_id, item_id)` pair, and a router decides per question whether a past value is wanted. A failed model call withholds nothing, which keeps requirement 3. Requirement 5 is the miss: a later restatement of the old value is a new row no verdict names, and Search returns it.

[OmniMem](../../systems/omnimem/) writes the verdict onto the link and never deletes the link. A contradiction is a link on both rows, `verified` when the model confirmed it, and a resolution — `supersedes`, `both_valid`, `both_wrong`, `false_positive` or `reopened` — is added to both with its winner, reason, `resolved_by` and the history of earlier verdicts (`crates/omnimem-engine/src/resolution.rs:1-21`, `:354-495`). The scan skips a resolved pair, so it is not relinked, and the briefing and hooks stop warning about it while recall shows the verdict. The loser becomes `superseded` and is folded into its winner's hit, or `rejected` under `both_wrong`. An agent's verdict is a proposal the MCP client puts to the person, or parks for the settings window for a week. Requirement 5 holds for the pair and not for the claim: a restatement of the loser in new words is a new accepted row, which only a later scan can link.

[Hermes Memory Installer](../../systems/hermes-memory-installer/) resolves a conflict it never detects. A rebuild groups derived objects by entity type and the first 40 characters of the normalized title, keeps the freshest `active` and marks the rest `superseded`, without comparing what they say (`scripts/memory_governance_rebuild.py:807-816`, `:1811-1836`). The disposition is recomputed from scratch on every 15-minute rebuild and recorded nowhere, so requirements 4 and 5 fail by construction. It also lands on the derived row only: the object layer filters `status = 'active'`, and the Hindsight-cache layer beside it returns the loser's source fact unfiltered.

[ZettelForge](../../systems/zettelforge/) detects in one place and disposes in another, and neither records why. Its consolidation pass flags a pair of notes sharing an entity when exactly one carries a negation word, counts the older as contradicted, and puts the count in a log event (`src/zettelforge/consolidation.py:286-305`, `:341-384`). Supersession runs on every write with no detector: a later note sharing one CVE, named tool or city sets `superseded_by` on the older, and the LLM updater's DELETE does the same to the nearest vector hit (`memory_manager.py:1579-1650`, `memory_updater.py:82-100`). Neither names an actor or a reason. The MCP and web recall pass `exclude_superseded=False`, so the disposition never reaches the agent.

[Willder](../../systems/willder/) detects and does not resolve, by rule. Two
writers of one fact inside a second are settled by storage order, the loser is
kept as superseded, and its writer is told on its next tool call; the
task-start block serves the conflicting versions together and asks the person
(`services/memory/conflict.ts:74`, `:338`). Two agents claiming one task are
both stored and each is told of the other. The failure is one layer up. A fact
dispute between same-tier writers can be resolved by a scope admin through a
signed-in route, and the route's own header says the graph-side effect is not
wired: the row changes status and the losing edge is still served
(`app/api/facts/disputes/[id]/resolve/route.ts:1-5`).

[Engram](../../systems/engram/) detects after the write and resolves by label. A save commits, an FTS query on its title inserts `pending` relation rows for up to three same-project candidates, and the agent is told to call `mem_judge` on each. A `supersedes` verdict is stored and printed beside later hits; neither row leaves search until the agent deletes or consolidates it.

[dsh-engram](../../systems/dsh-engram/) detects at write time and resolves only in a person's panel. A save between cosine 0.88 and 0.92 of an active neighbour that the band's rules do not merge, including a near-restatement that differs in a number, is written active with a `contradicts` edge to up to three neighbours; an optional external judge can confirm or drop each edge first. The governance view lists the pairs, and a person dismisses one into a `related` edge or forgets the loser, with a `governance` or `forget` row in `op_log`. Until then both claims serve every search and the profile, so the edge is a queue that holds nothing back, and the agent has no verb to drain it.

[IBEX Harness](../../systems/ibex-harness/) builds the disposition table and no disposer. Its conflict stage compares validity intervals: a newer same-subject memory whose interval starts after the old one ends supersedes it in the write transaction, and any overlap becomes a `pending` row in `memory_conflict_escalations` with `resolved`, `dismissed`, `resolved_at` and `resolved_by` columns waiting. Two open-ended memories always overlap, the default classifier escalates every overlap, and the insert counter is labelled *"no consumer yet"*; no statement in `services/` or `packages/` updates the table. Both memories stay active, and the read path drops the lower-ranked side of each pending escalation, so the disposition the schema reserves for a person is made by composite score and never recorded (`services/memory/app/conflict/service.py:125-145`, `services/memory/app/read/conflicts.py:38-55`).

[TOMC Memory](../../systems/tomc/) detects on every read and resolves by handing the evidence over. When a later line matching a change vocabulary names a record's key or value, the record is typed `STATE?` and that line is packed under it, so the reader sees the doubt and its cause together (`src/tomc/strategies/latest.py:293-332`, `:386-391`). Nothing is recorded: the flag is recomputed from the text on every recall, no disposition can be stored, and the only way to settle it is to append a line the parser reads as a plain assignment. That fails requirements 4 and 5 by construction, and holds requirement 3: the flagged value is still served, beside its cause.

[Praxis](../../systems/praxis/) meets the first four requirements and turns the fifth around. Findings are typed `duplicate_source`, `duplicate_content`, `duplicate_entity` or `contradiction`, open ones stay retrievable with a priority penalty, and `conflicts resolve` takes `resolved`, `suppressed`, `false_positive` or `acknowledged` with a free-text resolution and no actor (`src/praxis/commands/conflicts.py:94-117`). The write path does consult the resolution: `insert_conflict` reads the existing record and, finding it resolved, opens a new conflict with `previous_conflict_id` (`src/praxis/commands/conflict_ledger.py:209-214`). Scans run on every apply and promote, so a `keep_both` decision on a duplicate reopens the next time its change set is promoted, and the suite asserts that it does (`tests/test_release_hardening.py:589-623`). Only the dedupe merge acts on the graph, and `dedupe split` reopens the conflict it closed.

[GSW Memory](../../systems/gsw-memory/) keeps both answers and never notices it has two. When the reconciler merges a later verb phrase into an earlier one, a question with the same text and a different answer is appended beside the original rather than compared with it, and the only answer it ever replaces is `None` (`src/gsw_memory/memory/reconciler_utils/matching.py:307-354`). Both questions reach the entity summary the answerer reads. A second writer replaces without detecting: question resolution applies the model's answers by whatever question id it returns, so an answered question can be overwritten with no record of the earlier value (`:501-536`). Requirement 3 holds only because nothing is flagged, and a rebuild from the operator outputs repeats both outcomes.

[Mnemosyne OS](../../systems/mnemosyne-os/) detects at the write, resolves by a person, and the resolution misses the read that asks. A non-session write close in meaning and far in wording from one of the five nearest live rows is stored with `pending_review` and a pointer to the old row; both stay live, the response names the resolve route, and `invalidate_old` sets the old row's `valid_to` and writes a `superseded` trace in one transaction, with a real-database test (`main.py:221-241`, `:1274-1316`, `tests/test_v9_conflict_flag.py:78-142`). The search route and the injection plan filter on `valid_to`. The four-channel recall in `api/memory_os.py`, which also returns close candidates as a question for a person, filters on `is_deleted` only, so the retired row keeps its rank. The route has no authentication and records the resolver as the literal `human_resolve`.

[Yggdrasil](../../systems/yggdrasil/) detects three ways and has one disposition: the oldest wins. `ygg review` groups duplicates by content hash, by equal opening text and by embeddings at cosine 0.95 within project and type, keeps the oldest of each group and archives the rest with a `SUPERSEDES` edge from the keeper, asking per group on a terminal or archiving groups at 0.97 unattended under `--yes` (`yggdrasil/ygg.py:723-741`, `:809-818`). A daily local-model pass labels a pair `DUPLICATE` or `SUPERSEDES_A`/`_B` and on a duplicate also archives the newer row (`yggdrasil/ygg_writepath.py:146-158`). Stale markers are a content regex a person must archive by hand. Requirement 2 fails by construction, since keep-newer and keep-both are not offered for a duplicate, and requirement 3 fails one step earlier: a write within cosine 0.92 of a live memory is never stored, so the pair a reviewer would need to see does not exist. The `CONTRADICTS` edge the agent may record for review is read by no review path.

[Luna](../../systems/luna-local-agent/) detects with a model and resolves by a label the same kind of model wrote. Its per-person conclusions are marked `said` or `inferred` by the pass that reads conversations back, and the night batch asks one model call per person for `SAME` groups and `CONFLICT` pairs; code retires the lower of each pair by kind, then by when each was last seen, with *"contradicted by #n"* as the reason, and a person can restore it (`mind/conclusions.py:568-625`). It meets requirement 4 halfway, a reason with no actor, and misses 2, 3 and 5: the loser is retired at once with no keep-both, and later read-backs check only the rows a person marked wrong, so a contradicted conclusion can be written again. Nothing checks a `SAID` line against the exchanges it cites (`:461-466`), so the label that decides every contradiction is the reading model's word, and a said row never fades. **A provenance rank settles a contradiction only as well as the code that assigns the provenance.**

[aelfrice](../../systems/aelfrice/) records a disposition the read path does not consult. `aelf resolve` picks a winner by origin precedence and writes `SUPERSEDES` and `RESOLVES` edges and an audit row naming the rule in one transaction, changing neither belief (`src/aelfrice/contradiction.py:287-371`). `retrieve` hands the supersession lane to a resolver whose default is off, pending a demote-versus-exclude benchmark, because the commit-message triple extractor also writes `SUPERSEDES` from prose that only looks like a supersession (`src/aelfrice/retrieval.py:283-301`, `:1033-1058`, `:4305`). So the record, the actor and the reason exist, and a resolved pair is injected exactly as before. The ingest detector that would find contradictions is off by default as well. **A disposition counts only on the read path that serves the prompt.**

[Eidetic](../../systems/eidetic/) resolves by declaration and disposes by weight. A card that declares `contradicts:` or `supersedes:` marks a same-project target on the next reindex, only when the declarer is at least as new and of equal or higher source tier; a refused declaration becomes a `relation_claim` finding that is shown and does not penalize, and removing the line clears the target (`bin/index_impl.py:1187-1326`, `bin/drift_check.py:433-484`). The disposition is a 0.4 or 0.35 multiplier. Search filters on type alone, and the session-start context lists every feedback rule under *ALWAYS APPLY* without its status, so the loser of a declared contradiction is still served (`bin/search_impl.py:366-395`, `bin/assemble_context.py:327-430`). Undeclared detection, M1, ships behind a flag that defaults off.

[librocat](../../systems/librocat/) makes a dismissal permanent and the approval a switch. Same-title pairs, model-confirmed duplicates, tag synonyms, see-also pairs, shelves and passed review dates become proposals keyed on kind, subject and target, and `fileProposal` files a key once ever, so a decided finding is never raised again and a committed case reruns the review to show it (`apps/web/convex/model.ts:2671-2703`, `apps/web/tests/dashboard.e2e.test.ts:130-134`). A stale finding carries its date as the target and returns at the next one. The same key refuses a better merge draft after the first was dismissed. Who decides depends on the library's Approve changes switch: on, both deciding paths refuse a token that names an OAuth client, so only a person's dashboard session approves; off, the default, `decide` is on the agent's MCP surface and the proposal records the agent's client beside the user id (`apps/web/convex/libro.ts:2193-2297`, `apps/web/convex/changes.ts:714-742`). Retrieval honours the disposition by sinking the superseded concept, and the ready-reference step that runs afterwards can lift it back.

[MemoryOS (memengine)](../../systems/memengine-memory-api/) resolves by configured authority and holds what authority cannot settle. A registered writer carries a priority per category, so a higher writer's value is `UPDATE`, a lower one's is `REJECT`, and an older event from the same source loses before any model is asked (`api/services/conflict_resolver.py:2399-2526`). A correction with no safe target is stored as a pending candidate, not a memory, and retrieval withholds the record it would replace until an admin key applies or declines it (`api/services/conflict_resolver.py:1351-1362`, `api/services/retriever.py:341-386`). The decline is keyed on the candidate and its source event, so the same correction in the next event is pending again, and `REJECT` keeps the rejected text only in an audit row nothing reads.

[MemForge](../../systems/memforge/) built the resolver and not the detector. Its sleep cycle's phase 2.5 reads up to 20 unresolved rows of `memory_conflicts`, scores each side, marks both `contested` when the scores are within one point and otherwise drops the loser's confidence to at most 0.2 with a `_conflict_loser` flag (`src/sleep-cycle.ts:951-1104`). No code in `src/` inserts into `memory_conflicts`; the one insert is the test that exercises the phase (`tests/contested-conflicts.test.ts:94`), so `contested` has no producer and the README's `/conflicts` route is not registered. The disposition is a confidence number no read filters on, which sends the loser to the model for rewriting on the next cycle. **Test the resolver with rows the detector wrote.**

[Squish](../../systems/squish-memory/) fuses detection and resolution into one synchronous step on the write path. Before `squish_remember` returns, `resolveContradictions` compares the new text with up to 100 active rows of the project, selected with no `ORDER BY`, by Jaccard word overlap in seven scenarios, and `applySupersession` retires every match: `superseded`, `is_active = 0`, `valid_to` closed (`core/memory/contradiction-resolver.ts:375-394`, `:442-570`, `:698-760`). An optional model validator can veto; nothing else stands between a word-overlap score and retirement. There is no audit row, no confidence floor, no proposal and no un-supersede, and deleting the replacement leaves the predecessor retired (`core/memory/stale-cleaner.ts:193`, `:1364`). The read side then undoes part of it by accident: association expansion fetches neighbours by id after the supersession filter, so the `supersedes` edge the resolver writes can pull the retired row back.

[xopc](../../systems/xopc/) has the resolver and half the detector. Its write-time reconciler detects an overlapping value in the same slot and resolves it by authority — explicit supersedes, a newer dynamic value supersedes, the rest are stored `conflicted` or `needs_review` (`src/user-model/repository.ts:361-441`). The daily maintenance adds a second detector that moves an active assertion to review when an owner evidence link with relation `contradicts` is newer than it (`src/memory-maintenance/service.ts:194-224`), and every product insert into `user_assertion_evidence` passes `supports`; the only `contradicts` row in the tree is raw SQL in that pass's test. The user documentation describes the pass as checking contradictions.

[Curion](../../systems/curion/) detects on the write path and resolves nothing. When a new summary matches one of its supersession phrases, older active rows that share its words get a `supersededBy` pointer and stay `active` (`src/retrieval/supersession.ts:314-408`, `src/storage/storage.ts:575-648`); recall multiplies a superseded row's score by 0.01 only when its replacement is in the same candidate set, and otherwise the old value ranks as before (`src/retrieval/superseded-demotion.ts:37`, `:68-130`). The common correction phrasings, `X, not Y` and `use Y instead of X`, are refused at the pre-check with a question about replacing older memories, and neither tool takes an answer (`src/controller/remember-controller.ts:274-291`).

[NeuralMemory](../../systems/neural-memory/) has the resolver and drops its output. The encode pipeline's conflict step calls `try_auto_resolve` on each contradiction, whose rules return `keep_new` for a newer memory more than a day later or a longer restatement within the hour, and `keep_existing` for a grounded one (`src/neural_memory/engine/conflict_auto_resolve.py:46-130`). The function reads storage and writes nothing, and the step appends its verdicts to a list and logs a count (`src/neural_memory/engine/pipeline_steps.py:1850-1880`). Only conflicts it cannot settle reach the writer that marks the old memory disputed. The status the recall pipeline filters on is real, and a person's `nmem_conflicts` resolution sets it; the automatic verdict never does, and no test drives a contradiction through the pipeline and then recalls.

[Surreal-Memory](../../systems/surreal-memory/), a fork of NeuralMemory, wires the resolver's output for one writer. Its conflict step appends the old anchor to `pending_supersessions` on a `keep_new` verdict or when an unsettled conflict drops the old memory's activation below 0.2, and `smem_remember` applies the list before its save: `valid_until`, `superseded_by` and a `SUPERSEDES` edge, which the recall handler filters (`src/surreal_memory/engine/pipeline_steps.py:1386-1421`, `src/surreal_memory/mcp/remember_handler.py:517-523`). The Stop, PreCompact and task-context hooks run the same pipeline and never read the list. The resolver is called with a fixed `new_confidence=0.5`, which switches off its stale-memory rule and its both-fresh guard (`src/surreal_memory/engine/conflict_auto_resolve.py:72-98`). **Apply a verdict in the step that computed it, or every caller has to remember to.**

[Provena](../../systems/provena/) detects on write and has a person resolve, and the resolution is an edge. A claim with the same subject and predicate, a different value and an overlapping validity interval opens a `related_to` case; a human key decides it as contradiction, temporal change or dismissed, and a temporal change must name the superseding claim (`src/web/app.py:258-266`, `:429-448`). The decision adds `contradicts` or `supersedes` and writes no status, which the architecture document states, so retrieval, which filters on status, keeps delivering the older claim until the reviewer also sets it superseded.

[HiveDock](../../systems/hivedock/) has a model detect and a person resolve, and the person must write the result. Its refinement pass proposes `conflict` actions over memories that disagree, optionally with a recommended source; the action waits pending and changes nothing. `refinement_apply` refuses a conflict unless the person names one of the originals as the source and supplies the final text, retires every original in the same transaction, and keeps them for undo (`src-tauri/src/telemetry_store/refinement.rs:723-800`). The disposition is a replacement rather than a status, so retrieval needs no filter to stop serving the losing side. Detection runs only when a person starts a refinement run.

[CogniRepo](../../systems/cognirepo/) detects on write and hands the agent a verb that cannot always name what it found. `store_memory` returns each of the top five neighbours with more than 30% word overlap as a conflict, typed `value_contradiction` when only numbers or time units differ, and stores the new text anyway (`interface/tools/store_memory.py:57-82`). The docstring points at `supersede_learning`, which takes the conflict's id; FAISS rows have no id, so on that backend the id is empty and the verb falls through to the learning store. On Chroma it deletes the one row, and the episodic, learning and project-store copies the same write made stay live (`interface/server/mcp_server.py:600-624`).

[Knowledge Compiler](../../systems/knowledge-compiler/) resolves without detecting. Its `vault_correct` takes the new fact and the stale phrase from the caller, refusing to run without the phrase, and sorts every note holding it: historical first, by symlink, `log.md`, a record directory such as `raw/` or `wiki/sources/`, a dated filename or a retired status; then the named authoritative note; then the rest as restatements (`scripts/vault_correct.py:264-316`, `:356-453`, `:1009-1011`). The authoritative note gets the fact, each restatement gets a link to it, and the historical notes stay as written, which is a disposition `keep_both` cannot express: the old claim kept as record and removed from living text. Everything applies under one SHA-256 compare-and-swap after a default dry run (`:1279-1326`). What it does not write is the loser: the `log.md` entry records the fact and the notes touched, not the phrase replaced, and no record stops the next distillation from writing it again (`:1239-1252`).

[cc-memory](../../systems/cc-memory/) resolves at three points and records the loser at none. On write, trigram similarity to the active rows chooses merge at 0.80 or more, supersede from 0.50, else insert, inside one `BEGIN IMMEDIATE`, and both rewriting branches archive the old row and link the new one to it (`cc_memory/core/db.py:1846-2040`). The extractor is shown the stored rows and may return `supersedes` or `archive` for an id it was shown (`cc_memory/llm/parse.py:128-142`, `cc_memory/llm/memory_writer.py:450-512`). Consolidation asks Haiku for stale-and-current pairs and archives only in favour of the higher id (`cc_memory/core/consolidate.py:1007-1083`). Each disposition is a row going inactive; the archive reason goes to the log, and every later duplicate check reads active rows only, so the next extraction can recreate what was decided against. The merge branch's own comment says the similarity cannot tell "120s" from "45s".

[Neural Ram](../../systems/nram/) resolves every detected contradiction by model verdict, and the threshold it checks is one a new memory already passes. The dream cycle's contradiction phase asks an LLM which of a pair wins, haircuts both sides by a factor that diminishes with repeated detection, and supersedes the loser when the winner's confidence before the haircut exceeds 0.85 (`internal/dreaming/phase_contradictions.go:337-418`). User memories are stored at 1.0 by default (`internal/service/settings.go:1467`), so the first verdict between two of them hides the loser from recall at once. A `conflicts_with` lineage row records the pair; the dream log records the factors with a null before state, and the cycle rollback treats the row as informational (`internal/dreaming/rollback.go:151-154`). A second detector in enrichment, `NewConflictDetector`, is constructed only in its tests.

[infernoflow](../../systems/infernoflow/) detects drift against code rather than contradiction between memories, and its disposition misses two reads. A file-specific entry carries the commit it was written at, and every injected read flags it *may be stale* when `git diff --quiet` reports the file changed since (`lib/memoryView.mjs:39-55`). Automatic maintenance never disposes of these; it suggests (`lib/maintenance.mjs:7-8`). The disposition is `infernoflow resolve <id> --note`, which stamps `meta.resolved` with a time and a note and no actor, in every copy (`lib/commands/resolve.mjs:27-32`). The session context and rule files drop the entry. `ask`, behind `amp_search`, and `switch`, behind `amp_handoff`, read without the predicate and return it unmarked (`lib/commands/ask.mjs:156`, `lib/commands/switch.mjs:62-66`). Two entries that disagree are never detected at all. **A disposition belongs in the one read function every surface calls, or each new surface reopens the finding.**

[TRACE](../../systems/pruvcode-trace/) detects and declines to resolve, by design. `decision_conflicts` parses `name = value unit` settings among active decisions in one task, file and symbol and returns the other event ids when the values differ; its docstring says *"Never infer a replacement"* (`memory/relevance.py:29-47`). Recall marks both sides `uncertain` with `conflicts_with`, and the reference tells the agent to supersede the outdated one explicitly. Until someone does, both values reach the prompt.

[kgai](../../systems/kgai/) detects a conflict as a graph shape and resolves it with an ordinary write. Two decisions taking authority over one element with neither superseding the other, which happens when teammates decide in parallel and sync, are two heads, and `kg conflicts` lists them (`src/internal/engine/reads.go:55-84`). Any later decision that takes authority over that element supersedes both, and both stay in history (`src/internal/engine/engine.go:390-405`). Until then `kg context` shows both heads with their rationales. Nothing requires a person: the agent resolves a branch with one more `kg ingest`, and no state records that the resolution was a resolution.

[kgg](../../systems/knowledge-graph-governance/) declines to resolve as a stated position. A deterministic negation and antonym detector records two active claims in one slot as a ledger row, both stay current, and *"It never picks a winner"* is the design; a row resolves only when a later apply no longer finds the pair, and resolution keeps both snapshots (`kgg/contradictions.py:259-291`). The ledger is advisory to readers through `kgg explain` and never reaches the write path. In a scoped schema its rows carry no scope, so an apply in one scope resolves every other scope's open rows (`kgg/engine.py:146-153`).

[amem](../../systems/amemhq-amem/) detects in a nightly batch and, by default, disposes of nothing. The sweep hands each category's notes to the strong model in batches of 25, marks both sides of a pair with `conflict`, `conflicts_with` and the model's reason, and stops there in `review` mode (`packages/amem-core/src/memory.ts:1213-1218`, `:1321-1332`). Search excludes only retired notes, and the result block does not carry the flag, so both values keep reaching the prompt (`packages/amem-core/src/storage.ts:788`). The review file renders each pair as one decision and asks the reader to hand it back to the assistant, which holds no verb to apply it (`packages/amem-core/src/quality.ts:147-148`, `:194-200`). `auto` mode retires the side the model names superseded from the wording, returns null rather than guess, and never retires a note an operator restored (`packages/amem-core/src/memory.ts:1335-1363`). **A flag the read path ignores is a log entry, not a disposition.**

[n2n-memory](../../systems/n2n-memory/) detects a near-duplicate on every write and resolves it by length. `deduplicateObservations` treats two observations as one when the normalised text is equal, one contains the other at word boundaries, or word Jaccard reaches 0.7, and keeps whichever string is longer (`src/utils/similarity.ts:74-113`). No finding is typed and no disposition is recorded. *"The cache is thread-safe"* written after *"The cache is not thread-safe"* scores 0.8 and is discarded, and the tool replies that zero observations were added; the reverse order overwrites. **A similarity threshold cannot tell a restatement from a correction, so a merge that picks a winner silently is a resolution with neither an actor nor a reason.**

[Obsidian CLI Memory Bank](../../systems/obsidian-cli-memory-bank-skill/) detects a possible reversal only at question time and leaves the disposition to the agent reading it. `obmem ask` reads the notes that match a question, then lists the `Decisions.md` entries recorded after each run note it read, the next three runs plus later ones on the same subject within seven days, under *"check none replaces the answer above"* (`scripts/obsidian_memory.py:3761-3819`, `:3893`). Nothing is written back: the earlier decision keeps its place in the register and in the distilled notes' capped lists, and the prompt hook, which does not call `ask`, serves it without the check.

[Cairntir](../../systems/cairntir/) resolves supersession in one read mode and only reports a branch. Task-mode handoff walks each family of drawers linked by `supersedes_id`, marks every ancestor of a live leaf `superseded`, and returns two live successors of one drawer as a conflict with status `unresolved` (`src/cairntir/context.py:214-262`); tests pin both shapes and that a successor in another wing or not yet valid hides nothing (`tests/unit/test_context_acceptance.py:278-316`). Recall, `session_start` and the default handoff carry no such step and serve the corrected drawer beside its correction. **A disposition computed in one read function is a feature of that function, not of the store.**

[SpAIder](../../systems/spaider/) resolves at ingest and asks first whether there is anything to resolve. A model classifies each new sentence as a current state or an event; only a state reaches a judge, which picks the strictly older edges sharing an endpoint that it makes outdated, and those edges and their FACT nodes are marked superseded (`backend/app/services/supersession.py:50-76`, `:150-216`). The judge's verdict is final and unreviewed. The resolution stops at the graph: the episode holding the replaced sentence is never marked, and `spaider.recall` still returns it (`backend/app/services/recall_service.py:31-38`).

[Cortex (MOCA)](../../systems/cortex-app/) resolves a conflict as a signed act and puts the act on the agent's surface. A second live value under a `claim_key` marks the group `contested`, and `resolveScopeConflict` either retracts every side or retracts the losers and approves the winner (`packages/core/src/conflicts-timeline.ts:476-571`). The daemon signs it with the curator keypair and exposes it as `cortex_conflicts` `resolve`, on the same `write` rung as assertion (`packages/cli/src/server.ts:10796`, `packages/cli/src/auth.ts:237`). A committed test resolves over `/mcp` and asserts the winner is `accepted` (`evals/e2e/test/wave32-connectors-governance-e2e.test.ts:2929-2973`). Resolution is accountable, and the agent that contested can also settle it.

[Hicortex](../../systems/hicortex/) resolves a correction by rewriting the old fact and lets a weaker one stand as a ranking penalty. A nightly verdict per candidate pair is `merge`, `corrects`, `supersedes`, `conflicts` or `none`; a `corrects` at confidence 0.80 or above on a knowledge row rewrites the target in place with a *previously believed … until* footer, a `memory_history` row and the trigger absorbed, and rollback undoes the newest row and records itself (`packages/hicortex/src/reconsolidation.ts:2035-2110`, `:2139-2233`). Below the gate, or on a decision or experience, the old row is only marked `retracted` (`:1517-1534`), which multiplies its score by 0.5; the read-time walk follows `superseded_by` and not `corrected_by`, so the retracted row stays in the pushed index beside its correction (`packages/hicortex/src/retrieval.ts:432-452`, `:883`, `:502-582`). `conflicts` writes a link and nothing else. **A disposition that only lowers a score has decided nothing the ranker cannot overrule.**

[TruvaG3](../../systems/truva-g3/) types the finding and disposes of it in the same model call. Each candidate fact is shown its five nearest neighbours for the same user, and one batched call per turn returns `ADD`, `UPDATE`, `DUPLICATE` or `CONTRADICT` with a target id (`orchestration/user_memory_extraction.go:497`, `:2319-2338`). `CONTRADICT` deletes the target with `ForgetFact`, discarding the error, and then writes the replacement, so a failed write loses both values (`:609-634`). The target id is used as returned, and nothing keeps the old value, the verdict or the turn. **A disposition that deletes before it writes, and keeps nothing, can be neither reviewed nor undone.**

[icelake](../../systems/icelake/) treats a missing judgment as a reason to retry, not to add. A candidate whose neighbour scores high enough goes to one batched reconcile call, and decisions naming an id the model was not shown are dropped (`src/icelake/ingest/reconcile.py:247-312`). If any collision then has no decision, the batch raises and stays in dead letters (`src/icelake/ingest/pipeline.py:772-775`). The neighbour set is the same member in the same source channel, and the model sees neighbour text without its speaker (`src/icelake/ingest/reconcile.py:225-232`, `:266-273`). So a contradiction across channels is never detected and both values stay live, and a third party's report can retire a member's own statement. **Scope the collision set as narrowly as disclosure, and contradictions across the boundary go unseen.**

[causal-memory](../../systems/causal-memory/) resolves a contradiction at write time with no model, in one direction. Before inserting an edge, the writer finds valid edges with exactly the same decision text and invalidates any whose outcome reads negative when the new one reads positive (`crates/causal-memory/src/store/write.rs:316-348`). A later failure never retires an earlier success, and no reason is stored. Pairs the rule leaves go to an LLM judge in `sleep` or the agent's `resolve_updates`, whose shipped action retires the loser; the benchmark reporting C7 at 100% runs the annotate action that keeps it retrievable (`crates/causal-memory/src/consolidate/types.rs:87-93`, `:149`; `benches/causal_eval/main.rs:1065-1066`).

[TIMPS](../../systems/timps/) turns detection into refusal, and the refusal lands on the correction. Before a write, `ChronosForge.checkConflict` compares it with the 30 newest valid nodes in domain `general` and reports a conflict at a trigram overlap of 0.45 or a word Jaccard of 0.25 against any node of higher importance, which every stored node has; `ConstitutionalGuard` then refuses the write (`packages/memory-core/src/ChronosForge.ts:745-781`, `packages/memory-core/src/ConstitutionalGuard.ts:72-80`). Supersession runs only after that, at 0.82, so a restated fact never supersedes in that domain, which the project's own test comment says (`packages/memory-core/src/Governed forgetting.test.ts:24-33`). The refusal is logged, the old value keeps serving, and the MCP tool replies `Stored` (`timps-mcp/src/registerTools.ts:105-107`).

[Junto Memory](../../systems/junto-memory/) detects at write time, names the prior, and leaves the disposition to the writer. `memory_record_learning` looks up active learnings at similarity 0.6 before the add and, when a local judge is configured, classifies each as CONTRADICTS, CONSISTENT or UNRELATED (`src/shared_memory/tools/storage.py:546-552`, `:657-683`). The reply tells the author to supersede one with `memory_change_status`; the gate is *"ADVISORY, NEVER BLOCKS"* and both records stay active until an agent acts (`src/shared_memory/claim_gate.py:29`). Nothing records that a CONTRADICTS finding was ignored.

[MIRSAD](../../systems/mersad/) detects by key and author and resolves by a person off the agent's surface. A value for a subject and predicate written by an agent other than the standing value's author is stored pending with a conflict row, and every standing-value read excludes it (`mirsad/core.py:648-667`, `:715-742`). The owner rules at the CLI with `--winner standing` or `challenger`, and the ruling closes every other current row for the pair and returns what it closed (`mirsad/core.py:1036-1165`, `mirsad/cli.py:115-124`). The verb is absent from the MCP surface and CI asserts it. Authorship is the caller's `agent` argument, so the standing author's name skips detection, and the ruling records no resolver (`mirsad/core.py:649`, `:1148-1151`).

[Gemdex](../../systems/gemdex/) detects twice and resolves only by a person's delete. At save time it compares the new memory's centroid with up to eight neighbours and returns at most three at cosine 0.93 or above, telling the agent to consolidate with `update_memory`; both are already stored (`packages/core/src/memory/memory-store.ts:641-695`, `packages/mcp/src/handlers.ts:209-219`). A hygiene run asks a model to label each cluster member `keep`, `duplicate`, `superseded` or `contradicted`, requiring one keeper and quoted evidence (`packages/core/src/hygiene/judge.ts:17-31`). The verdicts filter nothing: members stay recallable until a person selects them in the app, and `apply` then refuses unless a keeper exists and no member's `updatedAt` moved (`packages/core/src/hygiene/hygiene-manager.ts:268-285`).


[Agent Memory (agent-memory-lab)](../../systems/agent-memory-lab/) makes the detected conflict the answer until it is resolved. A typed atom whose value differs from an accepted or contested one over an overlapping interval, and which states no start time of its own, is stored `CONTESTED`, and the read projection returns no value for that slot while the dispute is in force (`src/agent_memory/consolidation/admission_runtime.py:516-532`, `src/agent_memory/retrieval/atom_state.py:123-135`). Resolution is a host call with its own verification event and authority under a version check. Accepting a contested value needs evidence for its exact interval, and peers with the same coverage become `REJECT` or `L0_ONLY` with that evidence attached (`src/agent_memory/consolidation/admission_runtime.py:581-748`). No MCP tool resolves, and the resolver shipped beside the API decides from a verification tool's finding rather than from a person.

[Meelin](../../systems/meelin/#7-write-mechanics) gives resemblance and replacement different consequences. A `newer` link can put both statements into a result requested with `k=1`. A `replaces` link excludes the older statement. Deleting the replacement removes the link by cascade, restoring the old answer. The committed test requires both results in sequence.

[SuperAgent-OpenCode](../../systems/superagent-opencode/#what-verification-verifies) counts successful repairs by scanning `memory_repair` events. The default allowance is 3 per memory id. Pruning old metrics can reopen the allowance even though the versions record every change. When a repair limit matters, test it again after maintenance.

## Tests to require

- Detect a contradiction, resolve it every available way, and assert retrieval
  changes correspondingly for each.
- Resolve, then re-run the pipeline that produced the finding, and assert the
  resolution survives.
- Assert a pending finding is still retrievable and a resolved one is not
  ambiguous.
- Feed the detector known non-conflicts (same fact, different phrasing; two facts
  about different periods) and count false positives.
- Assert every resolution records an actor and a reason.
- Leave a finding unresolved for the retention period and assert something
  sensible happens.
- Measure kept-versus-dismissed over a real queue; that ratio is the detector's
  precision and nothing else reports it.

## Related patterns

- [Rejected-value tombstone](../rejected-value-tombstone/)
- [Trust-state machine](../trust-state-machine/)
- [Governed write gateway](../governed-write-gateway/)
- [Bi-temporal fact validity](../bi-temporal-fact-validity/)

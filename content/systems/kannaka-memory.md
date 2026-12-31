---
title: "kannaka-memory"
eyebrow: "What a retraction changes in local recall and on the swarm"
description: "A Rust memory for agents that keeps a retracted claim beside its correction locally and omits the claim from direct swarm recall."
root: ../..
page_kind: system
source_name: "kannaka-labs/kannaka-memory"
source_url: https://github.com/kannaka-labs/kannaka-memory
archive_name: ""
revision: cd1ebab9e0d27d74fe5a058e3979f6b0992b4266
revision_url: https://github.com/kannaka-labs/kannaka-memory/commit/cd1ebab9e0d27d74fe5a058e3979f6b0992b4266
analyzed_at: 2026-12-31
licence: "Space Child License v1.0, restricted by field of use. The Claude Code and npm manifests declare MIT."
size: "158,147 lines across 201 Rust files, including 153,766 lines under src/"
activity: "2,068 commits by 11 author names from 17 February to 30 December 2026. Cargo.toml version 0.17.26"
tests: "2,017 #[test] attributes, 25 #[ignore] attributes and 97 tests in 14 Rust files under tests/. I ran no upstream tests."
capabilities: "trust_state, bitemporal, audit_log, negative_eval"
capability_evidence:
  trust_state: "HRM evidence ranking | src/medium/hemisphere.rs:1043-1101, src/hrm_store.rs:1866-1878,3910-3937, src/openclaw.rs:2206-2232 | Dream synthesis sets hallucinated. HrmStore::resonate_query_split separates flagged hits by default and recall takes the evidence list. The local attention beam uses a different path. | src/hrm_store.rs:4592-4632"
  bitemporal: "HRM temporal metadata | src/memory.rs:95,181-187, src/bin/kannaka.rs:3275-3285,3364-3391,3696-3697, src/hrm_store.rs:3237-3279, src/openclaw.rs:2171-2181,2244-2251 | set_temporal writes effective_at, observed_at and expires_at alongside created_at. RecallAsOf sets the instant for the inclusive expiry check. | src/openclaw.rs:5383-5411"
  audit_log: "HRM retractions and withdrawals | src/bin/kannaka.rs:3823-3857, src/retraction.rs:68-85,241-262,289-325, src/hrm_store.rs:571-621 | retract appends and syncs a chained record with the memory ID, actor, reason, time and content hash. Withdrawal appends a second event. Replaying the file determines which IDs are muted. Coverage is confined to these decisions. | src/retraction.rs:390-404,456-479, src/openclaw.rs:5247-5291"
  negative_eval: "HRM recall and remote context | src/openclaw.rs:5383-5411, src/hrm_store.rs:4592-4632, src/bus_rows.rs:491-540 | Tests exclude an expired value, a dream from the evidence ranking and a held ID from both remote reads. Controls recover the excluded rows and keep eligible hits. | src/openclaw.rs:5383, src/hrm_store.rs:4592, src/bus_rows.rs:491"
stack_storage: "files"
stack_retrieval: "vector"
stack_source: "reviewed"
matrix:
  memory_unit: "HyperMemory stores text, a hypervector, amplitude, phase, frequency, provenance, validity times and a hallucinated flag."
  storage: "A local .hrm file and sidecars for retractions, held IDs and reactivations."
  retrieval: "Standard recall separates dreams and drops expired hits by default. Local recall marks a retracted hit and can add its correction beyond top_k."
  write: "Remember inserts by default. Optional repeat reinforcement skips dreams. Peer admission sanitises wave fields before checking whether corroboration is enabled."
  update_delete: "Retract mutes an ID. A withdrawal restores it. Forget deletes by ID. The same text can enter under a different ID."
  scoping: "Remote queries filter held IDs and private messages before ranking. These are shared publication rules for outside callers."
  integration: "Rust library, CLI, agent tools, ACP, Claude Code plugin, NATS and Nostr."
  background: "Dream consolidation synthesises cross-cluster rows. The medium excludes muted rows from phase coupling."
  trust: "The receiver owns the dream flag. A local command records retractions and withdrawals in an append-only chain."
  strengths: "Direct swarm recall excludes retracted rows before scoring. A local hit can carry both the original claim and the memory that corrects it, even with one ranked slot."
  risks: "A correction inherits the original score. Retraction follows the ID, so a fresh copy can rank again. The local attention path bypasses the standard dream split."
---

## 1. Executive Summary

kannaka-memory stores agent memories as hypervectors and lets peers query a
local store. Ask for the best match to a retracted claim and local recall can
return 2 rows for 1 slot. The first carries the retraction. The second explains
what replaced it. **The correction inherits the first row’s score**, so a
consumer that sorts the pair by similarity can mistake a link for independent
evidence.

The answer also depends on who will use it. Direct swarm recall removes the
retracted claim before scoring. An agent composing a reply for someone else
can see the marked claim and its correction. A separate hold list keeps a row
out of both remote paths while preserving local access.

**Licence.** Section 2.1 of the Space Child License v1.0 limits its free grant
to a *Peaceful Purpose* as defined in §1.5. Section 5.1 requires a separate paid
agreement for offensive military use. Section 3.2 requires distributed
derivatives to carry equivalent peace terms. Cargo points to `LICENSE` and
`NOTICE` names the same licence. Both `.claude-plugin/plugin.json` and
`packaging/npm/package.json` declare MIT.

## 2. Mental Model

A **dream** is a synthesis the medium generates from other memories. The
`hallucinated` flag identifies it. Standard recall gives dreams a separate
list so that a synthesis need not compete with its sources.

**Expiry** removes a ranked hit at a specified instant. **Retraction** leaves
the original readable locally, records a reason and can name a correcting
memory. **Withdrawal** ends that retraction. **Forget** deletes a memory by ID.
A hold is independent of all four decisions.

```mermaid
%% caption: A local retraction changes which rows can influence the medium and which readers see the original. A withdrawal appends another decision for the same ID.
flowchart TD
    R["Local retract command<br/>ID, reason, optional correction"] --> L[("Append Retract or Withdraw<br/>to the retraction log")]
    L --> A["Replay by memory ID<br/>and refresh the muted set"]
    A --> Q{"Where is a retracted<br/>memory being read?"}
    Q -->|Local recall| M["Mark the original hit"]
    Q -->|Remote ask| P["Exclude private and held rows<br/>and dreams before scoring"]
    P --> M
    M --> C["Attach a linked correction<br/>even outside the ranked slots"]
    C --> O["Local result or visibility check<br/>for a remote prompt"]
    Q -->|Direct swarm recall| E["Exclude the retracted ID<br/>before scoring"]
```

## 3. Architecture

| Layer | What runs |
| --- | --- |
| Encoding | `src/encoder_select.rs:189-212` selects a backend. The default Cargo features include `native-embed`, so a new MiniLM store can embed locally. |
| Storage | `HrmStore` caches memories from wavefront metadata. In a chiral store it maps right-hand IDs to left-hand copies. The store reads retractions and holds from separate files beside the medium. |
| Retrieval | `src/openclaw.rs` assembles results. `src/hrm_store.rs` ranks the full medium or passes selected IDs to `src/medium/core.rs:287-304`. The latter returns an empty result for an empty selection. |
| Agent | `src/agent.rs` registers tools and formats prompt context. The CLI and the local library can use a store without joining a swarm. |
| Swarm | `src/bin/handlers/swarm.rs` handles direct queries, remote asks and peer exemplars. `src/nats.rs` carries memory events when publishing is enabled. |

## 4. Essential Implementation Paths

- **Write.** `remember` parses the temporal arguments, obtains the inserted or
  reinforced ID, applies the supplied bounds to that ID and saves the store
  (`src/bin/kannaka.rs:3275-3285,3363-3392`).
- **Retract.** The CLI resolves the target and optional correction, rejects a
  self-reference or a correction that is missing or retracted, and calls
  `retraction::append` (`src/bin/kannaka.rs:3823-3857`).
- **Read.** `recall_split` refreshes retractions, asks for ranked candidates,
  filters them and calls `mark_retracted` on each list
  (`src/openclaw.rs:2211-2232,2244-2252,2308-2309`).
- **Serve.** Follow `recall_open` for direct queries and
  `ask_remote_with_journal` for generated answers. They choose different
  candidate sets (`src/bin/handlers/swarm.rs:926,963,1030,1381`).
- **Forget.** `forget` calls the engine’s delete by ID. `save` flushes the
  store before it tries to publish pending events
  (`src/openclaw.rs:3573-3605`).

## 5. Memory Data Model

`HyperMemory` separates the time a fact became true (`effective_at`) and
stopped being true (`expires_at`) from the time it was observed (`observed_at`)
and stored (`created_at`). `TemporalSpec::from_memory` substitutes creation time
for a missing observation. It preserves unknown validity bounds
(`src/memory.rs:95,181-187`, `src/temporal.rs:45-53`).

A retraction refers to a UUID. Each line in `<store>.retractions.jsonl` holds
a decision, the target ID, a BLAKE3 hash of its text, an optional
`corrected_by` ID, `by`, `at`, `why` and the preceding line’s hash.
`Mark::of` compares the stored hash with the text at read time and reports
`content_unchanged`. The active set uses the UUID as its key
(`src/retraction.rs:68-85,153-163,241-262,339-347`).

That distinction matters on a repeat. With the default settings the same
sentence can produce 2 IDs. Retracting the first leaves the second eligible.
`reinforcement_is_off_unless_asked_for` checks the distinct IDs and then
enables reinforcement on the same store (`src/openclaw.rs:4407-4445`).

## 6. Retrieval Mechanics

### Which rows get a slot

`HrmStore::resonate_query_split` first scores the requested number of rows.
If a dream occupies a slot, it widens the search to the larger of `3k` and
`k + 10`, partitions the hits by `hallucinated` and truncates each list to
`k`. With no dream among the first hits it returns immediately. The separate
list therefore shows only dreams encountered during ranking
(`src/hrm_store.rs:3908-3938`).

The CLI has 2 switches with different effects. `--show-dreams` prints the
separate list. `--include-dreams` sets `KANNAKA_RECALL_INCLUDE_DREAMS=1`,
putting dreams in the shared ranking and leaving the separate list empty
(`src/bin/kannaka.rs:3646-3654,3696-3721`, `src/hrm_store.rs:1866-1878`).

Standard recall discards `__consolidation` bookkeeping and drops a ranked
memory when `expires_at <= recall_now()`. `recall --at` sets that clock.
`KANNAKA_RECALL_EXPIRED=keep` disables the expiry check. The predicate tests
the end of validity only. Moving the clock does not rewind the retraction log
(`src/openclaw.rs:2171-2181,2211-2248`, `src/medium/hemisphere.rs:144-183`).

### Why 1 hit can produce 2 rows

After ranking, `mark_retracted` sets `retracted` on the original. If the
correcting ID is in the list, that row gains `corrects`. Otherwise the
function looks it up by ID and inserts it immediately after the original,
copying the original’s similarity and strength. This lookup runs outside the
expiry filter and the dream split. The inserted row can carry its own mark,
but the function skips over it instead of following a chain recursively
(`src/openclaw.rs:2515-2555`).

### Which reader gets the text

| Reader | Candidate and result rules |
| --- | --- |
| Local `recall` tool | Takes the evidence list and renders the retraction reason and correction relationship (`src/agent.rs:277-278,439-455`). |
| Direct swarm query | `recall_open` excludes muted, held, private, facet and dream rows before scoring. It checks withholding and holds again and truncates the result (`src/bus_rows.rs:66-111`). |
| Model answering a remote ask | `recall_for_asker` permits marked retractions, excludes facets from its candidates and checks privacy, dream status and holds again after correction insertion (`src/bus_rows.rs:124-153`). |

A private message is recognised by a provenance prefix on the text.
A hold uses a UUID in `<store>.held-back.txt`. An unreadable or malformed
list withholds every row from these remote readers. A missing file does so
only with `KANNAKA_HOLD_LIST_REQUIRED=1` (`src/hold_list.rs:24-77`,
`src/hrm_store.rs:3475-3485`). These rules separate local and remote use.
I found no stored user, tenant or project key matched to the requester on
these reads.

## 7. Write Mechanics

`remember_reporting` inserts by default. With
`KANNAKA_REINFORCE_ON_REPEAT=1`, it looks for an exact match after trimming
whitespace. It skips dream rows, rows with zero amplitude and the fragments
called facets. A muted match can accrue a sighting without gaining amplitude
(`src/openclaw.rs:76-82,1486-1505,1646-1652,1785-1814`). The CLI applies
supplied timestamps to the returned ID, so a reinforced row can acquire an
expiry (`src/hrm_store.rs:3237-3279`).

Peer writes separate a local judgement from the sender’s fields.
`absorb_gate::admit` clamps amplitude and frequency, normalises phase and
sets `hallucinated` to false before consulting the corroboration setting.
The listener applies the clean fields to the incoming memory. With the gate
enabled and live seeds, admission can stage a claim for corroboration.
The exemplar receiver commits a pending promotion after a successful insert
(`src/absorb_gate.rs:143-179,217-250,307-336`,
`src/bin/kannaka.rs:7305-7333`, `src/bin/handlers/swarm.rs:2103-2150`).

The swarm publisher sends exemplar identifiers and statistics. The receiver
also understands older exemplars carrying text and skips those without it
(`src/exemplar_wire.rs:18-46`, `src/bin/handlers/swarm.rs:1670,2050,2577`).

Dream synthesis sets `hallucinated` locally. Retraction has a separate effect
on consolidation. The store extends the muted set to facets and opposite
hemisphere copies. The coupling loop skips muted rows on both sides of each
pair (`src/medium/hemisphere.rs:670-712,793,1101`,
`src/hrm_store.rs:602-622`).

## 8. Agent Integration

The agent’s `remember` tool accepts content, importance and category. Its
`recall` tool calls standard recall and formats the result. A retracted
row carries the time, actor, reason and optional correction reference
(`src/agent.rs:265-301,425-456`).

For a remote ask, `remote_ask_options` sets `for_others`. Both full and
attention modes then call `recall_for_asker`. The agent skips the tool loop
for these asks (`src/agent.rs:1573-1612,1796-1822`).

Local attention takes another route. It selects IDs by word overlap from
`all_memories` and scores that beam directly. The beam path checks expiry and
bookkeeping and marks retractions. It bypasses the dream partition used by
standard recall (`src/agent.rs:1949-1979`, `src/hrm_store.rs:1799-1810`,
`src/openclaw.rs:2458-2509`).

## 9. Reliability, Safety, and Trust

**The log is the retraction state.** Before appending, `retraction::append`
reads the existing chain and checks that the transition is legal. It opens
the file for append, writes one line and calls `sync_all`. Withdrawal adds
another line. Replay removes the ID from the active set. A failed chain check
stops new appends, while the reader warns and applies the records it could
parse (`src/retraction.rs:168-235,241-262,289-325`,
`src/hrm_store.rs:571-598`).

That earns the mutation audit mark for retractions and withdrawals. Ordinary
writes and deletes have a different contract. After a successful flush,
`save` can publish `MemoryRemember` and `MemoryForget`. Disabling swarm
publication leaves the local change intact
(`src/openclaw.rs:1157-1176,1321-1349,3573-3591`,
`src/forget_events.rs:150-160`).

**The identity on the decision is supplied by the caller.** The CLI takes
`--by` and `--why` after the memory has entered the store. Peer quarantine
uses corroboration for promotion. I found no admission queue that requires
an independent human decision on either path.

**A hash can serve several purposes.** The retraction hash detects changed
text. `reputation hard-reject` decodes the hash into `_mem_hash` and calls
`record_poison` on the origin. Neither path checks a new write against a
durable set of rejected values (`src/bin/handlers/reputation.rs:188-235`).

## 10. Tests, Evals, and Benchmarks

I inspected the committed tests and ran none of them.

| Case | What the assertions establish |
| --- | --- |
| `src/openclaw.rs:5247-5291` | A query for 1 result returns the marked hit and its correction. The original amplitude stays fixed. Withdrawal restores a single unmarked hit in the same process. |
| `src/retraction.rs:390-404,456-479` | The second record references the first line’s hash. The file after withdrawal starts with the entire original file and the active set is empty. |
| `src/openclaw.rs:5383-5411` | Both times for a personal best appear with expiry disabled. With it enabled the old time disappears and the new one survives. A query before expiry recovers the old time. |
| `src/hrm_store.rs:4592-4661` | Default ranking excludes the dream and retains the observed memory. The dream appears separately. Opting in restores shared ranking. |
| `src/bus_rows.rs:491-540` | A held ID disappears from 4 combinations of direct recall and remote prompt construction while another ID survives. Local recall keeps the held row. Removing the hold restores remote access. |
| `src/openclaw.rs:7168-7213` | A captured sink receives a forget event after save with publication enabled. Disabling it produces no event. |

The distinction between test and caller matters here. The retraction
serialization test builds rows from local recall and checks a
`content_withheld` marker (`src/bus_rows.rs:314-353`). The direct swarm
query calls `recall_open`, which removes the retracted candidate before
serialization.

## 11. For Your Own Build

### Steal

Test both sides of a visibility rule on the same store. Show that the held
row is reachable locally, its neighbour survives the remote filter and
removing the hold restores the original result.

### Avoid

Giving a linked correction the score of its source. Give consumers a
relationship field and a separate indication of which rows the query scored.
Apply eligibility checks to rows added by following links.

### Fit

This model suits an agent that needs to explain why it changed its mind
while limiting what peers can retrieve. A product that promises to suppress
the same claim after re-import needs a rejection key that survives a new ID.

## 12. Open Questions

Should a linked correction with its own expiry be eligible after that expiry?
Should local attention use the same dream policy as standard recall?

## Appendix: File Index

| Path | What to check |
| --- | --- |
| `src/memory.rs`, `src/temporal.rs` | Validity, observation and recording time |
| `src/bin/kannaka.rs`, `src/retraction.rs` | Command validation, log append, verification and replay |
| `src/hrm_store.rs`, `src/medium/hemisphere.rs` | Muted rows, dream generation and evidence ranking |
| `src/openclaw.rs` | Repeat handling, expiry and correction expansion |
| `src/agent.rs`, `src/bus_rows.rs`, `src/hold_list.rs` | Which rows reach a prompt or a peer |
| `src/absorb_gate.rs`, `src/bin/handlers/swarm.rs` | Peer admission and promotion |
| `src/forget_events.rs`, `src/remember_events.rs` | Event construction and publication settings |

### Recorded searches

At the pinned tree root, these searches locate the decisions behind the marks.

- `git grep -nE 'hallucinated|resonate_query_split|recall_with_beam' -- src` locates the dream writers, standard partition and separate beam route.
- `git grep -nE 'set_temporal\(|expired_as_of|RecallAsOf' -- src` traces timestamp writers and the clock used for expiry.
- `git grep -nE 'retraction_of\(|content_unchanged|retracted_ids\(|LocalAuthority|rt::append'` distinguishes the ID lookup from the content comparison.
- `git grep -niE 'tombstone|blocklist|denylist|rejected_(value|content|hash)|hard-reject'` finds peer presence tombstones and the reputation command. I found no value veto on memory insertion.
- `git grep -niE 'origin_agent ?(==|!=)|namespace|tenant|user_id|project_id|scope_key|scope_id|owner_id'` and `git grep -nE 'recall_open|recall_for_asker|hold_list\(' -- src` separate peer identity from the shared filter on remote reads.
- `git grep -niE 'fn (approve|promote|release)[a-z_]*\(|pending_review|review_queue'` finds staging and retention promotion. The admission decision runs in `admit`.
- `git grep -nE 'MemoryForget \{|publish_pending_forgets|set_swarm_publish' -- src` locates both the producer and its switch.

The atlas points directly to the upstream revision. This repository is excluded
from archiving to avoid redistributing its history.

## History

**2026-12-31** — [`cd1ebab9e0d27d74fe5a058e3979f6b0992b4266`](https://github.com/kannaka-labs/kannaka-memory/commit/cd1ebab9e0d27d74fe5a058e3979f6b0992b4266) — 198 commits on. [Retractions and withdrawals](#9-reliability-safety-and-trust) add `audit_log`. The other 3 marks hold. [Standard recall](#6-retrieval-mechanics) separates dreams by default. The prior account overstated repeat reinforcement, which requires an opt-in. Delete events have a producer, and swarm publication depends on configuration. I screened the current tree before reading it. The screen found 1 plugin manifest, 2 build hooks, 2 dependency files inside the cooldown and 0 unpinned surfaces. I installed and ran nothing from upstream.

**2026-11-03** — `4bd8db6e9880b8707ff950f8efbe4abf239125cf` — recorded searches re-run at the same pin. Two recorded searches use `\b` or `\s` under `git grep -E`, which git built on macOS's regex library cannot match, so the part of each pattern using them matched nothing. They are rewritten with `-w` or POSIX classes and re-run. Two said no match and were wrong: `disputed` has two writers, both reached only from tests, so it has no production writer as stated; and the MCP search finds comments recording the server's removal. No mark moves.

**2026-10-15** — `4bd8db6e9880b8707ff950f8efbe4abf239125cf` — 126 commits on, version 0.16.6 to 0.16.16. `trust_state` holds, re-anchored on remember's duplicate rule and recall ([section 2](#2-mental-model)). `bitemporal` is **gained, earned at the old pin**: the three temporal bounds and their CLI writers predate it ([section 5](#5-memory-data-model)). `negative_eval` is **gained**, from two recall cases added after it ([section 10](#10-tests-evals-and-benchmarks)). Overtaken: recall drops expired rows by default and dream rows on request; every write publishes an event. Wrong at the old pin: the consolidation filters, belief formation, the absence of a validity interval, the merge record, the MCP surface and the version. Screened from a full clone: one Claude Code plugin manifest, a `build.rs`, an npm `postinstall` and two dependency files inside the cooldown. Nothing was installed, built or run.

**2026-09-19** — `2b35b46d05ceb3b84bedce9d7a520618b204effe` — `trust_state` re-tested. The mark holds, the consolidation anchors held exactly (`src/consolidation.rs:1673` and `:1812` for the weaving filters, `:1192-1197` for bridge protection) and the absorb-gate anchors are re-mapped to the code rather than the module doc. The sanitizer returns `hallucinated: false` unconditionally at `src/absorb_gate.rs:167-169` under a `SECURITY (inc-1b)` comment, and the absorb signature takes `_wire_hallucinated` at `:222` with the comment *deliberately ignored — never trust the wire immune flag*. A parameter named for the thing it refuses to read is a good way to keep a later contributor from wiring it up.

One correction to the framing. The record described the flag as an immune marker, which is half of it: consolidation Stage 8 *sets* it on memories it synthesises by combining clusters (`:1651`), and destructive dampening skips flagged memories on purpose because they serve as cross-cluster integration bridges. So the flag marks material the system creates for itself, keeps out of belief, and protects from decay because it raises topology rather than asserting content. That is a more interesting arrangement than a defence flag, and it is what the record now says. Screened again first; nothing was installed and no suite was run.

**2026-09-16** — `2b35b46d05ceb3b84bedce9d7a520618b204effe` — first reading, at a commit dated 15 September 2026. Licensed under the bespoke SPACE CHILD LICENSE v1.0, which carries field-of-use restrictions and is therefore not an open-source licence under the OSI definition. Screened before opening, from a shallow clone: six files scanned, one auto-run surface, two build-time execution points, no unpinned surfaces and three dependency files inside the seven-day cooldown. Nothing was installed, built or run.

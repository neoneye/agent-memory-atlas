---
title: "Ada"
eyebrow: "Recurrent associative memory"
description: "Ada learns from sensor readings and words, then uses the same regional connections to recall an experience and influence its next action."
root: ../..
page_kind: system
source_name: "munch2u-a11y/ADA"
source_url: https://github.com/munch2u-a11y/ADA
archive_name: "munch2u-a11y--ADA"
revision: 3251a0ee06b6423aab84515c7e92dc29dfa3cbf7
revision_url: https://github.com/munch2u-a11y/ADA/commit/3251a0ee06b6423aab84515c7e92dc29dfa3cbf7
analyzed_at: 2026-12-28
licence: "MPL-2.0 in LICENSE and README.md"
size: "8,905 lines across 42 Python files, plus a 6-line shell launcher"
activity: "3 commits on main, all dated 2026-12-28"
tests: "Runtime checks and a parameter inventory. I found no committed behavioral test suite."
capabilities: "audit_log"
capability_evidence:
  audit_log: "word and experience associations | core/live.py:245-258, core/organism.py:62-63, core/gravity.py:362-379, core/senses.py:238-253, core/concepts.py:98-105 | Each run opens a new events.jsonl exclusively. A measured label updates counts and triggers recomputation. gravity_change appends the word, axis and value triples gained or lost. concept_confirmation appends the outcome and new counts. The receipt covers the journal digest. | none"
stack_storage: "files"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A measured channel and value, a word linked to it, a regional activity distribution, an action awaiting an outcome or a notebook question"
  storage: "PyTorch checkpoints compressed with zstd, per-run JSONL journals, JSON receipts and immutable notebook editions"
  retrieval: "Exact word and topic lookup, transition neighbors, centered cosine over regional mixtures, and keyed reads from two recurrent stores"
  write: "Each pulse updates addressed matrix components. Labels accumulate contrast counts. Delayed outcomes train shared connections."
  update_delete: "Recompute label membership from counts. Condition edit corrections on shared features. Old runs retain their own state."
  scoping: "Named learner directories. Speakers share word statistics. Request features select applicable edit corrections."
  integration: "Local Python loop. Memory affects neural activity, available words and motor choices directly."
  background: "Online updates at unroll boundaries. Explicit sleep fork fits selected replies. Startup can grow contrast blocks."
  trust: "Measured values constrain labels. Listener outcomes can boost a link. A mismatch cannot veto it."
  strengths: "Frozen action keys for delayed feedback, explicit records of link changes and a reload check before advancing the head"
  risks: "Averaging merges distinct origins. A single eligible word can conceal weak ranking. Live operation requires specific Linux hardware."
---

## 1. Executive Summary

Ada is a recurrent learner that remembers sensor readings, words and the
consequences of its actions across restarts. It saves the address of an action
so a later reply can be measured at the same place even after the network
learns. Its weakest point is attribution. Different sources can produce
identical feedback, and a correct spoken word can be the only one the rules
allowed.

The most useful distinction for an experimenter is between **what Ada recalled,
what it could say and what it chose to publish**. The journal exposes those
decisions separately. A transcript alone cannot tell them apart.

## 2. Mental Model

A pulse is one observation and action cycle. An experience has an identity
independent of its name. For example, selecting, planning and using the same
positive board ID all reach `board/<id>`. The links retain their different
roles. A matching number on an unrelated channel gets a different address
(`core/concepts.py:7-14`).

A teacher can point to a recent observation and suggest a word. Ada supplies
the measured value. A word becomes eligible by distinguishing that value
from other values on the same channel. More evidence can remove a link
without erasing the observations that produced it
(`core/senses.py:193-211,220-253`, `core/gravity.py:362-379`).

Consider a channel on which every labeled observation has the same value.
Even 100 matching labels give zero excess over the channel's baseline.
With 3 hits in 3 uses of a word and the value present in 3 of 8 observations,
the strength is about 1.92. That clears the default 1.5 threshold. The next
competition decides which word, if any, gets the link
(`core/gravity.py:30-33,56-78`, `core/defaults.json`).

```mermaid
%% caption: A label that wins both competitions can trigger recall even when the motor policy stays silent.
flowchart TD
    A["Teacher names a contact"] --> B["Count word and value"]
    B --> C{"At least 3 hits and strength above 1.5?"}
    C -->|No| D["Keep counts only"]
    C -->|Yes| E["Choose a value per word<br/>then a word per value"]
    E -->|Unique winner| F["Active word link"]
    F -->|Word heard| G["Queue experience"]
    G --> H["Bias both stacks<br/>on the next pulse"]
    F -->|Matching observation| I["Score eligible words"]
    I --> J["Motor decides<br/>whether to compose"]
```

## 3. Architecture

One Python process runs a sensory stack H and a language and action stack C.
The initial 4 and 6 layers in `Pair` become 8 and 12 when `Learner.expand`
calls `deepen`. Each stack owns 8 matrices of 64 × 64 values. Both use a
shared tensor with 32 pairs of vectors per region
(`core/mind.py:177-196,234-250`, `core/learn.py:130-171`).

The launcher changes into `core/`. Each named learner has a head under
`runs/<name>/` pointing to a run directory. The checkpoint contains weights,
optimizer state, recurrent stores, language graph, random generator state
and pending activity. Notebook pages live outside that file
(`core/live.py:17-27,187-217,245-263`, `core/learn.py:190-207`,
`core/organism.py:81-82`).

### Deployment and ergonomics

The CPU creation and verification paths are `./ada --name first --init` and
`./ada --name first --verify`. They use PyTorch, NumPy, `zstd` and temporary
space in `/dev/shm`. The journal and notebook are readable as text. Editing
a referenced page invalidates its digest.

Live operation requires an idle NVIDIA GPU, CUDA, NVML and Linux hardware
monitor readings for both `k10temp/Tctl` and `amdgpu/PPT`. Missing sensors
raise an error. Even the sleep branch constructs the sensors before it
selects traces. A CPU initialization tells an operator little about whether
the machine can resume the learner
(`core/live.py:225-242,273-295`, `operations/hardware.py:13-35`).

## 4. Essential Implementation Paths

| Entry | Where the decision happens |
| --- | --- |
| Observation | `Life.tick` advances the network, samples its route and finishes the contact after the action. `Concepts.experience` updates means and queues the nodes (`core/organism.py:478-504`, `core/senses.py:147-189`, `core/concepts.py:171-195`). |
| Teaching | `:label` reaches `Contacts.teach`. The queued line meets its observation in `Gravity.observe` and `Contacts.contrast`. Trail captions call `telling.learn` (`core/live.py:439`, `core/gravity.py:272-308`, `core/telling.py:10-32`). |
| Recall | `Concepts.language` follows active links. `Learner.advance` drains `take` and sends the mixture and source to `Pair.forward` (`core/concepts.py:158-168,205-221`, `core/learn.py:286-292`). |
| Free speech | `Life.motor` calls `Gravity.steer` before sampling an action. `choose` samples an allowed spelling. A separate gate can discard a finished draft (`core/organism.py:278-308`, `core/gravity.py:507-572`). |
| Delayed credit | `Turns.open` saves the action, `before` locates a return and `link` measures its effect. `Learner.finish` consumes those changes (`core/turns.py:42-51,98-105,121-162`, `core/learn.py:521-533`). |
| Notebook | `NotebookStudio.control` freezes the previous edition. `browse` offers it to `desk.act`. `file_checked` writes a card, any new edition and a receipt (`core/notebook.py:90-101,112-143,146-197,200-214`, `core/desk.py:57-76`). |

## 5. Memory Data Model

The language graph carries separate tables for measured nodes, heard words,
label edges, confirmations and pending activations. A node and a word each
accumulate a running mean of regional routing weights, an observation count
and the last accepted pulse. Reusing the same or an older pulse cannot
increment that row (`core/concepts.py:17-40,135-168`).

Repeated unchanged heat readings contribute once until the value changes.
Discrete events can contribute again at a new pulse. Teaching a label skips
the ordinary heard-word mean for that line, so the teaching example cannot
supply its own independent word sample (`core/concepts.py:158-195`).

The notebook distinguishes what the learner has ever collected from what
it has opened for this request. A question in the archive can count toward
the working card after Ada reads it again. It need not become a duplicate
in the archive. The key folds case and whitespace
(`core/notebook.py:20-31,157-180`).

## 6. Retrieval Mechanics

**The network reads before it writes.** Each stack projects its prior
activity into normalized regional queries. A learned per-region coefficient
blends its own matrix response with the other stack's response. Updating
one key leaves orthogonal keys unchanged, while overlapping keys can
interfere (`core/mind.py:112-137,255-269`).

**The concept path loses source distinctions.** Ada averages the node
mixtures within each queued event, then averages across events. Each
source also contributes one scalar. The event metadata, including a named
speaker where available, goes into the journal. Only the mixture and mean
source reach this neural input (`core/concepts.py:124-132,205-221`,
`core/learn.py:286-292`).

For the same node, an `own` event and an `outside` event together give
`(0 + 1) / 2 = 0.5`, exactly the code for one `file` event. Their mean
mixtures also agree. The two inputs to this projection are identical.
Other inputs to the recurrent network can differ. The collision says
nothing about whether the complete states coincide
(`core/mind.py:277-285,335-346`).

**Speech has a narrower path.** A question uses the last interrogative
clause and a snapshot taken at the beginning of the line. Topic matching
and transition neighbors restrict the search. A measured label must agree
with the attended channel and value. With no candidate, Ada removes
`compose` from the legal actions for a fresh draft
(`core/gravity.py:272-284,309-328,381-419,513-517`).

For the survivors, Ada multiplies excess strength by a centered cosine
factor, topic weight and a boost for affinity and observed confirmation.
The winning focus constrains the continuations. A joined clause can offer
exactly one next word, regardless of the byte predictor's distribution
(`core/gravity.py:420-460,562-572`).

## 7. Write Mechanics

Writes run synchronously. A matrix update becomes visible on the next
pulse. Each region mixes retention, writing and release toward zero.
The eligibility input influences the policy, so setting it to zero alone
cannot guarantee a frozen store (`core/mind.py:99-137,308,349-354`).

The label graph uses a separate rule. `force` subtracts expected hits
from observed hits and divides by `sqrt(n × base × (1 − base) + 0.25)`.
Recomputation scans the accumulated histograms. Binding selects a value
per word and axis, then a word per axis and value. Each contest compares
boosted hits and then strength. An exact tie leaves the slot empty
(`core/gravity.py:30-33,56-78,362-379`).

**The two feedback paths compute keys at different times.**
For a tracked action, Ada freezes a
normalized key when the action occurs. It samples the stores at that key
around the returning observation. For the separate `:reply` exchange saved
for sleep, Ada carries the original anchor and mixture but computes the
key when the first reply byte arrives. The key projection can learn in
between (`core/turns.py:42-51,121-131`, `core/organism.py:136-154,445-455,488-497`,
`core/learn.py:377-388`).

For an action at pulse 100 and a reply starting at pulse 150, the online
trace uses the projection from pulse 100. The saved exchange uses the
projection available just before pulse 150. Sleep consumes that exchange's
stored change directly. The discrepancy can arise before sleep starts.

The default return horizon is 512 pulses. An unaddressed reply with
several matching actions produces `turn_ambiguous`. At an unroll boundary, normally 24 steps,
the learner fits shared edge values to 0.35 times the measured changes.
The update must lower the batch's root mean square residual. This checks
the fit to those traces, leaving performance on later actions unmeasured
(`core/turns.py:32-40,179-206`, `core/learn.py:391-414,482-486,521-525`).

### Operational cost

The loop performs its own updates. A normal save serializes and independently
reloads the entire snapshot. A separate `--sleep` invocation selects completed
reply points from a quiet day and writes a delta against that day. A waking
start can also grow a contrast block from two groups of traces. Both passes
run in the foreground (`core/live.py:82-115,169-185,273-340,460-476`).

## 8. Agent Integration

Ada uses memory directly in its sensory, language and action computations.
The operator can inspect `:concepts`, `:gravity` and `:turns`. The lower-level
`:refer` handler can bind a form to a completed contact, but the live
dispatcher blocks that command before it reaches `RootStudio.control`.
The public teaching paths for measured labels and trail captions remain
available (`core/live.py:434-449`, `core/referents.py:258-268`).

A numbered `:bad` followed by a numbered `:good` can localize an edit
correction. The operations must differ on the same input digest. Shared
request features must have favored the rejected operation and opposed
the accepted one. On another request, Ada subtracts that correction's
contributions unless all its keys occur. The adjusted scores bias the
choice among 4 edits (`core/organism.py:192-199,309-312`,
`core/purpose.py:100-179,357-364,425-464`).

## 9. Reliability, Safety, and Trust

**The mutation journal earns `audit_log`.** Each run opens a fresh
`events.jsonl` for exclusive creation. The label writer increments counts,
then recomputes membership. `gravity_change` records the word, axis and
value triples that enter or leave the candidate set. The subsequent
`direct_links` event records the winners. A change in strength can switch
the winner without changing membership or emitting `gravity_change`.
`concept_confirmation` records the originating event, route, match and
updated totals
(`core/live.py:245-258`, `core/senses.py:238-253`,
`core/gravity.py:56-78,362-379`, `core/concepts.py:98-105`).

**A journal entry can outlive an abandoned run.** A thermal stop closes the
journal and retains the previous head. A successful save checks a fresh
reload, hashes the journal, manifest and state, writes a receipt and replaces
the head atomically. Use that receipt to identify the committed run
(`core/live.py:169-185,455-476`).

**Verification covers less than resume requires.** The CPU verifier checks
the run and snapshot. Resume also checks the source inventory and opens
the notebook pages named in the summary. Removing a prior run that holds
one of those pages can break resume even if the current checkpoint verifies.
A sleep checkpoint also depends on its original day
(`core/live.py:82-103,125-136,192-217,241-242`, `core/desk.py:57-67`).

**Marks withheld.**

- `tombstone` — `localize` pops the pending rejection. The resulting feature weights can change a preference without forbidding the rejected edit.
- `trust_state` — grounding is computed from matching edges. Mismatches can remove the confirmation bonus but cannot push it below zero. The label has no discrete verdict field (`core/concepts.py:56-61,86-96`).
- `bitemporal` — pulse numbers order observations and returns. They do not encode independent validity and recording intervals.
- `scope_enforced` — learner directories separate branches. Correction keys describe request features, and speaker names share the same word table (`core/purpose.py:14-30,100-121`, `core/concepts.py:158-168`).
- `human_review` — the operator supplies labels or grades completed actions. Notebook `review` means the learner reads an old edition.
- `negative_eval` — I found no committed retrieval case that keeps a control result while excluding a specific memory.

## 10. Tests, Evals, and Benchmarks

I summed the module counts in `docs/initial-architecture.json` and obtained
34,027,464 parameters, matching its total. I did not initialize Ada or run
the live loop. The README limits the release check to CPU creation and
verification. I found no linked research paper, behavioral benchmark result
or automated retrieval suite in the pinned tree.

The logged `structure_choice.original` removes the boost from the final
ranking. Binding has already used the boost to select the candidates.
A word eliminated there cannot win the logged comparison
(`core/gravity.py:56-78,429-443`, `docs/grounding.md`).

Three tests would separate the effects.

1. Hold the observation fixed and compare the two source combinations in section 6. Check both the recorded origins and the tensors passed to the projection.
2. Compare candidate membership with both boosts set to zero on a fork. Report empty, single-word and competitive choices separately.
3. Insert an unrelated learning interval between an action and its addressed reply. Compare the two keys in section 7 and report drift alongside the fitted residual.

## 11. For Your Own Build

### Steal

Save the actual lookup key with a pending action. Keep the outcome match,
the grade and the applied update as separate events. This lets a reviewer
distinguish a late reply from evidence that the action worked.

### Avoid

Averaging categorical source IDs destroys distinctions that are cheap to
retain. Use separate source counts or per-source mixtures when the distinction
between testimony and observation affects a decision.

### Fit

This design suits a lab studying online learning on a fixed instrumented
machine. The operator must preserve the code, device assumptions and
referenced files with each learner. A service that needs individual fact
removal or isolated users would need a separate record store and a way to
remove the influence of prior learning.

## 12. Open Questions

- How often do the saved action key and the reply-time key differ enough to change which regional update is accepted?
- How often does a fresh learner have competing eligible words after the supplied lessons?
- How much of the speaker distinction survives through other recurrent inputs when the concept projection merges origins?

## Appendix: File Index

| Concern | Files |
| --- | --- |
| Launch, save and recovery | `ada`, `core/live.py`, `operations/hardware.py` |
| Recurrent reads, writes and fitting | `core/mind.py`, `core/learn.py`, `core/defaults.json` |
| Label production and recall | `core/senses.py`, `core/telling.py`, `core/concepts.py`, `core/gravity.py` |
| Action outcomes and corrections | `core/organism.py`, `core/turns.py`, `core/purpose.py` |
| External pages | `core/notebook.py`, `core/desk.py` |
| Release evidence | `README.md`, `docs/grounding.md`, `docs/learning.md`, `docs/initial-architecture.json` |

### Recorded searches

```sh
git ls-files | grep -iE 'test|spec|bench|eval|citation|license|notice|contributing'
git grep -n -i -E 'pytest|unittest|def test_|assert |arxiv|bibtex|@article|@misc|citation|doi[.:]|benchmark|leaderboard|ablation'
git grep -n -i -E 'tombstone|rejected_edit|supersed|retract|forget|unlink|valid_from|valid_to|recorded_at|tenant|user_id|agent_id|project_id|approve|quarantine|trust_state|events.jsonl|gravity_change'
git grep -n -E 'concepts\.confirm|\.recompute\(|\.bind\(\)|structure_choice|\.localize\(|\.associations\('
rg -n 'sample_association|consolidate\(|returns|associations|\.bind\(|\.recompute\(|\.steer\(|\.choose\(|\.activate\(|\.turns\.|gravity\.observe|contacts\.finish|\.advance\('
rg -n '(:refer|bind_names|\.graph\.bind\(|\.refer\(|\.bind\(e,role|\.bind\(.*label|\.feedback\()'
```

## History

**2026-12-28** — [`3251a0ee06b6423aab84515c7e92dc29dfa3cbf7`](https://github.com/munch2u-a11y/ADA/commit/3251a0ee06b6423aab84515c7e92dc29dfa3cbf7) — First reading by Codex. I verified the GitHub blobs and reconstructed the 3 commits locally. I screened the snapshot before reading and repeated the screen with Git history. It found 0 auto-run surfaces, 0 build-time execution paths, 0 unpinned surfaces and 1 manifest inside the cooldown. I installed and ran nothing from Ada. The label mutation journal earns `audit_log` ([section 9](#9-reliability-safety-and-trust)).

---
title: Gate the Expensive Path
eyebrow: Pattern · Cost
description: Decide whether the expensive memory operation is worth doing before doing it, and fail open so a broken gate degrades to the old behaviour rather than to silence.
root: ../..
page_kind: pattern
stance: reporting
---

## Intent

Put a cheap decision in front of an expensive one. Before searching the store,
running a summarizer, or loading a body of text into the prompt, spend a little
to decide whether the expensive step is worth taking at all.

## The problem

Memory operations are usually written as unconditional. Every turn searches.
Every message triggers consolidation. Every skill is in the prompt because it
might be needed. Each of these is defensible alone and expensive in aggregate.

Cost is the obvious objection and the weaker one. The stronger objection is
**quality**:

- Retrieval that runs every turn returns something every turn, and irrelevant
  memory in the prompt does not sit inertly — it bends the answer.
- A summarizer invoked after a single exchange has nothing to summarize and
  emits noise that then becomes durable.
- Context spent on skills or facts that this turn will not use is context the
  turn needed for something else.

An unconditional pipeline has no way to express "nothing here is worth doing."

## The pattern

Insert a decision cheap enough that running it always is affordable, and let it
skip the step that is not:

```text
turn/message
   → cheap decision: is the expensive step warranted?
        no  → skip it entirely
        yes → run it, ideally using parameters the decision already produced
```

Three invariants:

1. **The gate must be much cheaper than what it guards.** A small model, a
   regex, a token count, a modification timestamp — if the gate costs what the
   operation costs, it is just the operation with extra steps.
2. **The gate must fail open.** A gate exists to skip work; a broken gate must
   degrade to doing the work, not to silently skipping it. Failing closed turns
   an outage into invisible memory loss.
3. **The gate should record its reason.** A skipped operation with no trace is
   indistinguishable from a bug.

Where possible, have the gate produce the parameters the guarded step needs, so
one call does two jobs.

```mermaid
%% caption: a cheap gate decides whether the expensive operation runs, logs its reason when it skips, and fails open to running the work when the gate itself errors
flowchart TD
    T["Turn"] --> G{"cheap gate"}
    G -- "no · reason logged" --> Skip["skip: answer without it"]
    G -- "yes + parameters" --> Work["expensive operation"]
    G -- "error" --> Work
    Work --> Out["answer"]
    Skip --> Out
```

## Why it works

It converts a fixed cost into a conditional one, and — more importantly — it
gives the system a way to say *nothing*. A retrieval layer that must always
return its top-k will return five weak matches for "what is 2+2". Abstention is
a capability, and an unconditional pipeline does not have it.

It also concentrates a judgement that was previously implicit. "Is this turn
about the user's history?" was always being answered — by the ranker, badly,
after the search. A gate answers it once, explicitly, before spending anything.

## Tradeoffs

- **A false negative is invisible.** A wrongly skipped retrieval produces a
  confident answer missing context nobody knows was missing. False positives
  merely cost a search. The asymmetry means gates need measuring, and almost
  nobody measures them.
- **The gate is a new dependency on the critical path.** A model-based gate adds
  latency and a failure mode to every turn in order to remove work from some.
  Whether that trades well depends on the ratio of turns that need the operation.
- **Gates drift.** A heuristic tuned when the corpus was small, or a prompt
  tuned against one model, silently mis-fires later.
- **Layered gates compound.** Three independent gates in series, each right 95%
  of the time, pass only about 86% of what they should (0.95³ ≈ 0.857), so
  about one warranted operation in seven is skipped.
- **A gate is a policy in disguise.** "Does this need memory?" encodes a view of
  what memory is for, in a prompt or a regex nobody reviews as policy.

Do not gate an operation you have not measured. If you cannot say what the
expensive step costs and how often it helps, a gate is a guess with a latency
penalty.

## Cost to adopt

**Build:** a decision cheap enough to run always, a fail-open error path, and a
recorded reason for every skip.

**Forces elsewhere:** a model-based gate adds latency and a failure mode to
every turn in order to remove work from some, so the trade depends on the
fraction of turns that need the operation. Gates also encode policy — "does this
need memory?" is a view about what memory is for, living in a prompt nobody
reviews as policy.

**Ongoing:** the false-negative rate is invisible by construction and needs
deliberate measurement. Waku's labelled accuracy test has no committed run, so
even that gate's rate is unknown.

**Skip it if** you have not measured what the expensive step costs and how often
it helps. A gate without that is a guess with a latency penalty.

## Seen in the atlas

[Waku Agent](../../systems/waku-agent/) is the clearest case, and it gates at
three levels. `retrieval_gate.py` asks a small model, per turn, whether memory
is needed at all — returning `{"retrieve", "query", "reason"}`, so the same call
that decides also supplies the search query. Consolidation batches rather than
running per message, justified on quality as well as cost: batching "gives the
summarizer enough context to extract facts worth keeping." Skills load by
progressive disclosure — frontmatter always, body on match, referenced files on
demand.

Waku also demonstrates the fail-open invariant and states it in the code: "Fails
open: if the gate itself errors, we retrieve — a stale memory beats a lost one."
Its exception path returns `(True, message, "gate failed open (...)")`, and a
separate branch treats a reply containing no JSON the same way — a defence added
after reasoning models began emitting a thinking block before their answer.

[Atomic Agent](../../systems/atomic-agent/) gates the same class of work one step
later: its v2.5 query rewriter is heuristic-gated, so the rewrite runs only when
a heuristic says it is worth the call. Its consolidator is bounded by a stated
invariant — at most one LLM call per cluster, even when that call must produce
both a lesson and a procedure.

The cheapest gate is a parser, not a model: [Gini](../../systems/gini-agent/)'s
temporal recall channel, described under
[hybrid retrieval fusion](../hybrid-retrieval-fusion/#seen-in-the-atlas).

[Daimon](../../systems/daimon/) runs the same idea with no model in either gate,
and with the fail direction reversed. Its proactive-recall gate is three lexical
tests, each defaulting to silence: an unknown project, a prompt with fewer than
two salient terms, or a candidate session sharing fewer than two *distinct*
terms all return nothing. Its world-check pass runs under one aggregate
`BUDGET_SECONDS = 0.8` and one `MAX_PROBES = 5`, the cap allocated in checkpoint
order so a burst of `gh` claims cannot starve the local probes, and an exhausted
budget skips the remaining probes.

Both skip rather than run, and the reason is that they guard different things
than Waku's gate does. A missing *suggestion* costs a reminder; a missing
*memory* costs the answer. Which way a gate should fail is a property of what
sits behind it, not a house style.

[Redis Agent Memory Server](../../systems/redis-agent-memory-server/) gates
extraction with a trailing-edge debounce, so a burst of messages produces one
extraction rather than many. [MetaClaw](../../systems/metaclaw/) gates in the
other direction — its policy optimizer short-circuits when volume is low,
declining to tune weights before there is enough data to tune on.

Two neighbours share the cost argument without a runtime gate in front of an
expensive step. [GenericAgent](../../systems/genericagent/) applies an explicit
cost model — `ROI = (error probability × cost) / per-turn word cost` — as a
written rule for what may occupy permanent context, and
[Hermes Agent](../../systems/hermes-agent/) refuses a write that would exceed its
character cap, which is a capacity limit rather than a decision to skip work.

Waku's gate has a measurement harness:
`evals/judge/test_retrieval_gate_accuracy.py` scores its decisions against twelve
labelled cases and reports both error directions separately; its own docstring
says it measures and does not gate, it skips without a provider key, and no run
is committed. For Atomic Agent's rewriter heuristic and Gini's temporal parser,
their reports record no accuracy measurement at all. The false-negative rate —
the one that matters — is unknown in every case.

[OpenCode Session Recall](../../systems/opencode-session-recall/) gates a read path rather than a write path, at three levels. A query ranks in-memory session cards and checks a slim FTS5 index before fetching anything, then drills only the top twelve sessions under per-session and per-query character budgets and reports in `coverage` what it skipped. The one path that sweeps tool outputs across sessions is refused in code unless the caller supplies a session list, a single target, a cursor, or a lower time bound with a project or directory constraint, and its opt-in auto-recall fires only on a narrow set of history cues and stays silent when no card scores.

[OpenAI Codex](../../systems/openai-codex/) gates its most expensive memory step, a full consolidation agent run, with a git diff. Phase 2 syncs the selected inputs into the memory folder and asks whether the workspace changed against the last successful baseline; when nothing changed and the required files validate, the job succeeds without spawning the agent. Two cheaper gates sit in front of that. Extraction waits for a session to be idle six hours and takes two sessions per start by default, and both phases skip when less than 25% of a Codex usage window remains. The retention prune runs before the quota check because it spends no tokens.

[Hermes Memory Installer](../../systems/hermes-memory-installer/) gates a remote recall three ways and lets it fail closed, for a reason its own operations log records. Live Hindsight recall runs only when `should_use_live_hindsight` finds too few direct hits among five local layers, the operator has set `MEMORY_LIVE_HINDSIGHT_ENABLED`, and a circuit file is not open (`scripts/tiered_context_injector.py:425-443`, `:1536`). A timeout opens the circuit for 600 seconds and queues the query for a background worker that drains oldest-first. The project's optimization report gives the direction: client timeouts did not cancel the server's work, and 19 abandoned recall requests had piled up (`docs/memory-quality-optimization-report.md:399-422`). A second gate, `should_use_expensive_fallbacks`, keeps the embedding and archive scans behind the same hit count.

[MemoHood](../../systems/memohood/) gates capture in two bands and fails each direction on purpose. `compute_signals` scores a turn on weighted keyword patterns; a score of zero drops it, four or more keeps it with no model call, and only the band between reaches one Gemini classification (`capture.py:577-598`). The supersede judge is gated the same way, by a cosine band, by the capture's kind and by whether a Gemini key is set (`capture.py:271-274`). Past the monthly spend ceiling the borderline band fails closed and the turn is not stored, while the recall gate, a pass-through by default, returns recall on every error (`gate.py:403-443`). The keyword list is where a memorable turn is lost without a call, and no test measures how often.

[Squish](../../systems/squish-memory/) builds the abstention and loses the gate. Its MCP recall contract drops every result whose rule-based confidence is under 0.60 and answers `NO CONFIDENT MATCH` when nothing is left (`core/retrieval/recall-response.ts:28-61`). The confidence itself does not discriminate on the project's committed fixture: the six misses among 46 golden queries score 0.80 to 0.96, the AUROC against the 40 hits is 0.50, and a constant would calibrate perfectly. The Codex plugin's prompt gate decides whether to search and then spawns `squish context` detached with `stdio: 'ignore'`, so the search it pays for reaches no prompt (`cli/commands/gate.ts:84-93`, `plugins/codex/scripts/new-hook.js:49-59`). **Measure the gate's discrimination, not only its calibration, and check that its output arrives.**

[Inhabyt](../../systems/inhabyt/) gates its deep recall on a 600M classifier rather than on the main model. Each turn's cheap routes — recent pairs, one session pair, embedding and BM25 excerpts — are handed with the request to LiquidAI D1 Omni 600M, and only a probability over 0.5 that evidence is missing dispatches the recall worker, a full nested model loop over both speakers in every session (`memory.py:67-80`, `:88-118`, `agent.py:588-596`). The check fails open: an exception is logged as `evidence_error` and the turn proceeds without the worker. Every verdict is journalled with its probabilities and timing, and the repository commits no measurement of how often the gate misses.

A keyword gate needs a test where the keyword matches and the gate must stay shut. In [Ember Bots](../../systems/ember-bots/#10-tests-evals-and-benchmarks), the disabled rule has a different keyword from the enabled one. The test passes even if the matcher ignores `enabled`. Give both rules the same keyword and different bodies, then require exactly the enabled body in the model context.

## Tests to require

- Feed the gate turns that plainly need memory and turns that plainly do not,
  and measure both error rates separately. The false-negative rate is the one
  that matters.
- Break the gate — make it throw, time out, and return malformed output — and
  assert the system does the expensive work anyway in every case.
- Assert every skip is logged with a reason a human can read.
- Run a turn that needs memory with the gate forced closed, and confirm the
  resulting answer is detectably worse; if it is not, the guarded operation may
  not be earning its place either.
- Measure the gate's own cost against the work it avoids, in latency and tokens,
  on realistic traffic rather than on a benchmark of memory-heavy questions.
- Where several gates compose, test them together — the compound skip rate is
  not the product of the individual ones.

## Related patterns

- [Zero-LLM capture](../zero-llm-capture/)
- [Source-diverse context](../source-diverse-context/)
- [Decay and reinforcement](../decay-and-reinforcement/)
- [Skills as procedural memory](../skills-as-procedural-memory/)

---
title: Cache-Preserving Injection
eyebrow: Pattern · Cost
description: Split injected memory by how often it changes, so a per-turn recall block cannot invalidate the provider's prompt-prefix cache on every request.
root: ../..
page_kind: pattern
stance: reporting
---

> **This is a cost pattern, and it is here on a narrow argument.** The
> [patterns index](./) declines context-window pruning as a prompt-assembly
> concern rather than a memory one, and that decision stands. This page is the
> part of that territory which is not about token budgets: **where you inject
> memory constrains what your memory system is allowed to be**, and systems in
> the atlas have shaped their write paths around that constraint rather than
> around anything about recall.

## Intent

Place injected memory according to how often it changes, so that the stable part
of the prompt stays byte-identical between turns and the provider's prefix cache
survives the session.

## The problem

The obvious place to put memory is the system prompt, near the top, where the
model is most likely to attend to it. Every provider that offers prompt caching
keys that cache on an **exact prefix match**. The two facts collide.

A retrieval block is a function of the current message. Put it in the system
prompt and the system prompt differs every turn, so the cached prefix misses on
every request — and the miss is not partial. Everything from the first differing
byte onward is re-processed, which for a memory-augmented agent is usually the
whole prompt.

This is invisible in exactly the way that matters. Retrieval quality is
unaffected, tests pass, and the only signal is the bill. These reports record a
system in this state, and none of the projects appears to have noticed:

- [Helm](../../systems/helm/) — *"Prompt-prefix caching is invalidated on every
  turn, by construction."* `INDEX.md` is stable and arrives through an import,
  but `--append-system-prompt` carries `buildPersona(mode) +
  recallMemories(prompt)`, and the recall block is a function of the current
  message.
- [CSM](../../systems/csm/) — the per-turn injection invalidates the prefix cache
  every turn, and the report notes that nothing measures the cost.
- [RisuAI](../../systems/risuai/) — the injected block varies per turn,
  *including randomly*, which defeats caching by construction.
- [SillyTavern](../../systems/sillytavern/) — memory is injected at an unstable
  position rather than in a stable prefix.
- [OpenCode](../../systems/opencode/) — no memory of its own, but everything a
  plugin injects goes through `experimental.chat.system.transform` into the
  system prompt, so the *contract* hands every plugin author this failure.
- [MemoraX Code](../../systems/memorax-code/),
  [OpenMasq](../../systems/openmasq/), [PLUR1BUS](../../systems/plur1bus/) and
  [Mnemosyne](../../systems/mnemosyne/) — per-turn recall injected into the
  prompt, each recorded in its report as invalidating the prefix cache on every
  turn whose recalled set changes.

The cost is not a rounding error, and it compounds with the thing memory systems
are for. The more memory you inject, the larger the prefix you are invalidating.

## The pattern

Sort injected material by volatility and give each class a position that matches:

```text
system prompt (cached prefix)
  ├─ persona, policy, instructions        — changes ~never
  └─ memory INDEX / stable working set    — changes between sessions
─────────────────────────────────── cache boundary
user turn (never cached)
  └─ query-specific recall results        — changes every turn
```

Three shapes implement this, and they differ in what they give up:

**Split by position.** Stable memory stays in the prefix; query-specific recall
moves into the user turn. Nothing is lost — the model sees the same tokens, in a
different envelope. Helm's report notes this arrangement is "one line away" and
that the system's own static channel already demonstrates it.

**Freeze the snapshot.** Render memory into the system prompt once, at session
start, and refuse to update it mid-session. Writes still land on disk
immediately and durably; they simply do not reach the model until the next
session begins.

**Split the memory, not the position.** Put a one-line index of the store in the
prefix and load an item's body on demand. This is the cheapest of the three where
the unit is large and individually addressable, and it is described under
*Why it works* below because its cost curve differs from the other two.

```mermaid
%% caption: stable memory is rendered once into the system prompt and turn-varying material is appended to the user turn, so a mid-session write persists to disk without invalidating the prefix cache
flowchart TD
    A["session start"] --> B["render stable memory<br/>into system prompt"]
    B --> C["prefix cached"]
    D["turn N"] --> E{"material varies<br/>with this turn?"}
    E -- "no" --> C
    E -- "yes" --> F["append to the user turn"]
    F --> G["prefix cache still hits"]
    H["mid-session write"] --> I["persist to disk"]
    I -.->|"deliberately not re-rendered"| C
```

## Why it works

Caching is a prefix property, so the only thing that matters is *where the first
difference falls*. Moving the volatile block after every stable byte converts a
guaranteed miss into a guaranteed hit without changing what the model reads.

The second-order effect is the interesting one. Once prompt cost is a static,
known quantity, a memory budget becomes enforceable — which is what lets
[Hermes Agent](../../systems/hermes-agent/) take the position that memory is
**hard-bounded and frozen, because the prompt cache matters more than
completeness.** `MEMORY.md` is capped at 2,200
characters and `USER.md` at 1,375. When an `add` would exceed the cap the write
is *refused*, and the tool returns the current entries with an instruction to
consolidate and retry within the same turn. Compaction is not a background
worker; it is a synchronous obligation handed to the model at the moment of
overflow.

That is a write path, a correction path and a capacity policy all derived from a
caching constraint. It is why this belongs in a memory pattern library rather
than in a prompt-engineering note.

**[Ollama](../../systems/ollama/)'s built-in agent was the third shape, and the cheapest of
the three, until Ollama removed the agent in September 2026.** Rather than choosing where to put the memory, it split the memory
itself: `SkillCatalog.SystemContext()` renders one `- name: description` line per
skill into the system prompt, and the body of a skill loads only when something
calls the `skill` tool, arriving as a tool result in the message history. The
comment gives the reasoning as a token argument rather than a caching one —
*"advertises the catalog without expanding full instructions in every request.
The skill call is the explicit loading boundary"* — and the caching property
falls out for free, because the index is computed once at start from a
name-sorted list and is therefore byte-identical for the session.

Call it **index in the prefix, body after it**. It costs one line per item
always and the full item only when used, which inverts the usual scaling: a
store that grows in *item size* costs nothing extra, and only a store that grows
in *item count* pushes on the prefix. It applies wherever memories are large,
individually addressable and rarely all needed at once — documents, playbooks,
runbooks — and not at all where the unit is a one-line fact, since there the
index and the body are the same size.

The catch is that it moves retrieval into the model. Nothing here scores a match;
the model reads forty descriptions and picks. That is fine for forty and not for
four thousand, and it makes the quality of the *description* the whole retrieval
system — which is why Ollama's bundled `skill-creator` spends most of its length
on how to write one.

## Tradeoffs

- **Freshness is the price of freezing.** Under the frozen-snapshot shape, a
  memory written at turn 3 is invisible to the model until the next session.
  Hermes accepts this explicitly. If your agent must act on what it just learned,
  take the split-by-position shape instead, which costs nothing in freshness.
- **The bounded variant hands editorial control to the model.** Hermes's refusal
  loop makes the model choose what to discard under time pressure, with no review
  and no record of what was dropped — which is the failure
  [append-only memory audit](../append-only-memory-audit/) exists to prevent.
- **Attention position is not free.** Material moved out of the system prompt and
  into the user turn is in a different position, and whether that changes how the
  model weighs it is not something this atlas has measured.
- **It only pays where caching does.** A local model, a provider without prefix
  caching, or sessions of one or two turns will not repay the restructuring.
- **Splitting has a floor.** If the "stable" block is itself regenerated by a
  nightly consolidation pass, the cache dies once a day rather than once a turn —
  better, but the boundary should be drawn where the regeneration happens, not
  where the taxonomy suggests.

## Seen in the atlas

- **[SuperAgent-OpenCode](../../systems/superagent-opencode/#8-agent-integration)** puts the live task notes at the end of the request and remembers which old tool results it shortened. When the next request fits again, restoring those results would change the prefix a second time. `stickyCompressedIds` keeps the shorter versions in place. The regression test raises the budget from 700 to 100,000 tokens and checks that the first result stays compressed (`tests/context.test.ts:626-660`).
- **[Hermes Agent](../../systems/hermes-agent/)** — the frozen snapshot, with a
  capacity policy and a write-refusal path that follow from the cache
  constraint.
- **[Nuum](../../systems/nuum/)** — the memory section frozen per epoch in
  `prompt-cache.json` so the system-prompt prefix stays byte-identical between
  turns. An explicit `update_state` write bumps the epoch; the extractor that
  runs after every turn does not, and `run.test.ts` pins both halves. The cost
  is the same boundary seen from the store: what the extractor writes or
  removes changes the files at once and the frozen prompt only at compaction or
  the next explicit write.
- **[Reasonix](../../systems/reasonix/)** — split by position, with the cache as
  the stated design constraint. The cached system prompt carries a memory
  protocol that is byte-identical across projects plus the pinned fact bodies,
  and a test fails if the saved-fact index reaches it; relevant facts arrive in a
  recall block after the user's text, and standing instructions ride the turn.
  The cost is on correction: a pinned fact forgotten mid-session stays in the
  prompt until the next session.
- **[Hipocampus](../../systems/hipocampus/)** — size caps on the always-loaded
  files justified in the spec as a caching decision: *"stable content maximizes
  prompt cache hit rate"*, with about 3K tokens of `ROOT.md` per session chosen
  to sit inside the prompt cache.
- **[Memobase](../../systems/memobase/)** — the profile is injected at the front,
  which the report notes is friendlier to prefix caching than the alternative.
- **[Graphify](../../systems/graphify/)** — assembles context in a way the report
  contrasts explicitly with "invalidating a prefix cache on every request".
- **[Ollama](../../systems/ollama/)** — the index/body split, with a sorted
  catalog line in the prefix and the instruction body arriving as a tool result;
  removed with the built-in agent in September 2026.
- **[Context Mode](../../systems/context-mode/)** — the boundary shape by
  accident of lifecycle: its `<session_knowledge>` block is emitted once at
  `SessionStart` and once at `PreCompact` and never re-rendered mid-session, so
  it lands in the cached prefix. Nothing in that tree says this was reasoned
  about, so it is an arrangement that could silently stop being true
  if a maintainer added a per-turn refresh.
- **[Khabeer](../../systems/khabeer/)** — that failure, with the intent written
  down. A port of Hermes whose specification states the frozen-snapshot rule in
  so many words, and whose runtime rebuilds the system prompt from the memory
  files inside every provider request builder — once per tool step on the
  Anthropic path. Most of the Hermes store came across; the one
  property this pattern names did not, because the function that renders the
  block is called `systemPromptSnapshot` and holds no state.
- **[loom (Aaen Studios)](../../systems/aaen-loom/)** — the cache window used to schedule the write side. A chat counts as paused four minutes after its last reply, a minute inside the five-minute cache, so the quiet turn that looks back for notes reads the chat from the cache, and a session of 100,000 tokens moves to a fresh one only once the cache is cold (`server/instance.calx:2205-2222`). On the read side the profile goes in as one text block when a session has not had its revision, and notes arrive only as tool results. The cost: a profile rewrite reaches an open session as an added block on its next turn.
- **[Cairn (jimovonz)](../../systems/jimovonz-cairn/)** — the split done by a local proxy on the wire rather than by the host. The session's bootstrap is added as a system block and the request's last `cache_control` breakpoint is moved onto it; the per-prompt recall block is appended to the last user message, after every breakpoint (`cairn/proxy/request_inject.py:157-224`). The proxy hashes the bootstrap each turn, and once it changes mid-session it stops moving the breakpoint, so a volatile bootstrap is re-billed instead of invalidating the prefix (`cairn/proxy/server.py:221-258`); `tests/test_proxy_request_inject.py:46-115` pins both placements. The cost: without the proxy, the same context enters the transcript through hook output.
- **[Helm](../../systems/helm/)**, **[CSM](../../systems/csm/)**,
  **[RisuAI](../../systems/risuai/)**, **[SillyTavern](../../systems/sillytavern/)**
  — the counter-examples, each invalidating on every turn.
- **[OpenCode](../../systems/opencode/)** — the contract-level version: a host
  whose only injection seam is the cache-sensitive one.
- **[Lobu](../../systems/lobu/)** — the deliberate case and its own
  counterexample, in one product. Org guidance is injected into every managed
  agent's system prompt under a hard 3,000-character cap, ordered by event id
  with no timestamps or counts and a deterministic truncation marker,
  explicitly so that it *"counts as stable data"* inside the cached prefix.
  The per-turn memory plugin does the opposite, prepending a freshly recalled
  memory block ahead of the user message on every turn; the turn machinery
  keys transient context per message rather than per turn for exactly this
  reason, naming *"a prompt-cache prefix that changes on each call"* as the
  failure.
- **[dsh-continual-harness](../../systems/dsh-continual-harness/)** — the session-stable anchor as the default, with a measured reason and a visible price. The block is ranked against the session's opening request and cwd, republished only on a first injection, a new refinement, an emptied store or a new matched key, and replaced in place; the config comment reports a 95.4% against 81.2% cache-read hit rate over one six-message session. To stay byte-stable the default block drops entry content and lists 15 ids, under a header telling the model to read entries on demand, which no plugin tool can do.
- **[Orgtree](../../systems/orgtree/)** — two cache decisions about one memory.
  The breadcrumb tail is spliced into a cheap-compacted successor's system
  prompt for its first turn only, and `_retire_breadcrumb_splice` clears the
  marker at the first successful result, because re-splicing a file the agent
  appends to every turn would rewrite the prefix each turn; the docstring puts
  the stake at roughly 24% against 61% of cold starts prevented. The standing
  notes go the other way: they sit in the hashed identity, so an edit
  deliberately forces a cold respawn rather than letting a warm process serve
  the old notes. The cost is that turn two onward sees the breadcrumbs only
  through conversation history.
- **[dsh-auto-memory](../../systems/dsh-auto-memory/)** — stability bought by rounding rather than by anchoring. The injected index is ordered by importance times a recency decay counted in whole days, so a ranking that moves with use changes the text at most once a day. A read bumps its counter on disk and rebuilds the index only when it revives a hidden memory, leaving the new order for the next write (`src/store.ts:298-308`, `:432-448`). An empty store injects nothing at all.
- **[OpenMem](../../systems/openmem/)** — the constraint applied to removal
  rather than injection. Its context proxy adds one constant standing
  instruction to every system prompt from the first request on, so trimming
  never changes the cached prefix. It stores each cut, in-turn gap and
  reasoning-strip point with fingerprints, so later requests render the same
  bytes until the next trim. Stripping signed reasoning from each former
  latest message as newer ones arrived rewrote the trimmed history to the
  cache on every turn that thought, so the strip point moves only at a trim.
- **[billion-context](../../systems/billion-context/)** — the constraint as the
  whole product. A proxy that folds history into model-written summaries
  rewrites the middle of the prompt by design, so it confines every rewrite to
  a fold: transformed bytes, emergency clips and deferred ref tags are latched
  at first application, replayed verbatim on quiet turns and released together
  at the next successful fold (`kernel/src/types.ts:287-424`). Token counts,
  ref numbers and first-sight timestamps are stored once, so a restart
  re-renders the same bytes. The README treats a sustained cache-hit rate
  below 95% as a fault to diagnose.
- **[Context Bank](../../systems/context-bank/)** — the bounded variant without the refusal. Each always-loaded file has a character cap and a read policy in `AGENTS.md`, `rules.md` every session and `active-context.md` on resume, and a session-start hook injects a `doctor` finding when one is over. Nothing refuses the write: compaction runs only when a person asks, and it copies the whole file to a dated archive before shrinking it. What leaves the prefix is kept on disk, which is the record [Hermes Agent](../../systems/hermes-agent/)'s refusal loop does not leave, at the price of a budget that holds only as well as someone runs the command.

Note that [MemOS](../../systems/memos/)'s "activation memory: KV/prefix cache" is
a *different* mechanism — reusing model state rather than positioning text — and
falls under the KV-cache scope boundary in the
[comparative report](../../families/#not-in-scope-the-kv-cache).

[Signet AI](../../systems/signetai/) splits the session-start payload rather than the memory design. Its session-start handler returns a short stable banner separately from a dynamic context block, with identity files selected by preset and budgeted per file. A second session-start for the same session hits a dedupe guard and returns the same stable banner with a one-line marker and no memories rather than re-injecting. The invariant block sits ahead of the variable one, and per-turn recall arrives through the prompt-submit hook and the MCP tools instead of being woven into the system prompt.

- **[Operator Memory](../../systems/operator-memory/)** — the frozen preamble as a cross-harness contract. Its shared spec asks every adapter for a contribution *"rendered once and held immutable for the session so its prefix remains cacheable"*, and the adapters meet it differently: Claude Code memoises one render per process and shares it between `prompt.compose` and `agent.spawn`, with a test that a concurrent compose and spawn run the helper once (`packages/claude-code/test/register.test.ts:44-61`); OpenCode V2, Pi and DeepSeek cache per session or agent. Codex is the recorded exception, re-rendering at compaction and for each subagent because it cannot restore context at the head. The cost is the Nuum boundary at process scope: an edit made in a Claude Code session reaches the prompt only after a restart, and nothing caps the size of what is frozen.

- **[Tobs (DeepSeekBot)](../../systems/deepseekbot/)** — the frozen pair with its delivery path for change. `SOUL.md` and `MEMORY.md` are rendered once per Session, recorded with it, and refreshed only after compaction and only if the files changed; each section is headed with its share of a per-Bot character limit and truncated past it with a note asking the Bot to consolidate. A mid-Session edit, whoever made it, becomes one `memory-change` Inbox notice listing paths and never bodies. The cost sits with Claude Code and Codex engines, whose `memory_write` leaves an uncommitted file the next notice reports.

- **[memory.cpp](../../systems/memory-cpp/)** — the prefix computed and not shipped. `durable_stable_prefix` builds a task-free block from a fixed query over durable kinds, sorted and deduplicated, and a test asserts two tasks hash it identically and that neither task's text is in it. The pack that `memory compile` prints is rendered separately and carries the task on its third line, above every memory, and `memory pack` writes a `Generated at:` timestamp above that (`crates/memory-cli/src/main.rs:10526-10597`, `:10642-10643`, `:10725`). The stable prefix leaves the tool only as a field of the JSON output, so the hash the README demonstrates describes bytes no provider receives first.

**[Praxi-Bot](../../systems/praxi-bot/) puts recalled memory in front of the user message and says why in the module header.** `render_recall_block` builds a block that `with_recall` prepends to the turn's user text, *"never the system prompt, to keep the prompt cache valid"* (`crates/memory-store/src/lib.rs:9-10`, `crates/agent-core/src/exec.rs:473-513`). The block is recomputed each top-level turn within an 800-token budget, and untrusted memories go in a second, escaped section of the same message. Each recall stamps `last_used_ms` on the rows it returns, which feeds the recency boost of the next one.

**[Studio for Janas](../../systems/studio-for-janas/) is the plain counterexample: the recalled facts go in the system message.** `buildOptions` joins the fixed prompt, the user's prompt and a block of up to six facts chosen for the message being sent (`src/components/chat/ChatView.tsx:464-472`). The first message of the request therefore changes whenever the recalled set does. The engine behind it is a local `janas-server` or llama.cpp process, so the cost is re-evaluating the conversation from the top; nothing in the tree measures it.

**[Ditto Harness](../../systems/ditto-harness/) keeps the system prompt stable and puts the recalled block right after it.** `insert_after_system` places a second system message, *"Relevant memory context for this turn"*, before the first non-system message, so it sits ahead of the whole conversation history, and `prepare` rebuilds it from each turn's user input (`crates/harness/src/chat.rs:136-181`, `:270-352`). Nothing bounds it in bytes: the first two of eight entries carry both texts of the exchange whole until a dream writes a summary, and the rest fall back to the full prompt as a title (`crates/harness/src/memory/prompt_context.rs:286-378`). The fixed system prompt stays cacheable, and the history behind the block does not.

**[Engramory](../../systems/engramory/) moved its index out of the runtime context because the context is resent whole.** Its dsh plugin first registered `MEMORY.md` as a runtime context; dsh joins every runtime context into one snapshot and sends it again whenever any part changes, and the plugin's comment records six copies of a 20 KB index in a 13-step session (`adapters/dsh/plugin/index.js:297-303`). The index now goes out as a message of its own, appended to the step, and a session projection folds the SHA-256 of the copy the session holds, so it is sent again only when the text changes or a compaction has taken the copy out (`:1595-1654`). What remains is the cost of change itself: each edit to the index appends another full copy, up to the 25,600-byte cap, and the earlier ones stay until a compaction.

**[Daemonkey](../../systems/daemonkey-agent/) budgets the stable prefix per region and orders the regions by how often they change.** Four profile cells inject every turn in a fixed order, from the weekly-condensed layer to the cell rewritten most, so a change invalidates as little as possible (`workers/notebook_store.py:24-42`). Each cell has a token cap and the four share a 5,000-token ceiling, enforced when the agent writes; overflow moves the oldest dated entries to an indexed section instead of refusing (`workers/notebook_tiers.py:312-346`, `agent_tools/update_bro_note.py:913-960`). The list of archived sections omits their character counts because those change on every append (`workers/notebook_tiers.py:289-306`). The state card, which changes most, goes in the uncached tail with the recalled snippet (`daemon_api.py:713-774`, `workers/closure_check.py:782-836`).

**[Stratavell](../../systems/stratavell/) measures its own layout against the one it rejected.** Summaries sit in the first user message after the system prompt and are only ever extended, the task-state snapshot and pinned instructions change only when the summary frontier does, and task-state changes and retrieved evidence ride in the last user message after the final breakpoint (`engine/assemble.go:476-493`). The project keeps the other order as an ablation: on its generated 64k sessions it costs $11.25 against $5.50 per session, at a 50.3% cache hit rate against 77.8%, recomputable from `bench/results/2026-11-30/ablation64k/runs.jsonl`. The cost is that a summary publish rewrites everything after the summaries, so publication is batched to request boundaries.

**[Previously](../../systems/previously-lab-agent/) freezes the system prompt for one conversation slice and lets memory change it only at the boundary.** Every input, including the card's relative-date annotations, the timeline brief and the strand menu, is anchored to the slice start, so the assembled string is byte-identical for a slice's life of at most 30 minutes (`src/app/api/chat/turn-workflow.ts:679-712`, `:820-828`). Card evolution runs at the boundary, and its one-sentence summary is frozen into the new slice's frontmatter so the slice-head block replays it unchanged (`src/app/api/chat/steps.ts:1184-1187`). The code names its two exceptions: a direction landed mid-slice, and an explicit memory request, each of which changes the prefix from the next turn.

## The same constraint, one layer down

Everything above is about where a *memory system* puts its recall block. The same
prefix property is being defended one layer below, at the proxy, by projects with
no memory at all — and one of them has written the argument out more carefully
than anything in this atlas.

[llmtrim](https://github.com/fkiene/llmtrim) is an MPL-2.0 compression proxy that
sits between a coding agent and its provider, examined on 2026-08-09 at
[`d7fd2c4e3ec4a9e354f98227546e3f75b5c0f1c6`](https://github.com/fkiene/llmtrim/commit/d7fd2c4e3ec4a9e354f98227546e3f75b5c0f1c6).
It gets no report here, because its store is in-process only, size-capped and
explicitly never written to disk — nothing survives the session, which is the
inclusion bar. `crates/llmtrim-core/src/memo.rs` matters to this page for
three reasons.

**It names the failure precisely, and the failure is caused by compression
itself.** Its stages are deterministic per request but read the whole
conversation, so *"the compressed form of an old message can change when a new
turn arrives. Two consecutive turns then serialize a divergent prefix → the
provider cache is busted → the product's headline savings leak silently on
exactly the highest-traffic (agent) shape."* That is the same silence the top of
this page describes — quality unaffected, tests pass, only the bill moves — found
in a system whose entire purpose is reducing the bill.

**It supplies the number this page otherwise cannot.** The module's opening cites
a 2026 measurement putting 85–95% of an agentic request's prompt tokens at
unchanged turn-to-turn. That is a claim about agent traffic rather than a cache
hit rate, and it is the reason the boundary's position matters so much for
exactly the shape memory systems serve.

**Its fix is the split-by-position shape applied to history rather than to
memory.** A cumulative 128-bit hash chain over the *original* bytes fingerprints
each message prefix; the longest run whose boundaries are all present in the store
is the frozen prefix, and its slots in the compressed output are overwritten with
the bytes emitted last turn. Appending a turn leaves every earlier boundary hash
unchanged; editing one byte of an old message invalidates that boundary and every
one after it — which is the prefix-cache semantics restated as a data structure.
Writes are first-write-wins, so a frozen message is never re-mutated.

Two details are worth stealing regardless of layer. The memo is *"an optimization,
never a correctness dependency"* — any doubt (a restructured message array, a cold
prefix, an unexpected count delta) falls back to full recomputation. And it
carves out the one stage where splicing is unsound: the n-gram stage assigns
placeholders from frequencies across the whole conversation, so reuse is disabled
whenever that stage is on, rather than reaching into the stage to freeze its
dictionary. A caching optimisation that knows which of its own components it
cannot safely apply to is rarer than it should be.

A second proxy shows the other half of the trade. [headroom](https://github.com/headroomlabs-ai/headroom),
examined at
[`675d13f08d42455c8fa17bda878c1a11b905cee4`](https://github.com/headroomlabs-ai/headroom/commit/675d13f08d42455c8fa17bda878c1a11b905cee4),
implements what it calls CCR — Compress-Cache-Retrieve — where a dropped payload
is stashed in SQLite keyed by the hash that goes into the prompt, and a retrieval
tool call trades the hash back for the original: *"lossy on the wire, lossless
end-to-end."* CCR is a dereference table rather than a memory. The
[Headroom report](../../systems/headroom/) covers the repository's separate
cross-agent memory subsystem, and places CCR in the compression product beside a
`CacheAligner` that flags content which would bust a provider's prefix cache and
never rewrites the prompt. The CCR shape is the one a memory system reaches for
when a recalled item is too big to inject — put the handle in the prefix and let
the model ask for the body, which is what [Ollama](../../systems/ollama/)'s agent
did above with a name instead of a hash.

## Tests before relying on it

- Capture the exact bytes of two consecutive requests and diff them. The first
  differing byte is the cache boundary; assert it falls after the stable block.
- Assert a mid-session memory write does not change the system prompt, under the
  frozen shape — and that it *does* reach disk.
- Assert the stable block is byte-identical across turns, including ordering of
  anything assembled from a set or a dict.
- Under the bounded variant, assert a write that exceeds the cap is refused and
  returns the current entries, rather than silently truncating.
- Measure it. Every claim on this page is about a mechanism read in code, and
  the one hit rate quoted on it, dsh-continual-harness's, comes from a config
  comment over a corpus that project's tree excludes.

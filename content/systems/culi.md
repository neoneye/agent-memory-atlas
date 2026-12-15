---
title: "culi"
eyebrow: "Markdown cards for Claude Code and Codex, injected per prompt without a model call, learned from transcripts on a count"
description: "A Go binary keeping rules and lessons as Markdown cards in git, injecting them into Claude Code and Codex, and mining new ones from transcripts."
root: ../..
page_kind: system
source_name: "hung12ct/culi"
source_url: https://github.com/hung12ct/culi
archive_name: "hung12ct--culi"
revision: 9296c6185e60d0572789f5428983075093cfa854
revision_url: https://github.com/hung12ct/culi/commit/9296c6185e60d0572789f5428983075093cfa854
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with the README; no rider"
size: "20,341 lines of Go in 113 non-test files; the memory is internal/knowledge, internal/retrieve, internal/learn/mine and internal/mcpserver/tools.go (384 lines)"
activity: "132 commits from 18 July to 4 November 2026, 111 as Hung Nguyen and 21 as hung12ct; the pin is six commits past the v0.8.1 tag"
tests: "292 Go test functions and one benchmark in 65 files, 9,530 lines; CI runs go test with the race detector"
capabilities: "trust_state, scope_enforced, negative_eval"
capability_evidence:
  trust_state: "card lifecycle in each card file's frontmatter, indexed into cards.status | internal/knowledge/card.go:27-34, internal/retrieve/retrieve.go:84-87, :244-247 | a card is confirmed, candidate or retired; both injection paths and search_context drop candidate and retired cards before ranking, so a mined card waits outside every prompt until it confirms. Limits: confirmation is a count the miner reaches on its own (default two observations, internal/learn/mine/cards.go:137-144), the filter is a deny-list so an unknown status string injects, and expand_card returns any card by id whatever its status (internal/mcpserver/tools.go:102-131) | internal/retrieve/retrieve_test.go TestRetrieveSkipsLifecycleStates (vacuous: an empty result passes)"
  scope_enforced: "card scopes (global, lang, repo, branch, dir) on the prompt, session-start and MCP search paths | internal/retrieve/scope.go:32-52, internal/retrieve/retrieve.go:84-96, :124-126, :244-250 | DetectScope turns the working directory into an allowed set and the retriever drops any card whose scopes miss it, then lets the narrowest scope win among cards sharing a key. Limits: repo scope is the git root's basename, so two checkouts named alike share cards; search_context takes the directory from the caller; save_lesson takes the scope from the caller; expand_card checks none | internal/retrieve/retrieve_test.go TestRetrieveScopeFilter, TestRetrieveKeyShadowing"
  negative_eval: "retriever scope boundary on a populated store | internal/retrieve/retrieve_test.go:52-66, :68-93 | TestRetrieveScopeFilter stores a lang:go and a lang:javascript card answering the same words and asserts exactly the Go card comes back; TestRetrieveKeyShadowing asserts the global card of a shared key is absent inside repo:x and present outside it. The fixture suite's abstain cases (eval/suite.yaml) assert nothing injects for six prompts under a hit-rate floor, internal/evalrun/evalrun_test.go:17-45 | internal/retrieve/retrieve_test.go TestRetrieveScopeFilter"
stack_storage: "files, sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A card: one Markdown file with YAML frontmatter, typed rule, lesson, style, pattern, skill or agent, carrying scopes, an optional shadowing key, trigger keywords, a baseline flag, a lifecycle status, an observation count, a supersedes id and a provenance source"
  storage: "~/.culi/knowledge as Markdown files in a git repository, the source of truth; ~/.culi/index.db, SQLite with an FTS5 table, embeddings, an injection log, per-session state and card feedback counters, rebuildable from the files except the runtime tables"
  retrieval: "A cheap gate on the prompt, then a scope filter and key shadowing in Go, trigger pins, BM25 over FTS5 and an optional cosine arm over Ollama embeddings fused by reciprocal rank, a feedback multiplier, an arm-depth rule and a relative floor; packed into a 700-token budget per prompt and 1,200 at session start"
  write: "Three ways in. A person writes a Markdown file. The agent calls save_lesson, which writes a confirmed lesson or appends to a similar one. A detached worker after each session mines transcript windows with an LLM into candidate lessons and rules, and branch history and style observations into further cards"
  update_delete: "Lifecycle flips in the file: reinforcement confirms a candidate, supersession and review rejection retire a card, an unreinforced candidate retires after 30 days; card rm and the console remove delete the file; every path ends in a best-effort git commit, and the console can restore one card from any commit"
  scoping: "Card scopes global, lang, repo, branch and a hashed directory, matched against a scope derived from the working directory; repo is the git root's basename; the agent picks the scope on save_lesson and the directory on search_context"
  integration: "Claude Code hooks on SessionStart, UserPromptSubmit and SessionEnd, Codex hooks on four events including Stop, a stdio MCP server with search_context, expand_card and save_lesson, a CLI and a localhost console"
  background: "A detached culi learn worker spawned at session end mines queued transcripts under a lock, daily call and spend caps and per-transcript cursors, then synthesises style cards, indexes branch patterns, retires stale candidates, embeds new cards and commits"
  trust: "Status confirmed, candidate or retired, filtered on every injection path; a mined card confirms on its second matching observation or at once when the model rates a stated rule at 0.8 or more; review is optional and decides sooner"
  strengths: "No model call on the prompt path, with a test that the hot-path packages cannot import an LLM SDK; plain files in git with per-card history and revert; a deterministic gate and floor that inject nothing when nothing fits; a committed retrieval suite with abstain cases under a CI floor"
  risks: "The miner confirms its own candidates by re-observing them, and a model-rated stated rule confirms and enters every session's baseline at once; a rejected lesson is retired on its record and dedup skips retired cards, so the same lesson mined again returns as a new candidate; repo scope keys on a directory basename"
---

## 1. Executive Summary

culi is one Go binary that keeps a developer's rules, lessons, styles and
patterns as small Markdown cards in a git repository, and injects the ones that
fit each prompt into Claude Code and Codex from lifecycle hooks, with no model
call on that path. The notable part is the discipline of the read side: a
deterministic gate, a scope filter, two lexical and semantic arms and a relative
floor that would rather inject nothing, measured against a committed suite in
CI. The weak part is the write side it calls self-improving. A background miner
turns transcripts into candidate cards and confirms its own candidates when it
sees them twice, so review is optional, and a rejection does not stop the same
lesson from being mined again.

**Licence.** MIT, in full in `LICENSE`, and the tree honours it: the
implementation, the tests, the fixture store and the retrieval suite are all
committed. The one artifact the README leans on that is not committed is the
harness behind its memory benchmark against [claude-mem](../claude-mem/); the
fixtures and run scripts that produced its table are described in
`docs/comparison.md` and are not in the tree ([section 10](#10-tests-evals-and-benchmarks)).

## 2. Mental Model

A memory is a card: a Markdown file under `~/.culi/knowledge/` with
frontmatter (`internal/knowledge/card.go:15-46`). A card is a claim about how
to work, not a fact about the world. "Wrap Go errors with a package prefix" is
the shape. What can be wrong about it is whether the user actually holds the
convention, and in which repositories.

**Status is the belief axis, and it has three values.** Empty or `confirmed`
injects, `candidate` waits and `retired` is kept on disk and never injects
(`internal/knowledge/card.go:27-34`). Both injection paths and the MCP search
skip the other two before ranking (`internal/retrieve/retrieve.go:84-87`,
`:244-247`). Nothing else carries epistemic weight: `Observations` is a counter
and the feedback multipliers only reorder.

**How a card becomes a belief depends on who wrote it.**

- A file a person writes is confirmed by default, because its status is empty.
- A lesson the agent saves through `save_lesson` is written `confirmed`, on the
  comment that it is *"explicit user intent ⇒ instant confirm"*
  (`internal/mcpserver/tools.go:207-213`). Nothing checks that the user asked.
- A lesson or rule the miner extracts is a `candidate` with one observation
  (`internal/learn/mine/cards.go:79-96`). When a later session yields a card
  the dedup calls a duplicate, the count rises, and at `confirm_at`, default 2,
  the card confirms and retires the card it supersedes
  (`internal/learn/mine/cards.go:126-165`, `internal/config/config.go:136`).
- A mined rule the model rates at 0.8 or more with non-empty evidence is a
  *stated rule* and is born confirmed and on the session-start baseline
  (`internal/learn/mine/cards.go:28-35`, `:79`, `:94`). Both numbers are the
  model's own output.
- Branch patterns and `culi gen` cards are written confirmed
  (`internal/learn/patterns/mine.go:151`, `internal/learn/branchgen/cards.go:67`).

**How it stops being one.** A card retires when a confirmed successor names it
in `supersedes`, when the style synthesiser lists it as contradicted, when a
person rejects or retires it, or, for candidates only, after 30 days without
reinforcement (`internal/learn/mine/cards.go:167-186`,
`internal/learn/style/synth.go:179-183`, `internal/learn/mine/janitor.go:30-61`).
Only culi-authored cards can be retired by code; a hand-written file has to be
edited (`internal/learn/mine/cards.go:54-63`, `:199-201`). Deletion removes the
file.

```mermaid
%% caption: culi's card lifecycle; the miner confirms its own candidates on a count, and a rejected lesson re-enters as a new candidate because dedup skips retired cards
flowchart TD
  sess["Session ends:<br/>transcript queued"]
  sess --> miner["Detached worker:<br/>windows to one<br/>LLM call"]
  miner --> dedup{"Dedup against<br/>same-type cards,<br/>retired excluded"}
  dedup -->|"duplicate"| reinf["Observations + 1"]
  dedup -->|"new"| rated{"Rule rated 0.8+<br/>with evidence?"}
  rated -->|"no"| cand["candidate<br/>never injected"]
  rated -->|"yes"| conf["confirmed<br/>injected"]
  reinf -->|"count reaches 2"| conf
  cand ~~~ review
  review["culi review or<br/>console, optional"]
  review -->|"approve"| conf
  review -->|"reject"| ret["retired<br/>kept on disk"]
  ret -.->|"same lesson<br/>mined again"| dedup
  agent["Agent: save_lesson"]
  agent -->|"born confirmed"| conf
  conf --> inject["Hooks: scope filter,<br/>BM25 + cosine,<br/>700-token pack"]
```

## 3. Architecture

A single statically linked binary, `culi`, built from `cmd/culi/main.go`, plays
every role: hook handler (`internal/hook`), stdio MCP server
(`internal/mcpserver`), learning worker (`internal/learn`), CLI
(`internal/cli`) and a localhost console (`internal/serve`). There is no
resident process; each hook is a fresh process that opens the store, answers and
exits.

Two stores. The Markdown files in `~/.culi/knowledge` are the truth, and
`culi init` makes the directory a git repository. `~/.culi/index.db` is SQLite
with `cards`, an FTS5 table, `embeddings`, and the runtime tables `injections`,
`session_state`, `card_stats` and `meta` (`internal/store/store.go:180-257`). The
card tables are rebuilt from the files by `indexer.Sync`, which upserts changed
files and deletes rows for removed ones (`internal/indexer/indexer.go:23-68`).

Learning runs in a detached `culi learn --auto` spawned by the session-end hook
(`internal/hook/handlers.go:291-307`), under a lockfile, per-transcript cursors
and a ledger of daily call and dollar caps (`internal/learn/llmtier/llmtier.go:173-186`).
Backends are Codex CLI, Claude CLI, the OpenAI or Anthropic API, or Ollama.

### Deployment and ergonomics

Nothing has to run. Retrieval works with SQLite alone; a local Ollama with
`nomic-embed-text` adds the cosine arm, and a dead Ollama collapses to BM25
(`internal/retrieve/retrieve.go:1-6`). No key is needed to store or retrieve;
learning needs a signed-in CLI, an API key or Ollama, and `none` disables it.
Install is a `curl … | sh` that checks a SHA-256 and runs `culi init`, which
registers three Claude Code hooks and four Codex hooks
(`internal/cli/init.go:350-352`, `:457-460`). The store is readable Markdown
under git, repairable by hand; `culi index --full` rebuilds the index.

## 4. Essential Implementation Paths

**Prompt injection.** `handlePrompt` loads config, swaps the session's last
prompt, runs `retrieve.Gate`, derives scope from the hook's `cwd`, retrieves,
packs against what the session already received, records the injection and
returns the envelope (`internal/hook/handlers.go:45-96`). Any error fails open
with empty output (`internal/hook/hook.go:5`, `:72`).

**Session start.** `handleSessionStart` resets the session after a compaction,
syncs the index, embeds new cards for at most two seconds, prunes runtime rows
older than seven days, and packs baseline cards within 1,200 tokens
(`internal/hook/handlers.go:98-176`). An empty result yields a one-line note
saying the store has nothing for this repository, so silence is
distinguishable from absence (`internal/hook/handlers.go:177-202`).

**Retrieval.** `Retriever.Retrieve` drops lifecycle states and out-of-scope
cards, keeps the narrowest card per key, runs BM25 and the optional cosine arm,
fuses by reciprocal rank with `k = 60`, applies the utility multiplier and scope
boost, and then three filters: a two-term lexical floor, an arm-depth rule of
six and a relative floor of 0.6 (`internal/retrieve/retrieve.go:22-42`,
`:65-174`).

**Pull side.** The MCP server registers `search_context`, `expand_card` and
`save_lesson` and nothing else (`internal/mcpserver/server.go:64-82`).
`search_context` runs the same retriever with no gate; `expand_card` fetches up
to ten bodies by id and counts each as positive feedback
(`internal/mcpserver/tools.go:47-131`).

**Agent write.** `saveLesson` validates the scope string, tries
`mergeIntoExisting` (cosine 0.90 or Jaccard 0.60 against live culi-authored
lessons in the same scope, appending an `**Update <date>:**` block), else writes
a new confirmed lesson under `lessons/<year>/`, syncs, embeds and commits
(`internal/mcpserver/tools.go:182-311`).

**Mining.** `MineSession` reads new transcript bytes, extracts windows around
corrections, standing instructions, repeats and tool errors with no model, sends
one schema-bound call, escalates once on failure, and `apply` routes each card
through `applyCard` (`internal/learn/mine/mine.go:73-247`,
`internal/learn/transcript/windows.go:66-91`). The prompt tells the model the
windows are data and asks for zero output by preference
(`internal/learn/mine/prompt.go:25-48`).

**Lifecycle verbs.** `Confirm`, `Reject`, `RetireCard` and `reinforce` are in
`internal/learn/mine/cards.go:122-235`. `culi review` and the console call
`Confirm` and `Reject` verbatim (`internal/cli/review.go:46-61`, `:148-159`;
`internal/serve/api.go:152-213`).

**Deletion and history.** `culi card rm` and the console's `remove` delete the
file, resync and commit (`internal/cli/card.go:82-99`,
`internal/serve/api.go:269-283`). The console's revert restores one card file
from a chosen commit and commits that (`internal/serve/api.go:382-416`,
`internal/serve/git.go:34`).

## 5. Memory Data Model

The card struct and its frontmatter are the schema
(`internal/knowledge/card.go:15-66`, `internal/knowledge/parse.go:15-30`). The
SQLite `cards` row mirrors it with `scopes` as JSON, `status` as free text and
`origin` copied from the provenance source (`internal/store/store.go:181-201`).
`Status` is parsed as any string; only `candidate` and `retired` are filtered,
so a hand-typed `status: rejected` injects like `confirmed`
(`internal/knowledge/parse.go:61`, `internal/retrieve/retrieve.go:85`).

**Provenance** is a source word (`import`, `learn`, `mcp`, `gen`, `patterns`,
`manual`), the contributing repositories, the model and a source hash. It
decides one thing: whether code may rewrite the file. Two copies of that list
disagree. The miner's `culiAuthored` names five sources
(`internal/learn/mine/cards.go:54-63`). `save_lesson`'s merge and the console's
editor name three (`internal/mcpserver/tools.go:351-360`,
`internal/serve/api.go:293-302`).

**Scope** is a list of `global`, `lang:<x>`, `repo:<name>`,
`branch:<repo>@<glob>` and `dir:<hash>`, with rank branch, repo, lang, then
global (`internal/knowledge/card.go:78-105`). `repo:<name>` is
`filepath.Base` of the git root (`internal/retrieve/scope.go:41-42`), so every
checkout called `api` shares one scope.

**Time.** There is no valid time. The file's mtime is the janitor's clock
(`internal/learn/mine/janitor.go:14-29`), `save_lesson`'s merge writes the date
into the body, and git holds when each change was committed.

**Runtime tables.** `injections` logs what reached which session, with harness
and directory; `card_stats` keeps decayed expand, reference and downvote
counts; both feed ranking and the console, and the first is pruned at seven days
(`internal/store/store.go:224-254`, `internal/store/injections.go:96-108`).

## 6. Retrieval Mechanics

Retrieval is automatic on every prompt and tool-mediated over MCP. The gate
skips acknowledgements, slash commands, very short prompts and prompts too
close to the previous one before any query (`internal/retrieve/gate.go:7-13`). Scope is a hard filter and also a small additive
boost of 0.004 to 0.012, which the comment calls a tiebreaker rather than a tier
(`internal/retrieve/scope.go:21-28`). Trigger keywords pin a card, at most two
per injection, and a machine-written card's pins still need arm evidence
(`internal/retrieve/retrieve.go:150-156`, `:205-234`).

The packer walks ranked cards greedily, choosing body, summary or a one-line
pointer per card against what the session has already seen, and never
re-injects a level the session holds (`internal/pack/pack.go:58-115`). Pointers
are `▸ <short id>` lines the agent expands through `expand_card`; an unexpanded
pointer is penalised at session end (`internal/hook/handlers.go:207-232`).

Feedback is bounded: `UtilityMultipliers` clamps to 0.5–1.5 with Laplace
smoothing and read-side decay, so a downvote reorders and cannot bury
(`internal/store/stats.go:91-124`). The failure the docs name is precision: in
the fixture suite about one injected card in three is not one the suite
expected (`docs/evaluation.md:60-61`).

## 7. Write Mechanics

**Hot path.** Hooks never call a model. The prompt hook writes only the
injection log and the session's last prompt. `save_lesson` is synchronous and
model-free; with Ollama up it waits up to five seconds to embed the new card,
and BM25 finds it at once either way (`internal/mcpserver/tools.go:235-241`).

**Deferred.** Mining runs after the session ends, so a mined card is retrievable
no earlier than its confirmation: at the next session that yields the same
lesson, or at once for a stated rule. The worker is capped at 50 transcripts per
run, 40 calls and $0.50 a day by default (`internal/config/config.go:121-136`).

**What the worker rewrites.** Per run it touches only cards that matched: one
reinforced, one written, a superseded one retired. Style synthesis reads the
observation ledger and upserts style cards by slug; branch indexing rewrites a
pattern card when its source hash moves (`internal/learn/learn.go:336-346`). No
pass rereads the whole store with a model. The janitor scans every candidate's
mtime, which costs no model call.

**Dedup.** `findMatch` compares a mined card's title and summary to existing
cards of the same type by cosine (0.92 duplicate, 0.78 near) or Jaccard (0.60,
0.40) and drops the near band rather than guess
(`internal/carddedup/carddedup.go:31-35`, `internal/learn/mine/mine.go:216-229`).
The candidate set excludes retired cards (`internal/carddedup/carddedup.go:116-124`).

**Hostile input.** Windows are cut only around the user's own turns and tool
errors (`internal/learn/transcript/windows.go:66-91`); `<private>` blocks and
eight credential shapes are masked before any backend sees them
(`internal/learn/transcript/redact.go:12-41`); culi's own model sessions are
marked internal and skipped (`internal/learn/mine/prompt.go:17-23`).

## 8. Agent Integration

The agent gets context pushed into its prompt and three MCP tools. It can
search, expand and save. It cannot approve, reject, retire or delete through
MCP; those verbs are on `culi review`, `culi card` and the console. The
`save_lesson` description tells the model to use it *"when the user asks to
remember"*, which is a request to the model rather than a check
(`internal/mcpserver/server.go:75-81`).

Claude Code registers SessionStart, UserPromptSubmit and SessionEnd; Codex adds
Stop (`internal/cli/init.go:350-352`, `:457-460`). culi also finds Codex
rollout files through Codex's local state databases, opened read-only, when a
hook gives no transcript path (`internal/learn/codexscan/scan.go:1-3`). A
compaction resets the session's injection record so the baseline comes back
(`internal/hook/handlers.go:109-114`). Adapting it to another harness means a
new `harness` adapter and hook registration; the retriever and store do not
care which agent asked.

## 9. Reliability, Safety, and Trust

**The review queue is not a gate.** The review CLI's own comment calls itself
*"the optional HITL gate"* and adds that confirmation *"also happens
organically at two observations"* (`internal/cli/review.go:19-22`). The miner
that wrote a candidate is the actor that confirms it, on a count of its own
dedup verdicts. A stated rule skips the count on two fields the model fills:
`confidence` and `evidence` (`internal/learn/mine/cards.go:33-35`). No code
compares `evidence` with the transcript; it is appended to the body as text
(`internal/learn/mine/cards.go:76-78`). `TestRemineReinforcesAndConfirms` and
`TestStatedRuleConfirmsAsBaseline` assert both as intended behaviour
(`internal/learn/mine/mine_test.go:283-325`, `:489-512`).

**The docs disagree with the code on what is remembered.** `docs/learning.md`
says review decides sooner, which matches the code. The comparison table says
culi remembers *"Only cards you wrote or approved"* (`docs/comparison.md:32`).
That holds when `confirm_at` is set high and no stated rule clears 0.8.

**A rejection does not stick.** `Reject` sets `retired` on the file
(`internal/learn/mine/cards.go:219-235`). The next time a session yields the same
lesson, dedup skips retired cards and the lesson is written as a new candidate
file, with a short-id suffix when the title repeats (`internal/carddedup/carddedup.go:116-124`,
`internal/learn/mine/cards.go:101-107`). One more matching session confirms it.
The style synthesiser does better: a retired style card blocks re-synthesis
under the same slug (`internal/learn/style/synth.go:199-204`). The key is
still the model-chosen slug, not the value.

**Supersession and contradiction take ids from model output.** `validSupersedes`
checks only that the id exists (`internal/learn/mine/cards.go:237-248`), and
style synthesis retires every id the model lists as contradicted
(`internal/learn/style/synth.go:179-183`). Either can retire any culi-authored
card, including a `save_lesson` lesson or an imported one. Hand-written files
are safe because `RetireCard` refuses them.

**Who can write.** The agent can write a confirmed lesson to any `repo:<name>`
or to `global` through `save_lesson` (`internal/mcpserver/tools.go:188-194`),
and can extend an existing culi-authored lesson by sending a near-duplicate.
`~/.culi/knowledge` is an ordinary directory, so a harness with file-write tools
can add a card that is confirmed because its status is empty.

**The console is guarded against the browser.** State-changing routes refuse a
non-loopback `Host` and a non-loopback `Origin`, which covers DNS rebinding and
cross-site posts (`internal/serve/api.go:30-51`). There is no token, so any
local process, an agent's shell included, can call
`POST /api/candidates/{id}/approve`.

**Deletion and history.** Each write path read here ends in `knowledge.Commit`,
which is best-effort by contract and returns an error the callers drop when the directory
is not a repository (`internal/knowledge/commit.go:12-39`). Git is therefore the
only record of what changed, and only when it works. Removal deletes the file,
the index row and its embedding (`internal/store/cards.go:99-122`); `card_stats`
rows for the removed id remain.

## 10. Tests, Evals, and Benchmarks

I ran nothing; this section reports what is committed. There are 292 Go test
functions in 65 files, and CI runs `go test -race ./...` on every push and pull
request (`.github/workflows/ci.yml:43-44`).

**Retrieval.** `TestRetrieveScopeFilter` and `TestRetrieveKeyShadowing` are
real negative retrieval assertions on a populated store: the wrong-scope card
shares the query's words and must be absent while the right one is present
(`internal/retrieve/retrieve_test.go:52-93`). `TestRetrieveSkipsLifecycleStates`
is vacuous: it seeds only a candidate and a retired card and asserts an empty
result, which a retriever returning nothing also passes (`:126-140`).

**The fixture suite.** `eval/suite.yaml` holds 38 cases against 36 fixture
cards, six of them abstain cases that must inject nothing. `TestFixtureSuite`
indexes the fixture, runs the suite keyword-only and fails below a hit rate of
0.90, MRR 0.85 or abstain accuracy 1.0 (`internal/evalrun/evalrun_test.go:13-45`).
The hit floor keeps the abstain cases honest. The docs report 29/32 hits
keyword-only and 30/32 hybrid on 2026-11-03 and say the maintainer wrote both
cards and prompts (`docs/evaluation.md:30-42`).

**Lifecycle.** The mining tests cover candidate creation, reinforcement to
confirmation, `confirm_at` of 1 and 3, supersession and the refusal to rewrite
hand-authored files (`internal/learn/mine/mine_test.go`). No test exercises
`Reject`, and none asserts that a rejected lesson stays out after re-mining.

**The memory benchmark.** `docs/comparison.md:34-74` records two fixtures, five
arms and per-arm costs on 2026-11-04, with culi v0.8.1 passing every one of its
61 checks and claude-mem 15.9.0 passing 41 of its 53. The fixture repositories and
the harness that ran `claude -p` per arm are not in the tree; what is committed
is `scripts/bench-hook.py` for hook latency and `internal/retrieve/bench_test.go`.
The doc attributes culi's result to stated conventions becoming baseline rules,
which is the auto-confirm path in [section 9](#9-reliability-safety-and-trust).

No paper is cited in the README or docs.

## 11. For Your Own Build

### Steal

- **A dependency firewall test on the hot path.** `TestHotPathDependencyFirewall`
  runs `go list -deps` over the prompt-path packages and fails if an LLM SDK is
  reachable (`internal/hook/hotpath_deps_test.go:11-54`).
- **Inject nothing on purpose.** A gate before retrieval, an arm-depth rule and
  a relative floor, with abstain cases in a CI suite whose hit-rate floor stops
  an empty retriever from passing them.
- **A coverage note when the baseline is empty**, so the model can tell an
  empty store from a store with nothing for this repository.
- **Per-card revert from git history**, itself committed, as the undo for a
  file-backed store.
- **Machine-written trigger keywords need arm evidence**; hand-written ones pin.

### Avoid

- **Confirmation on the producer's own count.** If review is the quality
  boundary, a candidate should not confirm without an actor other than the
  miner, or at least without observations from distinct sessions recorded on
  the card.
- **Gates on fields the model fills.** A confidence threshold and a non-empty
  evidence string are both model output; check the evidence against the source.
- **A retired record as the only memory of a rejection.** Keep the rejected
  title, summary or embedding where dedup will see it.
- **Two copies of the "who may rewrite this" list.**

### Fit

This suits one developer who wants Claude Code and Codex to share a few hundred
conventions with near-zero latency and a store they can read and revert. With
`confirm_at` raised and the review screen used, it is a curated store with an
assistant that drafts. With the defaults it is an automatic one that can promote
a misread instruction into every session's baseline. It does not serve teams, or anyone
needing facts rather than conventions: there is no user identity, no time model
and no record of a decision outside git.

## 12. Open Questions

- Should reinforcement require a distinct session id per observation? The card
  records a count and not which sessions produced it.
- Is the comparison table's *"Only cards you wrote or approved"* meant to
  describe a configuration with `confirm_at` above the default?
- Will rejected lessons be fed back to the miner, as the style synthesiser's
  slug check partly does?
- Will the memory benchmark's fixtures and harness be published so the table
  recomputes?

## Appendix: File Index

- **Storage and schema:** `internal/knowledge/card.go`, `parse.go`,
  `render.go`, `update.go`, `commit.go`; `internal/store/store.go`, `cards.go`,
  `injections.go`, `stats.go`; `internal/indexer/indexer.go`.
- **Retrieval and packing:** `internal/retrieve/retrieve.go`, `scope.go`,
  `gate.go`, `fuse.go`; `internal/pack/pack.go`.
- **Hooks:** `internal/hook/hook.go`, `handlers.go`; `internal/cli/init.go`.
- **Write path and lifecycle:** `internal/mcpserver/tools.go`;
  `internal/learn/mine/mine.go`, `cards.go`, `dedup.go`, `janitor.go`,
  `prompt.go`; `internal/carddedup/carddedup.go`;
  `internal/learn/style/synth.go`; `internal/learn/patterns/mine.go`;
  `internal/learn/transcript/windows.go`, `redact.go`; `internal/learn/learn.go`.
- **Review and console:** `internal/cli/review.go`, `card.go`;
  `internal/serve/serve.go`, `api.go`, `git.go`.
- **Tests and evals:** `internal/retrieve/retrieve_test.go`,
  `internal/evalrun/evalrun_test.go`, `eval/suite.yaml`,
  `internal/learn/mine/mine_test.go`, `internal/hook/hotpath_deps_test.go`.
- **Not read closely:** the importer's merge prompts, `culi gen` beyond its
  card status, Codex rollout recovery, the console front end.

### Recorded searches

Run at the tree root of the pinned checkout. Each was paired with a control the
same pattern should hit.

- `git grep -n -E 'CREATE (VIRTUAL )?TABLE' -- '*.go' ':!*_test.go'` — seven tables, `cards`, `cards_fts`, `embeddings`, `injections`, `session_state`, `card_stats`, `meta`; no mutation event table.
- `git grep -n -i -E 'tombstone|blocklist|denylist|rejected_' -- '*.go'` — no match; control `git grep -c -i 'retired' -- '*.go'` matches in many files.
- `git grep -n -i -E 'valid_from|valid_to|valid_at|invalid_at|event_time|occurred_at|validfrom' -- '*.go'` — no match; control `git grep -c -i -E 'updated_at' -- '*.go'` matches.
- `git grep -n -i -E 'isatty|isterminal|term\.Is' -- '*.go'` — no match; control `git grep -c -E 'os\.Stdin' -- '*.go'` matches `internal/cli/review.go`.
- `git grep -n -E 'Evidence' -- internal/learn/mine ':!*_test.go'` — the struct field, the confirm test at `cards.go:34` and two body appends; no comparison with transcript text.
- `git grep -n -E 'Reject\(' -- '*_test.go'` — no match; control `git grep -n -E 'Reject\(' -- '*.go'` finds the definition and three callers.
- `git grep -n -E 'mcp.AddTool' -- internal/mcpserver` — three registrations, `search_context`, `expand_card`, `save_lesson`.
- `git ls-files | grep -i bench` — `internal/retrieve/bench_test.go` and `scripts/bench-hook.py`; `git grep -l -i -E 'inverr|logx'` finds only `docs/comparison.md` and a transcript test, so the benchmark fixtures are not committed.
- `git ls-files | grep -c -E '_test\.go$'` — 65.
- `git grep -n -E 'DELETE FROM card_stats' -- '*.go'` — no match; control `git grep -c -E 'DELETE FROM' -- '*.go' ':!*_test.go'` matches in `internal/store/cards.go` and `internal/store/injections.go`.

## History

**2026-12-15** — [`9296c6185e60d0572789f5428983075093cfa854`](https://github.com/hung12ct/culi/commit/9296c6185e60d0572789f5428983075093cfa854) — first report, at the merge of pull request 20 extending the benchmark docs, six commits past v0.8.1, dated 4 November 2026. Three marks: `trust_state`, `scope_enforced` and `negative_eval`; `human_review` withheld because the miner confirms its own candidates ([section 9](#9-reliability-safety-and-trust)). Screening found a Makefile and a `CLAUDE.md`, read as data, and no SECURITY.md. Read only with `git grep`, `sed` and `git log`; nothing installed, built or run.

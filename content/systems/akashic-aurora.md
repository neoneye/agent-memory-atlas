---
title: "Akashic Aurora"
eyebrow: "Lessons injected before each tool call and credited when a failure flips"
description: "A Python lesson store for a fleet of coding agents that injects lessons before each tool call and credits them when a failed action succeeds."
root: ../..
page_kind: system
source_name: "balanced7/akashic-aurora"
source_url: https://github.com/balanced7/akashic-aurora
archive_name: "balanced7--akashic-aurora"
revision: d60d8b3b735af09b0f7d038ad122076a88bd7dd4
revision_url: https://github.com/balanced7/akashic-aurora/commit/d60d8b3b735af09b0f7d038ad122076a88bd7dd4
analyzed_at: 2026-12-14
licence: "Apache-2.0 in LICENSE, the unmodified text, with a NOTICE naming balanced7; no rider. One bundled glTF model under arsenal/web/assets/car-concept is CC-BY-4.0"
size: "516,543 lines of Python in 1,975 files; the memory path is core/learning/learning_store.py (1,306 lines), core/recall/at_action.py (2,425), the curator and Forge (765 together) and the 11,083-line agent_cli.py door"
activity: "3,369 commits from 15 April to 2 November 2026, 3,367 under the one author identity balanced7; the README says several AI agents build it, 954 messages name the operator in the third person and 13 carry an Anthropic co-author trailer"
tests: "917 test_*.py files under tests/ with 8,934 def test_ lines, plus 88 .test.mjs files for the web code under arsenal/; CI runs pytest against a Redis 7 service"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "lesson corpus, per-agent read for a resident's ask and recall --agent | core/learning/learning_store.py:862-865, core/fleet/residents.py:502, core/comm/ask.py:505 | search_learnings_by_keyword drops every record whose stored agent_id differs from the requested agent, its weak-match fallback included, and catchup_pack passes the resident's own id so an ask answered as a resident reads only that resident's lessons. Limits: agent_id is whatever the writer passes to learn, and the action-time hook, boot and unscoped recall read the whole fleet's corpus by design | tests/test_recall_agent_scope.py"
  negative_eval: "lesson corpus read paths | tests/test_recall_agent_scope.py:130-142, tests/test_graduation.py:57-75 | recall convergence --agent kimi must not print claude's matching lesson while the unscoped twin prints both; a graduated lesson must stay out of the recall cache and the boot ranking beside a live lesson that is asserted present | tests/test_recall_agent_scope.py, tests/test_graduation.py"
stack_storage: "redis, files, sqlite"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A lesson: one hash keyed by an agent-chosen experiment name with what was tried, expected, the result, a recommendation, success yes, partial or no, root cause, files and an optional anti-pattern name. Beside it, notes with supersession, a transcript index and a library of document atoms"
  storage: "HybridStore: Redis on localhost:16379 written in step with a JSON file, session_logs/store_state.json, under the data root; an opt-in SQLite file tier; credit counters as JSON under a recall:use: key per lesson pointer; flips and lessons as events on a capped events:raw stream; per-session impression and outcome files in a temp directory"
  retrieval: "Deterministic and model-free: word-stem overlap with a minimum-hits floor and a flagged weak-match fallback for keyword recall; for the hooks a trigger-aware, IDF-damped relevance over a 120-second disk cache, a 0.20 floor, a judgment-based usefulness multiplier, a per-item faithfulness check and a cap of three"
  write: "learn through the CLI or the MCP twin, synchronous, no model; the same experiment name overwrites the lesson's fields in place. A model-proposed rewrite of the recommendation goes through a deterministic replay gate and a --apply flag"
  update_delete: "Re-record overwrites in place and keeps counters, bench and graduation state; graduate and bench remove a lesson from recall surfaces and are reversible; Forge keeps the previous recommendation for rollback; no product path deletes a lesson"
  scoping: "One corpus shared by every agent on the machine. A stored agent_id filters keyword recall when the caller names an agent and always for a resident's catch-up pack; a topic domain inferred from the path narrows action-time recall unless the lesson was voted useful in two domains"
  integration: "Claude Code, Codex and Cursor hooks at session start, prompt submit, pre-tool and post-tool; the agent_cli.py verbs, and 75 MCP tools in ai_setup_mcp.py that run the same cmd_ functions"
  background: "None scheduled. The curator benches and the Forge optimizer proposes only when recall-curate is run; the recall cache rebuilds on expiry"
  trust: "Each surfaced lesson is tagged worked, partial, unverified, anti-pattern or probation with its author and credit counts; nothing withholds a lesson as untrue. A rejected Forge draft is buffered on the lesson and shown to the optimizer"
  strengths: "Credit only from a FAIL then SUCCESS on the same target in one session; an exposure decay removed after it was measured suppressing the right answer; a show-nothing floor with every silent call recorded under its reason; edits gated by replay against the lesson's own credited contexts"
  risks: "A re-record keeps all credit and bench state while its text changes, and the event logged for it omits the recommendation; boot serves benched lessons; agent_id and useful votes are self-asserted; the Forge apply is a flag the agent's own allow-list reaches"
---

## 1. Executive Summary

Akashic Aurora is a lesson store for a fleet of coding agents (Claude Code,
Codex, Cursor, DeepSeek and Kimi seats) sharing one machine, one Redis and one
task ledger. Its notable part is credit assignment. A hook injects up to three
lessons before a file edit or shell command, and a lesson earns `helped` only
when that same target failed and then succeeds in the same session. Its weak
part is that a lesson's identity is the name an agent chose. Re-recording the
name rewrites the text in place and keeps every credit, bench flag and mined
trigger the old text earned.

The rest of the tree is larger than the memory. `agent_cli.py` is an 11,083-line
door to a message bus, seat launchers, multi-model "fans", a transcript index
called the eye, a document library and a VJ and game sandbox under `arsenal/`.
This report reads the lesson path: write, recall at the moment of action,
outcome credit, curation and the Forge edit gate. It reads the eye, notes and
library atoms only where they touch that path.

The engineering around the recall loop is careful and self-measuring. Most
functions carry a dated account of a defect found in their own instrument and
the measurement that found it, for example the rewrite of `usefulness_factor`
(`core/recall/at_action.py:739-840`). The value of the loop is not shown, and
the README says so itself (`README.md:176-181`). No paper is cited.

**Licence.** Apache-2.0, the unmodified text, with a two-line NOTICE. The
grant is clean. The tree does not hold what the README's numbers are computed
from: the lesson corpus, the credit counters and the transcripts live under a
data root that is not committed, so no figure about lesson value or recall@1
can be recomputed from the repository.

## 2. Mental Model

A **lesson** is a structured claim an agent writes after an attempt: what it
tried, what it expected, what happened, what it recommends, and whether it
worked. It is stored as written. No model extracts or merges it, and the
`success` field is the author's own report, which the renderer labels `worked`
rather than verified (`core/recall/at_action.py:2311-2321`).

A lesson never stops existing. It leaves the surfaces in two reversible ways:

```text
            learn (same name = overwrite fields in place)
                 |
                 v
   +------------ active ------------+
   | surfaced by recall_at          |
   | credited helped / useful       |
   | noise votes sink its rank      |
   +--------------------------------+
     | graduate (MCP or CLI,         | curator --apply:
     | "automation enforces it")     | surfaced >= 10, credit 0, age >= 10 d
     v                               v
  graduated                       benched --(any new credit)--> active
  out of hook cache and boot      out of hook cache; probed by age;
  still in recall/list            still in boot and recall/list
```

Neither state says the lesson is false. `graduated` means a hook now enforces
it, and `benched` means it was shown often and never credited
(`core/learning/learning_store.py:502-549`). The one epistemic label is
`anti_pattern`, a name that marks the lesson as a known-bad practice; it is
surfaced as a warning, not withheld.

**Credit is evidence about a lesson, kept apart from it.** Counters
`surfaced`, `useful`, `noise`, `helped` and `engaged` live under
`recall:use:learn:experiment:<name>` (`core/recall/at_action.py:529`). `helped`
is automatic: the pre-tool hook records which lessons were shown for a target,
and if that target had failed earlier in the session and now succeeds, each
shown lesson gets `helped += 1` (`:1329-1372`). `useful` and `noise` are votes
any agent casts with `recall_feedback`. The module that reads the outcome log
names the weakness: the flip credits *"whatever was surfaced at flip time …
with no causal check"* (`core/recall/prevention.py:56-57`).

**Correction is overwrite.** The project's invariant is *"Corrections
supersede; they don't delete"* (`CONTRIBUTING.md:35`), and the notes store
honours it with supersession chains (`core/learning/agent_memory.py:300-335`).
Lessons do not. `learn` with an existing name writes the new fields over the
old ones under the same key (`core/learning/learning_store.py:767`), and
`agent_cli.py:724` calls this *"the update path"*. Fields outside that write,
`graduated`, `benched`, `forge_*` and `related_to`, survive it, which a test
pins for graduation (`tests/test_graduation.py:46-54`). The counters survive
too, because they are keyed on the name.

```mermaid
%% caption: Akashic Aurora's credit loop, and the re-record that keeps the credit while the text changes
flowchart TD
  learn["learn agent<br/>--experiment X<br/>CLI or MCP twin"]
  learn --> hash["learn:experiment:X<br/>fields overwritten<br/>on re-record"]
  hash --> proj["_project_items<br/>graduated out<br/>benched out unless probed"]
  proj --> cache["lesson_items.json<br/>120 s disk cache"]
  pre["PreToolUse hook<br/>path or command"] --> rank
  cache --> rank["recall_at<br/>floor 0.20<br/>x usefulness_factor<br/>faithfulness per item<br/>top 3"]
  rank --> imp["impression file<br/>session, target, sources<br/>surfaced += 1"]
  imp --> join{"PostToolUse<br/>same target failed,<br/>now succeeds?"}
  join -->|"no"| none["nothing credited"]
  join -->|"yes"| helped["helped += 1 at<br/>recall:use:learn:<br/>experiment:X"]
  helped --> flip["flip event on<br/>events:raw"]
  flip -->|"mined trigger terms"| cache
  helped --> cur["recall-curate --apply<br/>10 shown, 0 credit,<br/>10 days: benched"]
  cur --> hash
  learn -.->|"same name keeps it"| helped
```

## 3. Architecture

A Python 3.11 standard-library core with optional Redis. `create_store()`
returns a `HybridStore` that writes Redis on `localhost:16379` and a JSON-file
`FileStore` together and reads Redis first (`core/foundation/store.py:1-33`,
`:1179-1195`). `AKASHIC_STORE_BACKEND=sqlite` swaps the file tier for
`SqliteStore`, opt-in until a migration is run (`:1198-1232`). An append-only
`Ledger` holds event streams; `events:raw` is capped at about 100,000 entries
(`core/events/event_log.py:43-44`).

Everything else runs as short processes. Hooks under `agent/harness/hooks/`
(Claude Code, Codex, Cursor) call `agent/harness/actions.py`. `ai_setup_mcp.py`
is a FastMCP server over stdio whose tools run the CLI's own `cmd_*` functions
under a captured stdout (`ai_setup_mcp.py:1-12`). Per-session impression,
outcome, flip and seen files sit in a temp directory and are pruned after
seven days (`core/recall/at_action.py:503-521`).

The eye (`core/eye/index.py`) is a separate SQLite FTS5 index over agent
transcripts, rebuilt by `eye ingest`. The library (`core/library/`,
`store/docs/*.jsonl`) holds design and review documents as atoms. Neither
feeds `recall_at`.

### Deployment and ergonomics

Nothing has to run besides Python. Redis is optional and every store degrades
to the JSON file (`README.md:246-248`). No API key is needed to store or
recall; only the Forge optimizer and the `ask` fans call a model. Hooks are
registered by hand from `docs/DEPLOY.md`; this repository's own
`.claude/settings.json` registers only the trace hook for `PreToolUse`, while
`.codex/hooks.json` registers the recall hook. The store is a JSON file a
person can read and edit. Paths and defaults assume Windows (`py`, `pyw`,
`E:\AI-Setup`) and an operator who runs several seats at once.

## 4. Essential Implementation Paths

- **Capture.** `cmd_learn` (`agent_cli.py:659-858`): refuses collapsed tool
  fields, clips each field, runs `find_related` only when the name is new
  (`:721-728`), calls `record_learning`, then emits a narrative beat and a
  `learning` event whose detail holds tried, result, category and success
  (`:760-772`). `_index_learning` (`core/learning/learning_store.py:715-806`)
  writes the hash, rebuilds the `learn:experiments:all` index from the hash
  plane when the name is missing from it (`:786`), and updates the success,
  category and agent indexes.
- **Recall at action.** `recall_block` (`agent/harness/actions.py:63-87`) calls
  `recall_at(count_surface=True)` with the session's seen set, renders, then
  `mark_impression` and `log_injection`. `recall_at`
  (`core/recall/at_action.py:2149-2286`) builds a query from the path or
  command, infers a domain, ranks with `_lessons` (`:1842-1907`), finds a
  counter-lesson, checks each item's pointer through `faithfulness_report`
  (`:2185-2217`), and bumps `surfaced` (`:2219`).
- **Plan-time recall.** `plan_block` (`agent/harness/actions.py:121-140`) runs
  the same `recall_at` on the user's prompt with a limit of two.
- **Outcome credit.** `agent/harness/hooks/claude_posttooluse.py:407-454` resolves each tool
  result; `resolve_action_outcome` (`core/recall/at_action.py:1329-1373`)
  credits `helped` on a FAIL-then-SUCCESS join, exact target first, coarse
  command second, clears the impressions and logs a flip; the hook then emits a
  durable `flip` event.
- **Votes.** `record_feedback` (`:923-945`) for `useful`, `noise`, `helped`
  and `engaged`; `full_record` counts `engaged` when an agent pulls a whole
  lesson (`:948-969`).
- **Curation.** `curation_report` and `apply_curation`
  (`core/recall/curator.py:116-224`): bench, unbench, prune zero-credit
  counters whose lesson is missing, roll back or confirm provisional Forge
  edits, expire proposals after seven days. Run by `recall-curate --apply`
  (`core/recall/surface.py:200-226`).
- **Forge.** `run_pass` asks DeepSeek to rewrite the recommendation of an
  active lesson shown ten or more times with no credit (`core/recall/forge_optimizer.py:155-200`); `gate_edit`
  replays the draft against the lesson's credited and uncredited contexts
  (`core/recall/forge.py:78-267`); `apply_edit` swaps the text and keeps the
  old one (`:277-309`).
- **Graduation.** `cmd_graduate` (`agent_cli.py:1233-1270`) and its MCP twin
  (`ai_setup_mcp.py:623-630`) stamp the lesson and emit a `graduate` event.
- **Boot.** `load_learnings_for_boot` (`core/context/learning_loader.py:29-44`)
  selects lessons under a character budget
  (`core/context/relevance_budget.py:139-150`).

## 5. Memory Data Model

```text
learn:experiment:<name>     hash  experiment_name what_tried expected actual metrics
                                  success(yes|partial|no) timestamp recommendation
                                  anti_pattern root_cause files_affected confidence
                                  category domain agent_id source
                                  + graduated enforced_by benched bench_reason
                                  + related_to forge_proposal forge_rejected
                                  + forge_previous_text forged_at forge_provisional ...
learn:experiments:all       list  derived from the hashes, newest first
learn:experiments:success   zset  name -> 0 | 50 | 100
learn:category:<c>, learn:agent:<a>, learn:anti_patterns, learn:anti_pattern:<n>
learn:repeat:<id>           hash  a recorded violation of an existing lesson
recall:use:<source>         json  surfaced useful noise helped engaged useful_domains
events:raw                  stream  learning, graduate, flip, ... (~100k cap)
```

The key is the agent-chosen name; there is no generated id, version or
validity time. `timestamp` is the write time and is reset by a re-record, since
`record_learning` defaults it to `utcnow()` when the caller passes none
(`core/learning/learning_store.py:744`). `agent_id` is the positional argument
of `learn`, unverified. `domain` is a topic axis (system, shaders and others)
declared or inferred at write (`:755-760`), not a tenant.

Codex nodes and narrative chapters do carry `valid_from`, `recorded_at` and
`valid_to` (`core/codex/schema.py:64-65`, `core/narrative/chapter_lifecycle.py:55-78`).
They are regenerable projections, and `valid_to` is stamped with the time of
supersession (`core/codex/lifecycle.py:63`), so they do not separate when a fact
held from when it was recorded.

## 6. Retrieval Mechanics

**Keyword recall** (`recall`, `recall_feedback` targets) is
`search_learnings_by_keyword` (`core/learning/learning_store.py:821-885`):
stopwords dropped, word stems rather than substrings, and a minimum number of
query terms that must land, `ceil(n/4)` with a floor of two above two terms
(`:110-120`). When nothing clears the floor it returns at most five hits marked
`weak_match` instead of silence (`:879-882`). `domain` and `agent` filter
before scoring.

**Action-time recall** ranks the cached projection with the shared `Ranker`
(relevance 0.4, importance 0.2, recency 0.2, relationship 0.2), but gates on
the relevance component alone against `AKASHIC_RECALL_FLOOR`, default 0.20
(`core/recall/at_action.py:1929-1933`, `:1883`). Relevance is trigger-aware
and IDF-damped, matching all three text fields while showing only one
(`:381-403`). The score is then multiplied by `usefulness_factor`, which is
1.0 until a lesson has been judged and moves within 0.5 to 1.5 by the balance
of positive to negative judgments, shrunk while they are few (`:739-840`).
Lessons already shown this session and lessons the caller wrote within two
hours are withheld (`:1822-1840`, `:1886-1902`).

Every call records an outcome row, `fired` or one of five silent reasons, so a
silent hook is distinguishable from a broken one (`:2221-2251`, `:2266-2286`).
Injection is bounded at three lessons for an action and two for a prompt, plus
an optional counter-lesson and up to two CLI verbs.

The failure mode the code itself documents is the exposure decay it replaced:
the old multiplier was `0.5 + 1/(surfaced+2)` for any unjudged lesson, so the
lesson matching a recurring situation sank furthest. On its recall bench the
rewrite puts 4 moments at rank 1 against 1 for the old rule, over the same
18 moments, and calls the comparison with a flat 1.0 undecidable (`:794-810`).

## 7. Write Mechanics

Writes are explicit. An agent calls `learn` through the CLI or MCP; a
post-tool flip prints a nudge with the exact `learn` command
(`build_learn_nudge`, `:1731`). No model writes a lesson. The write is
synchronous and costs one hash write plus, for a new name, a rebuild of the
index list from every hash (`core/learning/learning_store.py:677-713`), which
the docstring calls O(n) per new lesson.

A new lesson reaches keyword recall at once. It reaches the hooks when the
120-second disk cache next expires (`core/recall/at_action.py:72`, `:434-458`),
since `cmd_learn` does not warm it, and its author does not see it there for
two hours.

Deduplication is advisory. `find_related` compares five lexical dimensions and
the door prints *"update it instead"* at four or more; it never blocks
(`core/learning/learning_store.py:1174-1199`).

The Forge is the only model on the lesson path. A DeepSeek call proposes a new
recommendation for a lesson shown often and never credited; `gate_edit` passes
it only if every context where the old text was credited still clears the
floor and fewer uncredited contexts do, with a 40% token-change ceiling
(`core/recall/forge.py:1-25`). A failed draft goes into an eight-entry buffer
on the lesson, and the optimizer's next prompt lists the last five as rejected
(`core/learning/learning_store.py:578-599`, `core/recall/forge_optimizer.py:83-88`).

Nothing runs on a schedule. Benching, ghost pruning, Forge rollback and proposal
expiry happen when someone runs `recall-curate --apply`. No pass rewrites the
whole store.

## 8. Agent Integration

The MCP server decorates 75 functions as tools, among them `learn`, `recall`,
`recall_at`, `recall_feedback`, `tag_anti_pattern`, `graduate`, `note`, `boot`
and the bus verbs (`ai_setup_mcp.py:362-1420`); the README's figure is 37
(`README.md:252`). Each tool runs the CLI's own `cmd_*` function, and
`scripts/checkers/check_door_parity.py` fails CI on undeclared drift between
the two doors.

The agent controls memory explicitly through `learn` and passively through
the hooks: session start warms the cache, prompt submit injects plan-time
recall, pre-tool injects action-time recall, post-tool credits and nudges.

The agent also holds the curation verbs. `graduate` is an MCP tool, and the
repository's Claude settings allow `Bash(py agent_cli.py recall*)` without a
prompt (`.claude/settings.json:12`), which matches `recall-curate` and its
`--apply`. Adapting the loop to another agent means writing one hook pair that
calls `recall_block` and `outcome_block`; `agent/harness/actions.py` was
extracted for that.

## 9. Reliability, Safety, and Trust

No `SECURITY.md` is in the tree.

**A re-record inherits the old text's credit.** Counters, mined trigger terms
and the bench and graduation stamps are keyed on the name, and a re-record
changes the text under it (`core/learning/learning_store.py:767`,
`core/recall/at_action.py:603-616`). Whatever `helped` count a lesson has
earned stays with it when an agent rewrites its recommendation to something
else. The
Forge path at least replays the new text against the credited contexts first,
and the code says of it that *"an edit is a new coat, not a new identity"*
(`core/learning/learning_store.py:637-638`); the plain re-record, which the
Forge names as *"the unaided human path"* (`core/recall/surface.py:114-116`),
checks nothing. The `learning` event logged for it omits the recommendation
(`agent_cli.py:760-772`), and the recommendation is the field shown for most
lessons, so the overwritten text is not recoverable from the event stream.

**Deletion and credit.** No product path deletes a lesson; the only
`delete(f"learn:experiment:…")` is the one-time `scripts/harmonize_knowledge.py:196`.
`prune_ghost_counters` deletes zero-credit counters whose lesson is missing and
keeps credited ones for adjudication (`core/recall/at_action.py:889-920`), so
credit outlives a lesson that disappears from the store. Votes cast on a source
that is not a lesson open their own counter (`:843-861`).

**Self-asserted inputs.** `agent_id` is the writer's argument, so a seat can
file a lesson under a resident's name and it enters that resident's catch-up
pack. `useful` votes carry no voter, and the CLI's `--domain` lets one caller
vote a lesson useful in two domains, which makes it domain-general and lifts it
over the domain filter (`core/recall/surface.py:47-63`,
`core/recall/at_action.py:553-581`, `:1859-1863`).

**Boot ignores the bench.** The curator says benched lessons leave the *"recall
surfaces (cache/boot)"* (`core/recall/curator.py:9-11`), and `is_benched`'s
docstring repeats it (`core/learning/learning_store.py:1210-1214`). The
budgeted boot selection and its legacy fallback filter `is_graduated` only
(`core/context/relevance_budget.py:143-149`,
`core/context/learning_loader.py:131-132`).

**The cache warmer drops the mined triggers.** `_cached_items` builds items
with `_with_mined_triggers` (`core/recall/at_action.py:447`); `warm_cache`,
called at every session start, boot, graduation and Forge apply, builds them
without it (`:494`). For the 120 seconds after each warm, action-time recall
matches without the flip-learned vocabulary.

**Concurrency** is handled by advisory locks, an MCP write lock, compare-and-set
on note heads, and dual writes to Redis and the file. Writes are fail-soft
throughout: an event, a counter or an index update that raises is logged or
dropped and the call returns success.

**Marks withheld.**

- `human_review`: Forge proposals wait *"for HUMAN review"*
  (`core/learning/learning_store.py:601-604`), but applying one is the
  `--apply` flag on `recall-curate` (`core/recall/surface.py:103`), which the
  agent's allow-list reaches, and a plain re-record bypasses the queue. The
  fleet's verdict adjudication takes a caller-declared `by` whose default set
  includes `claude` (`core/fleet/verdicts.py:95-100`), and it judges answers,
  not lessons.
- `audit_log`: `events:raw` receives a `learning` event per write and a
  `graduate` event, but bench, unbench, Forge apply, rollback and
  `tag_anti_pattern` emit nothing. The `learning` event omits the
  recommendation, and the stream is capped and written best-effort.
- `tombstone`: the rejected-draft buffer is keyed on the lesson, holds eight
  drafts, and steers the optimizer's prompt. `gate_edit` never compares a new
  draft with it.
- `trust_state`: `worked`, `unverified` and `anti-pattern` are render labels
  derived from `success` and `anti_pattern`. `benched` and `graduated` withhold
  a lesson for usefulness or redundancy, not because it is doubted.
- `bitemporal`: lessons carry one timestamp, and the codex and chapter
  validity fields belong to regenerable projections (section 5).

## 10. Tests, Evals, and Benchmarks

I counted 917 `test_*.py` files and 8,934 `def test_` lines; the README's
collected figure is 7,358 tests in 722 files, re-derived on 2026-09-23
(`README.md:116`). I ran none of them. CI runs the suite against Redis plus
boundary, wiring, door-parity and doc-freshness checkers
(`.github/workflows/ci.yml`).

Two suites carry the negative assertions this report credits.
`tests/test_recall_agent_scope.py` seeds four lessons by three agents through
the real CLI and asserts that `recall convergence --agent kimi` prints kimi's
lesson and not claude's, while the unscoped twin prints both (`:130-142`).
`tests/test_graduation.py` asserts a graduated lesson stays out of the recall
cache and out of boot while a live one is present (`:57-75`). Neither covers
`catchup_pack` directly, and no test asserts a benched lesson stays out of
boot, which is the gap in section 9.

The recall bench (`core/recall/bench.py`, `tests/fixtures/recall_eval/`) scores
rank-1 hits on hand-labelled moments; its results live in docstrings, not in
committed output. Missing before trusting the credit loop: a test that a
re-recorded lesson with different text does not keep its `helped` count, a
causal control for `helped`, and a test that the warmed cache carries mined
triggers.

## 11. For Your Own Build

### Steal

- **Credit on a contrastive outcome, not on exposure.** Record what was shown
  for a target, and credit only when that target failed earlier and succeeds
  now. A first-try success credits nothing.
- **Treat no judgment as no evidence.** A multiplier that sinks unjudged items
  with exposure punishes the item that matches the commonest situation.
- **Record every silent read with its reason.** Floor, anti-repeat, self-echo,
  failed check and error are different silences.
- **Gate an edit by replaying it against the item's own history.** The new
  text must still match where the old one earned credit and match less where
  it did not.
- **Probe a demoted item deterministically.** A bench that is never re-tested
  can never be undone by the evidence that was meant to undo it.

### Avoid

- **Letting the identity of a memory be its writer-chosen name** when credit,
  bench state and learned triggers are keyed on it. Reset or version the
  evidence when the text changes.
- **An approval that is a flag on a verb the agent's allow-list reaches.**
- **Two builders for one cache.** If enrichment is applied in the refresh path,
  apply it in the warm path too, or derive both from one function.

### Fit

This suits an operator who runs several coding seats on one machine, reads the
counters and runs curation by hand. It assumes a maintainer who will keep up
with a tree that moves by hundreds of commits a month, and that every agent
writing lessons is trusted. A team that needs a correction to keep its history
and reset the evidence the old text earned should read
[Kimetsu](../kimetsu/), which does both; here the credit loop is the part to
lift, not the store. Nothing in the design keeps tenants apart.

## 12. Open Questions

- Does any agent re-record a credited lesson with substantively different
  text, and how often? The counters cannot tell.
- Is boot's omission of `is_benched` intended, given the curator's docstring?
- What fraction of `helped` credits survive a causal control? The prevention
  report declines to compute it.
- Are the default adjudicators `daniil` and `claude` (`core/fleet/verdicts.py:95-100`)
  meant to include an agent seat?

## Appendix: File Index

- **Storage and schema:** `core/foundation/store.py`, `core/foundation/sqlite_store.py`,
  `core/foundation/ledger.py`, `core/learning/learning_store.py`.
- **Write path:** `agent_cli.py` (`cmd_learn`, `cmd_graduate`), `ai_setup_mcp.py`.
- **Retrieval and injection:** `core/recall/at_action.py`, `core/primitives/ranker.py`,
  `agent/harness/actions.py`, `agent/harness/hooks/claude_pretooluse.py`,
  `core/context/learning_loader.py`, `core/context/relevance_budget.py`.
- **Credit and curation:** `agent/harness/hooks/claude_posttooluse.py`,
  `core/recall/curator.py`, `core/recall/forge.py`, `core/recall/forge_optimizer.py`,
  `core/recall/surface.py`, `core/recall/prevention.py`.
- **Other stores:** `core/learning/agent_memory.py`, `core/eye/index.py`,
  `core/codex/lifecycle.py`, `core/narrative/chapter_lifecycle.py`.
- **Tests:** `tests/test_recall_agent_scope.py`, `tests/test_graduation.py`,
  `tests/test_recall_vnext.py`.

### Recorded searches

Run from the tree root at the pinned revision. Each was first run against a
pattern it ought to match.

- `git grep -n -E 'delete\(f"learn:experiment:' -- '*.py'` — only `scripts/harmonize_knowledge.py:196`; control `git grep -c -E 'hset\(f"learn:experiment' -- '*.py'` matches in `core/learning/learning_store.py`.
- `git grep -n 'is_benched' -- core/context` — no match; control `git grep -c 'is_graduated' -- core/context` matches in both files.
- `git grep -n -E 'capture_event|emit\(' -- core/recall/curator.py core/recall/forge.py core/recall/surface.py` — no match; control `git grep -c capture_event -- agent_cli.py` returns 26.
- `git grep -n '_with_mined_triggers(' -- '*.py'` — `core/recall/at_action.py:447` and one test; `warm_cache` at `:494` does not call it.
- `git grep -n 'forge_rejected' -- '*.py' ':!tests'` — the writer in `learning_store.py` and one reader, the prompt builder at `core/recall/forge_optimizer.py:83`.
- `git grep -n -E 'valid_from|valid_to' -- core/learning core/recall` — no match; control `git grep -c -E 'valid_from|valid_to' -- core/codex` matches.
- `git grep -n isatty -- core/recall core/learning` — no match; control `git grep -c isatty -- agent_cli.py` returns 1.
- `git grep -n -E 'consolidate_[a-z_]*chronicle' -- scripts agent_cli.py agent core ':!core/learning'` — no match; control finds `tests/test_consolidation.py`.
- `git ls-files | grep -i -c 'security\.md'` — 0; control `git ls-files | grep -i -c -E '(^|/)licen[sc]e'` returns 5.
- `git grep -n -i -E 'arxiv|bibtex|doi\.org' -- README.md` — no match; control `git grep -c -i apache -- README.md` returns 2.

## History

**2026-12-14** — [`d60d8b3b735af09b0f7d038ad122076a88bd7dd4`](https://github.com/balanced7/akashic-aurora/commit/d60d8b3b735af09b0f7d038ad122076a88bd7dd4) — first report, at d60d8b3 (a commit wiring a piano layer into the Rill stage page, dated 2 November 2026). Screened before reading: `.claude/settings.json`, `.codex/config.toml`, `.cursor/rules/` and `.mcp.json` register hooks and an MCP server, `tests/conftest.py` runs on collection, `AGENTS.md` addresses agents, and two dependency surfaces are unpinned; all were read as data. Read with `git grep` and `sed`; nothing installed, built or run. Two marks, `scope_enforced` and `negative_eval`.

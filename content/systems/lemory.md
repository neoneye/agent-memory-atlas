---
title: "Lemory"
eyebrow: "A local context database over a Markdown vault whose AI-written notes can wait, unindexed, for a person"
description: "A local-first Python memory over a Markdown vault: hybrid search, typed agent fragments, and an opt-in queue that keeps AI-written notes unindexed until approved."
root: ../..
page_kind: system
source_name: "jwgo/lemory"
source_url: https://github.com/jwgo/lemory
archive_name: "jwgo--lemory"
revision: be9297d177895e4dbf0265eb779c3c8d806f6ab1
revision_url: https://github.com/jwgo/lemory/commit/be9297d177895e4dbf0265eb779c3c8d806f6ab1
analyzed_at: 2026-12-10
licence: "MIT in LICENSE, agreeing with pyproject.toml; no rider. Committed benchmark data carries its own terms, the namuwiki-derived sets CC BY-NC-SA 2.0 KR as their READMEs state"
size: "25,486 lines of Python in 78 modules under src/lemory, plus a React console under web/ shipped prebuilt in src/lemory/interfaces/console/dist; the memory write path is ingestion/memory.py (582 lines) and ingestion/fragments.py (319)"
activity: "325 commits from 8 July to 6 December 2026, 174 of them under the author name Claude, 128 ian.work and 22 jwgo; version 0.4.0, pinned at the merge of pull request 19"
tests: "694 pytest functions in 72 files under tests/, run by CI on Ubuntu with Python 3.11 to 3.13 and on Windows with 3.13; 186 Vitest cases in web/src"
capabilities: "human_review, negative_eval"
capability_evidence:
  human_review: "AI-written notes through save_memory, remember, reflect, the Claude Code SessionEnd hook and the chat save command | src/lemory/ingestion/memory.py:223-229, :471-490, src/lemory/ingestion/indexer.py:380-393, src/lemory/interfaces/mcp.py:269-271, src/lemory/interfaces/cli.py:858-866, src/lemory/interfaces/http.py:992-1000 | with memory_approval on, save_memory writes the note with lemory: false and lemory_pending: true; the indexer skips it, read_note and grep refuse it, and approve_memory strips both flags and re-indexes. The approve verb is on the CLI, the console and POST /memory/approve, and no MCP tool among the 23; save_memory drops both keys from caller meta (_RESERVED_FM, memory.py:96-102). Limits: memory_approval defaults to False (config.py:365-372); the same agent's append_note creates a new note with no pending flag (memory.py:291-296), capture files an indexed inbox note (brain/inbox.py:220-236), a belief re-remembered under an existing title is rewritten in place without re-queueing (fragments.py:117-122, :147-205), and consolidate and extract_skills write scene, persona and skill notes straight into the index, though only from notes already admitted | tests/test_ported_features.py:109-124, tests/test_agent_memory.py:47-57"
  negative_eval: "grep_notes and the line-read verb over the vault | src/lemory/retrieval/grep.py:468-492 | _opted_out and note_private refuse any note whose frontmatter says lemory: false, read from the live file so an opt-out holds before the next re-index; the pending queue rides on the same flag | tests/test_answer3_grep.py:80-92 marks one indexed customer note private and asserts the next grep returns exactly the earlier result set minus that note, and that reading it raises 404; tests/test_answer3_deep.py:147-156 asserts a private note's text reaches neither the sources nor any model prompt in the deep-ask loop; tests/test_ported_features.py:109-124 asserts a pending note is absent from search and first-ranked for the same query once approved"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A Markdown note in the user's vault. Agent writes add frontmatter: date, source, client, lemory_generated, and for typed fragments type (fact, decision, error, preference, procedure, relation, episode, belief), case, status, topic, anchor and a confidence on beliefs. Derived tiers are scene notes and one persona note"
  storage: "The vault's .md files are the source of truth; one SQLite file in WAL mode under .lemory or data_dir holds documents, chunks, FTS5, chunk vectors, links, entities, an embedding cache, a 1,000-row event log and meta; above a threshold an IVF-int8 numpy sidecar serves vector search"
  retrieval: "Hybrid search: CJK-bigram BM25 over FTS5, a vector arm, an optional morphology arm and a temporal leg fused by reciprocal rank at rrf_k, then title, recency and usage boosts and wikilink, mention and entity graph expansion; tag, folder, type, case, status, topic and date operators prefilter. recall is search with those operators; vault_context is a deterministic boot block"
  write: "MCP save_memory, remember, reflect, append_note, capture, anchor_note, consolidate_memory and extract_skills; a SessionEnd hook summarises a Claude Code transcript with an LLM; an OpenAI-compatible proxy logs each exchange as a session note; human edits in any editor are picked up by a file watcher"
  update_delete: "save_memory never overwrites and suffixes a clashing name; a near-duplicate is flagged possible_duplicate_of and linked, never merged; a belief under the same title is rewritten in place with the prior statement appended to a trail capped at 50; undo moves a Lemory-generated note to the vault's .trash; purge deletes only inside .trash; lemory: false removes a note from the index at the next sync"
  scoping: "One vault per process. type, case, status and topic are frontmatter operators the caller may pass to narrow a search, and default_scope is a configured operator string any query widens with scope:all; client is attribution only"
  integration: "MCP over stdio and Streamable HTTP with 23 tools, a REST API and web console on 127.0.0.1, a CLI, an OpenAI-compatible chat proxy that injects memory as a system message, a Claude Code SessionEnd hook, an Obsidian plugin, LangChain and LlamaIndex adapters and a JS client"
  background: "A file watcher re-indexes edits within seconds; optional auto_consolidate polls every minute and folds new fragments into scenes and the persona; first indexing runs in a background thread"
  trust: "An opt-in approval mode holds AI-written notes out of the index until a person approves them off the agent's tool surface; lemory: false is a per-note privacy exclusion every read surface honours; beliefs carry a 0 to 1 confidence; nothing marks a note as checked, doubted or rejected"
  strengths: "Plain Markdown a person can read and repair, with the index disposable; an approval queue the agent cannot clear and a privacy flag read from the live file on every surface; a trash guard keyed on a writer-owned marker; zero-LLM indexing and a measured hybrid retriever with a large committed benchmark tree"
  risks: "The approval queue is off by default and covers one family of writes, while append_note, capture and belief revision index at once; the event log is a 1,000-row ring buffer shared with searches; the December answer-accuracy figures were graded by a model and no per-question result is committed"
---

## 1. Executive Summary

Lemory is a local-first Python memory for AI agents over a folder of Markdown
notes, usually an Obsidian vault. Agents reach it through 23 MCP tools, a REST
API, a CLI and an OpenAI-compatible proxy. Its notable mechanism is an opt-in
approval mode: AI-written notes land as files but stay out of the index until
a person approves them, and the approve verb is not on the agent's tool
surface. The weakness is coverage. The mode is off by default, and the same
agent holds tools that write indexed notes with no queue at all.

Everything else is retrieval, and it is the bulk of the code. A Korean-aware
BM25 arm, a vector arm, a temporal leg and a link graph are fused by
reciprocal rank with no LLM at index time. The repository commits a large
benchmark tree, including harnesses run against other memory systems. Its
December answer-accuracy figures were produced by Claude Haiku answering and
Haiku grading as subagents, on the split the defaults were tuned on, with no
per-question output committed.

The vault is the source of truth and the SQLite index is derived, so a person
corrects memory by editing a file. Nothing in the store says whether a note is
true. A contradiction detector and a drift scanner report problems and leave
them to whoever reads the report.

## 2. Mental Model

**A memory is a Markdown note.** A person's own notes are memory as soon as
the watcher indexes them. An agent's notes are new files that `save_memory`
creates with `open(..., "x")`, stamped `lemory_generated: true`, and never
overwrites (`src/lemory/ingestion/memory.py:172-273`). Typed fragments are the
same notes with `type`, `case`, `status`, `topic` and `anchor` in frontmatter
(`src/lemory/ingestion/fragments.py:42-51`, `:80-137`).

**Nothing is extracted on write, and nothing is resolved.** Before the write,
`find_related_memories` compares the content with the index by cosine and
token overlap. It adds `related:` wikilinks and, above both thresholds,
`possible_duplicate_of:` (`src/lemory/ingestion/memory.py:116-155`). The old
note is untouched. The README states the policy as *"We link, you decide"*.

**A belief is the one fragment that changes in place.** `remember` with
`type="belief"` and a title already on disk rewrites that note. The new
statement goes on top, the confidence in frontmatter changes, and the old
statement, cut to 160 characters, is appended to a `## 변천` trail capped at 50
entries (`src/lemory/ingestion/fragments.py:117-122`, `:147-205`). Confidence
is a float the recall row returns; no read path filters on it.

**States, as far as the code has them.**

- *Indexed*: the default for any note.
- *Private*: `lemory: false` in frontmatter. The indexer drops the note and
  every read verb refuses it (`src/lemory/ingestion/indexer.py:380-393`,
  `src/lemory/retrieval/grep.py:468-492`).
- *Pending*: with `memory_approval` on, `save_memory` also writes `lemory: false`
  and `lemory_pending: true` (`src/lemory/ingestion/memory.py:223-229`). Pending
  is private plus a marker the queue lists.
- *Trashed*: moved to `<vault>/.trash` and dropped from the index; restorable.
- *Purged*: unlinked from `.trash`.

An `error` fragment also carries `open`, `resolved` or `blocked`. That is task
state, not belief state.

**How a memory stops being acted on.** A person edits or deletes the file, an
undo trashes it, or a newer note outranks it. The answer prompt tells the
model that *"the most recent note states the current fact"*
(`src/lemory/retrieval/answer.py:26-38`). Supersession is a ranking and a
prompt instruction, not a record.

```mermaid
%% caption: Lemory's approval queue holds one family of AI writes out of the index until a person approves; the same agent's other write tools index at once
flowchart TD
  agent["Agent's MCP tools:<br/>save_memory, remember,<br/>reflect; SessionEnd hook"]
  agent --> sm["save_memory<br/>new file, never overwrites,<br/>related and duplicate links"]
  sm --> gate{"memory_approval<br/>default off"}
  gate -->|"off"| idx["Index: FTS5, vectors,<br/>links in one SQLite file"]
  gate -->|"on"| pend["lemory: false<br/>lemory_pending: true"]
  pend --> hid["Indexer skips it;<br/>read_note and grep refuse"]
  hid --> person{"Person: CLI approve,<br/>console, or<br/>POST /memory/approve"}
  person -->|"approve"| strip["Both flags removed,<br/>note re-indexed"]
  strip --> idx
  person -->|"reject"| trash["Moved to .trash"]
  idx --> read["search_notes, recall,<br/>vault_context, proxy"]
  read ~~~ side
  side["Same agent, no queue:<br/>append_note new file,<br/>capture, belief revision"]
  side -->|"indexed at once"| idx
```

## 3. Architecture

One process, `lemory serve` or `lemory daemon start`, runs FastAPI, the
prebuilt console, MCP over Streamable HTTP at `/mcp`, the OpenAI-compatible
proxy at `/v1`, a file watcher and an optional consolidation thread.
`lemory mcp` is a separate stdio process over the same vault and SQLite file
(`docs/ARCHITECTURE.md`). Interfaces call only the `Engine` facade, and
`tests/test_architecture.py` fails the build on an import that skips it.

The store is the vault plus one SQLite file in WAL mode. Tables hold
documents with their parsed frontmatter, chunks with float32 vectors, an FTS5
table, links, entities, an embedding cache keyed on a hash of model, dimension,
task and text, usage hits, a 1,000-row `event_log` and `meta`
(`src/lemory/storage/sqlite_store.py:32-106`). Vector search is an exact numpy
scan below a threshold and an IVF index over int8 vectors with float32
rescoring above it (`src/lemory/storage/ann.py:1-20`,
`src/lemory/storage/sqlite_store.py:1087-1099`).

Providers are pluggable: a bundled Korean-tuned e5 embedder runs locally, and
Claude, Gemini, OpenAI-compatible servers or an on-device Gemma answer. With no
key, search, capture and imports still run and `ask` returns notes instead of
an answer.

### Deployment and ergonomics

- **What runs:** one Python process and one SQLite file beside the vault. No
  service, queue or vector database.
- **Offline:** search and indexing are fully local with the bundled embedder;
  lexical search starts before the model finishes downloading. Answers,
  the session hook's summary and LLM consolidation need a model, local or
  remote. Consolidation falls back to a deterministic digest without one.
- **API key:** not needed to store or search anything.
- **Install:** `pipx install` from the repository, then `lemory up <vault>`.
- **Repair by hand:** every memory is a Markdown file; deleting `.lemory/`
  and re-indexing rebuilds the store, losing the event log, usage counts,
  the trash map and the consolidation cursor.
- **Network:** the HTTP server binds 127.0.0.1, is tokenless for local
  clients, and refuses non-local clients unless `api_token` is set
  (`src/lemory/interfaces/http.py:243-258`).

## 4. Essential Implementation Paths

**Capture.** MCP `save_memory` and `remember` reach `Engine.remember_note` and
`fragments.remember`, both ending in `save_memory`
(`src/lemory/interfaces/mcp.py:364-430`, `src/lemory/engine.py:669-672`,
`:807-810`). `reflect` builds an `episode` fragment from summary, decisions,
resolved errors, next steps and touched notes, through the same path
(`src/lemory/ingestion/fragments.py:274-313`). The SessionEnd hook asks the
LLM for three to eight bullets and calls `remember_note`
(`src/lemory/interfaces/hooks.py:70-99`). `append_note`, `capture` and the
proxy's session log write their files directly
(`src/lemory/ingestion/memory.py:276-303`,
`src/lemory/brain/inbox.py:177-236`, `src/lemory/interfaces/proxy.py:76-92`).

**Indexing.** `Engine.index(paths=...)` re-indexes the written path
immediately. The indexer parses frontmatter, drops `lemory: false` notes and
deletes any earlier index entry for them, chunks, embeds through the cache and
writes FTS and links (`src/lemory/ingestion/indexer.py:370-400`).

**Retrieval.** `hybrid_search` and `_search_once` run the arms, fuse with
`rrf_fuse`, add title and recency boosts and expand over the link graph
(`src/lemory/retrieval/search.py:162-190`, `:352-420`, `:459`, `:1725`).
`recall` passes `type`, `case`, `topic` and `status` as frontmatter
prefilters and returns one row per note (`src/lemory/retrieval/recall.py:33-102`).

**Context assembly.** `context_block` builds the session boot text: stats,
persona, scene map, pinned anchors, open cases, recent notes, frequently hit
notes, hubs and tags, cut to `max_chars`
(`src/lemory/ingestion/memory.py:493-582`). The proxy injects that block and
four search hits as a system message after any client system message
(`src/lemory/interfaces/proxy.py:43-74`).

**Approve, undo, delete.** `list_pending` scans the vault reading 512 bytes per
file; `approve_memory` refuses a note without the pending marker, strips both
flags and re-indexes (`src/lemory/ingestion/memory.py:442-490`).
`trash_ai_note` refuses a note without `lemory_generated: true` unless the
console's own delete passes `human=True` (`:306-348`). `purge_note` unlinks
only inside `.trash` (`:424-435`).

**Consolidation.** `consolidate` collects typed fragments and digest bullets
newer than a stored cursor from the index, folds them into scene notes under a
count cap and updates one persona note, with an LLM or a deterministic
fallback (`src/lemory/ingestion/pyramid.py:115-155`, `:317-366`).

**Tests.** `tests/test_agent_memory.py`, `tests/test_ported_features.py`,
`tests/test_answer3_grep.py` and `tests/test_memory_write.py` cover the
write path, approval, privacy and fragments.

## 5. Memory Data Model

```text
note (Markdown file)        index (SQLite)
  frontmatter                 documents(path, title, content_hash, mtime,
    date, source, client                tags, frontmatter JSON, wikilinks)
    lemory_generated          chunks(doc_id, ord, heading, text, vec)
    lemory: false             chunks_fts, links(src, dst, kind, weight)
    lemory_pending            entities, entity_mentions
    type case status topic    embed_cache(key, vec)   note_hits
    anchor confidence         event_log(ts, kind, client, query, path, detail)
    related                   meta(trash_map, pyramid_cursor, ...)
    possible_duplicate_of
  body (+ ## 변천 trail for beliefs)
```

**Scope.** There is no user, tenant or agent key. One vault serves one
process. `case` groups fragments into a work thread and is a filter the
caller may pass; `search_notes` without operators sees every case.
`default_scope` applies a configured operator string to queries that carry
none, and `scope:all` in the query text lifts it
(`src/lemory/retrieval/search.py:76-82`, `:515-523`).

**Time.** `doc_date` picks one date per note: frontmatter `date`, `created`,
`day`, `updated` or `modified`, else a date in the filename, else mtime
(`src/lemory/retrieval/temporal.py:1-15`). Agent notes get the write day.
`indexed_at` records the index time. No field states when a fact held.

**Provenance.** `source`, `client` and `lemory_generated` are writer-owned:
`_RESERVED_FM` drops them from caller `meta` (`src/lemory/ingestion/memory.py:96-102`).
`remembered_at` records the fragment's write time. A belief's trail records
each prior statement and confidence change.

## 6. Retrieval Mechanics

Search is local and LLM-free on the default path. BM25 runs over Hangul
bigrams with typo repair; vectors come from the configured embedder; an
optional morphology arm and a temporal leg join the fusion when the query
asks about time (`src/lemory/retrieval/search.py:735-790`). Fusion is
reciprocal rank, with title, recency and usage boosts scaled to the fusion
constant (`:854-870`). Graph expansion follows wikilinks, unlinked mentions and
shared entities.

Query rewriting is rule-based: Korean and English recency words and explicit
ranges become boosts or windows, `after:` and `before:` become filters, and a
follow-up question carries the previous subject without an LLM
(`src/lemory/retrieval/temporal.py`, `src/lemory/retrieval/followup.py`). An
optional cross-encoder reranker ships off.

Agents choose retrieval through tools. `read_note` serves three tiers derived
at read time: one line, a heading skeleton, or the raw file
(`src/lemory/interfaces/mcp.py:248-283`). The answer path packs up to 40
chunks within a 40,000-character budget for a cloud model, and 8 chunks for
local models and verbatim questions, per the changelog's unreleased entry.

The failure mode the code addresses most directly is the stale fact with more
mentions than the new one. Recency and the answer prompt's "most recent
wins" rule carry it. Nothing on the read path knows that one note supersedes
another, so an undated human note can outrank a dated correction.

## 7. Write Mechanics

**Synchronous and cheap.** `save_memory` embeds the content for the
related-note pass, writes the file and re-indexes the one path before it
returns. With no embedder the pass is skipped. A memory is searchable when the
call returns, or after approval with the queue on. Over HTTP the MCP engine's
`index` is a no-op and the watcher picks the file up within seconds
(`src/lemory/interfaces/mcp.py:113-120`).

**Extraction exists in three opt-in places.** The SessionEnd hook summarises a
transcript of up to 60,000 characters with one LLM call. `lemory distill`
writes fact sheets with on-device Gemma. `extract_skills` asks an LLM to turn
a finished case into a skill note and expects most cases to fail its gate.

**Consolidation is incremental.** `consolidate` reads only fragments newer
than the cursor, so a pass costs in proportion to new material. Scene notes
are rewritten whole, capped at `scene_cap`, with the coldest scene absorbing
new groups once the cap is reached. The persona is capped at 2,000 characters.
`auto_consolidate` is off by default.

**Delete and correct.** An agent cannot delete. A person deletes through the
console, the undo button, or the file system. `lemory: false` removes a note
from the index at the next sync; `grep` and the line reader honour it before
that, reading the live file. The embedding cache is keyed on a hash of the
text and no code deletes from it, so a vector computed for a note later made
private or trashed stays in the SQLite file.

**Read-path cost.** `vault_context` is bounded to 2,400 characters by default.
The proxy inserts its block after the client's system messages and before the
conversation, and the block includes per-turn search hits, so the prefix after
the client's system prompt changes every turn.

## 8. Agent Integration

Twenty-three MCP tools carry read and write annotations. Reads:
`search_notes`, `grep_notes`, `ask_notes`, `recent_notes`, `read_note`,
`context_tree`, `list_notes`, `related_notes`, `vault_status`, `vault_context`,
`recall`, `resume_case`, `list_cases`, `suggest_links`, `today`. Writes:
`save_memory`, `remember`, `reflect`, `append_note`, `capture`, `anchor_note`,
`consolidate_memory`, `extract_skills`. None approves, trashes, edits or
deletes (`src/lemory/interfaces/mcp.py:139-552`).

`lemory skill install` and an agents onboarding text teach a policy: call
`vault_context` once, save decisions with `save_memory`, search before asking,
and never read a `lemory: false` note (`src/lemory/interfaces/agents.py:85-92`,
`src/lemory/interfaces/skills.py`). `lemory hooks install claude-code` adds the
SessionEnd hook to `~/.claude/settings.json`, keeping a `.bak`.

`resume_case` rebuilds a work thread from frontmatter and the sections
`reflect` wrote: timeline, decisions, open errors and next steps
(`src/lemory/retrieval/recall.py:117-198`). Anchored notes enter every
`vault_context`. The `--client` name passed at MCP start is written into each
note and event, so the console shows which tool wrote what.

## 9. Reliability, Safety, and Trust

**The approval queue holds against the agent that fills it.** The verb lives
on the CLI, the console and an HTTP route, and the MCP registry has no tool
that reaches it (`src/lemory/interfaces/cli.py:858-866`,
`src/lemory/interfaces/http.py:992-1000`). `save_memory` drops a caller's
`lemory_pending` and `lemory_generated` keys, with a test for both
(`tests/test_agent_memory.py:47-57`). A pending note is private, so the agent
cannot read it back through `read_note` or `grep_notes` either. An agent with
a shell can run `lemory approve`; nothing checks the channel.

**It covers one family of writes.** `memory_approval` is `False` by default,
with a comment that the visible feed and one-click undo are the standing
contract (`src/lemory/config.py:365-372`). With it on, `append_note` to a new
path writes a note with `lemory_generated: true` and no pending flag, and
indexes it (`src/lemory/ingestion/memory.py:291-298`). `capture` files an
indexed inbox note (`src/lemory/brain/inbox.py:220-236`). A belief revision
rewrites an admitted note and re-indexes it without returning to the queue.
Consolidation and skill extraction write LLM text into the index, drawing only
on notes already admitted.

**The trash guard trusts a marker only Lemory writes.** Undo refuses any note
without `lemory_generated: true`, and the reserved-key filter keeps a caller
from forging it. The console's own delete skips the check on purpose.

**The event log is a timeline, not a record.** Every write, approval, trash,
restore and purge appends a row with the client name. Searches and asks append
to the same table, and each insert deletes everything past the newest 1,000
rows (`src/lemory/storage/sqlite_store.py:1389-1408`). On an active vault the
log of who wrote a note is gone within days. `git_autocommit`, off by default,
commits `save_memory`, `append_note` and console edits to the vault's git
history, not approvals, belief revisions or anchors.

**Prompt-injected memories.** A note's text enters prompts as retrieved
context. Nothing classifies it. Only the approval queue, when on, stops an
agent's own write reaching the next session's context; human notes and
imported chats are trusted as written.

**Concurrency.** Exclusive-create file names prevent two saves of one title
from clobbering each other. SQLite WAL with a busy timeout lets the CLI and the
server share the index. The console editor rejects a save when the file's
mtime moved since it was opened (`src/lemory/engine.py:729-763`).

## 10. Tests, Evals, and Benchmarks

The Python suite holds 694 test functions in 72 files. Memory-relevant cases:
approval keeps a pending note out of search and lets it in once approved; a
non-pending note cannot be approved; a pending note is rejected through the
trash (`tests/test_ported_features.py:109-155`). Reserved keys cannot be
forged. Beliefs revise in place with a capped trail
(`tests/test_agent_memory.py:301-397`).

**Negative retrieval assertions.** `test_grep_skips_a_note_opted_out_after_indexing`
marks one indexed note private and asserts the next grep returns exactly the
earlier results minus that note, which fails on an empty result
(`tests/test_answer3_grep.py:80-92`). `test_private_and_bad_paths_never_leak`
scripts a deep-ask loop that tries to read a private note and asserts its text
reaches neither the sources nor any prompt (`tests/test_answer3_deep.py:147-156`).
The approval test's negative half uses `all(...)` over search hits, which an
empty result would pass. Its positive half, the same query ranking the note
first after approval, is what keeps it honest.

**Benchmarks.** `benchmarks/` holds harnesses for LongMemEval, LoCoMo, DMR,
BEIR, KorQuAD, JSQuAD, two Korean sets the project published and same-harness
runs of mem0, cognee, LlamaIndex, LightRAG, MemPalace, Hindsight, qmd and
others, with result JSON for most under `benchmarks/work/`. `BENCHMARKS.md`
records losses and negative results beside the wins.

The December 2026 figures in the README differ in kind. LongMemEval-S 0.90 at
n=60, EngramaBench 0.85 and HERB 0.60 are answer accuracies from a Haiku
answerer graded by Haiku, both run as subagents, on the dev split the 0.4.0
defaults were tuned on, except EngramaBench (`BENCHMARKS.md:1395-1450`). Only
the harness code and id manifests under `benchmarks/suite2026/` are committed,
so the numbers cannot be recomputed from the tree. `BENCHMARKS.md` says as
much.

**Missing tests I would want:**

- a pending-mode test that each agent write tool either queues or is
  documented as exempt;
- an assertion that an opted-out note's text is absent from `search_notes`
  with other hits present;
- a test that the event log keeps write events when searches are frequent.

## 11. For Your Own Build

### Steal

- **Hold an agent's write out of the index, not out of the file system.** The
  note is visible and editable in the user's editor while unretrievable by any
  agent, and approval is a frontmatter edit a person can also make by hand.
- **One privacy flag every read surface checks against the live file.** The
  index may be stale; the grep and line-read verbs re-read the frontmatter,
  and a test pins the stale-index case.
- **Writer-owned frontmatter keys.** A reserved set the caller's metadata
  cannot set, covering the trash marker and the queue flag together.
- **Link a near-duplicate instead of merging it.** A `possible_duplicate_of`
  flag and a drift report keep both notes and put the decision in front of a
  person.

### Avoid

- **A review queue on one write tool beside unqueued siblings.** If the agent
  holds `append_note`, gating `save_memory` reviews only the agent's courtesy.
  Route every agent write through the gate or say which ones skip it.
- **One capped table for reads and writes.** A 1,000-row ring buffer that
  searches fill evicts the write history first on a busy store. Keep mutations
  in their own uncapped table.
- **Headline accuracy from a model grading a model on the tuning split** with
  no per-question output committed. It is a direction, as the project says,
  and readers will quote it as a score.

### Fit

Lemory suits one person who keeps notes in Markdown and wants every agent on
the machine to read and add to them, with Korean as a first-class language.
The vault-as-truth design makes correction and exit cheap, and nothing needs
to run but one process. It does not suit a shared or multi-tenant store, an
agent whose writes must all be reviewed, or anyone who needs to know which
of two conflicting notes the system holds as true.

## 12. Open Questions

- Is `memory_approval` meant to cover `append_note`, `capture` and belief
  revision, or is the exemption deliberate?
- Will per-question answers and grades from `benchmarks/suite2026` be
  committed so the December figures recompute?
- Should the embedding cache drop entries when a note is opted out or purged?
- Does the event log's 1,000-row cap apply to write events by design, given
  that the console's Activity tab and attribution rely on it?

## Appendix: File Index

- **Storage and schema:** `src/lemory/storage/sqlite_store.py` (`SCHEMA`,
  `log_event`, `vector_search`), `src/lemory/storage/ann.py`.
- **Write path:** `src/lemory/ingestion/memory.py` (`save_memory`,
  `append_to_note`, `trash_ai_note`, `approve_memory`, `list_pending`),
  `src/lemory/ingestion/fragments.py` (`remember`, `_revise_belief`,
  `set_anchor`, `reflect`), `src/lemory/brain/inbox.py` (`capture`),
  `src/lemory/interfaces/hooks.py`, `src/lemory/interfaces/proxy.py`.
- **Indexing:** `src/lemory/ingestion/indexer.py`.
- **Retrieval:** `src/lemory/retrieval/search.py`, `recall.py`, `grep.py`,
  `temporal.py`, `answer.py`.
- **Context assembly:** `src/lemory/ingestion/memory.py` (`context_block`),
  `src/lemory/ingestion/pyramid.py`.
- **MCP, API, CLI:** `src/lemory/interfaces/mcp.py`, `http.py`, `cli.py`,
  `src/lemory/engine.py`, `src/lemory/config.py`.
- **Tests and evals:** `tests/test_ported_features.py`,
  `tests/test_agent_memory.py`, `tests/test_answer3_grep.py`,
  `tests/test_answer3_deep.py`, `benchmarks/`, `BENCHMARKS.md`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'memory_approval' -- '*.py'` — `config.py:372` (the default),
  `memory.py:228` and `:265`, `assistant.py:61`, `http.py:50` (settings key),
  `cli.py:840` (docstring) and two tests; no reference in `append_to_note`,
  `capture` or `_revise_belief`.
- `git grep -n -E 'approve' -- src/lemory/interfaces/mcp.py` — no match;
  control `git grep -n -E 'save_memory' -- src/lemory/interfaces/mcp.py` matches.
- `git grep -n -E '_git_checkpoint\(' -- 'src/*.py'` — `engine.py:758`,
  `memory.py:270` and `:302`, plus the definition; none in `approve_memory`,
  `_revise_belief`, `set_anchor` or `trash_ai_note`.
- `git grep -n -E 'DELETE FROM embed_cache|DELETE FROM note_hits|DELETE FROM event_log' -- 'src/*.py'`
  — only `sqlite_store.py:1405`, the event-log cap.
- `git grep -n -i -E 'tombstone|rejected_values|blocklist|denylist|do_not_remember' -- 'src/*.py'`
  — no match; control `git grep -n -E 'lemory_pending' -- 'src/*.py'` matches.
- `git grep -n -E 'valid_from|valid_to|valid_until|invalid_at|t_valid|bitemporal' -- 'src/*.py' 'tests/*.py'`
  — no match.
- `git grep -n -E 'user_id|tenant|agent_id|namespace' -- 'src/*.py'` — no
  match; control `git grep -n -E 'default_scope' -- 'src/*.py'` matches.
- `git ls-files | grep -i suite2026 | grep -v '\.py$'` — fifteen
  `manifests/*.json` files; no answer or grade output.

## History

**2026-12-10** — [`be9297d177895e4dbf0265eb779c3c8d806f6ab1`](https://github.com/jwgo/lemory/commit/be9297d177895e4dbf0265eb779c3c8d806f6ab1) — first report, at the merge of pull request 19 (a Korean work-material benchmark change), dated 6 December 2026. Two marks: `human_review` with its coverage limits ([section 9](#9-reliability-safety-and-trust)) and `negative_eval`. Screened before reading: no auto-run hooks, one build-time execution surface, four unpinned dependency surfaces and three dependency files inside the cooldown. Read only; nothing installed, built or run.

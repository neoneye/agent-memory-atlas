---
title: "Daemonkey"
eyebrow: "A local companion agent that budgets its owner's profile into the prompt prefix, behind a write gateway with a side door"
description: "A local Python companion agent keeping a user profile, a self-journal and playbooks as Markdown files, injected through a token-budgeted tier split and FTS5."
root: ../..
page_kind: system
source_name: "Vaan21th/daemonkey-agent"
source_url: https://github.com/Vaan21th/daemonkey-agent
archive_name: "Vaan21th--daemonkey-agent"
revision: 159e26b8b282c03ee141aebe52f7474338c6221a
revision_url: https://github.com/Vaan21th/daemonkey-agent/commit/159e26b8b282c03ee141aebe52f7474338c6221a
analyzed_at: 2026-12-10
licence: "AGPL-3.0 in LICENSE, the standard FSF text, agreeing with the README; no rider. Three Microsoft WebView2 DLLs and a compiled launcher ship in the tree with no licence of their own stated"
size: "135,787 lines of Python in 484 files; the memory is about 7,050 lines in workers/memory_*.py and workers/notebook_*.py, 2,256 in workers/playbook*.py, and the 1,243-line profile tool agent_tools/update_bro_note.py"
activity: "283 commits on master from 7 June to 7 October 2026, 282 authored as Daemonkey and one as OPUS; the pin merges the Gitee mirror two commits past the v1.1.0 tag"
tests: "276 pytest functions in 38 files under tests/; the memory tests cover the tier split, the write guard, playbook growth and compression, and none runs a query against the FTS5 index"
capabilities: ""
stack_storage: "files, sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A Markdown entry in one of thirteen cells of the owner's profile, one file per cell under soul/notebook; a state-card row with a value, an as_of date and evidence; a self-journal entry; a playbook file with an index record carrying a four-step stale state; session turns and summaries as index chunks"
  storage: "Markdown under soul/ and data/playbooks, a JSON playbook index, session JSONL under sessions/, and a derived SQLite file data/memory_index.db holding memory_chunks, a standalone FTS5 table over jieba-segmented text, an optional embedding BLOB and a hit_count per chunk"
  retrieval: "FTS5 BM25 over jieba tokens with stop-words, a small synonym table and an agent-chosen source filter; an LLM rerank on by default for recall_memory; embeddings fused only in recall_memory's agent mode or by environment flag; per turn, the top owner-profile chunk at BM25 of -9 or better and up to two playbook titles are injected"
  write: "The agent calls update_owner_note, tier AUTO, which reroutes dated text to the stories cell, refuses to-do leads and entries over 420 characters, auto-demotes the oldest dated entries when a core cell exceeds its token cap, appends a changelog row and reindexes; per-turn hints tell the agent when to call it"
  update_delete: "replace_section, edit_text and delete_state_field on the same tool; edit_text reaches the protected changelog and understanding cells; a deleted session is purged from the index; playbooks retire by state and leave the index only when the weekly curator retires them"
  scoping: "One owner per installation, no user or tenant key; recall_memory's scope argument is a source-type filter the agent chooses, and the auto-injection reads only the owner-profile source"
  integration: "In-process tools in the daemon's own tool loop: update_owner_note, recall_memory, update_self_evolution, extract_playbook, manage_hygiene_rules, reap_memory; the four core cells, the state card and recall hints are assembled into the system prompt of the workbench, room, desktop pet and WeChat or Feishu turns"
  background: "A 6-hour tick runs a weekly LLM condensation of the state history, staged into the demoted cell, and promotes demoted entries recalled three times; a weekly curator merges near-duplicate playbooks by LLM and retires the rest; hygiene rules purge the index at the first prompt load after they change"
  trust: "Playbooks carry normal, suspected, confirmed-stale and retired, moved by failure feedback and the curator, and shown to the model as labels; the profile has no status, and a state-card value older than seven days is shown as awaiting update"
  strengths: "A prompt-prefix budget enforced per cell at write time, with overflow moved rather than refused; the every-turn prefix ordered cold to hot and the archive index stripped of character counts so the cache holds; a single write gateway that routes, caps and logs; reasons for each change written beside the code"
  risks: "The write guard's path regex names the pre-split single files, so write_file and edit_file reach every soul/notebook cell at a tier the default policy auto-approves; the changelog is editable by the tool it logs; recall counts reset at every notebook write; playbook stale states label and never filter; no retrieval test"
---

## 1. Executive Summary

Daemonkey is a local Python companion agent whose memory is Markdown on disk:
a profile of its one owner split into one file per cell under `soul/notebook/`,
a self-journal, an autobiography and a folder of playbooks, with a derived
SQLite FTS5 index over them and the session transcripts. The notable part is
that the prompt-prefix budget organises everything: four cells inject every
turn under per-cell token caps, and a write over budget demotes the oldest
dated entry instead of failing. The weak part is enforcement. The write guard's
path pattern names the files the profile was split out of, so `write_file`
reaches every cell, and the default policy approves it.

Around the memory sit a browser workbench, a room, a desktop pet and WeChat and
Feishu bridges, all reading the same files. Everything outside the four core
cells folds to a list of titles the model can recall by search.

Corrections exist without identity. An entry is a line of Markdown, edited in
place by a substring replacement, and the changelog that records the edit is a
section the same tool can edit. Playbooks carry a four-step stale state that
the injection prints as a warning and no read filters on. No mark is awarded;
the near-misses are named in sections 5, 7, 9 and 10.

**Licence.** AGPL-3.0, the standard FSF text with nothing added, and the tree
ships binaries the grant does not describe. `assets/webview2/` holds three
Microsoft WebView2 DLLs and the root holds a compiled `Daemonkey.exe`, with no
licence file or notice for either; the launcher is built from
`tools/DaemonkeyBoot.cs` by `tools/build-boot-exe.ps1:4-16`, and the DLLs have
no source here. The README's ATM-Bench scores are attributed to `data/atm-bench/agent_loop.py`
and `eval_agent_mode.py` (`workers/memory_agent.py:11-20`), and `.gitignore`
excludes everything under `data/` except two folders (`.gitignore:20-35`), so
the harness behind the published numbers is not in the tree.

## 2. Mental Model

A memory is a line in a Markdown cell, and what makes it a belief is where it
sits. Eleven cells are declared in one table, each with a purpose, whether it
enters the prefix, whether dated text belongs in it, and whether the tool may
write it (`SECTIONS`, `workers/notebook_tiers.py:48-114`); the store adds
three more files, for speaking rules, the state history and demoted entries
(`workers/notebook_store.py:24-40`). Four reach every
turn: `understanding`, `about-user`, `how-we-work` and `speech-discipline`
(`INJECT_SECTIONS`, `workers/notebook_store.py:42`). The rest are listed by
title under a heading telling the model the full text is in the index
(`soul_loader.py:453-500`).

**Entry into the prefix.** The agent writes. `update_owner_note` moves text
starting with a date into `stories`, refuses an entry that opens like a to-do
or runs past 420 characters, and accepts `force=true` to skip both
(`workers/notebook_tiers.py:189-227`, `agent_tools/update_bro_note.py:775-797`).
The model-written weekly summary does not write the prefix: the condenser stages
its entries in the demoted cell and writes a proposal file nothing reads
(`workers/state_condenser.py:477-560`).

**Leaving the prefix.** When a core cell exceeds its cap, or the four together
exceed 5,000 tokens, the write moves the oldest dated entries to a `## 已下沉`
("sunk") section, still indexed and never injected
(`agent_tools/update_bro_note.py:913-960`, `workers/memory_reaper.py:418`,
`:499-561`). An undated entry is treated as a standing principle and is never
moved. Every six hours, entries in that section recalled three or more times
are moved back into `understanding` (`workers/scheduler.py:445-468`,
`workers/memory_reaper.py:633-704`).

**Death.** An entry dies when the agent removes it with `edit_text` or
`replace_section`, or a person edits the file. Nothing marks it rejected,
superseded or doubted, and nothing prevents it being written again.

**The state card is the one dated structure.** Eight fixed fields
(`soul_loader.py:78-81`) and up to five emergent ones carry a value, an `as_of` the model must give as an ISO date, and
evidence; a change appends `old → new` to a history table
(`agent_tools/update_bro_note.py:396-438`, `:530-580`). At read time a value
older than seven days is rendered as awaiting update, and an emergent field
older than 30 days is dropped from injection and kept in the file
(`daemon_api.py:713-774`, `workers/cognition_loader.py:265-350`).

**Playbooks have a ladder.** `正常 → 疑似 → 确认 → 退休` (normal, suspected,
confirmed stale, retired), advanced by failure feedback and set directly by the
curator (`workers/playbooks.py:377-410`, `:463-479`).

```mermaid
%% caption: Daemonkey's profile write path: one gateway with routing, a budget and a changelog, a side door the path guard does not name, and a recall counter that every write resets
flowchart TD
  turn["Agent turn,<br/>nudged by write hints"]
  turn --> gw["update_owner_note<br/>tier AUTO"]
  gw --> route["Dated text rerouted<br/>to stories"]
  route --> val{"To-do lead or<br/>over 420 chars?"}
  val -->|"yes, no force"| refuse["Refused,<br/>nothing written"]
  val -->|"no"| cap{"Core cell over<br/>its token cap?"}
  cap -->|"yes"| sink["Oldest dated entries<br/>moved to sunk section"]
  cap -->|"no"| log
  sink --> log["Changelog row<br/>appended in same file"]
  log --> cells["soul/notebook/<br/>one file per cell"]
  side["write_file, edit_file:<br/>guard regex names only<br/>pre-split file names"]
  side -->|"confirm tier,<br/>auto by default"| cells
  cells --> core["Four core cells in<br/>every turn's prefix"]
  core ~~~ reidx
  cells --> reidx["Reindex: delete and<br/>reinsert every chunk,<br/>hit_count back to 0"]
  reidx --> fts["memory_chunks + FTS5,<br/>hygiene rules applied"]
  fts --> recall["recall_memory and<br/>top-1 auto-injection"]
  recall -->|"hit_count + 1"| fts
  fts --> up{"Sunk entry with<br/>3 hits, 6-hour tick"}
  up -->|"promote"| cells
```

## 3. Architecture

One Python process, `opus_daemon.py`, hosts a FastAPI daemon (`daemon_api.py`
and `api_routes/`), the tool loop (`tool_loop.py`), over a hundred agent tools under
`agent_tools/`, and background threads from `workers/scheduler.py`. The model is
any OpenAI-compatible endpoint the owner configures.

The memory has four layers on disk. The **soul layer** under `soul/` holds the
identity files, the profile cells, `SELF-EVOLUTION.md` and `OPUS-MEMORIES.md`.
An optional global directory set by `OPUS_GLOBAL_SOUL_DIR` receives a copy of
each single-file write for other containers to share; it is off unless that
variable is set (`soul_loader.py:191-275`). **Playbooks** are one Markdown file
each under `data/playbooks/` with an `_index.json` of metadata. **Sessions** are
JSONL with a `.summary.json` per compacted session under `sessions/`. The
**index**, `data/memory_index.db`, is rebuilt from all three
(`workers/memory_index.py:673-952`).

Retrieval is FTS5 with jieba segmentation, because the default tokenizer finds
nothing in unspaced Chinese (`workers/memory_index.py:35-66`). Embeddings are
optional, fetched from Zhipu's `embedding-3` by default or a configured endpoint
and stored as a BLOB on the chunk row (`workers/memory_embed.py:1-40`). An LLM
rerank of a 30-chunk pool is on by default for `recall_memory`
(`workers/memory_rerank.py:28-38`).

Background work runs on three schedules. A 6-hour tick runs the state condenser
when seven days or 30 history rows have passed, then the promotion pass
(`workers/scheduler.py:397-468`, `workers/state_condenser.py:63`). A weekly
tick runs the playbook curator (`workers/scheduler.py:484-516`). Hygiene runs
once per process, at the first prompt load, when the built-in rule version or
the local rule file has changed (`soul_loader.py:1087-1113`,
`workers/memory_hygiene.py:266-291`).

### Deployment and ergonomics

Python 3.10 and a model API key are the requirements; there is no database
server. Windows starts from `Daemonkey.exe`, macOS and Linux from `start.sh`.
Everything stays on the machine except model calls, the optional embedding
endpoint and the rerank judge. The store is the selling point and is true to
it: every memory is Markdown a person can open, edit and copy, and the index
can be deleted and rebuilt. Before a state-field delete, a heading repair or an
entry normalisation, the tool copies the whole profile to
`data/runtime/BRO-NOTEBOOK.bak-<timestamp>.md`, with no retention limit; an
ordinary append or edit is not backed up (`agent_tools/update_bro_note.py:130-135`,
`:159`, `:190`, `:522`, `:622`, `:810`).

## 4. Essential Implementation Paths

- **Profile write.** `update_owner_note` (alias `update_bro_note`,
  `agent_tools/update_bro_note.py:1153-1243`), tier `AUTO`. `_run` (`:743`)
  routes the section, validates, appends or edits, checks the cell and core
  budgets and demotes (`:913-960`), appends the changelog row (`:981`), writes
  through `write_global_then_sync` (`soul_loader.py:230-275`), which in the
  split layout calls `notebook_store.write_full` (`workers/notebook_store.py:398`),
  and reindexes (`:994`).
- **State card.** `_run_state` (`agent_tools/update_bro_note.py:530`) replaces
  one table row and appends to the history (`:396-438`); `_delete_state_field`
  (`:489-527`) removes a row with a backup and no history or changelog line.
- **Write nudges.** `memory_write_hint` and `casual_profile_hint` add per-turn
  reminders to call the tool when a message looks like "remember this" or casual
  personal news (`workers/closure_check.py:930`, `:1061`), wired at
  `daemon_api.py:2149-2163`.
- **Recall.** `recall_memory` (`agent_tools/recall_memory.py:96-240`) calls
  `search` (`workers/memory_index.py:1352-1586`) with a pool, then the rerank;
  `mode='agent'` runs a 15-round tool loop over search, date and location
  filters (`workers/memory_agent.py:245-465`).
- **Automatic injection.** `relevant_memories` (`workers/closure_check.py:788-836`)
  injects one profile chunk's first 180 characters when BM25 is -9 or better;
  `relevant_playbooks` (`:569-769`) lists up to two playbook titles with
  stale-state labels; `relevant_docs` lists the knowledge base.
- **Prefix assembly.** `_load_bro_notebook` (`soul_loader.py:453-500`) reads the
  four inject cells and an archive title list; `notebook_tiers.render_tiered`
  does the same for the single-file layout (`workers/notebook_tiers.py:289-306`).
- **Hygiene.** `is_noise` (`workers/memory_hygiene.py:109-151`) runs inside
  `_insert_chunk_with_fts` for every insert (`workers/memory_index.py:487-491`);
  `purge_noise` and `migrate` clean what is already indexed (`:169-291`).
- **Playbooks.** `extract_playbook` (`agent_tools/extract_playbook.py`, tier
  `CONFIRM`) with `extract`, `revise`, `feedback`, `distill` and
  `distill_confirm`; `record_playbook_result` advances the ladder
  (`workers/playbooks.py:411-461`); `curate` merges and retires
  (`workers/playbook_curator.py:160-254`).
- **Tests.** `tests/test_notebook_tiers.py`, `tests/test_memory_tiers.py`,
  `tests/test_notebook_guard.py`, `tests/test_playbook_guard.py`,
  `tests/test_playbook_growth.py`, `tests/test_memory_compression.py`.

## 5. Memory Data Model

```text
soul/notebook/<cell>.md      header: section, label, inject, budget_tok
  understanding  about-user  how-we-work  speech-discipline   -> every turn
  state (table: field | value | as_of | evidence)              -> own channel
  background stories moments archive watch next-mate           -> titles only
  changelog (| time | who | what |)  state-history  demoted    -> titles only
data/playbooks/<slug>.md + _index.json
  stale_state  normal | suspected | confirmed | retired
  stale_hits  use_success  use_fail  verified_at  used_count
data/memory_index.db
  memory_chunks(id, source, section, chunk_index, content, token_count,
                updated_at, embedding BLOB, hit_count, last_hit)
  memory_fts(content_tok, source, section)   standalone FTS5, rowid = id
```

The cell budgets are 1,200 tokens for the state card, 1,000 for
`understanding`, 2,800 for `about-user`, 1,700 for `how-we-work` and 2,000 for
the rest, under a 5,000-token ceiling on the core
(`workers/notebook_tiers.py:312`, `:340-346`).

**Provenance.** A changelog row records the time, a fixed writer string
`OPUS · update_owner_note`, the cell, the operation and a 46-character preview
(`agent_tools/update_bro_note.py:304-341`). A state-card row records free-text
evidence. A profile entry records nothing about the conversation it came from.

**Temporal fields.** The state card's `as_of` is the model's "last confirmed"
date for the value (`agent_tools/update_bro_note.py:1194-1200`). The history
row records the old value, the new value, that `as_of` and the evidence, and no
time of recording (`:405-411`); the changelog row in another cell does carry a
timestamp. Chunk `updated_at` is the time of the last reindex, so every profile
chunk carries the same time, and `filter_by_date` in agent mode filters on it
(`workers/memory_agent.py:270-289`). `bitemporal` is withheld: the history keeps
superseded values with the date they were confirmed, but recording time sits in
another table with no key back to the row.

**Scoping.** One owner per installation. Client notes (`client:<id>`) and
knowledge documents (`doc:<id>`) are sources in the same index, and the `scope`
argument chooses among source types (`workers/memory_index.py:1412-1430`).
`scope_enforced` is withheld because no stored user, project or tenant key exists
to apply.

## 6. Retrieval Mechanics

The query is segmented with jieba, stripped of stop-words and single
characters, expanded through a short Chinese-to-English synonym table, and
joined with `OR` (`workers/memory_index.py:69-185`). A query with explicit FTS5
syntax passes through, and `NOT x` becomes a `NOT LIKE` predicate
(`:1432-1458`). `MATCH` is limited to the content column so source and section
names do not match. BM25 ranks; an optional term-overlap gate drops chunks
sharing fewer than two real terms with the query (`:1515-1530`).

Every chunk returned increments `hit_count` (`workers/memory_index.py:1569-1583`).
This includes the per-turn auto-injection, which searches with
`top_k=max(3, limit)` and uses one hit, so three chunks count for one injection
(`workers/closure_check.py:800-803`). `incremental_update` deletes every chunk
of the source and inserts new ones, and `update_owner_note` calls it after each
write (`workers/memory_index.py:954-1027`, `agent_tools/update_bro_note.py:994`).
The counter promotion depends on therefore counts only the hits since the last
profile write. A 2,000-character chunk usually holds several entries, and
`_chunk_hits` takes the maximum count of any chunk containing the entry's
first 36 characters, so an entry inherits its neighbours' recalls
(`workers/memory_reaper.py:581-619`).

Per turn the injection is small and placed after the cached prefix: one
180-character profile snippet, at most 1,200 characters of playbook titles, a
document catalogue and the state card line, all in the dynamic tail
(`workers/closure_check.py:292`, `:782-784`). The stable part is ordered cold
to hot so a change in the busiest cell invalidates the least
(`workers/notebook_store.py:24-42`), and the archive list omits character
counts because they change on every append (`workers/notebook_tiers.py:289-306`).

## 7. Write Mechanics

Writes are synchronous tool calls in the agent's turn. A profile write is a
file rewrite plus a full reindex of the profile, with no LLM call; it is
retrievable at once and in the prefix on the next turn through
`reload_soul_into_runtime`. Session turns are indexed as they are appended
(`workers/memory_index.py:1029-1062`).

The background passes are bounded. The condenser makes one LLM call over the
state card, its history, recent events and the current `understanding`, at
most weekly. The curator merges at most one cluster of playbooks above 0.86
similarity per week, backing up the originals (`workers/playbook_curator.py:39-40`).

**Overflow is moved, not refused.** `demote_to_fit` picks the oldest dated
entries in the focus cell, then in the fullest core cell, and protects the line
being written, which it once demoted while reporting success
(`agent_tools/update_bro_note.py:944-960`). The module that implements it still
states, as its second hard constraint, *"只出建议，不自动删 —— 满了不自动挪"*
("suggestions only, no automatic removal — no automatic move when full",
`workers/memory_reaper.py:15-16`). The write path has moved entries
automatically since 29 September 2026, and the docstring was not changed.

**Hygiene rules are value-keyed and index-only.** `manage_hygiene_rules` adds a
literal substring of at least six characters to `data/my_hygiene_rules.json`,
and `is_noise` drops any chunk containing it at every later insert, for every
source unless the rule names one (`agent_tools/manage_hygiene_rules.py:65-97`,
`workers/memory_hygiene.py:141-149`). This is the nearest thing to a tombstone:
a durable record keyed on content that stops it re-entering. It is withheld
because it guards the derived index and not the memory. `update_owner_note`
never consults it, a matching entry in a core cell is still injected every turn,
and a rule that matches one line of a profile section removes the whole
section's chunk from recall.

**Agent-generated facts** are the only kind. The tool description asks the model
to write only what the owner said, and `validate_entry` checks shape, not
source (`agent_tools/update_bro_note.py:1155-1162`).

## 8. Agent Integration

The agent holds every verb: write, edit, delete a state field, recall, propose a
journal change, add a hygiene rule, extract and confirm a playbook. Tiers decide
whether a person sees the call. `AUTO` runs; `CONFIRM` asks unless the policy
allows it; `GUARD` asks unless the policy is `guard`
(`daemon_api.py:798-820`). The workbench sends `auto_confirm` from local storage
with `confirm` as the default, under which `AUTO` and `CONFIRM` both run without
a question (`static/chat.js:430`, `:4838`, `daemon_api.py:1752`).

The same memory serves every surface. WeChat and Feishu turns run in background
sessions, with a typed confirmation word for tools that do ask
(`workers/wechat_listener.py:28-30`). Adapting this to another agent means
taking the tool loop with it: the tools register into the daemon's own registry
and none is exposed over MCP for memory.

## 9. Reliability, Safety, and Trust

**The write gateway has a side door.** `notebook_guard` exists so that every
profile write passes the routing, budget and changelog of `update_owner_note`,
and its docstring says why: a second entry point had let the profile grow
(`workers/notebook_guard.py:1-21`). Its path pattern names
`soul/OWNER-NOTEBOOK.md`, `soul/BRO-NOTEBOOK.md`, `SELF-EVOLUTION.md` and
`OPUS-MEMORIES.md` (`:30-34`). Since 30 September 2026 the profile lives in
`soul/notebook/<cell>.md`, and the pattern does not match those paths.
`write_file` and `edit_file` call the guard and then write
(`agent_tools/write_file.py:387-394`). Both classify `soul/` as `CONFIRM`
after a decision to downgrade it from `GUARD`
(`agent_tools/write_file.py:112-133`, `agent_tools/edit_file.py:29`), and the
default policy approves `CONFIRM`. The description the model reads still says
`soul` is `GUARD` (`agent_tools/write_file.py:573`). The guard's test checks the four single-file names and no cell file
(`tests/test_notebook_guard.py:18-30`).

**The changelog is not append-only.** `edit_text` and `rename_section` are
allowed on every cell, the protected `changelog` and `understanding` included,
by design (`agent_tools/update_bro_note.py:755-767`). The edit is itself logged
as a new row, but the old row's text is gone. Writes that skip the row:
`delete_state_field` (`:489-527`), promotion (`workers/scheduler.py:462-464`),
the condenser's staging (`workers/state_condenser.py:555-560`) and any
`write_file` to a cell. `audit_log` is withheld.

**The trust ladder labels.** A playbook at `退休` or `确认` is listed in the
injection with "invalid, index only, do not execute"; at `疑似`, "verify before
use" (`workers/closure_check.py:721-740`). No read excludes it:
`relevant_playbooks` does not filter on the state, and `extract_playbook`'s
`load` returns it. Only the curator's retirement also removes the file's chunk
from the index (`workers/playbook_curator.py:239-249`); a playbook that
reaches `确认` through failure feedback stays searchable. `trust_state` is
withheld because the one state that should withhold a playbook is a label.

**Review exists in prose.** A journal proposal to change the autobiography is
written with `⏳ pending review` and the instruction that a person change it to
`✅` and edit the file by hand (`agent_tools/update_self_evolution.py:152-161`,
`:344-345`). No code reads either mark, and the tool's `replace` operation can
rewrite a pending entry, although its docstring says the journal is
append-only (`:30`, `:170-173`). `distill_confirm`, which admits a distilled
playbook, is an action on the agent's own `extract_playbook`
(`agent_tools/extract_playbook.py:294-295`). The condenser writes
`understanding_proposal.md` "for people to see" and then promotes by recall
count instead (`workers/state_condenser.py:477-482`, `:530-541`). `human_review` is
withheld.

**Deletion.** Deleting a session removes the JSONL, the summary and every
session chunk (`daemon_session.py:188-223`, `workers/memory_index.py:1065-1104`).
What the agent wrote into the profile from that session stays, and so do the
profile backups in `data/runtime/`.

## 10. Tests, Evals, and Benchmarks

The suite tests mechanics closely, often with the incident that motivated the
test in its docstring. Tier tests feed a fixture profile to `split_tiers` and
assert that core text is in and archived text is out, with a control on each
side (`tests/test_notebook_tiers.py:16-50`). That is the nearest case to
`negative_eval`. It is withheld because it asserts which cells form the
assembled prefix, a budget placement, and not that some material must not be
retrieved; the archived text is meant to stay retrievable.

The tests that check the owner's real files skip in the published tree, because
the shipped files are empty templates (`tests/test_memory_tiers.py:11-15`,
`:40-48`, `tests/test_notebook_tiers.py:190-198`). No test calls `search` on a
real index: `tests/test_playbook_growth.py:146-151` monkeypatches it.

The README reports ATM-Bench, 31 questions, with an agent-mode score of 51.6%
after reranking and 41.9% without, judged by `deepseek-v4-flash`. The benchmark
paper is [arXiv:2603.01990](https://arxiv.org/abs/2603.01990); Daemonkey has no
paper of its own. The harness files the engine names are excluded from the tree
by `.gitignore`, and no result file is committed, so the figures cannot be
recomputed from this repository.

Missing before trusting it: a test that a hygiene rule keeps a chunk out of a
populated search, a test that a retired or confirmed-stale playbook is absent
from injection, and a test that `write_file` to a cell is refused.

## 11. For Your Own Build

### Steal

- **Give each prefix region a token budget and enforce it at write time.** A
  cell that is full moves its oldest dated entry out of the prefix and into the
  index, and says so in the tool result.
- **Treat undated entries as standing principles** that overflow never moves,
  and dated ones as events that age out.
- **Order the stable prefix by how often each part changes,** coldest first,
  and keep counters and timestamps out of it.
- **Declare every memory region once, with its purpose, in one table** the
  writer, the reader and the tool's error messages all read.

### Avoid

- **A path guard written against file names.** When the layout changes, the
  guard keeps passing its test and stops guarding. Guard the directory, or
  route all writes through one function the file tools cannot reach.
- **A usage counter on a derived row that every write recreates.** Put the
  count on the entry's own identity, or it measures time since the last write.
- **A trust ladder spent as prose to the model.** If a state means "do not use",
  the read should exclude it.

### Fit

This is a single-owner companion whose memory is engineered for prompt economy,
by someone who wrote down every defect it found. Read it for the prefix budget
and the cache discipline. Do not adopt it where corrections must be auditable,
where more than one person's memory shares an installation, or where the agent
must not be able to rewrite its own record of what it believes about the user.

## 12. Open Questions

- Is `soul/notebook/` meant to be covered by `notebook_guard`, and should
  `write_file` treat a cell as `GUARD`?
- Should promotion count recalls on the entry rather than on a chunk that every
  write recreates?
- Is `understanding_proposal.md` read by anything outside this tree?
- Will the ATM-Bench harness and result files be committed?

## Appendix: File Index

- **Storage and schema:** `workers/memory_index.py` (`_ensure_tables`,
  `_insert_chunk_with_fts`, `incremental_update`, `rebuild`), `workers/notebook_store.py`,
  `workers/notebook_tiers.py`, `workers/playbooks.py`, `soul_loader.py`
  (`write_global_then_sync`, `read_global_soul_file`), `identity.py`.
- **Write path:** `agent_tools/update_bro_note.py`, `agent_tools/update_self_evolution.py`,
  `agent_tools/extract_playbook.py`, `agent_tools/manage_hygiene_rules.py`,
  `workers/notebook_guard.py`, `workers/playbook_guard.py`, `agent_tools/write_file.py`.
- **Retrieval:** `workers/memory_index.py` (`search`, `_tokenize_for_query`),
  `agent_tools/recall_memory.py`, `workers/memory_agent.py`, `workers/memory_rerank.py`,
  `workers/memory_embed.py`.
- **Context assembly:** `soul_loader.py` (`_load_bro_notebook`, `load_soul`),
  `workers/closure_check.py`, `workers/cognition_loader.py`, `daemon_api.py`.
- **Background:** `workers/scheduler.py`, `workers/state_condenser.py`,
  `workers/memory_reaper.py`, `workers/playbook_curator.py`, `workers/memory_hygiene.py`.
- **Tests:** `tests/test_notebook_tiers.py`, `tests/test_memory_tiers.py`,
  `tests/test_notebook_guard.py`, `tests/test_playbook_guard.py`,
  `tests/test_playbook_growth.py`, `tests/test_memory_compression.py`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -i -E 'tombstone|rejected_value|denylist|blocklist' -- '*.py'` — no match; control `git grep -c -i -E 'rejected' -- agent_tools/wish_update.py` — 9.
- `git grep -n -i -E 'create (virtual )?table' -- '*.py' '*.sql'` outside `tests/` — `workers/memory_index.py:425` and `:454` only; no event table.
- `git grep -n -E 'notebook/' -- workers/notebook_guard.py tests/test_notebook_guard.py` — no match; control `git grep -c -E 'OWNER-NOTEBOOK' -- workers/notebook_guard.py` — 4.
- `git grep -n -E 'stale_state' -- '*.py'` outside `tests/` — writers in `workers/playbooks.py` and `workers/playbook_curator.py`, readers in `workers/closure_check.py:727-738`, `workers/playbook_case.py:283` and `agent_tools/extract_playbook.py:265-270`, all formatting; none in a query or a filter.
- `git grep -n -E 'OPUS-MEMORIES|Daemonkey-MEMORIES' -- '*.py'` — loaders, the index, the guard, tests and tool text; no writer.
- `git grep -n -i -E 'valid_from|valid_until|valid_at|effective_at|occurred_at' -- '*.py'` — no match; control `git grep -c -E 'as_of' -- agent_tools/update_bro_note.py` — 23.
- `git grep -n -E 'memory_index|search\(|recall_memory|relevant_memories|is_noise|stale_state' -- tests` — `tests/test_playbook_growth.py`, which monkeypatches `search`; `tests/test_radar_html_fts_translator.py`, which imports the query tokenizer; `tests/test_tool_catalog.py`, the tool catalogue's own search. No test queries the memory index or calls `is_noise`.
- `git grep -n -E 'promote_by_hits\(' -- '*.py'` — one caller, `workers/scheduler.py:462`.
- `git ls-files | grep -c -i 'atm'` — 0; control `git ls-files | grep -c -E '^tests/'` — 38.
- `git grep -n 'understanding_proposal' -- .` — only `workers/state_condenser.py`, which writes it; no reader.
- `git grep -l -i -E 'FastMCP|mcp\.server|@mcp\.tool|stdio_server' -- '*.py'` — no match; control `git grep -c -i 'mcp' -- agent_tools/mcp_call.py` — 52, a client.

## History

**2026-12-10** — [`159e26b8b282c03ee141aebe52f7474338c6221a`](https://github.com/Vaan21th/daemonkey-agent/commit/159e26b8b282c03ee141aebe52f7474338c6221a) — first report, at the merge of the Gitee mirror two commits past the v1.1.0 release, dated 7 October 2026. No mark; the near-misses for `trust_state`, `audit_log`, `human_review`, `tombstone` and `negative_eval` are in [section 9](#9-reliability-safety-and-trust), [section 7](#7-write-mechanics) and [section 10](#10-tests-evals-and-benchmarks). Screened before reading: no auto-run surface, no build-time execution, two unpinned dependency surfaces. Read with `git grep` and `sed`; nothing installed, built or run.

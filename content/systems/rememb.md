---
title: "rememb"
eyebrow: "Agent-written entries searched by keyword, with a version history per entry, soft delete, and clipped tool calls written by hooks, in one home-directory store by default"
description: "A local Python MCP server and IDE hooks keeping agent memory as versioned, soft-deletable entries in a JSON or SQLite store, searched by keyword."
root: ../..
page_kind: system
source_name: "LuizEduPP/Rememb"
source_url: https://github.com/LuizEduPP/Rememb
archive_name: ""
revision: f4e2413b1dc60c6ef72867b1caa63ddcb657746f
revision_url: https://github.com/LuizEduPP/Rememb/commit/f4e2413b1dc60c6ef72867b1caa63ddcb657746f
analyzed_at: 2026-12-19
licence: "MIT in LICENSE, agreeing with pyproject.toml; four bundled skill directories carry an all-rights-reserved Anthropic licence that bars redistribution, and the package configuration ships them; no rider against analysis"
size: "5,139 lines of Python in 25 files under src/rememb plus a 1,586-line web UI script; 1,139 lines of tests in 9 files; src/rememb_skills holds 605 files of bundled agent skills, read only for their licences and the rememb skill's opening"
activity: "222 commits from 10 April to 15 November 2026, 218 by the author under three git identities and 4 by dependabot; renamed from memdir on 11 April 2026; pyproject version 0.4.20, 13 commits after tag v0.4.19"
tests: "49 pytest functions in 9 files; ci.yml runs them with ruff on Python 3.11 to 3.14 for pushes to main and develop and on 3.14 for pull requests; the one Docker test is deselected by the default marker and skips without REMEMB_DOCKER_SMOKE"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "soft-deleted entries on default search and the web entry list | src/rememb/store/crud.py:430-435 | _active_entries drops rows carrying deleted_at before search, read, recent and paging; a deleted entry that matches the query must be absent while a live entry matching it is returned, and include_deleted must return both | tests/test_store.py:135-152; tests/test_web.py:30-46"
stack_storage: "files, sqlite"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "One agent-written entry of free text with a section and tags, carrying a version number and an embedded list of its prior snapshots; hooks add clipped tool-call and stop records as entries in the actions section"
  storage: "One store per directory: .rememb/entries.json by default or .rememb/entries.db, an SQLite table holding each entry as a JSON payload, beside config.json and meta.json; the global store lives under the home directory"
  retrieval: "Lexical only: a linear scan scoring phrase containment plus query-token overlap with section, tags and content and a second tag overlap, top 5 by default, 160-character excerpts; deleted rows excluded unless include_deleted is passed"
  write: "No language model. The agent calls rememb_write with text, section and tags; a post-tool hook records the tool name, folder and 200 characters of input and output, and a stop hook a handoff; exact duplicates in a section are refused"
  update_delete: "rememb_edit appends the old state to the entry's history and bumps its version; rememb_delete sets deleted_at; rememb_restore undoes a delete or reinstates a version; consolidate and clear remove rows and their histories with no record"
  scoping: "Physical: one store per root directory with no scope key on an entry; the installed MCP server reaches only the global store, project stores exist only for --project arguments, and the store is a caller argument"
  integration: "Stdio MCP server with 18 tools, an optional loopback SSE transport, SessionStart, PostToolUse and Stop hooks for Cursor and Claude Code, an installer writing MCP blocks and rules for eleven hosts, and a loopback web UI"
  background: "None. Hooks run per event; every search with hits rewrites the store to bump access counts"
  trust: "No state. An entry is live or soft-deleted; tags hook, auto and handoff mark hook-written rows; the installed rules call the store authoritative"
  strengths: "A per-entry version history with diff and restore on the agent's surface; soft delete kept out of every default read under test; capture through hooks that needs no model and drops repeated events"
  risks: "rememb_search is annotated read-only and rewrites the whole store; consolidate folds live entries into deleted keepers and, with clear, removes rows with no record; the installed MCP server and the hooks can address different stores"
---

## 1. Executive Summary

rememb is a local memory store for coding agents, exposed as an MCP server, a
set of IDE hooks and a loopback web UI. A memory is an entry the agent writes
with a section and tags. Editing appends the prior state to the entry's own
history, deleting sets `deleted_at`, and the agent can list, diff and restore
versions. The notable part is that correction surface, held on the agent's
own tools. The weak part is that the surface is not a record: two verbs on the
same surface remove entries and their histories with nothing kept.
`rememb_search` is annotated read-only and rewrites the whole store on every
hit. By default every project shares one store under the home directory.

Retrieval is a lexical scan over every entry, with no index and no embedding.
Hooks record each non-read tool call as a clipped entry and inject recent
entries at session start. No paper is cited.

**Licence.** The root `LICENSE` grants MIT for the rememb code, and four of
the 61 bundled skill directories bar the redistribution the package
configuration performs. `src/rememb_skills/docx`, `pdf`, `pptx` and `xlsx`, 186 files
in all, each carry a `LICENSE.txt` reserving all rights to Anthropic, PBC and
barring users from copying, derivative works, and *"Distribute, sublicense, or
transfer these materials to any third party"*. `pyproject.toml:98-100`
packages every file under `rememb_skills` into the distribution, and neither
`LICENSE` nor the README names the exception. Four more directories carry
Apache-2.0 and 53 carry no licence file. Because a copy of the tree would
reproduce those 186 files, the atlas holds no archive copy of this
repository; the pinned commit is checkable only upstream.

## 2. Mental Model

A memory is a short text the agent decided to keep. `write_entries` validates
the section against the store's configured list, collapses whitespace in the
content, normalises tags, and appends an entry with an eight-hex id, version 1,
an empty `history` list and two timestamps (`src/rememb/store/crud.py:484-558`).
Six sections ship by default: `project`, `actions`, `systems`, `requests`,
`user` and `context` (`src/rememb/config.py:36-45`). Nothing extracts,
summarises or verifies, and an entry carries no author, source or confidence.
The installed rules tell the agent to treat rememb as *"the authoritative
local memory layer"* (`src/rememb/agent_rules.py:10`).

An entry holds one of two states, live or soft-deleted, and four transitions
move it:

- **Edit.** `_bump_revision` appends a snapshot of the current section,
  content, tags and timestamps to `history`, bumps `version` and stamps
  `updated_at`, then the new fields are applied
  (`src/rememb/store/crud.py:455-460`, `:962-985`).
- **Delete.** `delete_entries` takes the same snapshot and sets `deleted_at`
  (`src/rememb/store/crud.py:829-856`).
- **Restore.** `restore_deleted_entry` snapshots and clears `deleted_at`.
  `restore_entry_version` snapshots and copies an old revision's fields back
  into the head (`src/rememb/store/crud.py:859-871`, `:1236-1252`).
- **Removal.** `consolidate_entries` merges entries whose section and
  normalised text match and drops the losers from the list.
  `clear_entries` empties the list (`src/rememb/store/crud.py:696-812`,
  `:874-897`). Neither keeps a snapshot, and both drop the history of what
  they remove.

Every default read passes through `_active_entries`, which drops rows with
`deleted_at` (`src/rememb/store/crud.py:430-435`). The agent's read, search,
recent, get and tag tools take `include_deleted`, so soft-deleted text stays
one argument away (`src/rememb/mcp_server.py:261-329`).

Two side effects of the write path behave like correction and are not built
as one. The duplicate guard builds its map from every row, deleted rows
included. After a delete, writing the same text into the same section is
refused with the deleted row's id in the error
(`src/rememb/store/crud.py:520-532`). Consolidation also reads every row, so a
live entry whose normalised text matches an earlier deleted one is removed and
merged into the deleted keeper (`src/rememb/store/crud.py:738-799`).

```mermaid
%% caption: An entry's lifecycle. Edit and delete keep the prior state in the entry's history; consolidate and clear remove the row and its history with no record
flowchart TD
  w["rememb_write, or a<br/>post-tool or stop hook"]
  w --> dup{"same section and<br/>exact text in any row,<br/>deleted rows included?"}
  dup -->|"yes"| refused["refused as duplicate;<br/>hooks drop it silently"]
  dup -->|"no"| live["live entry<br/>version 1, history empty"]
  live -->|"rememb_edit"| snap["prior state appended<br/>to history, version + 1"]
  snap --> live
  live -->|"rememb_delete"| del["deleted_at set,<br/>snapshot appended"]
  del -->|"rememb_restore"| live
  del -->|"include_deleted true"| seen["returned by search,<br/>read, recent and get"]
  live --> gone["rememb_consolidate or<br/>rememb_clear: row and<br/>history removed,<br/>nothing recorded"]
  del --> gone
```

## 3. Architecture

One Python package, `rememb`, with a Typer CLI entry point. `rememb` with no
command starts the web UI. The three subcommands are `mcp`, `hook` and
`install` (`src/rememb/cli.py:106-123`, `:126`, `:201`, `:216`).

- **MCP server** (`src/rememb/mcp_server.py`): the low-level `mcp` SDK
  server over stdio, or over SSE on 127.0.0.1:8765 when started by hand from
  a terminal (`src/rememb/cli.py:169-177`, `src/rememb/mcp_server.py:1006-1033`).
  Eighteen tools.
- **Store registry** (`src/rememb/mcp_stores.py`): the `global` store at the
  home directory plus one store per `--project` argument. The model picks one
  through a `store` enum on each tool (`src/rememb/mcp_stores.py:50-75`,
  `src/rememb/mcp_server.py:136-146`).
- **Hooks** (`src/rememb/hooks.py`): `rememb hook post-tool`, `stop` and
  `session-start`, reading the host's JSON payload on stdin.
- **Installer** (`src/rememb/install.py`): writes an MCP block, the rules text
  and, for Cursor and Claude Code, the three hook commands into eleven hosts'
  config files. It is a dry run unless `--apply` is given
  (`src/rememb/install.py:19-29`, `:97-117`, `:400-463`).
- **Web UI** (`src/rememb/web/`, `src/rememb/static/`): FastAPI on
  127.0.0.1:18181 over the global store only (`src/rememb/config.py:15-16`,
  `src/rememb/web/deps.py:17-19`).

Storage sits behind a two-backend protocol (`src/rememb/storage/base.py:13-38`).
The JSON backend keeps the list in `.rememb/entries.json` under an `flock`
(`src/rememb/storage/json_backend.py:22-102`, `src/rememb/storage/locking.py:16-56`).
The SQLite backend keeps one row per entry with the whole entry as a JSON
`payload`, plus `section`, `content` and three timestamp columns
(`src/rememb/storage/sqlite_backend.py:22-35`). Switching the config key to
`sqlite` migrates the JSON file and renames it `entries.json.migrated`
(`src/rememb/storage/sqlite_backend.py:144-162`).

Both backends implement a mutation as read everything, modify the list, write
everything. The JSON backend rewrites the file in place under the lock. The
SQLite backend runs `DELETE FROM entries` and re-inserts every row inside
`BEGIN IMMEDIATE` (`src/rememb/storage/json_backend.py:78-102`,
`src/rememb/storage/sqlite_backend.py:79-82`, `:126-142`).

### Deployment and ergonomics

`pip install rememb` and an IDE restart is the whole setup. Python 3.11 or
later, no service, no API key and no model download. The store is
human-readable JSON by default and repairable by hand. If `entries.json`
stops parsing, `load_entries` copies it to `entries.json.corrupted` and
recovers every object that has an `id`, then overwrites the file with what it
recovered (`src/rememb/storage/json_backend.py:41-71`).

Initialising a project store adds only `.rememb/entries.db` to the project's
`.gitignore` (`src/rememb/store/crud.py:605-617`). The JSON backend is the
default, so `.rememb/entries.json` is not ignored. There is no `init`
command: `_assert_initialized` tells the user to run `rememb init`, and the CLI
registers `mcp`, `hook` and `install` (`src/rememb/store/crud.py:84-86`).
Stores are created on first use instead.

## 4. Essential Implementation Paths

**Agent write.** The `rememb_write` handler fills a missing section with
`context` when the store has one, then calls `write_entry` or `write_entries`
with `skip_duplicates=True` (`src/rememb/mcp_server.py:377-411`, `:129-133`).
`write_entries` refuses a batch past `max_entries`, 100,000 by default, then
checks each `(section, content)` pair against every stored row and the rest of
the batch (`src/rememb/store/crud.py:514-537`, `src/rememb/config.py:57`).

**Hook write.** `run_hook` resolves the store and dispatches on the event
(`src/rememb/hooks.py:228-245`). `resolve_hook_root` walks up from the payload's
`cwd` to the nearest initialised `.rememb` other than the home directory's,
else the global store (`src/rememb/hooks.py:44-54`). `post-tool` skips tools
named `rememb_*`, and `read`, `grep`, `glob` and `ls` unless they failed
(`src/rememb/hooks.py:123-130`, `src/rememb/config.py:34`). It writes the tool
name, the folder, and input and output clipped to 200 characters each into
`actions`, tagged `hook` and `auto` (`src/rememb/hooks.py:133-140`,
`src/rememb/config.py:27-33`). `stop` writes a handoff of `stopped`, `failed`,
`open` and `cwd`, tagged `handoff` and `hook` (`src/rememb/hooks.py:143-152`).
A duplicate is swallowed (`src/rememb/hooks.py:155-161`).

**Retrieval.** `search_entries` selects live entries, optionally filtered by
section and exact tag, and calls `_keyword_search`. It then bumps
`access_count` and `last_accessed` on every hit through a full-store mutation
(`src/rememb/store/crud.py:1092-1146`).

**Context injection.** `build_session_start_block` writes store paths, counts
per section and the top 50 tags. Then come every `handoff` entry, newest
first, and the ten most recently updated entries, each clipped to 160
characters. Non-handoff entries are dropped from the end until the block fits
2 KiB (`src/rememb/hooks.py:164-212`, `src/rememb/config.py:22-26`). The block
goes out as Claude Code's `additionalContext`, Cursor's
`additional_context`, or plain text (`src/rememb/hooks.py:215-225`).

**Update, delete, restore.** `edit_entries`, `delete_entries`,
`restore_deleted_entry` and `restore_entry_version`, described in section 2,
back `rememb_edit`, `rememb_delete` and `rememb_restore`
(`src/rememb/mcp_server.py:350-363`, `:413-463`). `rememb_versions` and
`rememb_diff` read the history (`src/rememb/store/crud.py:1225-1288`).

**Removal.** `rememb_consolidate` calls `consolidate_entries` on one section
or all. `rememb_clear` calls `clear_entries` when the model passes
`confirm: true` (`src/rememb/mcp_server.py:465-491`).

**Schema.** The entry dict is assembled at `src/rememb/store/crud.py:543-552`.
The SQLite table is at `src/rememb/storage/sqlite_backend.py:22-35`.

## 5. Memory Data Model

An entry is `id`, `section`, `content`, `tags`, `version`, `history`,
`created_at` and `updated_at`, with `deleted_at`, `access_count` and
`last_accessed` added when they apply (`src/rememb/store/crud.py:543-552`,
`:847`, `:1139-1140`). A `history` item is a snapshot of `version`,
`section`, `content`, `tags`, `created_at`, `updated_at` and `deleted_at`. It
records no operation name, actor or reason
(`src/rememb/store/crud.py:372-381`). The history lives inside the entry, so
it is exported, consolidated and cleared with it.

Sections are the only built-in taxonomy and are per store. Removing a section
from the config moves its entries to `uncategorized` and stamps `updated_at`
(`src/rememb/store/crud.py:233-267`).

**Scope.** There is no scope field on an entry. A store is a directory, and
the boundary is which directory a call reaches. Four paths reach a store, and
they need not agree:

- **The installed MCP server** runs `rememb mcp` with no arguments, so its
  only store is the global one (`src/rememb/install.py:16-17`, `:182-183`).
- **A manual MCP config** with `--project` adds a store per path. The model
  chooses among them per call with `store`, default `global`
  (`src/rememb/cli.py:145-158`, `src/rememb/mcp_server.py:226-230`).
- **The hooks** write to the nearest initialised project store above the
  working folder, else the global store (`src/rememb/hooks.py:44-54`).
- **The web UI** reads and writes the global store only
  (`src/rememb/web/deps.py:17-19`).

A project store is initialised on first use through `ensure_store_root`,
whose only caller is the MCP tool dispatch for a `--project` store
(`src/rememb/mcp_stores.py:103-116`, `src/rememb/mcp_server.py:101-103`). So
with the installer's config every project shares the home-directory store,
and SessionStart injects one project's recent entries into every other.

**Time.** `created_at` and `updated_at` are record times. `updated_at` moves on
every edit, delete, restore and section migration. There is no validity time.

## 6. Retrieval Mechanics

`_keyword_search` builds one string per entry from section, tags and content,
lowercased with whitespace collapsed (`src/rememb/store/crud.py:116-124`).
The score adds three terms (`src/rememb/store/crud.py:137-157`):

- 1.0 when the whole normalised query is a substring of that string;
- the share of query tokens found among the string's tokens;
- the share of query tokens found among the tag tokens alone.

Tokens are `[\w-]+` runs (`src/rememb/store/crud.py:58`). Entries scoring zero
are dropped, the rest sorted and cut to `top_k`, five by default
(`src/rememb/config.py:21`). A tag that matches counts twice, once in the
document and once on its own. Ties keep storage order.

The scan runs over every live entry in Python on each call, after loading the
whole store (`src/rememb/store/crud.py:1123-1128`). There is no index, no
stemming, no recency term and no vector arm. The agent rules hand relevance to
the model: *"Apply your own semantic relevance judgment after keyword search"*
(`src/rememb/agent_rules.py:25`).

The MCP reply is markdown grouped by section, with id, score, tags and date,
and content clipped to `search_excerpt_chars`, 160 by default.
`max_chars: 0` returns the full body (`src/rememb/mcp_server.py:189-195`,
`src/rememb/store/crud.py:1337-1385`). `rememb_read` returns every live entry
in a section or the store, and `rememb_read_page` pages them by storage order
or recency (`src/rememb/store/crud.py:1008-1089`).

Failure modes follow from the scorer. A query that shares no token with an
entry returns nothing, so a synonym misses. A query word that appears in
most entries, such as a hook entry's `tool:` or `cwd:` prefix, scores them
all. Hook entries sit in the same pool as agent-written facts.

## 7. Write Mechanics

The agent writes memories explicitly through `rememb_write`, and the hooks
write two kinds of record automatically. No language model is involved at any
point. Deduplication is exact: the guard keys on section plus the content
after whitespace collapse, case kept (`src/rememb/store/crud.py:168-184`,
`:520-537`). `consolidate_entries` keys on lowercased text, so it merges
entries the guard let through. It keeps the longer text, the union of tags,
the earliest `created_at`, the latest `updated_at` and summed access counts
(`src/rememb/store/crud.py:713-797`).

`rememb_edit` has no duplicate guard, so the agent can rewrite any entry to
text that already exists elsewhere (`src/rememb/store/crud.py:934-985`).

The hook dedup has a consequence for handoffs. `format_stop_entry` fills
`stopped` with *"session stopped in"* and the folder, and `failed` and `open`
with `none`, when the payload carries none of the keys it reads
(`src/rememb/hooks.py:143-152`). Those entries are identical for every stop
in one folder. The first is stored and each later one is dropped as a
duplicate, so the handoff SessionStart puts first is the oldest.

### Operational cost

Writes block the caller only for a local file write, and a new entry is
searchable on return. The cost grows with the store, not the change. Every
write, edit, delete, restore and search hit reads and rewrites every entry,
history snapshots included (`src/rememb/storage/json_backend.py:78-102`,
`src/rememb/storage/sqlite_backend.py:126-142`). Hook entries arrive once per
non-read tool call. A search over N entries is O(N) tokenisation plus an O(N)
rewrite. The JSON rewrite happens in place after `seek(0)`, unlike
`save_entries`, which writes a temp file and renames it
(`src/rememb/helpers.py:95-108`). A crash mid-write leaves a truncated file for
the salvage path in section 3.

On the read path the SessionStart block is bounded at 2 KiB and enters once
per session as hook context. Search replies are bounded by `top_k` and the
excerpt length. `rememb_read` with no section is unbounded.

## 8. Agent Integration

Eighteen MCP tools: `rememb_list_stores`, `rememb_get`, `rememb_recent`,
`rememb_list_tags`, `rememb_read`, `rememb_read_page`, `rememb_search`,
`rememb_versions`, `rememb_restore`, `rememb_diff`, `rememb_write`,
`rememb_edit`, `rememb_delete`, `rememb_clear`, `rememb_stats`,
`rememb_consolidate`, `rememb_list_skills` and `rememb_use_skill`
(`src/rememb/mcp_server.py:523-542`). Each carries an annotation set:
read-only, additive or destructive (`src/rememb/mcp_server.py:578-590`).

The annotation on `rememb_search` is wrong. It is marked
`readOnlyHint: True` and described as *"Safe, read-only"*
(`src/rememb/mcp_server.py:750-777`), and `search_entries` writes
`access_count` and `last_accessed` and rewrites the store on every hit
(`src/rememb/store/crud.py:1132-1144`). The suite asserts both facts in
different files: the annotation table at `tests/test_mcp_server.py:72` and
`:116`, and the access count at `tests/test_store.py:156-165`. A host that
auto-approves read-only tools runs a store-wide write without asking.

The model has full agency over memory. It writes, edits, deletes, restores,
reads deleted text, merges duplicates and wipes a store, all from one
surface. `rememb_clear` is gated by a `confirm` argument the model supplies,
and by a rule asking it to clear *"only when the user explicitly requests a
full reset"* (`src/rememb/mcp_server.py:465-469`, `src/rememb/agent_rules.py:42`).

`rememb_list_skills` and `rememb_use_skill` serve the 61 bundled skill files
as instruction text (`src/rememb/utils.py:152-190`, `:347-356`). They are
procedural content shipped with the package, not memory the agent writes.

Automatic injection is the SessionStart block. Compaction is not handled:
the installer registers only SessionStart, PostToolUse and Stop
(`src/rememb/install.py:25-29`). Adapting to another host means writing that
host's hook registration. The hook payload parser already accepts several key
spellings (`src/rememb/hooks.py:36-41`).

## 9. Reliability, Safety, and Trust

**Correction is reversible and unrecorded.** The history list makes an edit or
delete recoverable from inside the entry, and the agent can diff and restore
it. Two things keep it from being a mutation audit. A snapshot names no
operation, actor or reason, and `restore_entry_version` writes an ordinary
snapshot, so a restore and an edit look the same afterwards
(`src/rememb/store/crud.py:372-381`, `:1236-1252`). And `rememb_consolidate`
and `rememb_clear` delete entries with their histories and write nothing
(`src/rememb/store/crud.py:799`, `:891-895`). The README calls the store an
*"audit trail"* (`README.md:7`), and the code keeps a revision list that the
agent's own tools can erase. `audit_log` is withheld.

**Consolidation can hide a live memory.** `_consolidate` iterates every row
and never consults `deleted_at` (`src/rememb/store/crud.py:738-751`). If a
deleted entry precedes a live one with the same lowercased text, the live one
is the loser. Its id and history are dropped and its text merged into the
deleted keeper, which stays deleted. The tool description says losing entries
are *"not restorable"* (`src/rememb/mcp_server.py:907-918`).

**The near-tombstone is a side effect.** The duplicate guard refuses a write
whose section and exact text match a deleted row
(`src/rememb/store/crud.py:520-532`). That stops the identical sentence in the
identical section. It is the deleted record itself, not a record of the
rejected value. A trailing period, another section or `rememb_edit` walks past
it, and consolidate or clear removes it. The error names the deleted id, which
`rememb_restore` accepts. The `tombstone` mark is withheld, and no test
exercises the guard against a deleted row.

**Scope.** Isolation between projects is a directory boundary the default
install does not use. The `store` argument is chosen by the model, and no
read path filters on a stored key. `scope_enforced` is withheld: a physical
partition is a real boundary and a different one.

**Prompt injection persists.** Clipped tool output is stored verbatim, and
the hook skips only reads, greps, globs and listings
(`src/rememb/hooks.py:123-140`). A fetched page or command output then sits in
`actions` and can reach the next session's SessionStart block. Nothing labels
an entry by source beyond the `hook` and `auto` tags.

**Privacy.** Delete is soft and the text stays in the store, readable by the
agent with `include_deleted`. `clear_entries` empties the list. Under SQLite
the freed pages are not overwritten, since the backend sets no
`secure_delete` (`src/rememb/storage/sqlite_backend.py:47-59`). `SECURITY.md`
states that hook output is stored as plaintext (`SECURITY.md:58`).

**Concurrency.** The JSON backend holds an exclusive `flock` across each
read-modify-write, and SQLite uses `BEGIN IMMEDIATE` with a process-wide lock
around one shared connection (`src/rememb/storage/json_backend.py:83-102`,
`src/rememb/storage/sqlite_backend.py:41-59`). Two processes, such as a hook
and the MCP server, serialise on the store. The suite's lock test checks
cross-process exclusion for `r+` (`tests/test_storage.py:63-91`).

**Uncertainty.** None is representable. Entries are live or deleted, and the
rules call the store authoritative.

## 10. Tests, Evals, and Benchmarks

I read the suite statically. Nothing was installed, built or run, and I make
no claim that any test passes. The screen flagged `tests/conftest.py` as
build-time execution and `server.json` as an MCP manifest, and found unpinned
manifests under `src/rememb_skills`.

The 49 test functions cover:

- the store (`tests/test_store.py`, 12): write, edit, history, batch writes,
  delete, versions, diff, restore, export, consolidate, section migration and
  clear;
- the MCP surface (`tests/test_mcp_server.py`, 8): the tool contract,
  annotations and each handler, with `_get_root` patched to a temporary store;
- hooks (`tests/test_hooks.py`, 8), the web API (`tests/test_web.py`, 4),
  storage backends and locking (`tests/test_storage.py`, 5), the installer
  (`tests/test_install.py`, 5), the CLI (`tests/test_cli.py`, 4), SSE routes
  (`tests/test_mcp_sse.py`, 2) and one opt-in Docker build
  (`tests/test_docker.py:11-14`).

**Negative retrieval assertions.** `test_recent_page_search_and_tags` writes
two entries matching `alpha`, edits and deletes one, and asserts that default
search returns exactly the live one. The same test asserts that
`include_deleted=True` returns both (`tests/test_store.py:135-152`). The
deleted entry matches on content and tag, so the exclusion is the filter and
not a miss, and the exact-list equality cannot pass on an empty result.
`test_entries_hide_deleted_and_support_history` asserts the same over the
web list route (`tests/test_web.py:30-46`). That earns `negative_eval`, about
soft-deleted content on the read path.

**What is not tested.** The store routing test writes to a project store and
counts it, and asserts nothing about the global store
(`tests/test_mcp_server.py:217-249`). No test covers a write refused by a
deleted row, consolidation over a deleted row, the SessionStart block across
two projects, or repeated Stop handoffs. The consolidate tests use only live
duplicates (`tests/test_store.py:192-205`).

There is no benchmark, eval harness or retrieval-quality test, and no paper.

Tests I would want: a live entry and a deleted one with the same lowercased
text through `rememb_consolidate`; a SessionStart from project B after writes
from project A under the installed config; an assertion that a read-only tool
leaves the store file unchanged.

## 11. For Your Own Build

### Steal

- **Keep the prior state inside the record on every change.** A snapshot list
  appended before each edit and delete makes `diff` and `restore` one
  function each, and a restore that appends a new head keeps the path back.
- **Exclude soft-deleted rows in one helper every read calls.** A single
  `_active_entries` with an explicit opt-in flag is easy to test and hard to
  bypass by accident.
- **Capture tool calls without a model, clipped and deduplicated.** A hook that
  writes the tool name, folder and a bounded slice of input and output costs
  nothing per call, and a duplicate check drops a retried call.
- **Mark the store a call reached in the reply.** Prefixing each result with
  `[store=id]` when several stores are configured shows the model which
  boundary it read from (`src/rememb/mcp_server.py:149-153`).

### Avoid

- **A read-only annotation on a tool that writes.** Hosts act on these hints.
  Record access counts in a separate append, or drop them, rather than
  rewriting the store from a search.
- **Removal verbs that bypass the history.** If edits are recoverable, merge
  and wipe must leave at least a record of what they took, or the history
  covers only the safe operations.
- **Housekeeping that reads deleted rows.** Dedup and merge passes should start
  from the same live-row helper the reads use.
- **Two components that resolve the store differently.** An installer that
  configures the global store, beside hooks that prefer the nearest project
  store, splits one session's memory across two places once a project store
  exists.

### Fit

This suits one developer who wants an inspectable notebook the agent keeps,
with undo, across IDEs on one machine, and who is content that every project
shares it. The store is a JSON file you can read and edit, and there is
nothing to run. It stops fitting as the store grows, since every write and
every search hit rewrites all of it. It does not fit a team, a correction
that must stick, or a store where removals must be accountable, since the
agent holds every verb and two of them leave no trace.

## 12. Open Questions

- Whether the duplicate guard's reach into deleted rows is intended as a
  block on re-assertion, or an accident of building the map from all rows.
- Whether committing `.rememb/entries.json` to a project repository is
  intended, since only `entries.db` is ignored.
- Whether the installer should pass `--project` for a project install, so the
  MCP server and the hooks address the same store.
- Which payload keys Cursor and Claude Code send to the Stop hook, which
  decides whether handoffs differ from one stop to the next. Answering that
  needs a run.
- Whether the four Anthropic-licensed skill directories reach the PyPI
  artifact. The package configuration includes them; the artifact was not
  inspected.

## Appendix: File Index

- **Storage and schema:** `src/rememb/storage/base.py`,
  `src/rememb/storage/json_backend.py`, `src/rememb/storage/sqlite_backend.py`,
  `src/rememb/storage/locking.py`, `src/rememb/helpers.py`,
  `src/rememb/config.py`.
- **Write, update, delete, restore:** `src/rememb/store/crud.py`.
- **Retrieval:** `src/rememb/store/crud.py` (`_keyword_search`,
  `search_entries`, `read_entries_page`).
- **Context injection and capture:** `src/rememb/hooks.py`.
- **MCP:** `src/rememb/mcp_server.py`, `src/rememb/mcp_stores.py`.
- **Install and rules:** `src/rememb/install.py`, `src/rememb/agent_rules.py`.
- **Web UI:** `src/rememb/web/app.py`, `src/rememb/web/deps.py`,
  `src/rememb/web/routes/entries.py`, `src/rememb/web/routes/system.py`,
  `src/rememb/static/app.js` (API calls only).
- **CLI and paths:** `src/rememb/cli.py`, `src/rememb/utils.py`.
- **Tests:** `tests/test_store.py`, `tests/test_mcp_server.py`,
  `tests/test_hooks.py`, `tests/test_web.py`, `tests/test_storage.py`; headers
  and test names of the other four files.

Not read: the bundled skills under `src/rememb_skills` beyond their
`LICENSE.txt` files and the `rememb` skill's opening, the web UI's rendering
code, `CHANGELOG.md` and `MCP_TOOLS.md`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root.

- `git grep -n -i -E 'tombstone|rejected|denylist|blocklist' -- src/rememb tests` — one hit, the test name `test_duplicate_post_tool_is_rejected` at `tests/test_hooks.py:77`; control `git grep -c -E 'deleted_at' -- src/rememb/store/crud.py` — 7.
- `git grep -n -i -E 'valid_from|valid_to|valid_at|valid_until|event_time|bitemporal|as_of' -- src/rememb tests` — no match; control `git grep -c -E 'created_at' -- src/rememb/store/crud.py` — 8.
- `git grep -n -i -E 'candidate|verified|trust|confidence|pending|status' -- src/rememb/store src/rememb/storage src/rememb/mcp_server.py` — three hits, all `_batch_status_lines` in `src/rememb/mcp_server.py`; control `git grep -c -E '"version"' -- src/rememb/store/crud.py` — 8.
- `git grep -n -i -E 'project_id|user_id|tenant|namespace|agent_id|scope' -- src/rememb/store src/rememb/storage` — no match; control `git grep -c -E 'section' -- src/rememb/store/crud.py` — 131.
- `git grep -n -i -E 'audit|event_log|events' -- src/rememb` — hits only `HOOK_EVENTS`, `CURSOR_HOOK_EVENTS`, `CLAUDE_HOOK_EVENTS` and the installer's hook mutation; control `git grep -c -E 'history' -- src/rememb/store/crud.py` — 10.
- `git grep -n -i -E 'approve|approval|review|pending' -- src/rememb` — rule and tool-description text asking the model to review near-duplicates, the hook's `pending` payload key, the installer's change list and UI previews; no state; control `git grep -c -i 'confirm' -- src/rememb/mcp_server.py` — 7.
- `git grep -n -E '_is_deleted_entry|_deleted_at\(' -- src/rememb/store/crud.py` — definitions at 384-390 and uses at 435, 844, 865, 1138, 1159, 1219 and 1231; none inside `consolidate_entries` at 696-812 or the duplicate map at 520-537.
- `git grep -n -E '(^|[^_a-z])init\(' -- src/rememb` — the definition at `src/rememb/store/crud.py:563` and one caller, `src/rememb/mcp_stores.py:113`; `ensure_global_root` receives `init` as an argument; control `git grep -n '@app.command' -- src/rememb/cli.py` — three commands, `mcp`, `hook` and `install`.
- `git grep -n -E 'embedding|vector|faiss|chroma' -- src/rememb` — no match; control `git grep -c -E '_keyword_search' -- src/rememb/store/crud.py` — 2.
- `git grep -n -i -E 'arxiv|bibtex|@article|doi\.org|CITATION' -- . ':!src/rememb_skills'` — no match; control `git grep -c -i 'mcp' -- README.md` — 30.
- `git grep -n -i -E 'renamed|formerly|previously known' -- README.md CHANGELOG.md` — no match; `git log --oneline` lists `22bcba7`, *"rename project from memdir to rememb"*, dated 11 April 2026.

## History

**2026-12-19** — [`f4e2413b1dc60c6ef72867b1caa63ddcb657746f`](https://github.com/LuizEduPP/Rememb/commit/f4e2413b1dc60c6ef72867b1caa63ddcb657746f) — first report, at the head of `main`, a merge of pull request 29 dated 15 November 2026, 13 commits after tag `v0.4.19`. One mark, `negative_eval`, on soft-deleted entries ([section 10](#10-tests-evals-and-benchmarks)); `tombstone`, `audit_log` and `scope_enforced` are withheld with reasons in [section 9](#9-reliability-safety-and-trust). Screened before reading: one auto-run surface, `server.json`; one build-time execution point, `tests/conftest.py`; six unpinned surfaces, five of them under `src/rememb_skills`. Read only; nothing installed, built or run.

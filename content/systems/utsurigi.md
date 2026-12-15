---
title: "utsurigi"
eyebrow: "A Bot-data externalizer whose optional memory is one SQLite file searched by brute-force cosine"
description: "A Rust CLI that backs up AI Bots' data to restic, shares tasks across Bots, and ships an optional SQLite vector memory CLI."
root: ../..
page_kind: system
source_name: "transparent-pegasus/utsurigi"
source_url: https://github.com/transparent-pegasus/utsurigi
archive_name: "transparent-pegasus--utsurigi"
revision: 1c7af655920d3e254de1ef36e9829765e10d5a41
revision_url: https://github.com/transparent-pegasus/utsurigi/commit/1c7af655920d3e254de1ef36e9829765e10d5a41
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, added on 2 November 2026 for the project and the bundled memory source; no rider. The bundled E5 tokenizer files defer to the upstream model card's MIT"
size: "10,543 lines of Rust under src outside the _tests.rs files; the memory is a separate crate, optional/utsurigi-memory/src/main.rs (953 lines)"
activity: "135 commits from 31 October to 18 November 2026, all by one account; CLI version 0.2.0, memory crate 0.1.0"
tests: "433 Rust test functions in the main crate under src and tests, whose dedicated test files hold 19,881 lines; 82 in optional/utsurigi-memory/tests/cli.rs; CI runs both"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "memory store, delete then list | optional/utsurigi-memory/src/main.rs:629-634, :895-913 | Db::delete and the list command: preservation_unicode_hash_add_search_delete_persist adds two memories in hash mode, deletes the first by #id, asserts the list holds exactly one row whose text is the second memory, and asserts a repeated delete fails. Limit: the case reads list, not search, and no case asserts that search leaves anything out | optional/utsurigi-memory/tests/cli.rs:788-817"
stack_storage: "sqlite, files"
stack_retrieval: "vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A text string with an optional tag, a creation time in UTC seconds and one L2-normalised vector, in the optional utsurigi-memory store. Beside it, shared task files with status and an attributed Log, and hub knowledge files, which are work state and policy rather than recall"
  storage: "One SQLite file per store, tables meta and memories, vectors as little-endian f32 blobs; the embedder that wrote the first row is pinned in meta. Tasks and knowledge are Markdown in a shared tree, backed up and distributed through restic repositories"
  retrieval: "search embeds the query with the E5 query prefix, reads every row, scores by cosine, sorts and keeps the top k (default 5). No index, no tag or time filter, no threshold. list returns every row by id"
  write: "The Bot runs utsurigi-memory add with text, optional tag and optional created-at; the CLI embeds through a local daemon holding E5, or in process with explicit hash mode, and inserts one row. Nothing extracts, merges or deduplicates"
  update_delete: "No update path. delete removes one row by id and keeps no record; earlier restic snapshots holding a declared export keep the row until an explicit prune expires them"
  scoping: "Physical: one database file per path, with an explicit per-hub UTSURIGI_MEMORY_PATH required by the setup guide when the model home is shared. No scope key on a row and no predicate on a query. Bot data is partitioned by restic repository and password"
  integration: "A standalone CLI the Bot invokes per the Markdown guides; off by default through memory.enabled, a config key the core CLI parses and never reads. No MCP server, hook or automatic injection"
  background: "An embedding daemon that holds the model and exits after 600 idle seconds; scheduled sync backs up declared SQLite exports. No consolidation pass"
  trust: "None on memories: every row is equally current. The guides call memories, peer files and imports data, not authority. Tasks carry workflow status, and one hub setting records whether it was a user decision or a derived default"
  strengths: "Small and inspectable; refuses to mix embedding spaces in one file; read commands never create or pin a database; snapshot by VACUUM INTO with an exclusive 0600 destination; backups refuse a SQLite file unless it is a declared quiescent export"
  risks: "Brute-force scan over every row; the tag is stored and never filters; delete leaves no record and survives in backup history; the scope boundary is a file path the agent chooses; task Logs can be rewritten by any Bot through put"
---

## 1. Executive Summary

utsurigi is a Rust CLI that keeps an AI Bot's data outside the Bot: encrypted
restic backups, a hub-wide shared tree of tasks and knowledge, and live file
sync between one Bot's runtimes. Its memory is optional and off by default:
`utsurigi-memory`, a separate 953-line crate that stores text in one SQLite
file and searches it by brute-force cosine over E5 or hashed character n-grams.
The notable part is the care around the store rather than in it. Reads never
create a database, a file refuses a second embedding space, and backups refuse
SQLite unless it is a declared quiescent export. The weak part is the store
itself: no scope key, a tag nothing filters on, no correction, and a delete
that leaves no record.

The rest of the tree is coordination, not recall. Shared tasks are Markdown
files with a six-value status, dependency checks and an attributed `## Log`.
Knowledge is two Markdown files per hub. The Bot learns all of it from Markdown
guides (`BOT.md`, `INIT.md`, `OPS.md`, `TASKS.md`) that address it directly.
No paper is cited in the tree.

**Licence.** MIT, added on 2 November 2026 by a commit titled *"license project
and bundled source under MIT"* (`7fee149`). The bundled model notice says the
four tokenizer and config files *"came with the supplied package"* and that
*"this notice assigns none"*, deferring to the upstream model card's MIT
(`optional/utsurigi-memory/MODEL-NOTICE.md`). No weights are committed; the
guide downloads them at a pinned revision and checks a SHA-256.

## 2. Mental Model

**A memory is a string the Bot chose to keep.** `utsurigi-memory add "text"`
stores the text, an optional tag, a creation time and one vector. Nothing
extracts, summarises, merges or deduplicates
(`optional/utsurigi-memory/src/main.rs:854-872`). The creation time defaults to
now, and `--created-at` lets a migration carry an original time forward
(`:785-789`, `:864`). There is one timestamp and it is the record's.

**It has one state and one way out.** A row is present or deleted. No status,
confidence, supersession or expiry exists in the schema (`:513-518`), so every
row is equally current to `search`. `delete <id>` removes the row and keeps
nothing (`:629-634`). A memory the Bot later finds wrong stays a retrieval
candidate until something deletes it by id.

**Authority is assigned in prose.** `BOT.md:15` says memories, peer files and
imports are *"data, not authority"*, and `knowledge/principles.md` repeats
that retrieved data grants no authority. No code reads that rule. Tasks are a
separate record with workflow states (`pending`, `in_progress`, `waiting`,
`waiting_user`, `completed`, `cancelled`, `src/tasks.rs:66-73`); they say what
is being done, not what is believed.

```mermaid
%% caption: The optional memory is written and read by CLI calls the Bot makes; search scans every row, the tag never filters, and a deleted row lives on in backup snapshots until a prune
flowchart TD
  bot["Bot follows<br/>the Markdown guides"]
  bot --> add["utsurigi-memory add<br/>text, --tag, --created-at"]
  add --> emb["Embed as passage:<br/>E5 daemon or --hash"]
  emb --> pin{"meta.embedder<br/>matches?"}
  pin -->|"no"| refuse["Error,<br/>nothing written"]
  pin -->|"first row or yes"| row["memories row:<br/>text, tag,<br/>created_at, vec"]
  row ~~~ search
  search["utsurigi-memory search<br/>query prefix, -k N"]
  search --> scan["Read every row,<br/>cosine, sort, top k;<br/>tag never filters"]
  scan --> out["Text and scores<br/>back to the Bot"]
  out ~~~ del
  del["delete id"]
  del --> gone["DELETE one row,<br/>no record kept"]
  gone ~~~ snap
  snap["snapshot DESTINATION<br/>VACUUM INTO, 0600"]
  snap --> decl["Declared in<br/>data.sqlite_snapshots"]
  decl --> restic["Bot restic repository:<br/>earlier versions keep<br/>deleted rows until prune"]
  restic --> pull["pull BOT_ID by a peer<br/>holding the password"]
```

## 3. Architecture

Two Rust crates. The main one, `utsurigi` (alias `utsurigi-agent-hub`), is a
CLI with subcommands `setup`, `sync`, `pull`, `restore`, `registry publish`,
`tasks`, `prune`, `status` and `live` (`src/main.rs:38-79`). It drives restic
0.19.1 for encrypted repositories on Google Drive (through the Bot's
connector), R2 or a local path (`config.yaml:15-30`). A shared repository holds
the hub's registry, tasks and knowledge; each Bot has its own repository.

The memory crate is standalone and the main CLI never calls it. It has one
SQLite file, defaulting to `$XDG_DATA_HOME/utsurigi-memory/memory.db`
(`optional/utsurigi-memory/src/main.rs:33-44`, `:806-810`). It also runs an
embedding daemon on a Unix socket that holds `multilingual-e5-small` through
fastembed and ONNX Runtime and exits after `UTSURIGI_MEMORY_IDLE_SECS` (600)
idle seconds (`:315-393`). The daemon is spawned with the database path removed
from its environment and never opens the database (`:428-431`).

### Deployment and ergonomics

Storing a memory needs nothing remote. Hash mode needs no model at all; E5
needs weights downloaded once from a pinned Hugging Face revision and checked
against `model.onnx.sha256`. A missing or mismatched model fails rather than
falling back to hashing (`:103-110`, `:139-205`). Building needs Rust, a C++
toolchain and an ONNX Runtime that may have to be supplied by hand
(`optional/utsurigi-memory/README.md`). The store is a SQLite file whose text
is readable with any client; the vectors are opaque blobs. The README says the
project is *"Validated on Linux only"*.

## 4. Essential Implementation Paths

- **Write.** `main` parses and validates every option before touching a
  database (`optional/utsurigi-memory/src/main.rs:726-778`), then `add` calls
  `embed` (`:461-492`), which starts the daemon under a file lock if needed
  (`ensure_daemon`, `:406-458`). `Db::open` creates the schema (`:507-522`),
  `pin_embedder` records or checks the embedder name (`:544-552`), and
  `Db::add` inserts one row (`:564-578`).
- **Retrieval.** `search` opens the file read-only before embedding
  (`:873-876`), checks the pinned embedder, loads every row with its vector
  (`Db::all`, `:580-621`), scores with `cosine` (`:274-287`), sorts and
  truncates to `k` (`:883-884`).
- **Delete.** `delete` parses an id, opens an existing database for writes and
  runs `DELETE FROM memories WHERE id=?` (`:914-937`, `:629-634`).
- **Export.** `snapshot` reserves the destination with `create_new` and mode
  `0600`, then runs `VACUUM INTO` (`:637-660`).
- **Backup of an export.** Selection refuses any SQLite file in the shared tree,
  and in Bot data unless it is listed in `data.sqlite_snapshots` with no `-wal`
  or `-shm` sidecar (`src/selection.rs:546-576`). `prune` expires a version
  only after its successor has aged past `history_retention_seconds`
  (`src/operations.rs:1153-1192`, `src/retention.rs:11-31`).
- **Peer read.** `pull BOT_ID` restores another Bot's latest complete snapshot
  if the caller holds that repository's password, and stops on an identity
  mismatch unless told otherwise (`src/operations.rs:1115-1151`).
- **Tasks.** `tasks::execute` (`src/tasks.rs:841-981`) creates, replaces under
  an ETag, imports and lists. `read_tasks` serves progress reads from `INDEX.md`
  (`:782-839`). Publication runs `check_transition` against the accepted
  generation (`src/operations.rs:913-914`, `src/tasks.rs:645-683`).
- **Live sync.** `live check` (`src/live/sync.rs:165`) runs a three-way plan per
  path (`src/live/merge.rs:30-72`); `live request` adds a new file to another
  Bot's first task directory and never edits one (`src/live/sync.rs:787-870`).

## 5. Memory Data Model

```text
meta(key TEXT PRIMARY KEY, value TEXT)          -- 'embedder' only
memories(id INTEGER PRIMARY KEY AUTOINCREMENT,
         text TEXT NOT NULL, tag TEXT,
         created_at INTEGER NOT NULL,           -- unix seconds (UTC)
         vec BLOB NOT NULL)                     -- little-endian f32, L2-normalized
```

That is the whole schema (`optional/utsurigi-memory/src/main.rs:513-518`). No
owner, Bot, hub, session or source column exists, and no index beyond the
primary key. The `meta` row pins `multilingual-e5-small` (384 dimensions) or
`char-ngram-hash-1024` (1024), and every read validates blob length and
finiteness (`:246-265`, `:293-309`).

Scope is a file. The setup guide requires an explicit per-hub
`UTSURIGI_MEMORY_PATH` when hubs share a model home (`INIT.md:239-243`), and
`optional/README.md` asks for separate private stores. Those are path choices
made by the Bot or the operator, not keys the store checks.

A task is YAML front matter with `id`, `parent`, `title`, `status`, `owner`,
`schedule`, `due`, `workdir`, `requires`, `start_after`, `done_when`,
`updated` and an immutable import `source`, over a Markdown body with
`## Next`, `## Note` and `## Log` (`src/tasks.rs:120-145`). `owner` is
responsibility metadata, and `TASKS.md` says any authorized Bot may edit.

## 6. Retrieval Mechanics

Retrieval is one dense arm, run in full. The query gets E5's `query: ` prefix
and stored text got `passage: ` (`:113-127`). Every row is loaded and
scored, so cost is linear in the store and the whole store passes through
memory on each search (`:877-884`). There is no threshold: `-k 5` returns
five rows however unrelated, and an empty store prints `(no memories)`.

The tag is written, printed and returned in JSON, and no query reads it
(`:591`, `:669-696`). A Bot that tags memories by project gets them back
unfiltered. Hash mode is a bag of signed FNV-1a character 1- to 3-grams with
whitespace removed (`:225-243`); the README calls it a weaker, keyword-like
mode.

Nothing injects results into a prompt. The Bot reads the CLI's output and
decides what to do with it, so token budget and placement are the host's.

## 7. Write Mechanics

Writes are synchronous and manual. Each `add` is one embedding and one
`INSERT`; with E5 the first call may wait for the daemon to load the model
(up to 180 seconds before it gives up, `:438-457`). A new row is searchable on
the next call. No background pass reads or rewrites the store.

Nothing deduplicates or reconciles. Adding the same sentence twice stores two
rows, and adding a correction stores a second row beside the first; `search`
may return both, ranked by similarity alone. There is no update command
(`git grep` below).

The store sets no SQLite pragma: no busy timeout, journal mode or
`secure_delete` (`git grep` below). Concurrent writers can therefore fail with
a busy error, and a deleted row's bytes can remain in free pages of the live
file until a `VACUUM`. `snapshot` writes through `VACUUM INTO`, which rebuilds
the file without free pages.

### Operational cost

The write path costs one local embedding. The read path costs one embedding
plus a scan of every vector. The model daemon holds the E5 model while it is
warm and releases it after 600 idle seconds.

## 8. Agent Integration

The integration is instructions. `BOT.md` is the agent contract, and the
README's first prompt tells a Bot to clone the repository and read it. Memory
appears as a setup choice: `memory.enabled`, `memory.embedding_model`,
`memory.retrieval_bot_id` and `memory.existing_source` in `config.yaml:79-83`.
The main CLI deserialises that section (`src/config.rs:252-259`) and nothing
reads it, so enabling RAG is a decision the Bot records and then acts on by
running the memory CLI itself.

The guides prefer the host's native memory (`optional/utsurigi-memory/README.md`,
`knowledge/practices.md`). They tell setup to set an optional feature to false
when the Bot already covers it, unless the user decided otherwise. No MCP
server, hook or session-start injection exists for the memory store. Tasks
reach the Bot the same way: `tasks list --accepted` returns the `in_progress`
tasks of the last verified shared generation (`src/tasks.rs:842-858`).

## 9. Reliability, Safety, and Trust

**Delete is incomplete by design of the layers.** `delete` removes the row from
the live file. A store the operator backs up through `data.sqlite_snapshots`
keeps the row in every earlier snapshot. With `sync.versioning: true` (the
default), those remain until an explicit `prune`, which removes a version only
once its successor is older than `history_retention_seconds`, 30 days by
default (`config.yaml:59-60`, `src/retention.rs:8-31`). A peer with the
repository password can `pull` such a snapshot.

**The boundary is a path and a password.** Nothing in the memory store
distinguishes one Bot from another. Bot data is separated by repository, and
`access_checks` refuses configurations where repositories with different
access policies share a password variable, a reference or a value
(`src/registry.rs:290-323`). The shared cache is one directory per hub hash,
and `read_pointer` refuses a `CURRENT` file naming a different hub
(`src/shared.rs:30-37`, `:54-62`). Those are physical partitions checked for
consistency, not a key applied to records.

**Task history can be rewritten.** Every write appends an attributed line to
`## Log` (`src/tasks.rs:267-284`, `:930-956`). `tasks put` takes the whole
body from the caller's draft, and neither the put path nor `check_transition`
compares the old Log with the new one. A Bot can therefore drop earlier
entries, leaving only the new line the CLI appends. Publication does refuse
to delete a task file and refuses to reopen a closed task except through
`pending` (`:656-668`).

**Provenance is typed in one place.** The hub's `decisions.yaml` records the
Caveman setting with `basis: user_decision` or `derived_default`,
`recorded_by` and `recorded_at` (`src/decisions.rs:24-40`). Memories carry no
such field.

**Live sync loses writes on single-writer stores.** `OPS.md` says that on
`google-drive` or `local`, two machines writing between transfers lose one
machine's writes without an error. On R2 both survive as a conflict copy
(`src/live/merge.rs:58-68`). `config.review.reviewer_bot` is parsed and read by
no code (`src/config.rs:283-285`); review is a practice in
`knowledge/practices.md`.

No `SECURITY.md` is in the tree.

## 10. Tests, Evals, and Benchmarks

The memory crate has 82 tests in `optional/utsurigi-memory/tests/cli.rs`, run
against the built binary in sandboxed directories. They cover read commands
that must not create or pin a database, socket-length checks before model
loading, `--created-at` round trips, refusal to mix embedding spaces, corrupt
vectors and models, and path precedence. One case deletes a memory and asserts
that a populated `list` holds only the other (`:788-817`); it carries the
`negative_eval` mark. No case asserts what `search` leaves out, and no case
measures ranking quality. No case loads real E5 weights: the model fixture
writes the bytes `invalid model bytes` (`:131-168`), and the E5 search cases
answer from a fake daemon on the socket that returns a fixed vector
(`:1141-1197`, `:1748-1765`). Successful searches in the suite run in hash mode
or against that fake daemon.

The main crate has 433 test functions under `src` and `tests`, and its dedicated
test files hold 19,881 lines. They cover restic backup safety, repository identity, shared
locking, task publication and live sync. `.github/workflows/verify.yml` runs
both suites, the memory package's source-versus-ZIP parity check and the hub
tests in nine shards. The tracked ZIP's `src/main.rs` and `tests/cli.rs` match
the tracked source byte for byte.

No benchmark, retrieval eval or paper is in the tree. I ran nothing.

## 11. For Your Own Build

### Steal

- **Pin the embedding space in the file.** The first write records the model
  name, every later write and search checks it, and a mismatch is an error.
- **Make read commands unable to create state.** Open read-only, fail on a
  missing file, and never initialise a schema from a read.
- **Refuse to back up a live database.** Accept a SQLite file only when the
  operator declared it a snapshot and no WAL or SHM sidecar is present.
- **Reserve the export path exclusively before `VACUUM INTO`,** so an empty
  file left by an earlier attempt cannot be silently overwritten.

### Avoid

- **A tag that nothing filters on.** If a write path accepts a scope-like
  label, the read path should accept it too, or the label invites a belief in
  a boundary that is not there.
- **A delete without a record in a store that is backed up.** Without a log
  of what was removed, nothing can purge it from older snapshots later.
- **An append-only rule enforced only on the line the tool adds.** If the
  caller supplies the whole body, compare the old history with the new one.

### Fit

This suits an operator running several trusted Bots under one owner who wants
their data recoverable and their tasks shared, and who will accept the
host's native memory as the main one. The memory crate is a compact local
vector store for a single Bot with a few thousand short notes. It is not a
place to keep facts that change, facts several Bots must not see, or facts
that must be forgotten from backups. The project's own guides already say to
prefer native memory, and the code agrees.

## 12. Open Questions

- Is `memory.retrieval_bot_id` meant to become a code path, a Bot that answers
  other Bots' searches, or is it guidance only?
- Should `search` accept `--tag`, given that `add` does?
- Should `tasks put` refuse a body whose `## Log` does not begin with the
  stored Log?
- Would a test with real E5 weights, or a fixed set of stored vectors, be
  committed to show that search ranks the expected memory first?

## Appendix: File Index

- **Memory store:** `optional/utsurigi-memory/src/main.rs` (`Db`, `embed`,
  `serve`, `ensure_daemon`, `snapshot`, `main`),
  `optional/utsurigi-memory/README.md`, `optional/README.md`,
  `optional/utsurigi-memory/MODEL-NOTICE.md`.
- **Memory tests:** `optional/utsurigi-memory/tests/cli.rs`.
- **Tasks:** `src/tasks.rs`, `src/task_import.rs`, `TASKS.md`, `tests/tasks.rs`.
- **Backup and sharing:** `src/selection.rs`, `src/operations.rs` (`pull`,
  `publish`, `prune`), `src/retention.rs`, `src/registry.rs`, `src/shared.rs`,
  `src/decisions.rs`.
- **Live sync:** `src/live/sync.rs`, `src/live/merge.rs`, `src/live/crypto.rs`.
- **Agent guides:** `BOT.md`, `INIT.md`, `OPS.md`, `knowledge/principles.md`,
  `knowledge/practices.md`, `config.yaml`.
- **CI:** `.github/workflows/verify.yml`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root.

- `git ls-files | grep -c -i 'security'` — 0; control `git ls-files | grep -c -i 'license'` — 1.
- `git grep -n -E 'WHERE' -- optional/utsurigi-memory/src/main.rs` — `main.rs:538` (`meta WHERE key=?`) and `main.rs:631` (`DELETE ... WHERE id=?`); no tag predicate on any read.
- `git grep -n -E 'UPDATE ' -- optional/utsurigi-memory/src` — no match; control `git grep -c -E 'INSERT INTO' -- optional/utsurigi-memory/src` — 2.
- `git grep -n -i -E 'busy_timeout|journal_mode|secure_delete|pragma' -- optional/utsurigi-memory/src` — no match; control `git grep -c -i 'execute_batch' -- optional/utsurigi-memory/src` — 1.
- `git grep -n -E 'memory\.(enabled|retrieval_bot_id|existing_source|embedding_model)' -- src` — no match; control `git grep -c -E 'sharing\.bot_data' -- src` — matches in `migration.rs` and `operations.rs`.
- `git grep -n -i -E 'utsurigi-memory|UTSURIGI_MEMORY' -- src tests` — no match; control `git grep -c -i 'utsurigi-memory' -- .github` — matches in three files.
- `git grep -n 'reviewer_bot' -- src` — only `src/config.rs:284`, the field.
- `git grep -n -E '## Log' -- src` — `task_import.rs:178`, `tasks.rs:274-278` (`append_log`), `tasks.rs:914` and the test at `:989-992`; no comparison of an old Log with a new one.
- `git grep -n -i -E 'mcp|hook' -- src optional/utsurigi-memory/src` — one comment about a child-process hook in `src/head.rs:766`; no MCP server or agent hook.
- `grep -n -E '"search"' optional/utsurigi-memory/tests/cli.rs | grep -v -- '--hash'` — six lines, `:285`, `:857`, `:1061`, `:1192`, `:1294`, `:1752`: failure cases and fake-daemon cases; the model fixture writes `invalid model bytes` (`:148`), so no test loads E5 weights.
- `git grep -n -i -E 'arxiv|bibtex|citation' -- ':!*.json'` — no match; control `git grep -n -i -E 'restic' -- README.md` matches.

## History

**2026-12-15** — [`1c7af655920d3e254de1ef36e9829765e10d5a41`](https://github.com/transparent-pegasus/utsurigi/commit/1c7af655920d3e254de1ef36e9829765e10d5a41) — first report, at the merge of pull request #8 (`coord`), dated 18 November 2026, version 0.2.0. One mark, `negative_eval`, for a delete-then-list case in the memory crate ([section 10](#10-tests-evals-and-benchmarks)). Screened before reading with nothing flagged. Read only, with `git grep`, `sed` and `unzip -l`; nothing installed, built or run.

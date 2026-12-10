---
title: "Geniuz"
eyebrow: "Insert-only notes in one SQLite file per folder, where a correction is a reply and nothing is ever taken back"
description: "A Rust CLI and MCP server keeping agent notes in insert-only SQLite folders, searched locally by meaning and words, with corrections as threaded replies."
root: ../..
page_kind: system
source_name: "jackccrawford/Geniuz"
source_url: https://github.com/jackccrawford/Geniuz
archive_name: "jackccrawford--Geniuz"
revision: b9c7d4f84d0c16e7ea85566b6cf93d9e698ad79c
revision_url: https://github.com/jackccrawford/Geniuz/commit/b9c7d4f84d0c16e7ea85566b6cf93d9e698ad79c
analyzed_at: 2026-12-10
licence: "MIT in LICENSE, copyright 2026 Jack C. Crawford, agreeing with Cargo.toml; no rider"
size: "16,399 lines of Rust in 27 files under src: db.rs 2,997, folders/ 3,975 (tests.rs 1,806 of them), mcp.rs 1,760, main.rs 1,450; plus a Tauri dashboard (1,730 lines of Rust, 4,393 of JavaScript) and a SwiftUI menu-bar app"
activity: "480 commits from 19 March to 7 December 2026, 468 by Jack C Crawford and 12 by LIMEN; renamed from relay-for-claw to clawmark on 19 March and to Geniuz on 12 April 2026; version 5.2.0"
tests: "271 Rust test functions, 99 in src/folders/tests.rs and 64 in src/db.rs; the Xcode test targets are template stubs; no workflow runs cargo test, only cargo audit and release packaging"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "the image read path after an owner's withdrawal, and the time-window filter on every recall reader | src/db.rs:2018-2077, :2623-2637, src/mcp.rs:1017-1032 | the withdrawal test first asserts the image's bytes are in the file, then withdraws it and asserts the folder's image list is empty, list lines name no image, the bytes are absent from the database and its WAL, and a new memory cannot attach it. The window test seeds thirty review memories outside a 7-day window and one inside it, and asserts exactly that one comes back from the semantic, keyword, recent and random readers. The thread test asserts an unrelated memory is absent from a thread read and present in a recent read of the same folder. No CI job runs them | src/db.rs the_owner_can_withdraw_an_image_and_its_bytes_leave_the_file, a_window_narrows_before_ranking_so_last_weeks_answer_comes_first; src/mcp.rs recall_with_thread_reads_the_whole_conversation"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A note: one memories row holding a JSON payload of content and a required one-line gist, a UUID, a created_at the database stamps, an optional parent in the same folder, and up to five downscaled WebP images"
  storage: "One SQLite file in WAL mode per folder, memory.db under ~/.geniuz or a directory the user added; folder identity in the file's _meta table; body and gist embedding tables and image tables in the same file; triggers refuse update, delete and replace on memories"
  retrieval: "One search per query: cosine over a local multilingual MiniLM ONNX model on body and gist vectors, blended with a rarity-weighted word-cover score, capitalised or quoted names matched verbatim and put first; time windows applied before ranking; grep, thread and random modes; recall --all fans out over every folder"
  write: "The agent or person calls keep with a named folder, content and gist, over MCP, the CLI or the dashboard; embedding runs synchronously and a failure still saves the note for word search; capture keeps prose files one level deep; no model extracts or summarises anything"
  update_delete: "None for notes: triggers abort UPDATE, DELETE and INSERT OR REPLACE, and a correction is a new note threaded to the wrong one. An image can be withdrawn or replaced by the CLI's hidden image admin with --confirm and its full ID; bytes, hash and size are erased and the row stays"
  scoping: "Physical partition: one database per folder, chosen by -f, the MCP folder argument, GENIUZ_DB, a .geniuz-folder dotfile or the default; no scope key on a row; keep refuses a missing or unknown folder while reads fall back to the default; agent homes are folders under a directory named agents"
  integration: "MCP stdio server with three tools (keep, recall, folders) and server instructions; a CLI any agent can shell to, with a printed skill; geniuz mcp install writes Claude Desktop's config; a Tauri dashboard and a macOS menu-bar app for people"
  background: "None that rewrites notes; search fills missing gist vectors for up to 1.5 seconds per query; an optional embedding helper process exits after five idle minutes; watch polls a folder and runs a command per new note"
  trust: "None: no status, confidence, author or source on a note; a wrong note and its correction rank independently, and a result line marks the reply with its parent and the parent with nothing"
  strengths: "Immutability enforced in the file, including the INSERT OR REPLACE hole; a write that must name its folder and refuses a wrong one; an import that drops every trigger and view a file carries; note text passed to watch commands as environment variables, never parsed by the shell"
  risks: "No way to take back a note's text short of dropping a trigger, so a secret or an injected instruction kept once is served forever; corrections neither outrank nor suppress what they correct; no provenance on a note; the test suite is not run in CI"
---

## 1. Executive Summary

Geniuz is a local memory for AI agents and the people using them: a Rust CLI and
MCP stdio server over SQLite files, one per folder. An agent keeps a note with a
gist and finds it later by a local embedding search blended with word matching.
The notable part is how hard the store refuses change. Triggers abort update,
delete and `INSERT OR REPLACE` on every note, a write must name its folder, and
an imported file's own triggers are dropped unrun. A correction is a new note
threaded to the wrong one. The weakness follows from the same choice: nothing
retracts, suppresses or even flags the wrong note at recall, and a note's text
can never be taken back.

It is a single-user tool. There is no account and no model call on the write
path, and the MCP server speaks over stdio. Folders are separate files, so a
project, a person's notes and an agent's "home" are partitions rather than
keys. Search runs on `paraphrase-multilingual-MiniLM-L12-v2` through ONNX
Runtime, pinned to one Hugging Face revision and checked by SHA-256
(`src/embedding.rs:3`, `:19`, `:48`).

The repository was named relay-for-claw and then clawmark before it became
Geniuz, and it still opens stores those names wrote (`OWN_PRODUCTS`,
`src/db.rs:55`). No paper is cited in the tree.

## 2. Mental Model

**A memory is a note a writer chose to keep, and it is never anything else.**
The payload is two fields, `content` and a required `gist`
(`src/db.rs:263-268`, `:281-284`). There is no extraction, no summary, no
profile and no derived fact. The agent decides what to keep, guided by the MCP
server's instructions: ask the person once, and in an unattended run keep what
the next run will need (`src/mcp.rs:81-89`).

**A note has one state, kept.** It has no status, confidence, author or source
field. The database stamps the time and no caller may set it; the library's one
way to choose a time is compiled into test builds alone (`src/db.rs:210-220`).
The wiki says it plainly: *"A memory is dated the moment it's kept, and nobody
chooses that time"* (`wiki/how-it-works.md:58`). When something happened goes
in the words.

**Correction is a reply.** A note may name a parent in the same folder, which
builds a thread (`src/db.rs:288-331`). The skill shipped to agents says there
is no edit and no delete, and a wrong memory gets its correction threaded to it
with `-p` (`skills/SKILL.md:207-209`). The thread is the record of the wrong
turn and the fix. Nothing changes the standing of the original. Search scores
both independently, and the result line shows `<- PARENT` on the reply and
nothing on the parent (`src/mcp.rs:903-913`). An agent that recalls the wrong
note sees no sign that a correction exists. The dashboard's Recent view shows a
reply count (`desktop/dashboard/frontend/src/surfaces/recent.js:178`); the MCP
and CLI result lines do not.

**How a note dies: it does not.** The one exception is an image. Its owner may
withdraw it, which erases its bytes, hash and size and keeps the row, or replace
it under the same ID (`src/db.rs:1747-1818`). The memories that showed it say an
image is unavailable. A whole folder can be archived, which moves the file and
deletes nothing (`src/folders/archive.rs:8`).

```mermaid
%% caption: a note is written once into the folder its writer names and is never changed; a correction is a second note threaded to the first, and recall ranks the two independently; only an image can be taken back, and taking it back erases the hash with the bytes
flowchart TD
  w["keep over MCP, CLI<br/>or dashboard"]
  w --> named{"Folder named<br/>and found?"}
  named -->|"no, or a typo"| refused["Refused,<br/>nothing written"]
  named -->|"yes"| file["That folder's<br/>memory.db"]
  file --> row["memories row:<br/>content, gist, parent,<br/>created_at by SQLite"]
  row --> trig["Triggers abort UPDATE,<br/>DELETE and REPLACE"]
  trig ~~~ wrong
  wrong["Note later found wrong"]
  wrong --> reply["New note threaded<br/>to it as a reply"]
  reply --> row
  row --> recall["recall: meaning, words<br/>and names, one folder"]
  recall --> hits["Wrong note and reply<br/>ranked independently;<br/>arrow on the reply only"]
  hits ~~~ admin
  admin["Owner: image admin<br/>withdraw, --confirm id"]
  admin --> erase["Bytes, hash, size erased;<br/>row kept as unavailable"]
  erase --> again["Same bytes kept again<br/>become a new image"]
```

## 3. Architecture

**One binary, one file per folder.** `geniuz` is a CLI, an MCP stdio server
(`geniuz mcp serve`), a terminal UI and an updater in one Rust crate. A second
binary, `geniuz-embed`, can hold the model warm over a Unix socket or named pipe
and exits after five idle minutes; it is off unless `GENIUZ_EMBED_SPAWN=1`
(`wiki/how-it-works.md:91`). The Tauri dashboard (`desktop/dashboard/`) and a
SwiftUI menu-bar app (`desktop/Geniuz/`) are front ends over the same library.

**A folder is a directory holding `memory.db`.** Its identity, name,
description, face and creation time live in the file's `_meta` table
(`src/folders/identity.rs:57-77`). The registry reads the data directory and any
directory the user added, one level down, and never searches the disk
(`src/folders/mod.rs:190`). A copy of a folder blocks every copy until one is
moved, because two files with one UUID would split a history. Moves across
drives are fenced, token-stamped and resumable (`src/folders/moving.rs:12`).

**Schema.** `memories(memory_uuid, payload, created_at, parent_uuid)`, a root
being its own parent; `memory_embeddings` and `memory_gist_embeddings` as BLOBs;
`images` and `memory_images`; and convenience views for anyone reading the file
with SQL (`schema/schema.sql:6-59`, `:89-209`). The schema is re-applied on
every open, idempotently, so a trigger dropped by hand returns the next time
Geniuz opens the file (`src/db.rs:124-166`).

### Deployment and ergonomics

Nothing has to run besides the process. Storing needs no key and no network
after the model download, about 130 MB, fetched once from Hugging Face. If the
model cannot load, embedding falls back to Ollama on localhost, and if that
fails the note is kept for word search (`src/db.rs:333-351`). Install is a DMG,
a signed Windows installer, or a `curl … | bash` on Linux. The store is SQLite
and readable with the shipped views, but repairable by hand only by dropping a
trigger. Files in the default data directory are created owner-only on Unix
(`src/private.rs:1-3`).

## 4. Essential Implementation Paths

**Capture.** MCP `tools/call` routes to `call_tool`, which refuses `keep` (and
its alias `remember`) without a non-empty `folder` before opening anything
(`src/mcp.rs:727-808`, `:747-752`). `execute_keep` reads up to five images,
each a file path or an existing image ID (`src/mcp.rs:228-305`). The CLI's
`keep` resolves `-c @file` or `-c -` and calls `get_db_to_keep`, which takes
`-f` only and never the dotfile, `GENIUZ_DB` or the default
(`src/main.rs:643-727`, `:205-210`). Both end in `DatabaseManager::keep_inner`,
which validates the gist, resolves the parent in this folder, embeds body and
gist, and inserts the note, both vectors and the image links in one transaction
(`src/db.rs:222-429`). `capture` keeps prose files (`md`, `txt`, `rst`, `org`)
from a directory one level deep, refusing other extensions without `--force`
(`src/main.rs:481-560`).

**Extraction and consolidation.** None. No model is called on any path. A gist
the dashboard drafts for a person is the note's own sentence nearest the whole
in meaning (`src/gist.rs:1-7`).

**Retrieval.** `execute_recall` dispatches to grep, thread, recent or search
(`src/mcp.rs:307-373`). Search is `semantic_search_with`
(`src/db.rs:703-853`). It narrows the embedding cache to the time window
before ranking (`:716`). Each note scores the closer of its body and gist
vectors, and the word cover lifts it by
`1 - (1 - meaning) * (1 - 0.5 * words)` (`:730`, `:763`). Notes with no vector
get a bounded share of the page by keyword (`:819-825`, `:1058`), and notes
holding a capitalised or quoted name in the query go first (`:831-850`,
`:1005`). `search_across` repeats this per folder and merges
(`src/folders/across.rs:43`).

**Context injection.** None automatic. The server instructions ask the client
to recall with no query at the start of a conversation, which lists the newest
gists (`src/mcp.rs:81-89`, `:375-399`).

**Update, delete, conflict.** None for notes (`schema/schema.sql:61-87`). Images
change only through `geniuz image -f <folder> admin withdraw|replace`, a hidden
command that prints what would change and then requires `--confirm` with the
image's full ID (`src/main.rs:729-789`). `change_image` turns on
`secure_delete`, admits one named image past the trigger through an
`image_change_allowed` key in `_meta` for its own transaction, and truncates the
WAL afterwards (`src/db.rs:1757-1818`, `schema/schema.sql:154-160`).

**Folder lifecycle.** Create, describe, rename, pin, move, archive, restore and
import live under `src/folders/`. A description edit keeps every earlier
wording as a dated `_meta` key (`src/folders/identity.rs:34-55`). Import copies
the file as bytes, checks it in a hidden directory, opens it with
`TRUSTED_SCHEMA` off, and drops every trigger and view it carried before
applying Geniuz's own (`src/folders/import.rs:395-425`).

**Background.** `watch` polls a folder and, with `--exec`, runs a shell
command per new note (`src/main.rs:1144-1260`).

## 5. Memory Data Model

The row is deliberately minimal, and the README states the rule: *"Rows are
added and never changed"* (`README.md:64`). The `memories` table has a
36-character UUID, a non-empty payload, a text timestamp defaulting to now, and
a parent constrained only by length (`schema/schema.sql:6-11`). Every time in
the store has one shape, UTC `YYYY-MM-DD HH:MM:SS` (`src/db.rs:269-278`).

**Scoping** is by file. No row carries a folder key; `folder_uuid` is read from
`_meta` to check a parent's address and to build addresses (`src/db.rs:306`,
`:1843`). A read names its folder by `-f`, the MCP `folder` argument,
`GENIUZ_DB`, a `.geniuz-folder` file in this or a parent directory, or else
"My memory" (`wiki/how-it-works.md:25`). A wrong name is an error at every
step, including a dotfile naming a folder that does not exist
(`src/folders/tests.rs:947-955`). An agent's home is a folder whose directory
sits under one named `agents`, which changes only how folders are listed and
grouped (`src/mcp.rs:524-527`).

**Provenance** is absent. The payload holds content and gist; no field records
which client, agent or person wrote a note (`src/db.rs:281-284`).

**Temporal fields** are `created_at` alone, set by SQLite. Images add
`withdrawn_at` and `replaced_at` (`schema/schema.sql:119-135`). There is no
validity time.

**Images** are stored once per distinct hash and linked to notes by position.
CHECK constraints tie bytes, hash and size together and require all three to be
absent once withdrawn (`schema/schema.sql:119-135`).

## 6. Retrieval Mechanics

Retrieval is tool-mediated: the agent calls `recall`. One query is read two
ways, with no mode to pick, and the comment records the reason: *"don't make
the user (nor the agent) choose between semantic and key word"*
(`src/db.rs:718-728`).

- **Meaning.** Brute-force cosine over every cached vector in the folder,
  loaded on each search (`src/db.rs:1447-1476`). The cost is linear in the
  folder's size, which suits a personal store.
- **Words.** A word counts by its rarity in the folder; a word in more than
  half of at least ten notes is dropped, which removes stop words in any
  language without a list (`src/db.rs:861-907`).
- **Names.** Capitalised words after the first, and quoted terms, must match
  verbatim and lead the page (`src/dig.rs:97`, `src/db.rs:831-850`).
- **Windows.** `since` and `until` narrow before ranking. The tool description
  is candid about the default: *"Without it, older memories outrank recent
  ones"* (`src/mcp.rs:182`).
- **Grep, thread, random.** Exact lines from full content, a whole thread from
  any member, or one note at random.

There is no threshold, no recency weight and no supersession filter. Ties on
score break by newest. Results return gists unless `full` is set, ten by
default and at most a hundred, with a closing `searched:` line saying what was
searched and a harvest of recurring names and addresses
(`src/mcp.rs:335-372`, `src/dig.rs:201-315`).

The failure this ranking invites is the one the mental model names: an
out-of-date note with a strong match outranks the reply that corrects it.

## 7. Write Mechanics

Writes are hot-path and explicit. Every note comes from a `keep` call or a
`capture` of files, made by an agent or a person; nothing is inferred. No
deduplication runs on text: the same words kept twice are two notes. Images are
deduplicated by SHA-256 of the stored WebP (`src/db.rs:392-411`).

A parent must exist in the same folder. A missing parent, or an address naming
another folder, is refused with the reason rather than dropped into a new
thread (`src/db.rs:288-331`, tested at `:2124-2148`).

**Malicious input.** Nothing filters content. A database file of unknown origin
is a different matter: import drops the triggers and views it brought. A test
plants a trigger that would steal another folder's UUID and one that would
silently discard inserts, and asserts neither survives
(`src/folders/tests.rs:1355-1394`).

### Operational cost

The write blocks on two embeddings, body and gist, in process. Loading the
model takes a second or two on each CLI call unless the helper is running.
A note is retrievable when the transaction commits; there is no lag. No
background pass rewrites notes. A search may spend up to 1.5 seconds filling
gist vectors that notes kept before 5.1.6 lack (`src/db.rs:41`, `:914-935`).
Nothing is injected per turn unless the client calls `recall`.

## 8. Agent Integration

The MCP server lists three tools: `keep`, `recall` and `folders`
(`src/mcp.rs:114-222`, tested at `:1105`). `remember` and `recall_recent` are
accepted as unlisted aliases (`src/mcp.rs:736`). `folders` lists, filters,
reads and creates folders and sets a folder's emoji; it cannot rename, archive
or edit a description. No MCP verb touches an image after it is kept.

`geniuz mcp install` writes the server into Claude Desktop's config
(`src/mcp.rs:1540`). `geniuz skill` prints a guide for agents that use the CLI
instead (`skills/SKILL.md`). The server instructions do the work a hook does
elsewhere: recall at the start, keep before finishing, and keep without asking
in an unattended run (`src/mcp.rs:81-89`). The wiki says tool descriptions
alone were not enough, and agents *"ignored them until they had this
guidance"* (`wiki/how-it-works.md:7`).

Adapting it to another agent is cheap: any process that can run `geniuz keep`
and `geniuz recall` has the whole surface. `watch --exec` lets one agent react
to another's notes in a shared folder.

## 9. Reliability, Safety, and Trust

**Immutability is enforced in the file, not the library.** Three triggers abort
update, delete and replace on `memories` (`schema/schema.sql:61-87`). The third
closes a hole most append-only designs miss. `INSERT OR REPLACE` deletes the
conflicting row without firing delete triggers, and the schema comment says so.
A test asserts the replace is refused (`src/db.rs:2802`). Images carry the same
guards, with one door for the owner. The door is a `_meta` key naming one image,
and a test asserts another image cannot ride through it
(`src/db.rs:2097-2101`).

**The guard binds tools that follow it, not the file's owner.** Any process
running as the user can drop a trigger, and the wiki says changing the past
*"takes a deliberate step: dropping the trigger"*
(`wiki/how-it-works.md:13`). The image admin help is equally direct about its
two-run `--confirm`: it guards *"against a slip, not against intent"*
(`src/cli.rs:52`). On an ordinary open the schema is re-applied with
`IF NOT EXISTS`, so a dropped trigger returns, while a same-named trigger that
does nothing stays (`src/db.rs:124-166`). Only import replaces triggers by name.

**Nothing can be forgotten.** A secret, a personal detail or a prompt-injected
instruction kept once is served to every later recall. The only remedy is
outside the product: drop the trigger and delete the row, or archive the whole
folder. For images the remedy exists and is careful: `secure_delete`, a WAL
checkpoint, and a test that searches the database and WAL bytes for a slice of
the image after withdrawal (`src/db.rs:1786`, `:1808-1811`, `:2018-2054`). The
help text notes it reaches no backup, export or earlier conversation.

**No uncertainty can be expressed.** A note has no status. "I have this on
record but do not believe it" is a reply in prose, read only by someone who
opens the thread.

**Writes cannot land in the wrong folder by default.** Keep refuses an absent,
blank or unknown folder on both the MCP and CLI paths, and tests assert that
nothing was kept by fallback (`src/mcp.rs:1091-1102`, `:1114-1139`). Reads do
fall back, and the scope line on every answer says what was searched.

**Shell input stays data.** `watch --exec` substitutes `{gist}`, `{content}` and
`{json}` as `${GENIUZ_*}` references and passes the text as environment
variables, so shell syntax in a note never parses; it warns when a template
single-quotes them (`src/main.rs:12-41`, `:1161-1163`).

**Folders are visible to every agent of the user.** File permissions decide who
can read, and `recall --all` and any address open any folder the registry finds.
Separation between an agent's home and a shared room is a convention.

**Concurrency.** WAL mode with a 30-second busy timeout (`src/db.rs:129-133`).
Moves fence writers and resume after an interruption; ten folder tests are
named after the review rounds that found those cases
(`src/folders/tests.rs:464-665`).

## 10. Tests, Evals, and Benchmarks

The Rust sources hold 271 test functions in `#[cfg(test)]` modules beside the
code, with deterministic embedding backends so ranking is asserted without the
model (`src/db.rs:2564-2591`). The heaviest coverage is folder identity, moving
and import, and the immutability triggers. No workflow under
`.github/workflows/` runs `cargo test`; they run `cargo audit` and build
releases. `CONTRIBUTING.md` asks for `cargo test` to pass before a pull request.

**Negative assertions on read paths**, which carry the mark:

- `the_owner_can_withdraw_an_image_and_its_bytes_leave_the_file`
  (`src/db.rs:2018-2077`) asserts the image's bytes are present first. After
  withdrawal it asserts the folder's image list is empty, list lines carry no
  image, the bytes are absent from the database file and WAL, and a new note
  cannot attach it. It also asserts the same bytes kept again become a new
  image, which is the tombstone near-miss below, tested on purpose.
- `a_window_narrows_before_ranking_so_last_weeks_answer_comes_first`
  (`src/db.rs:2623-2637`) seeds thirty notes outside a 7-day window and one
  inside, and asserts exactly that one comes back from the semantic, keyword,
  recent and random readers.
- `recall_with_thread_reads_the_whole_conversation` (`src/mcp.rs:1017-1032`)
  asserts an unrelated note is absent from a thread read and present in a
  recent read of the same folder.

**Missing tests.** No test asserts what recall returns when a note and its
correction both match, because the design takes no position on it. No search
test crosses two folders to assert that a note in one is absent from a search
of the other, though the partition is a separate file. No benchmark or
retrieval-quality set is committed.

**Marks withheld.**

- `tombstone`: image withdrawal keeps the row and erases the hash with the
  bytes, so nothing is keyed on the value, and a test asserts the same image
  returns as a new one (`src/db.rs:2070-2072`). Notes have no rejection at all.
- `trust_state`: no status on a note. `withdrawn_at` is an image's lifecycle,
  not a belief about a memory.
- `bitemporal`: `created_at` alone, by design; event time lives in the text.
- `scope_enforced`: a folder is a separate database file with no key on a row
  and no predicate on a query, a physical partition.
- `audit_log`: the `memories` table is insert-only, but it is the memory, not
  a record of mutations to it. The two mutations that exist are recorded in
  place: an image's `withdrawn_at` and `replaced_at`, and a folder
  description's earlier wordings as dated `_meta` keys with no trigger.
- `human_review`: no note waits in a state. The image admin's `--confirm` is
  a value any caller with a shell can supply, as its own help says.

## 11. For Your Own Build

### Steal

- **Put immutability in the store's own triggers**, and close `INSERT OR
  REPLACE` explicitly: it deletes the old row without firing a delete trigger.
- **Make a write name its destination,** refuse a blank or unknown one, and let
  only reads fall back. Assert in a test that the default stayed empty.
- **Drop every trigger and view an imported database brings,** unread, with
  `TRUSTED_SCHEMA` off, and apply your own. A SQLite file is code as well as
  data.
- **Pass stored text to a shell as environment variables,** never by
  substitution into the command string.
- **Erase with `secure_delete` and a WAL checkpoint,** then test by searching
  the raw file bytes for a slice of what was erased.
- **Read the query by meaning and by words in one score,** and treat proper
  names as exact matches that lead.

### Avoid

- **Append-only without a retraction.** Corrections as replies keep history and
  leave the wrong note fully live in recall. Give the reply a type that the
  ranker or a filter reads, or show "corrected by" on the parent's result line.
- **A store with no erasure at all.** Personal notes will hold something that
  must go. Make the exception deliberate, logged and owner-only, as this design
  already does for images.
- **A tombstone that erases its own key.** If a withdrawn item should stay
  withdrawn, keep a digest of it.

### Fit

This suits one person, or one person's agents on one machine, who want a
durable, inspectable notebook every MCP client can reach, and who value never
losing a note over ever correcting one. It runs offline and needs nothing to
administer. Walk away if memory must be correctable in the strong sense:
retracting a wrong belief, forgetting on request, or telling a caller which of
two notes is current. Walk away too if several principals share a machine and
must not read each other's folders; the boundary is the operating system's.

## 12. Open Questions

- Is a reply that corrects its parent meant to gain a type, such as a
  `corrects` link, that recall could read, or is the thread the whole answer?
- Should a note's text gain an owner-only withdrawal like the image's, for a
  secret kept by mistake?
- Is the absence of `cargo test` from CI deliberate, given 271 tests and a
  contributing guide that asks for them?
- Would the MCP result line mark a parent that has replies, as the dashboard
  does?

## Appendix: File Index

- **Storage and schema:** `schema/schema.sql`, `schema/migrate-before-4.0.sql`,
  `src/db.rs` (`prepare`, `keep_inner`, `change_image`).
- **Write path:** `src/mcp.rs` (`call_tool`, `execute_keep`), `src/main.rs`
  (`Command::Keep`, `Command::Capture`, `get_db_to_keep`), `src/pictures.rs`.
- **Retrieval:** `src/db.rs` (`semantic_search_with`, `word_cover`,
  `name_hits`, `keyword_search_in`, `thread_in`, `grep_in`), `src/dig.rs`,
  `src/embedding.rs`, `src/window.rs`, `src/folders/across.rs`.
- **Folders:** `src/folders/mod.rs`, `identity.rs`, `moving.rs`, `import.rs`,
  `archive.rs`.
- **MCP, CLI, front ends:** `src/mcp.rs`, `src/cli.rs`, `skills/SKILL.md`,
  `desktop/dashboard/src/lib.rs`, `desktop/dashboard/frontend/src/`.
- **Tests:** `src/db.rs`, `src/mcp.rs`, `src/folders/tests.rs` (inline
  `#[cfg(test)]` modules).

### Recorded searches

Run with `git grep` from the tree root at the pinned revision. Each pattern was
first checked against a term it ought to match.

- `git grep -n -E "DELETE FROM memories|UPDATE memories" -- src desktop schema` — one hit, `src/folders/tests.rs:1386`, a test asserting the delete fails.
- `git grep -n -i -E "supersed" -- src schema desktop/dashboard/src` — no match; control `git grep -c -i "parent_uuid" -- src/db.rs` — 49.
- `git grep -n -i -E "openai|anthropic|chat/completions|api/generate|api/chat" -- src desktop/dashboard/src` — no match; control `git grep -c -i "ollama" -- src/embedding.rs` — 23.
- `git grep -n "cargo test" -- .github` — no match; control `git grep -n "cargo audit" -- .github` — `audit.yml:26`, `:29`.
- `git grep -n -i -E "valid_from|valid_at|valid_to|occurred_at|event_time" -- src schema` — no match; control `git grep -c "created_at" -- schema/schema.sql` — 10.
- `git grep -n -E "withdraw|replace_image|admin" -- src/mcp.rs` — no match; control `git grep -c -E "withdraw_image" -- src/main.rs` — 1.
- `git grep -n -E "folder_uuid" -- schema src/db.rs` — four `_meta` reads in `src/db.rs` outside tests; no column on `memories`.
- `git grep -n -i -E "tombstone|rejected_|forgotten|blocklist|denylist" -- src schema` — no match; control `git grep -c -i "withdrawn_at" -- schema/schema.sql` — 6.
- `git grep -n -i -E "replies|children|has_child|reply_count" -- src desktop/dashboard/src desktop/dashboard/frontend/src` — hits in the dashboard's `recent.js` and `find.js`, and one comment in each of `src/db.rs` and `src/pictures.rs`; no reply count on a search result outside the dashboard.

## History

**2026-12-10** — [`b9c7d4f84d0c16e7ea85566b6cf93d9e698ad79c`](https://github.com/jackccrawford/Geniuz/commit/b9c7d4f84d0c16e7ea85566b6cf93d9e698ad79c) — first report, at b9c7d4f (the merge of pull request #72, serde_json advisories, at version 5.2.0, dated 7 December 2026). One mark, `negative_eval`. Screened before reading: no auto-run surface, two build-time execution surfaces and four dependency files inside the cooldown window. Read with `git grep` and `sed`; nothing installed, built or run.

---
title: "ANTmemory"
eyebrow: "One SQLite work room shared by several coding agents, where search words are learned from use and a user's goal needs a quote found in the client transcript"
description: "A local Rust daemon giving several coding agents one SQLite work room per workspace, with append-only notes, goal cards and search words learned from use."
root: ../..
page_kind: system
source_name: "s9t2ksws87-jpg/ANTmemory"
source_url: https://github.com/s9t2ksws87-jpg/ANTmemory
archive_name: "s9t2ksws87-jpg--ANTmemory"
revision: dbc9a7cd646f1e83458eaa1017201a3d27e2b531
revision_url: https://github.com/s9t2ksws87-jpg/ANTmemory/commit/dbc9a7cd646f1e83458eaa1017201a3d27e2b531
analyzed_at: 2026-12-18
licence: "MIT in LICENSE, agreeing with Cargo.toml and server/package.json; THIRD_PARTY_NOTICES.md states MIT-derived storage and search code and Apache-2.0 embedding models; no rider"
size: "16,998 lines of Rust in 50 source files across six crates, 3,328 lines of integration tests in 17 files and 845 lines under scripts; legacy/v2 holds 68 files of the older Node version, not read"
activity: "11 commits from 24 August to 15 December 2026, all by s9t2ksws87-jpg; each release lands as one large commit; version 6.0.0, tagged v6.0.0 at 505016a, with two documentation commits after the tag"
tests: "210 #[test] attributes, 106 in 17 integration files and 104 in source modules, one of them ignored; test.yml runs cargo test, clippy and two Python MCP smoke scripts on Windows and Linux for pushes to main and pull requests"
capabilities: "trust_state, audit_log, negative_eval"
capability_evidence:
  trust_state: "record lifecycle status on search, board and later-record reads | crates/am-store/src/query.rs:196-202 | memory_state.status is active, superseded, retracted or expired; Filter::sql adds status='active' and an unexpired check to the FTS, vector, newest and eligible-id queries unless the caller passes include_history, and retract_context sets retracted with a required reason | crates/am-tools/tests/changed_file.rs:118-125"
  audit_log: "events table for records, goal cards, proposals and shared state | crates/am-store/src/lib.rs:262-273 | each command in Store::apply that changes a record, card, proposal or shared value inserts an events row with kind, subject, actor, connection, conversation, model and a reason, old and new payload; no statement in the crates updates or deletes events or memories | crates/am-store/tests/commands.rs:92-126"
  negative_eval: "retracted, archived and rejected-word records on search_context | crates/am-tools/tests/changed_file.rs:118-125 | a retracted record must be absent from a file-path search that returns its sibling and must come back under include_history; an archived record must be absent until include_hidden; a record read and then marked not_relevant must be absent for that word and present for another | same; crates/am-tools/tests/boundaries.rs:417-433; crates/am-tools/tests/routing_recall.rs:27-54"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "One agent-written note with topic, text, tags and file anchors; a correction is a new row linked to the old one; goal cards, goal proposals and compare-and-set shared values sit beside the notes"
  storage: "One SQLite WAL file per workspace: immutable memories rows, a mutable memory_state row each, an events table, relations, anchors and anchor observations, searches, reads and uses, learned-word aggregates, goals, proposals, utterances and an FTS5 trigram index"
  retrieval: "FTS5 trigram BM25 fused with a brute-force dot product over local ONNX embeddings, lexical rank leading; file paths in the query match anchors; continuation queries sort by creation time; two capped bonuses from learned words; four results by default"
  write: "No language model. An agent calls write_context with text; the daemon adds author, Git state and fingerprints of anchored files, files edited before the write come from client hooks, and a background worker embeds the row"
  update_delete: "No delete verb. correct_context inserts a successor and marks the old row superseded; retract_context sets retracted with a reason and can be undone; set_visibility moves a row out of default search; every one writes an event"
  scoping: "One database file per workspace, chosen from an environment variable, a .antmemory-workspace file, project markers above the working folder or a shared fallback; no scope column on any row; agent and tags are optional caller filters"
  integration: "A stdio MCP shim per client connection talking to one local daemon; twelve tools; a board in the MCP entry instructions; hooks for Claude Code, Codex and Antigravity; a read-only loopback viewer"
  background: "Embedding worker; expiry applied at the start of each tool call; integrity check, daily VACUUM INTO backup kept 14 deep and WAL checkpoint every six hours; no consolidation or summarisation"
  trust: "A four-value status withholds superseded, retracted and expired rows from default search; unknown and hypothesis are tags shown as labels; anchors are re-checked against the files on read; overall goals need a quote found in a client transcript"
  strengths: "Text that is never overwritten with an event for every change; recall and usefulness learned as separate capped signals per record and word; a tested path from a file name to the notes about it; negative assertions on the search path"
  risks: "The overall-goal gate checks that eight quoted characters exist in a transcript, not that the user asked for the card, and the same agent re-submits; author and actor are names the client process reports; search compares the query vector with every stored vector"
---

## 1. Executive Summary

ANTmemory is a local memory server that several coding agents share in one
workspace. Each MCP client starts a small stdio shim, the shims talk to one
daemon, and the daemon is the only writer of one SQLite file per workspace.
Agents write notes, post goal cards and search with trigram BM25 plus local ONNX
embeddings. No language model runs at write time.

Three mechanisms stand out. Record text is never updated: a correction inserts a
new row and marks the old one `superseded`, a retraction flips a status, and
each such change adds a row to an `events` table
(`crates/am-store/src/lib.rs:440-484`, `:262-273`). Search words are learned
from use in two separately capped classes, `recall` for a result that was opened
and `useful` for one that was cited, followed to its files or tied to finished
work (`crates/am-store/src/lib.rs:939-950`, `crates/am-tools/src/useful.rs:13-29`).
A card of kind `overall` is accepted only when a quote the agent supplies is
found inside a user message in the client's own transcript files; otherwise the
request is stored as an open proposal
(`crates/am-tools/src/tools/cards.rs:86-125`).

That gate checks existence and not meaning. The quote needs eight characters,
the card's title is never compared with it, any transcript of the workspace from
the last 45 days and any of three clients will do, and the agent that made the
proposal is the one that submits it again
(`crates/am-tools/src/utter.rs:17-19`, `:383-460`). The module header says an
agent with a shell is outside what it defends against
(`crates/am-tools/src/utter.rs:3-4`). `human_review` is withheld for those
reasons ([section 9](#9-reliability-safety-and-trust)).

Three marks: `trust_state`, `audit_log` and `negative_eval`. Withheld:
`tombstone`, `bitemporal`, `scope_enforced` and `human_review`.

The repository cites no paper; the only evidence document is the author's own
usage report from one room ([section 10](#10-tests-evals-and-benchmarks)).

**Licence.** MIT, in `LICENSE` at the root, *"Copyright (c) 2026 ANTmemory
contributors"*, agreeing with `license = "MIT"` in `Cargo.toml:8` and with
`server/package.json:7`. No rider and no clause about analysis or training.
`THIRD_PARTY_NOTICES.md` says the storage, migration, search and embedding code
retains derivations from `vbfs/agent-memory-store` 0.0.9, MIT, and reproduces
that licence. Model weights are not in the tree: `assets.lock.json` pins URLs
and SHA-256 values for ONNX Runtime 1.31.0 (MIT), an INT8 export of
`cl-nagoya/ruri-v3-70m` hosted at `mochiya98/ruri-v3-70m-onnx`, and
`Xenova/all-MiniLM-L6-v2`; the notices file gives both models as Apache-2.0.
`third_party/` holds 132 licence and notice files. `legacy/v2/LICENSE` is MIT
as well.

## 2. Mental Model

Think of a shared notebook with a pinboard at the door. A **record** is one note
an agent wrote: a topic, the text, tags, and **anchors**, which are file paths,
commits or URLs the note is about. The text of a record is fixed at insert. What
can change is a separate state row: `status` (`active`, `superseded`,
`retracted`, `expired`) and `visibility` (`hot`, `warm`, `cold`, `archive`)
(`crates/am-store/src/schema.rs:17-44`).

Records are linked by **relations**: `supersedes` for a correction,
`derived_from` for a note that continues another, and `resolves` for an
observation that settles a record tagged as an unknown
(`crates/am-store/src/lib.rs:423-434`, `:440-472`).

The pinboard holds **goal cards**. A `work` card is the agent's own bookkeeping.
An `overall` card stands for something the user asked for and needs a matched
quote. A request that fails the match waits in `goal_proposals`
(`crates/am-store/src/schema.rs:179-212`).

Every search, read and use is itself stored. A read that came from a search
result teaches the search's words to the record as **learned words**, and those
words add a small bonus when a later search uses them
(`crates/am-tools/src/tools/reading.rs:55-72`,
`crates/am-tools/src/search.rs:413-425`).

The diagram follows the three paths that matter: a change to a record, a search
that learns, and an overall goal.

```mermaid
%% caption: Every change passes through Store::apply into fixed rows plus an event; a read from a search teaches that search's words; an overall goal needs a transcript match
flowchart TD
  client["Agent client:<br/>Claude Code, Codex,<br/>Antigravity"]
  client --> shim["antmemory serve:<br/>stdio MCP shim,<br/>one per connection"]
  shim --> daemon["daemon: one writer<br/>per workspace v4.db"]
  daemon --> tool{"which tool"}
  tool -->|"write, correct,<br/>retract"| apply["Store::apply:<br/>one IMMEDIATE<br/>transaction"]
  apply --> mem["memories row:<br/>INSERT only"]
  apply --> state["memory_state:<br/>status, visibility"]
  apply --> ev["events row: actor,<br/>reason, old, new"]
  tool -->|"search_context"| rank["trigram BM25 fused<br/>with ONNX vectors"]
  state -->|"active and<br/>hot or warm only"| rank
  rank --> bonus["learned words add<br/>capped useful and<br/>recall bonuses"]
  bonus --> out["results, each with<br/>a read reference<br/>naming the search"]
  out -->|"read_context"| recalled["recalled use: 0.3<br/>once per conversation<br/>for the search's words"]
  recalled --> bonus
  tool -->|"post_goal<br/>kind overall"| gate{"quote inside a<br/>user message in a<br/>client transcript?"}
  gate -->|"found"| goal["goals row with<br/>utterance basis"]
  gate -->|"not found"| prop["goal_proposals row:<br/>open until the agent<br/>re-submits or settles"]
```

## 3. Architecture

The workspace has six crates. `am-domain` holds the command and anchor types.
`am-store` owns the schema, the single write function and the read queries.
`am-anchor` parses anchors and resolves them against the working tree and Git.
`am-embed` runs the ONNX models. `am-tools` holds the twelve MCP tools, ranking,
the learned-word arithmetic, the transcript matcher and workspace resolution.
`am-cli` is the `antmemory` binary: shim, daemon, hook entry, viewer,
maintenance and migration.

**Processes.** `antmemory serve` is started by an MCP client. It resolves the
workspace, reads the client name and conversation id from its own environment,
and sends them in a hello message to the daemon over local IPC, starting the
daemon if none is listening (`crates/am-cli/src/serve.rs:69-99`, `:112-130`).
The daemon opens `stores/<slug>/v4.db`, creates a `Session` from the hello and
serves that connection's tool calls
(`crates/am-cli/src/daemon.rs:62-139`, `:429-435`, `:476`).

**Store.** `Store::apply` is the one write path. It opens a `BEGIN IMMEDIATE`
transaction, refuses when a freeze marker file exists, and dispatches on a
`Command` enum (`crates/am-store/src/lib.rs:187-236`). Each mutating branch
calls `event`, which inserts into `events`
(`crates/am-store/src/lib.rs:262-273`).

**Workspace resolution.** In order: `ANT_MEMORY_WORKSPACE`, a
`.antmemory-workspace` file in the working folder or above it up to the first
project marker, a project marker such as `.git` or `Cargo.toml` at or above the
working folder, environment hints, an Antigravity window lookup, and last the
slug `_shared` (`crates/am-tools/src/workspace.rs:106-132`, `:334-346`,
`:469-497`). A registry file maps slug to
folder, and the daemon refuses a connection whose folder differs from the one
registered for its slug (`crates/am-cli/src/daemon.rs:83-109`).

**Embeddings.** A worker thread in the daemon embeds rows that lack a vector
for the active model and publishes them through `Store::apply`, which discards
a vector whose content hash does not match the row
(`crates/am-cli/src/daemon.rs:222-294`, `crates/am-store/src/lib.rs:877-898`).

**`legacy/`.** `legacy/v2` is the Node implementation of the older public 2.x
line, kept for migration; `SECURITY.md` calls it historical migration evidence
and not the active server. It was not read.

### Deployment and ergonomics

The README describes a Windows x64 ZIP as the packaged form. `assets.lock.json`
pins the model and ONNX Runtime downloads by URL and SHA-256, and
`scripts/setup_clients.py` registers the MCP server, writes a work-room section
into each client's global instructions and adds hooks. Nothing was installed for
this report, so none of that was exercised.

`antmemory viewer` serves a browser page on `127.0.0.1`. It answers only `GET`,
requires a local `Host` and `Origin`, and opens the database with
`query_only` set (`crates/am-cli/src/viewer.rs:17-18`, `:40-48`, `:167-168`).
A person can look at records there and cannot change one.

Every six hours the daemon runs `PRAGMA quick_check`, takes a daily
`VACUUM INTO` backup, keeps the newest 14 and checkpoints the WAL
(`crates/am-cli/src/daemon.rs:25`, `:160-210`,
`crates/am-cli/src/maintain.rs:13`, `:32-86`). A failed integrity check skips
the backup so a damaged file does not push out a good one.

## 4. Essential Implementation Paths

**Write.** `write_context` requires only `content`; the first non-empty line
becomes the topic (`crates/am-tools/src/tools/writing.rs:117-147`). `prepare`
collects anchors from the `anchors` argument, from `source_ref`, from files the
client's hook saw edited in this conversation, and from file references found in
the text, then fingerprints each file
(`crates/am-tools/src/tools/writing.rs:30-66`). `insert_memory` inserts the
`memories` row with `author` set from the session's client name, writes a
`created` event and an `active`, `warm` state row
(`crates/am-store/src/lib.rs:318-347`).

**Correct.** `correct_context` requires a reason, copies unspecified fields from
the old row and issues `Command::Supersede`
(`crates/am-tools/src/tools/writing.rs:209-259`). The store refuses when the old
row is not `active` or has a successor, inserts the new row, adds a `supersedes`
relation and a `superseded` event, and copies the old row's learned evidence to
the successor at half weight (`crates/am-store/src/lib.rs:440-472`).

**Retract and restore.** `retract` requires a reason, writes a `retracted` event
and sets the status; `restore` refuses a row that has a successor
(`crates/am-store/src/lib.rs:474-498`).

**Search.** `search_context` builds a `Filter` from caller arguments, ranks,
renders, then records the search with the terms the ranker used
(`crates/am-tools/src/tools/searching.rs:52-59`, `:306-320`).

**Read.** `read_context` links the read to a search, records it, and unless the
caller passed `verdict="not_relevant"` records a `recalled` use of weight 0.3
for that search's words (`crates/am-tools/src/tools/reading.rs:55-67`). A
verdict adds a `cited` or `rejected` use
(`crates/am-tools/src/tools/reading.rs:68-72`).

**Overall goal.** `post_goal` with `kind="overall"` calls `verify_quote`; a
match becomes `Basis::Utterance`, a miss becomes `Command::ProposeGoal`
(`crates/am-tools/src/tools/cards.rs:86-125`). The store rejects an overall card
whose command carries no utterance (`crates/am-store/src/lib.rs:612-619`).

**Hooks.** A client hook's `PostToolUse` event marks an edited file as touched
for the next write, and marks a file opened after reading a record that anchors
it as a `followed` use of weight 0.4
(`crates/am-tools/src/hooks.rs:176-219`).

## 5. Memory Data Model

All tables are in `crates/am-store/src/schema.rs`; the schema version is 4
(`:7`).

| Table | Holds | Mutable |
| --- | --- | --- |
| `memories` (`:17-30`) | id, kind, topic, content, tags, author, source reference, content hash, authoring connection and conversation, `created_at` | no |
| `memory_state` (`:34-44`) | status, visibility, importance, `expires_at`, `updated_at` | yes |
| `events` (`:56-68`) | autoincrement `seq`, kind, subject, connection, conversation, actor, model, provider, build, JSON payload, `created_at` | no |
| `relations` (`:72-80`) | source, destination, kind, actor, reason | no |
| `anchors`, `anchor_observations` (`:238-259`) | parsed anchor with capture fingerprint; each later check with its result | no |
| `searches`, `search_results`, `reads`, `uses`, `learned_evidence` (`:114-174`) | the usage ledger | no |
| `learned_scope`, `learned_tags` (`:277-296`) | aggregates derived from the ledger | rebuilt |
| `goals`, `goal_proposals`, `goal_links` (`:179-221`) | cards, unverified requests, card-to-record links | yes |
| `utterances` (`:224-235`) | client, session, file, line number, line hash, quoted span, `said_at`, `verified_at`, `verified_by` | no |
| `memories_fts` (`:267-270`) | FTS5 trigram index over topic, tags, content and author | index |

"Mutable: no" is a statement about the statements in the crates, recorded under
[Recorded searches](#recorded-searches): none updates or deletes `memories`,
`events`, `relations`, `uses`, `learned_evidence`, `utterances` or
`anchor_observations`.

There is one time column per record, `created_at`. No table has a workspace,
project or user column. The `scope_key` on `uses` and the learned tables is the
counting unit for learning, a conversation id or `conn:<connection id>`, and no
read filters on it (`crates/am-tools/src/ctx.rs:271-273`).

A record's kind comes from its tags: `tk:unknown`, `tk:hypothesis`,
`tk:observation`, otherwise a note (`crates/am-domain/src/lib.rs:35-47`). A
hypothesis must name an unknown as its parent
(`crates/am-store/src/lib.rs:414-421`).

An utterance row stores the quoted span and a handle to the transcript line,
with a SHA-256 of the raw line, and not the whole message
(`crates/am-tools/src/utter.rs:236-249`).

## 6. Retrieval Mechanics

**Candidates.** Query terms come from an identifier pattern plus ICU word
segmentation, with a stop list, capped at 40 (`crates/am-tools/src/terms.rs:44-89`).
Terms of three or more characters go to the FTS5 trigram index and two-character
terms to a substring match with an idf bonus
(`crates/am-tools/src/terms.rs:92-96`, `crates/am-tools/src/search.rs:254-280`).
A query made only of code identifiers, file names or commit hashes keeps the
candidates that contain one of them at a word boundary and skips the vector arm
(`crates/am-tools/src/search.rs:256-258`, `:284`, `:480-501`). When an embedder is loaded, the query
vector is compared by dot product with every stored vector of the active model
that passes the filter (`crates/am-tools/src/search.rs:295-308`,
`crates/am-store/src/query.rs:262-273`).

**Fusion.** In hybrid mode a lexical hit scores
`max(lex / best_lex, 0.8 * support) + 0.1 * support`, where `support` is its
cosine over the best cosine. A hit found only by vector needs cosine 0.45 and is
scaled by 0.9. Scores are then normalised to a best of 1.0 and cut at
`min_score`, 0.1 by default (`crates/am-tools/src/search.rs:314-334`, `:355-371`,
`crates/am-tools/src/tools/searching.rs:28-29`).

**File anchors.** When the query contains something shaped like a path or file
name, records anchored to that file are added with a bonus of 0.35 for a full
path match and 0.1 for a name match, newest anchor first, after the same filter
(`crates/am-tools/src/search.rs:119-159`, `:391-409`,
`crates/am-store/src/query.rs:540-551`).

**Learned words.** The ranking key is
`score + bonus(useful) + recall_bonus(recall)`
(`crates/am-tools/src/search.rs:425`). Each bonus is a coefficient of 0.1 times
the largest strength among the matching words, not their sum, and the useful
bonus is capped at 0.3 (`crates/am-tools/src/useful.rs:69-75`). Up to two
records that match only by a learned word are admitted
(`crates/am-tools/src/search.rs:426-440`, `crates/am-tools/src/useful.rs:31`).

**Continuation queries.** A query containing one of twenty-one marks such as
`続き`, `latest` or `left off` is ranked by creation time. With no topic left
after removing the marks, the newest records are returned and the result's term
list is empty; with a topic, the topic's best-covering layer is sorted newest
first (`crates/am-tools/src/search.rs:163-166`, `:197-209`, `:211-234`).

**Filter.** `Filter::sql` adds `status='active'` with an unexpired check unless
`include_history` is set, and `visibility IN ('hot','warm')` unless
`include_hidden` is set (`crates/am-store/src/query.rs:196-202`). It is applied
to both lexical arms, the vector read, the newest-first read and the eligibility
check used for file hits, learned-only candidates and the past-reads block
(`crates/am-tools/src/search.rs:391-394`, `:429`,
`crates/am-tools/src/tools/searching.rs:200-203`).

Two reads do not filter and say so in their output. `list_context` returns every
row with its status as a label, and `read_context` by id returns any row, with a
line telling the reader a superseded text is history
(`crates/am-store/src/query.rs:87-105`,
`crates/am-tools/src/tools/reading.rs:103-105`,
`crates/am-tools/src/tools/mod.rs:364-393`).

## 7. Write Mechanics

Writes are explicit tool calls by an agent. There is no extraction from
conversations and no deduplication step: two notes with the same text are two
rows. What the daemon adds is provenance. It stores the Git head, branch and
dirty state at write time as a `recorded_env` event, and for each file anchor a
blob hash, the head commit and a fingerprint of the located span
(`crates/am-tools/src/tools/writing.rs:54-59`,
`crates/am-anchor/src/capture.rs:107-127`).

**Learning from use.** Each use row carries a kind, a weight, the words of the
search it traces to and a scope (`crates/am-tools/src/useful.rs:117-133`). The
store aggregates per record, word, class and scope
(`crates/am-store/src/lib.rs:953-991`):

- a positive use keeps the maximum weight seen in that scope, so repeating a
  read or a citation in one conversation adds nothing;
- `goal_done` adds 0.2 each time;
- a negative use is added in the `useful` class and kept as the minimum in the
  `recall` class;
- a `rejected` use is applied to both classes
  (`crates/am-store/src/lib.rs:943-950`).

Scopes are summed into one `raw` value per record, word and class. At read time
the value is capped, 3.0 for `useful` and 1.0 for `recall`, and multiplied by
`0.5^(days / 90)`, where `days` counts from the most recent positive use of that
word on that record (`crates/am-tools/src/useful.rs:21-25`, `:54-67`). The
header comment calls the weights provisional
(`crates/am-tools/src/useful.rs:3-4`).

A rejection is counted in the conversation of the search it names
(`crates/am-tools/src/useful.rs:117-133`), and a word stops matching when its
summed `raw` is zero or below (`crates/am-store/src/query.rs:857-867`). By that
arithmetic one `not_relevant` verdict removes a `recall` word that up to two
other conversations taught, and leaves it in place when three or more did. The
committed test covers one teaching conversation, and no test covers the second
case.

Each kind of use has one producer.

- `recalled`: a read linked to a search.
- `cited`: `verdict="useful"`, or an id in the `used` argument of a write. It
  counts only if the record was read in the same conversation within 24 hours,
  and at most five count per write.
- `anchored_outcome`: a write whose file anchors overlap a record read in the
  conversation.
- `followed`: the hook, described in section 4.
- `goal_done`: a card that closes as done.
- `rejected`: a verdict, or the `not_relevant` argument.
- `reformulated`: a search that rephrases one made within two minutes of an
  unused read.

The producers are at `crates/am-tools/src/useful.rs:141-176`, `:199-224`,
`crates/am-tools/src/tools/cards.rs:329-349` and
`crates/am-tools/src/tools/searching.rs:321-334`.

### Operational cost

No model is called on write or on read except the local embedding encoder. The
vector arm reads every stored vector of the active model and scores it in the
daemon process, so a search is linear in the number of records
(`crates/am-store/src/query.rs:262-273`). Anchor checks spawn `git` with a
budget of 1.5 seconds for a search and 5 seconds for a read, and report "not
checked" past it (`crates/am-tools/src/tools/mod.rs:178-179`). A quote check
reads up to 60 transcript files per client, outside the workspace lock
(`crates/am-tools/src/utter.rs:18`, `:447`, `crates/am-tools/src/mcp.rs:49-51`).
The ledger grows with use: every search, read and use is a row. The author's
field report states 59 MB for a room of 1,833 records; that figure is the
author's and was not measured here.

## 8. Agent Integration

The MCP surface is twelve tools: `show_board`, `search_context`, `read_context`,
`list_context`, `write_context`, `correct_context`, `retract_context`,
`set_visibility`, `post_goal`, `close_goal`, `show_goals` and `shared_state`
(`crates/am-tools/src/tools/catalog.rs:33-119`). Nine names from the 4.x line
are not listed and are dispatched when called
(`crates/am-tools/src/tools/catalog.rs:15-25`).

**Entry.** The MCP `instructions` string carries a short usage note and, except
for the client named `codex` or when `ANT_MEMORY_ENTRY_BOARD=off`, the rendered
board: overall goals, posted work cards, pinned notices, newest notes and recent
visitors (`crates/am-tools/src/mcp.rs:31-47`). Pinned notices are `hot`,
`active` rows written in the last seven days
(`crates/am-store/src/query.rs:877`, `:884-894`).

**Instructions to the model.** `scripts/global_instructions.en.md` is prose the
setup script writes into each client's global instruction file. It asks the
agent to call `show_board` and `search_context` on entering, to write a note
before its final reply, and to post an overall goal with the user's words. These
are requests to a model and nothing in the daemon enforces them.

**Conversation identity.** The shim passes a conversation id only when the
client exports one, `CLAUDE_CODE_SESSION_ID` for Claude Code or
`CODEX_THREAD_ID` for Codex (`crates/am-cli/src/serve.rs:101-109`). A session
with a conversation whose hook has reported is level C2, otherwise C1, and with
none C0 (`crates/am-tools/src/ctx.rs:287-295`). The level decides how reads are
linked to searches and whether repeated footers are folded; it is not an access
level.

**Read references.** Each search result prints `id@search_id`. Passing it back
to `read_context` links the read to that search after a check that the search
returned that record (`crates/am-tools/src/useful.rs:92-103`).

## 9. Reliability, Safety, and Trust

`SECURITY.md` describes a trusted single-user local tool with no accounts,
authentication or tenant isolation, and asks for security reports through
GitHub's private reporting. The marks below are read against that stated model.

**`audit_log`: awarded.** `events` is a named table in the store. Record
changes write `created`, `superseded`, `retracted`, `restored`,
`importance_changed`, `visibility_changed` and `expired`; cards and proposals
write `goal_posted`, `goal_edited`, `goal_closed`, `goal_proposed` and
`goal_proposal_resolved`; shared values write `state_set`. Each row has an
actor, connection, conversation and a payload with reason, old and new value
(`crates/am-store/src/lib.rs:262-278`, `:530-547`). No statement in the crates
updates or deletes the table. `read_context(history=true)` prints a record's
events and relations (`crates/am-tools/src/tools/reading.rs:288-316`). The
actor is the client name the shim reports, so the log says which client label
made a change and does not authenticate it
(`crates/am-tools/src/ctx.rs:275-284`).

**`trust_state`: awarded.** `status` is a stored four-value field, and three of
its values keep a row out of default search, the board and the later-records
hint (`crates/am-store/src/query.rs:196-202`, `:487-488`, `:884-894`). `retracted` is the
epistemic one: it is set by `retract_context` with a required reason and means
the note was wrong. The limit is that `tk:hypothesis` and `tk:unknown` are tags
rendered as labels and filter nothing
(`crates/am-tools/src/tools/mod.rs:375-381`), and any connected agent can
retract, restore or hide any record.

**`negative_eval`: awarded.** See [section 10](#10-tests-evals-and-benchmarks).

**`scope_enforced`: withheld.** The boundary between workspaces is a separate
database file. No row carries a scope key, and the two caller filters, `agent`
and `tags`, are optional arguments
(`crates/am-tools/src/tools/searching.rs:54-59`). Inside one file every agent
reads everything, which is the design. An unresolved connection lands in
`_shared`, and a `.antmemory-workspace` file redirects a folder to another
room; both are announced once in the first reply
(`crates/am-tools/src/workspace.rs:43-51`).

**`bitemporal`: withheld.** A record has `created_at` and its state has
`updated_at` and `expires_at`. Supersession keeps the old text and orders
versions, and nothing records when a statement was true. `utterances` has
`said_at` beside `verified_at`, which dates a piece of evidence and not a
memory.

**`tombstone`: withheld.** Retraction, supersession and the `rejected` use are
keyed on a record id, or on a record and a search word. Nothing is keyed on a
value, and an agent can write the retracted text again as a new record.

**`human_review`: withheld.** This is the near-miss worth reading. The state
exists: an overall-goal request without a match is a `goal_proposals` row with
`resolved_seq` null, and the store refuses an overall card without an utterance
(`crates/am-store/src/lib.rs:612-619`, `:761-773`). The tool takes only a
`quote` string; the files to read are derived from the session's client, cwd and
workspace root, and the daemon reads them
(`crates/am-tools/src/tools/cards.rs:18-21`, `crates/am-tools/src/mcp.rs:52-87`).
The handler is the only producer of `Basis::Utterance` for a new card
(`crates/am-tools/src/tools/cards.rs:90`). What the code concedes:

- **What is compared.** The NFKC-normalised quote must be a substring of one
  user message. Eight characters is the minimum
  (`crates/am-tools/src/utter.rs:17`, `:236`, `:384-387`). The card's title and
  note are not compared with the quote or the message.
- **Which messages count.** Up to 60 files per client modified in the last 45
  days, from Claude Code, Codex and Antigravity in turn, restricted to this
  workspace's folder and not to the calling conversation
  (`crates/am-tools/src/utter.rs:18-19`, `:401-447`).
- **Who clears the proposal.** The same agent calls `post_goal` again with a
  quote that matches, or settles the proposal with `close_goal(id="pN")`, whose
  default reason is *"settled by an agent (no reason given)"*
  (`crates/am-tools/src/tools/cards.rs:262-267`). No person-operated verb
  exists; the viewer is read-only.
- **What the reply says.** On a match the tool answers that it checked *"only
  that the words exist and where"* and that whether the card fits the user's
  request *"is for the caller to check"*
  (`crates/am-tools/src/tools/cards.rs:91-94`).
- **What the header says.** The matcher is meant to stop a misreading, a guess
  or a mix-up, and not a local process that can rewrite the transcript,
  *"shellを持つAgentを含む"*, including an agent with a shell
  (`crates/am-tools/src/utter.rs:3-4`).

So the agent that wrote the proposal can clear it whenever the user has typed
any eight consecutive characters the agent can quote. That is a provenance
check on one field of a card and not an actor the agent cannot be. The
committed test shows the gap without hiding it: a card titled `共有機能` is
posted on the quote `徒競走のゲームを作りたい`, with a comment that the caller
confirms intent (`crates/am-tools/tests/boundaries.rs:259-261`, `:301-303`). Work
cards and ordinary records have no gate of any kind.

**What does hold.** Closing an overall card needs a second message: the
posting utterance is refused, and the closing one must be dated after the
posting, or sit on a later line of the same file when it has no timestamp
(`crates/am-tools/src/utter.rs:41-60`). A tool result, a meta line, a compaction
summary and text inside tag blocks are not accepted as user words
(`crates/am-tools/src/utter.rs:82-94`, `:139-171`). An overall card cannot be
renamed in place, though a note can be appended to its basis
(`crates/am-store/src/lib.rs:687-689`, `:707-715`).

**Anchors.** A file anchor is re-resolved on each read: present, moved by a Git
rename, same content elsewhere, recoverable from Git, or missing, and when
present compared with the write-time blob hash and span fingerprint
(`crates/am-anchor/src/resolve.rs:135-152`, `:188-261`,
`crates/am-tools/src/anchorview.rs:79-95`). Each result is appended to
`anchor_observations`. Excerpts are read only from inside the workspace root,
because an anchor is a string an agent chose
(`crates/am-tools/src/anchorview.rs:144-155`).

**Usefulness is partly self-report.** `cited` comes from ids the writing agent
lists in `used` or from its own `verdict`, bounded by "read in this conversation
within 24 hours" (`crates/am-tools/src/useful.rs:141-161`). The bonus cap keeps
the effect on ranking at 0.3 against a best score of 1.0.

## 10. Tests, Evals, and Benchmarks

I installed, built and ran nothing. The Cargo manifests are inside the
seven-day cooldown and `crates/am-cli/build.rs` executes at build time, so this
is a static read of the test sources and no test is claimed to pass.

There are 210 `#[test]` attributes: 106 in 17 files under `crates/*/tests` and
104 in source modules, one of them marked ignored. The integration tests build a
`Store` in a temporary directory and call the tools through
`am_tools::tools::call`, so they exercise the handlers, the store and SQLite
without the daemon or IPC. `.github/workflows/test.yml` runs `cargo test`,
clippy and `scripts/smoke_mcp.py` on Windows and Linux.

**Negative assertions on the search path.**

- `retracted_records_follow_the_normal_history_filter` retracts one of two
  records anchored to a file, asserts the path search omits it and returns the
  other, then asserts `include_history` returns it
  (`crates/am-tools/tests/changed_file.rs:118-125`).
- `past_reads_respect_the_same_filter` archives a record that was read from a
  search, asserts a second conversation's search omits it, and that
  `include_hidden` returns it (`crates/am-tools/tests/boundaries.rs:417-433`).
- `reading_then_rejecting_across_connections_stops_recall_without_touching_raw_or_other_terms`
  teaches a word that is not in the text, rejects it from another connection,
  and asserts the word's search omits the record while a second learned word
  returns it and the text is unchanged
  (`crates/am-tools/tests/routing_recall.rs:27-54`).

Each pairs the absence with a presence on the same store, which is what keeps it
from passing on an empty result.

**Tests the nomination cites.** `not_relevant_read_does_not_teach_the_query`
asserts zero `recalled` and one `rejected` use
(`crates/am-tools/tests/boundaries.rs:447-456`).
`overall_goal_cannot_be_closed_with_its_posting_quote` writes a transcript file
under a temporary home and covers the posting match, four refused closings and
a closing found in another client's log
(`crates/am-tools/tests/boundaries.rs:226-324`).
`changed_file_path_leads_to_who_and_why_newest_first` asserts two records in
newest-first order with both authors and excludes a record on another file
(`crates/am-tools/tests/changed_file.rs:76-89`).
`continuation_question_returns_newest_records_and_does_not_learn_the_word`
asserts the order and that `learned_evidence` has no row for `続き` or `前回`
(`crates/am-tools/tests/continuation.rs:38-61`); the assertion names two terms
and not an empty table.

**Store rules.** `write_supersede_retract_restore` asserts a record's history
kinds in order; `goal_rules` asserts an overall card is refused with an
unverified quote and cannot close without an utterance;
`learned_summary_counts_each_conversation_once` asserts 1.4 from two citations
in one scope plus a 0.4 in another
(`crates/am-store/tests/commands.rs:92-126`, `:212-248`, `:272-291`).

**The field report.** `docs/FIELD_REPORT.md` is the author's count from one
room over seven weeks: 1,833 records, 1,600 searches, 522 attributed reads with 272 of
them crossing from one agent to another, 3,061 learned record-word pairs. Its
own limits section says there is no control group, one user, that 255 reads
have no known reader for an untraced cause, and that 81% of 46,683 events are
automatic `conversation_seen` rows. The database is not committed, so none of
it can be recomputed from the repository. It is usage data and not an
evaluation.

`docs/RELEASE_VALIDATION.md` states 204 tests passed and one was ignored on
Windows on 15 December 2026, and lists what was not covered. There is no
retrieval benchmark, which the nomination says in its own words.

## 11. For Your Own Build

### Steal

- **Text rows that only INSERT, with state beside them.** Splitting immutable
  `memories` from mutable `memory_state` makes "what did it say" and "may it be
  used" two questions with two tables, and makes a correction a new row by
  construction (`crates/am-store/src/schema.rs:17-44`).
- **One write function.** Routing every change through `Store::apply` is what
  lets one grep establish that the event table is append-only
  (`crates/am-store/src/lib.rs:187-236`).
- **Recall and usefulness as separate signals.** Opening a result is evidence a
  query led there, not that the record helped. Keeping the classes apart, taking
  one positive per conversation and the maximum over words stops one long
  session or one compound word from buying rank
  (`crates/am-store/src/lib.rs:953-991`, `crates/am-tools/src/useful.rs:69-75`).
- **A read reference that names its search.** `id@search_id` makes the link from
  read to query explicit and checkable
  (`crates/am-tools/src/useful.rs:92-103`).
- **Empty terms for a time query.** A "where were we" search records no terms,
  so reading its results teaches nothing
  (`crates/am-tools/src/search.rs:200-209`).
- **Anchors re-observed, never trusted.** Store a fingerprint at write time and
  report same, changed, moved or missing at read time
  (`crates/am-tools/src/anchorview.rs:79-95`).

### Avoid

- **Calling a substring match a review.** If a gate is meant to say a person
  agreed, the thing compared has to be the thing admitted. Here the quote is
  checked and the title is free.
- **A gate the proposer re-submits.** A proposal queue whose only drain is the
  proposing agent's next call records attempts; it does not hold anything back.
- **Attribution from an environment variable** where two agents must not be able
  to pass as each other. Here it is acceptable because the stated model is one
  trusted user.
- **Scoring every vector per query** past a few tens of thousands of records.

### Fit

Fits a single developer running several coding agents in one repository who
wants them to find each other's decisions, see what is in progress and trace a
changed file back to the note about it, with every change kept. It does not fit
more than one user, a deployment where agents are not trusted with each other's
notes, or a requirement that a forgotten statement stays forgotten. The packaged
build is Windows x64.

## 12. Open Questions

- Whether the provisional weights, the 0.1 coefficients and the 90-day
  half-life move ranking in the right direction. No committed experiment
  measures it.
- How many learned-only candidates enter results in a long-used room, and
  whether two slots is a help or noise.
- Which Claude Code, Codex and Antigravity transcript layouts the matcher
  accepts beyond the fixture shapes in the tests.
  `docs/RELEASE_VALIDATION.md` lists other log formats as not covered.
- What the unattributed reads in the field report are. The author records the
  cause as untraced.
- Whether the Linux build serves embeddings. The workflow runs the same steps
  on both systems, and `docs/RELEASE_VALIDATION.md` says Linux checks the core
  and BM25 path and not model inference.

## Appendix: File Index

| Path | Lines | Role |
| --- | --- | --- |
| `crates/am-store/src/schema.rs` | 329 | tables, schema version 4 |
| `crates/am-store/src/lib.rs` | 1,210 | `Store::apply`, every mutation, learned-word aggregation, v3 import |
| `crates/am-store/src/query.rs` | 934 | read queries, `Filter` |
| `crates/am-domain/src/command.rs` | 209 | `Command`, `Basis`, `ApplyCtx` |
| `crates/am-tools/src/tools/catalog.rs` | 127 | tool list and descriptions |
| `crates/am-tools/src/tools/mod.rs` | 476 | dispatch, labels, anchor budgets |
| `crates/am-tools/src/tools/writing.rs` | 341 | write, correct, retract, visibility |
| `crates/am-tools/src/tools/reading.rs` | 348 | read, list, history |
| `crates/am-tools/src/tools/searching.rs` | 372 | `search_context` |
| `crates/am-tools/src/tools/cards.rs` | 509 | cards, proposals, board |
| `crates/am-tools/src/search.rs` | 559 | ranking |
| `crates/am-tools/src/useful.rs` | 256 | weights, caps, decay, use producers |
| `crates/am-tools/src/utter.rs` | 635 | transcript quote matcher |
| `crates/am-tools/src/mcp.rs` | 267 | JSON-RPC handling, quote check outside the lock |
| `crates/am-tools/src/hooks.rs` | 240 | client hook events |
| `crates/am-tools/src/anchorview.rs` | 308 | anchor re-observation |
| `crates/am-tools/src/workspace.rs` | 702 | workspace resolution and registry |
| `crates/am-tools/src/ctx.rs` | 330 | `Workspace`, `Session` |
| `crates/am-tools/src/terms.rs` | 116 | query terms |
| `crates/am-anchor/src/resolve.rs`, `capture.rs` | 460, 180 | Git resolution, fingerprints |
| `crates/am-cli/src/serve.rs`, `daemon.rs` | 284, 671 | shim and daemon |
| `crates/am-cli/src/viewer.rs`, `maintain.rs` | 469, 383 | read-only viewer, backups |
| `crates/am-store/tests/commands.rs` | 335 | store rules |
| `crates/am-tools/tests/boundaries.rs`, `changed_file.rs`, `routing_recall.rs`, `continuation.rs`, `v6_room.rs` | 581, 179, 189, 74, 371 | tool-level tests read |

Read in part or by signature only: `crates/am-tools/src/board.rs`, `goals.rs`,
`render.rs`, `hook_paths.rs`, `report_refs.rs`, `tools/shared_state.rs`,
`crates/am-embed/src/lib.rs`, `crates/am-anchor/src/parse.rs`,
`crates/am-cli/src/ipc.rs`, `hook.rs`, `main.rs`. Not read:
`crates/am-cli/src/cutover.rs` and `migrate.rs` beyond their headers and SQL
statements, `crates/am-store/src/v3read.rs` and `verify.rs`, the Python and Node
scripts, the viewer's JavaScript, and `legacy/`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root.

- `git diff --stat 505016a dbc9a7cd646f1e83458eaa1017201a3d27e2b531` — five files, all documentation: `README.ja.md`, `README.md`, `docs/FIELD_REPORT.ja.md`, `docs/FIELD_REPORT.md`, `docs/UPGRADING.md`; `git rev-parse 'v6.0.0^{commit}'` resolves to `505016a`.
- `git grep -n -E 'UPDATE( |$)|DO UPDATE' -- 'crates/*/src/*'` — 23 lines: 19 in `crates/am-store/src/lib.rs` on `meta`, `memory_state`, `state`, `goals`, `goal_proposals`, `conversations`, `learned_scope` and `learned_tags`, two in `crates/am-cli/src/cutover.rs` on v3-shaped tables, two in a test fixture in `crates/am-tools/src/utter.rs`; none names `events`, `memories`, `relations`, `uses`, `learned_evidence`, `utterances` or `anchor_observations`.
- `git grep -n -i -E 'DELETE FROM|DROP TABLE' -- 'crates/*/src/*'` — three hits: `crates/am-store/src/lib.rs:139` rebuilds `memories_fts` in a schema upgrade, `:995-996` clear the derived `learned_scope` and `learned_tags` before a rebuild; control `git grep -c -E 'UPDATE memory_state' -- crates/am-store/src/lib.rs` — 4.
- `git grep -n -E 'INSERT OR REPLACE' -- 'crates/*/src/*'` — nine hits: `meta` at `crates/am-store/src/lib.rs:148`, `:174` and `:1176`, `connections` at `:799`, `embeddings` at `:894`, and v3-shaped tables at `crates/am-cli/src/cutover.rs:490`, `:542`, `:607` and `:610`.
- `git grep -n -i -E 'valid_from|valid_to|valid_at|valid_until|event_time|bitemporal|invalid_at|effective_(from|at)' -- crates docs README.md CHANGELOG.md scripts` — no match; control `git grep -c -i -E 'expires_at|said_at' -- crates/am-store/src/schema.rs` — 2.
- `git grep -n -i -E 'tombstone|rejected_value|denylist|blocklist|never_again|do_not_store' -- crates docs README.md CHANGELOG.md scripts` — no match; control `git grep -c -E "'rejected'|\"rejected\"" -- crates/am-tools/src crates/am-store/src` — one line in each of four files.
- `git grep -n -i -E 'workspace_id|tenant|user_id|org_id|namespace|project_id' -- crates/am-store/src` — no match; control `git grep -c -E 'scope_key' -- crates/am-store/src/schema.rs` — 9.
- `git grep -n -i -E 'approve|approval|confirm_goal|accept_proposal|promote' -- crates/am-tools/src crates/am-store/src crates/am-cli/src crates/am-domain/src` — no match; control `git grep -c -E 'ResolveProposal' -- crates` — five lines in three files.
- `git grep -n -E 'Command::PostGoal|Basis::Utterance' -- 'crates/*/src/*'` — nine lines; the tool layer constructs each once for a new card, at `crates/am-tools/src/tools/cards.rs:90` and `:187`; `crates/am-store/src/lib.rs:743` builds the closing basis inside the store; the rest match or render.
- `git grep -n -i -E 'arxiv|bibtex|@article|@inproceedings|doi\.org|CITATION\.cff' -- . ':!third_party' ':!legacy'` — no match; control `git grep -c -i 'FIELD_REPORT' -- README.md` — 1.
- `git grep -l -i -E 'retract|supersed|include_history' -- 'crates/*/tests/*'` — eleven test files; the pathspec `'crates/*/tests'` without the trailing `/*` matches nothing in this tree.

## History

**2026-12-18** — [`dbc9a7cd646f1e83458eaa1017201a3d27e2b531`](https://github.com/s9t2ksws87-jpg/ANTmemory/commit/dbc9a7cd646f1e83458eaa1017201a3d27e2b531) — first report, at the commit the author nominated in [neoneye/agent-memory-atlas#44](https://github.com/neoneye/agent-memory-atlas/issues/44): the v6.0.0 tag plus two documentation commits, checked by diff. Three marks: `trust_state`, `audit_log`, `negative_eval`. `human_review` is withheld on the overall-goal quote gate, with the reasons in [section 9](#9-reliability-safety-and-trust); `scope_enforced`, `bitemporal` and `tombstone` are withheld there too. Screened before reading: no auto-run surface, five Cargo files inside the seven-day cooldown, one build-time execution point (`crates/am-cli/build.rs`), one floating range under `legacy/v2`. Read only; nothing installed, built or run. `legacy/` was not read, and the field report's counts were not recomputed.

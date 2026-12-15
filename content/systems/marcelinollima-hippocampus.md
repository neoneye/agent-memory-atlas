---
title: "Hippocampus"
eyebrow: "A self-hosted Markdown memory server shared by every Claude Code session, whose status reweights search and whose backlog is closed by a model quoting itself"
description: "A self-hosted MCP memory server over Markdown files and SQLite, shared by every Claude Code session and project, with hooks that recall and curate automatically."
root: ../..
page_kind: system
source_name: "marcelinollima/hippocampus"
source_url: https://github.com/marcelinollima/hippocampus
archive_name: "marcelinollima--hippocampus"
revision: 313a1278f392563e78df0b976077e3f692488b7f
revision_url: https://github.com/marcelinollima/hippocampus/commit/313a1278f392563e78df0b976077e3f692488b7f
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with pyproject.toml; no rider"
size: "1,571 lines of Python in 9 modules under src/hippocampus and 860 in six Claude Code client scripts, plus a 412-line web UI; the memory is store.py (629 lines), search.py (177) and server.py (248)"
activity: "21 commits from 27 September to 22 November 2026 by one author under two names; version 0.4.0"
tests: "46 pytest functions in 4 files under tests (500 lines with conftest.py), over a deterministic bag-of-words embedder; CI runs them on Ubuntu and Windows under Python 3.10, 3.12 and 3.13, with a Docker smoke test and a local-install job on Windows and macOS"
capabilities: ""
stack_storage: "files, sqlite"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A Markdown file with flat frontmatter: a slug name, a one-line description, a type of project, reference, feedback or user, a modified time, a status of active, pending, resolved or superseded with the time it last changed, and a free body that may link other memories as [[name]]"
  storage: "Markdown files under data/memories, one folder per project, as the source of truth; a SQLite file holding the memories row, an FTS5 table, heading-sized chunks with float32 vectors, written links, similarity suggestions and the last review verdict per file, rebuildable from the files"
  retrieval: "BM25 over FTS5 and brute-force cosine over chunk vectors, fused by reciprocal rank with k=60, a 0.006 boost for name or project substrings in the query, resolved scaled by 0.8 and superseded by 0.6, then one hop over hand-written links; no project or client predicate"
  write: "The agent's save_memory and mark_memory, a session-end extractor running claude -p with only the memory tools, a Stop hook uploading Claude Code's local memory files, the web editor, and an opt-in daily reviewer that resolves pending items; each write embeds synchronously"
  update_delete: "A save rewrites the whole file; mark_memory sets a status and appends a dated note to the body; no verb deletes, and a file removed from disk is pruned from the index at the next sync; nothing records a removed value"
  scoping: "One store and one bearer token for every client, session, machine and project. project is a column and a folder; search and the recall hook ignore it, and list_memories, list_pending and the review route accept it as an optional substring"
  integration: "Streamable HTTP MCP server with six tools, a REST API, a D3 web UI, and Claude Code hooks for recall on every prompt, upload at Stop and SessionEnd, and extraction at SessionEnd and PreCompact; a URL secret path for clients without custom headers"
  background: "The extractor per session end or compaction; an optional systemd timer running the reviewer daily at 04:30; suggest-links by hand from the CLI"
  trust: "Status labels an injected note RESOLVED or SUPERSEDED and lowers its score; nothing is withheld from recall. A pending item is resolved by the agent, the extractor, the web editor or the reviewer, whose resolved verdict needs a quote that nothing checks against the text"
  strengths: "Markdown as the store with SQLite as a disposable cache; section-sized chunks; a pending ledger with related-pending hints at save time and a reviewer whose model gets no tools; design notes that give the incident behind each rule"
  risks: "mark_memory and read_memory take a name and act on the newest memory of that name in any project, so the reviewer can resolve a different project's note than the one it judged; every project's notes reach every prompt; an uploaded local file overwrites notes the server appended"
---

## 1. Executive Summary

Hippocampus is a self-hosted MCP memory server for Claude Code and other MCP
clients. It keeps memories as Markdown files with a small frontmatter, indexes
them in SQLite with FTS5, chunk vectors and a table of hand-written links, and
serves one store to every session, project and machine behind one bearer
token. Claude Code hooks inject matching notes on every prompt, upload Claude
Code's own per-project memory files, and run a curator model at session end.

The notable part is the pending ledger. A memory may be `pending`, the server
answers each save with open items that look like it, and a reviewer hands
pending items plus newer look-alike notes to a model that has no tools and must
quote the sentence that closes each one. The weak part is identity. The tools
that read and resolve take a bare name and act on the newest memory of that
name in any project, while every prompt searches every project.

## 2. Mental Model

A memory is a note the agent or a person wrote: an incident, a decision, a
recipe, a server map. It is stored as written and served as written. Nothing
is extracted from it, merged into it or scored for truth. The design treats
the Markdown file as the record and the database as a cache
(`src/hippocampus/store.py:1-7`).

Every note carries one of four statuses (`src/hippocampus/store.py:17`):

```text
             save_memory status=pending      mark_memory resolved
 (new) ──► active ◄──────────────► pending ───────────────────► resolved
              │                                                      │
              └── mark/save superseded ──► superseded ◄──────────────┘
                     any status can be set to any other by any writer
```

The states are not a lifecycle the code enforces. `save` and `mark` accept any
of the four from any caller (`src/hippocampus/store.py:332-338`,
`:386-388`), and nothing records which writer moved a note.

**`pending` is a to-do, not a doubt.** It marks unfinished work, so
`list_pending` can answer "what is still open". The other three states change
how a note ranks and how it is labelled, and never whether it is recalled.
`resolved` scores 0.8 and `superseded` 0.6, under the comment *"A
tie-breaker, not a hard filter: the label in the output is what warns"*
(`src/hippocampus/search.py:10-12`, `:118-122`). The design notes give the
reason: an old fix is still the best answer to "did we ever see this error?"
(`docs/design.md:55-59`).

**A note dies only when its file is removed.** No tool deletes. A file absent
from disk is pruned from the index at the next sync
(`src/hippocampus/store.py:264-272`), and nothing remembers it was there.

```mermaid
%% caption: Every prompt searches every project and status only reweights; the session-end curator and the daily reviewer resolve by a bare name, which reaches the newest note of that name in any project
flowchart TD
  prompt["User prompt,<br/>25 characters or more"]
  prompt --> hook["recall.py hook<br/>POST /api/search<br/>no project sent"]
  hook --> arms["BM25 top 40 and<br/>vector top 40 memories<br/>RRF k=60, name boost"]
  arms --> weight{"status"}
  weight -->|"active, pending"| keep["weight 1.0"]
  weight -->|"resolved, superseded"| down["x0.8 or x0.6,<br/>still returned"]
  keep --> ctx["Pinned block + top 4,<br/>labelled RESOLVED<br/>or SUPERSEDED"]
  down --> ctx
  ctx --> turn["Claude Code turn"]
  turn --> endh["SessionEnd, PreCompact:<br/>extract.py"]
  endh --> curator["claude -p with<br/>memory tools only"]
  curator --> verbs["save_memory,<br/>mark_memory by name"]
  verbs --> md["project/name.md<br/>rewritten whole"]
  md ~~~ timer
  timer["Daily timer, opt-in:<br/>review.py --auto"]
  timer --> judge["claude -p, no tools;<br/>resolved needs a<br/>non-empty quote"]
  judge -->|"HIPPOCAMPUS_REVIEW=apply"| mark["POST /api/mark<br/>name only"]
  mark --> newest["Newest note of<br/>that name,<br/>any project"]
  newest --> md
```

## 3. Architecture

One Python process serves three surfaces from one Starlette app: a streamable
HTTP MCP endpoint at `/mcp`, a REST API under `/api`, and a single-page D3 web
UI at `/` (`src/hippocampus/server.py:1`, `:108-198`, `:202-209`). An ASGI
wrapper checks the bearer token on `/mcp`, or accepts `/mcp/<URL_SECRET>`
without a header for clients such as claude.ai custom connectors
(`src/hippocampus/server.py:219-242`). Each REST route checks the same token
itself (`:101-106`).

`Store` owns the Markdown folder and the SQLite schema: `memories`, an FTS5
table with `remove_diacritics 2`, `chunks`, `vectors`, `links`, `suggestions`
and `reviews` (`src/hippocampus/store.py:32-53`). Embeddings come from
fastembed on ONNX with `paraphrase-multilingual-MiniLM-L12-v2`, loaded at boot
so the first recall does not time out (`src/hippocampus/config.py:18`,
`src/hippocampus/store.py:145-159`, `src/hippocampus/server.py:211-215`).

The Claude Code side is six standard-library scripts. `install.py` registers
`recall.py` on `UserPromptSubmit`, `sync.py --check` on `Stop` and
`SessionEnd`, and `extract.py --hook` on `SessionEnd` and `PreCompact`
(`clients/claude-code/install.py:34-42`). `review.py` runs by hand or from a
systemd timer (`deploy/systemd/hippocampus-review.timer`).

### Deployment and ergonomics

Local install is `pip install`, `hippocampus init`, which writes a random
token to `~/.hippocampus/server-token`, and `hippocampus autostart`, which
registers a login item on Linux, macOS or Windows
(`src/hippocampus/cli.py:11-30`, `src/hippocampus/autostart.py`). A server
install is `docker-compose.yml` with Caddy for TLS, binding the app to
`127.0.0.1` behind it (`docker-compose.yml`, `SECURITY.md`).

No API key is needed to store or search; the embedding model is downloaded
once and runs locally. The extractor and the reviewer need the `claude` CLI
and a Claude subscription (`docs/design.md:109-115`). The store is plain
Markdown a person can read, grep, edit and back up. After a hand edit,
`/api/sync` or `hippocampus sync` re-indexes it, and `sync --full` rebuilds the
whole index from the files (`src/hippocampus/store.py:248-306`).

## 4. Essential Implementation Paths

- **Capture by the agent.** `save_memory` calls `Store.save`, which slugs the
  name, looks up an existing row by name and project, writes the file with
  `render_md`, embeds it, upserts the index, reloads every vector and returns
  `related_pending` (`src/hippocampus/server.py:52-57`,
  `src/hippocampus/store.py:321-361`).
- **Capture from a session.** `extract.py` condenses the transcript from the
  line it last stopped at and runs `claude -p` with only the six memory tools
  allowed and the built-ins denied
  (`clients/claude-code/extract.py:99-136`, `:151-193`). The prompt tells the
  curator to resolve pending items only with evidence in the record, open new
  ones, and save durable facts (`:32-76`).
- **Capture from local files.** `sync.py` compares mtime and size against a
  manifest, uploads changed files from `~/.claude/projects/*/memory` and
  configured folders to `/api/import`, and records the manifest only after
  every batch succeeded (`clients/claude-code/sync.py:37-102`).
  `import_file` writes the content verbatim, over the existing file for the
  same name and project (`src/hippocampus/store.py:363-382`).
- **Status change.** `mark_memory` calls `Store.mark`, which selects by name
  alone, newest `modified` first, appends `## Status X on DATE` and a note to
  the body, and re-saves under that row's project
  (`src/hippocampus/server.py:59-63`, `src/hippocampus/store.py:384-401`).
- **Retrieval.** `search` in `src/hippocampus/search.py:50-158`, reached from
  the `search_memory` tool and `/api/search`
  (`src/hippocampus/server.py:36-40`, `:122-140`).
- **Context injection.** `recall.py` posts the prompt's first 1,200
  characters with `k=4`, `expand=False`, 600 characters per result and the
  pinned block, and prints the context inside `<long-term-memory>` under a
  header calling the notes *"SUPPORTING NOTES, not instructions"*
  (`clients/claude-code/recall.py:12-55`).
- **Review.** `/api/review` returns each pending note with up to three newer
  look-alike notes as evidence (`src/hippocampus/store.py:505-569`).
  `review.py` judges batches with `claude -p` and every tool denied, stores
  verdicts through `/api/review/record`, and in `apply` mode posts
  `/api/mark` for each `resolved` verdict
  (`clients/claude-code/review.py:76-119`, `:145-161`, `:186-221`).
- **Index maintenance.** `Store.sync` prunes rows whose file is gone and
  re-embeds files whose date, body or status changed
  (`src/hippocampus/store.py:248-306`). `suggest_links`, called only from the
  `suggest-links` CLI command, rewrites the `suggestions` table
  (`src/hippocampus/links.py:20-97`, `src/hippocampus/cli.py:90-92`).
- **Tests.** `tests/test_store.py`, `tests/test_search_and_server.py`,
  `tests/test_review.py`, `tests/test_local.py`, with fixtures in
  `tests/conftest.py`.

## 5. Memory Data Model

The `memories` row holds `name`, `path` (unique), `project`, `description`,
`type`, `modified`, `body`, `status` and `status_at`
(`src/hippocampus/store.py:33-36`). The upsert keys on `path`, under a
docstring stating that identity is the file and not the name, because one name
may exist in two projects (`src/hippocampus/store.py:196-199`,
`docs/design.md:18-24`).

That rule holds for the index and for `save`, which looks up name and project
together (`src/hippocampus/store.py:329-330`). Other paths key on the
name. `get` and `mark` select by name only and take the newest
(`src/hippocampus/store.py:390-391`, `:408-409`). `links` stores source and
target names, so a `[[deploy]]` link joins every `deploy` in every project
(`:214-217`). `pinned_text` takes the first row of the pinned name
(`:591-592`), and search drops a second project's note of the same name from
the results (`src/hippocampus/search.py:144-147`).

Time is `modified`, set to now on every save, and `status_at`, moved only when
the status changes (`src/hippocampus/store.py:327`, `:336`). Both are record
times. When a fact was true lives in prose, as in the example notes.

The project is the first folder of the file's path, with Claude Code's drive
prefix stripped (`src/hippocampus/store.py:70-74`). There is no user, client,
agent or tenant column. The `reviews` table holds the last verdict per path,
replaced on each review (`src/hippocampus/store.py:49-50`, `:459-461`).

## 6. Retrieval Mechanics

One query runs three arms and fuses them by reciprocal rank
(`src/hippocampus/search.py:50-123`):

- **BM25.** Up to 24 deduplicated tokens of three or more characters, minus
  English and Portuguese stopwords, joined with `OR` as prefix terms, top 40
  (`:28-47`, `:59-66`). The cap keeps a pasted terminal from exceeding SQLite's
  expression depth, per the comment at `:31-34`.
- **Vectors.** The query's first 1,200 characters are embedded and scored
  against every chunk vector in memory; the top 400 chunks yield up to 40
  distinct memories, each ranked by its best chunk (`:68-104`). An embedding
  failure falls back to BM25 (`:78-81`).
- **Name boost.** A flat 0.006 for memories whose name or project contains a
  query token of four or more characters, at most 12 (`:106-116`).

After fusion, `resolved` is multiplied by 0.8 and `superseded` by 0.6
(`:118-122`). When `expand` is true, up to five neighbours over hand-written
links join the top k; similarity suggestions never expand a search
(`:126-139`, `src/hippocampus/links.py:1-6`). The recall hook turns expansion
off (`clients/claude-code/recall.py:41`).

`context_block` renders each hit with its type, project, date, a status label
for anything not active, and its `via`, and ends with a line telling the model
that old facts may be stale (`src/hippocampus/search.py:161-177`). A pinned
note's text above `<!-- END-PINNED -->` is prepended to every recall
(`src/hippocampus/store.py:583-598`, `src/hippocampus/server.py:134-139`).

**No arm reads a scope.** `search` has no project parameter, `search_memory`
passes none, and the recall hook sends none
(`src/hippocampus/search.py:50`, `src/hippocampus/server.py:38-39`,
`clients/claude-code/recall.py:40-43`). Every project's notes compete for
every prompt. That is the stated product: notes are *"visible from every
machine and every project"* (`src/hippocampus/i18n.py:18-19`). The name boost
is the one place the project steers retrieval, at 0.006.

## 7. Write Mechanics

**Writes are synchronous.** `save` embeds on the request, upserts, and then
`load_vectors` re-reads every vector row in the database into memory
(`src/hippocampus/store.py:349-355`, `:180-188`). A new note is searchable as
soon as the call returns, and each save costs a full reload of the vector
matrix. `related_pending` then centres every vector on the corpus mean and
scores the saved note's chunks against each pending note's chunks, keeping
matches at or above 0.50 (`src/hippocampus/store.py:467-503`).

The hooks keep the prompt unblocked. `sync.py --check` takes about 20 ms by
the design notes and spawns a detached uploader (`docs/design.md:148-154`).
`extract.py` spawns a detached curator and returns at once, with a lock file
per session and `HIPPOCAMPUS_EXTRACTING=1` to stop it extracting itself
(`clients/claude-code/extract.py:139-150`, `:200-218`). Its notes land when
that `claude -p` run finishes, bounded by a 1,500-second timeout
(`clients/claude-code/_client.py:30-31`).

**Updates replace.** `save` writes the whole file from the given body
(`src/hippocampus/store.py:345-347`). The curator prompt asks the model to
prefer `mark_memory` and, when it must save over an existing note, to keep all
the old content (`clients/claude-code/extract.py:57-60`). That is a request to
the model; nothing compares the new body with the old one.

**A local upload overwrites the server's appended notes.** `import_file`
writes the uploaded content verbatim over the server's file
(`src/hippocampus/store.py:380-381`). Status survives, because a file without
one inherits the indexed status (`:235-237`, `docs/design.md:163-165`). A
`## Status RESOLVED on` note that `mark` appended on the server is not in the
local copy, so the next local edit of that file removes it. This follows from
the code; I did not run it.

**There is no delete verb.** Removing the file on the server and syncing
prunes it (`src/hippocampus/store.py:264-272`). If the note came from a Claude
Code memory folder, the local copy is still in the manifest, and its next
change uploads it again (`clients/claude-code/sync.py:61-68`).

No background pass rewrites the whole store. The reviewer reads every pending
note once, then only those whose file or evidence changed since their last
verdict (`src/hippocampus/store.py:553-558`).

## 8. Agent Integration

The MCP server registers six tools: `search_memory`, `read_memory`,
`save_memory`, `mark_memory`, `list_pending` and `list_memories`
(`src/hippocampus/server.py:36-97`). The server's instructions tell the model
to search before touching any server or database, to write through
`save_memory` rather than local files, and to mark pending work resolved when
it is done (`src/hippocampus/i18n.py:11-28`). English and Portuguese are both
first-class, down to status aliases in old files
(`src/hippocampus/store.py:18-20`).

Recall is automatic on every prompt of 25 characters or more that is not a
slash command, and fails silently on any error
(`clients/claude-code/recall.py:31-45`, `:58-62`). It is injected as hook
output on the user turn, about 3 KB by the design notes, so the system prompt
prefix is untouched (`docs/design.md:117-130`). Other MCP clients get the tools
and none of the hooks, which the README states.

Agency is high. The agent may create, rewrite and re-status any note, in any
project, with the token the hooks also hold. Adapting this to another agent
means porting four short scripts; the server is client-neutral.

## 9. Reliability, Safety, and Trust

**Resolution reaches the wrong note when names repeat.** The reviewer judges
a pending note identified by name and project, and records the verdict by both
(`src/hippocampus/store.py:455-456`). Applying it posts only the name
(`clients/claude-code/review.py:155-156`), and `mark` resolves the newest
memory of that name, which may sit in another project and may not have been
pending (`src/hippocampus/store.py:390-401`). The same holds for the curator's
`mark_memory` calls and for `read_memory`.

**The quote is required and never checked.** A `resolved` verdict without a
quote is downgraded to `unsure` (`clients/claude-code/review.py:110-112`). A
non-empty quote passes whether or not it occurs in the body or the evidence;
every use of `quote` in `review.py` is a read, a slice or a print. The model
has no tools, so a note cannot make the reviewer write anything, and the
`apply` default is `off` (`:80-86`, `:186-192`).

**Prompt injection is stated, not solved.** `SECURITY.md` says anyone who can
write a memory can influence Claude, and calls the "notes, not instructions"
label and the evidence-only extraction prompt mitigations. The extractor reads
tool results from the transcript and holds `save_memory`
(`clients/claude-code/extract.py:121-124`, `:29-30`), so a fetched page can
become a note that every later prompt in every project may recall.

**Authentication is one shared secret.** Tokens are compared with
`hmac.compare_digest` (`src/hippocampus/server.py:21-22`), the app binds to
`127.0.0.1` by default, and the MCP transport checks allowed hosts against DNS
rebinding (`src/hippocampus/config.py:83`, `src/hippocampus/server.py:202-208`).
The README lists one token per server as a known limitation. `/api/import`
resolves paths and refuses anything outside the memory folder or not ending in
`.md` (`src/hippocampus/store.py:365-368`).

**Durability is the filesystem.** Files are written with `write_text`, not a
temporary file and rename (`src/hippocampus/store.py:347`, `:381`). The
index is rebuildable from them. SQLite writes are short because embedding
happens before the write transaction (`:294-303`).

## 10. Tests, Evals, and Benchmarks

The suite is 46 pytest functions. Fixtures copy the seven example notes into a
temporary folder and replace the model with a bag-of-words hash embedder, so
no model is downloaded (`tests/conftest.py:16-41`). What they cover: slugs,
frontmatter parsing, chunking, sync and pruning, save and mark, pending order
and dates, related-pending hints, path traversal on import, token checks on
REST and MCP, the pinned block, and the reviewer's parsing, quote rule,
`changed_only` bookkeeping and `apply` routing.

Three cases assert that something stays out, and none is a negative retrieval
assertion on the rubric's terms:

- `test_save_points_to_related_pending` asserts that a note is not its own
  related item and that an unrelated save gets none, after a positive case on
  the same fixture (`tests/test_store.py:95-107`). The first excludes the query
  itself; the second is a relevance threshold.
- `test_mark_appends_dated_note_and_keeps_body` asserts `store.pending() == []`
  after resolving the one pending example, with no positive control in the case
  (`tests/test_store.py:73-79`). An empty result passes it.
- `test_search_endpoint_puts_pinned_on_top` asserts the pinned note is absent
  from `results`, which is de-duplication of material delivered above them, and
  passes on an empty list (`tests/test_search_and_server.py:55-60`).

`test_resolved_memories_rank_below_active` asserts that the resolved note is
in the results and labelled, and asserts nothing about its rank
(`tests/test_search_and_server.py:14-18`). No case writes the same name into
two projects and marks one.

CI runs the suite on Ubuntu and Windows under three Python versions, a Docker
smoke test that searches the examples through the real model, a gitleaks scan,
and a local install on Windows and macOS that pipes a prompt through the
installed recall hook (`.github/workflows/ci.yml`). There is no retrieval
benchmark and no paper. The calibration behind the 0.50 threshold, a
946-memory production index, is a comment (`src/hippocampus/store.py:25-30`).
I ran none of it.

## 11. For Your Own Build

### Steal

- **Keep the human-readable file as the record and the index as a cache.**
  One `sync --full` rebuilds everything, and a person can repair a note with an
  editor.
- **Surface related open items at the moment of writing.** The writer knows
  what it just finished; a similarity check against pending notes at save time
  asks it while it still knows.
- **Give the judging model no tools and demand a quote.** Hippocampus does the
  first half fully; the second half needs a substring check against the text
  the model was shown, which is one line.
- **Write the incident behind each rule.** `docs/design.md` ties nearly every
  constant to the failure that set it, which makes each one reviewable.

### Avoid

- **A stated identity rule that only some paths follow.** If two projects may
  hold the same name, every verb that reads or changes a note needs the
  project, or a path.
- **A status that only reweights, when one of its values means "no longer
  true".** A 0.6 multiplier keeps a superseded value competitive, and the label
  asks the model to discount it.
- **Bidirectional file sync with a one-way merge.** When both sides edit the
  same file, the uploader wins whole and the server's appended notes go.

### Fit

This suits one person who works across several repositories and machines with
Claude Code and wants notes about servers, databases and recipes to follow
them. It is small enough to read in an afternoon and runs on a laptop or a
small VPS. Walk away if two people or two trust levels share the server, if a
project's notes must not reach another project's prompts, or if a corrected
fact must stop being recalled rather than ranked lower.

## 12. Open Questions

- Does the author's index hold the same name in two projects with one pending?
  The design notes say same-name pairs exist; whether `mark` has resolved the
  wrong one needs the data.
- How often does the reviewer's quote fail to occur in the text it was given?
  The report files would show it.
- Do the README's 360+ memories and the comment's 946-memory index describe one
  store at two dates or two stores?

## Appendix: File Index

- **Storage and schema:** `src/hippocampus/store.py` (`SCHEMA`, `Store._upsert`,
  `Store.sync`, `parse_md`, `render_md`, `chunk`).
- **Write path:** `src/hippocampus/store.py` (`save`, `mark`, `import_file`,
  `record_reviews`), `clients/claude-code/extract.py`,
  `clients/claude-code/sync.py`.
- **Retrieval:** `src/hippocampus/search.py` (`search`, `context_block`),
  `src/hippocampus/store.py` (`related_pending`, `pending`, `list`,
  `pinned_text`), `src/hippocampus/links.py`.
- **Context assembly:** `clients/claude-code/recall.py`,
  `src/hippocampus/i18n.py`.
- **Background:** `clients/claude-code/review.py`,
  `src/hippocampus/store.py` (`review_candidates`),
  `deploy/systemd/hippocampus-review.service`,
  `deploy/systemd/hippocampus-review.timer`.
- **MCP, API and UI:** `src/hippocampus/server.py`,
  `src/hippocampus/web/index.html`, `clients/claude-code/install.py`.
- **Tests:** `tests/conftest.py`, `tests/test_store.py`,
  `tests/test_search_and_server.py`, `tests/test_review.py`,
  `tests/test_local.py`, `.github/workflows/ci.yml`.
- **Design and policy:** `docs/design.md`, `SECURITY.md`, `README.md`,
  `CHANGELOG.md`.

### Recorded searches

Run from the tree root at the pinned revision. Each pattern was first checked
against a term it ought to match.

- `git grep -n -i -E 'user_id|client_id|tenant|agent_id|owner_id'` — one hit,
  prose in `examples/memories/shop-api/orders-report-mismatch.md:13`. Control
  `git grep -c -i -E 'project' -- src/hippocampus/store.py` — 45.
- `git grep -n -i project -- src/hippocampus/search.py` — the name boost at
  `:108-112` and output fields at `:144-171`; no predicate.
- `git grep -n -E 'def search|search[(]store' -- src` — `search.py:50` with no
  project parameter, and the one call at `server.py:39`.
- `git grep -n -E "status ?= ?'|status\"\] ?==|STATUS_WEIGHT" -- src clients`
  — the multiplier at `search.py:12`, `:122`; `status='pending'` in the count,
  `pending` and `related_pending` (`store.py:315`, `:432`, `:483`); the
  review filter at `store.py:526`; a change check at `store.py:283`. No read
  excludes `resolved` or `superseded`.
- `git grep -n -i -E 'delete|unlink|os\.remove|rmtree' -- src clients` — index
  deletes in `store.py`, a lock file, an autostart file and the UI's legend
  set; no memory deletion verb.
- `git grep -n -i -E 'tombstone|blocklist|denylist|rejected'` — the test name
  `test_invalid_status_is_rejected` only. Control
  `git grep -c -i 'superseded' -- src` matches five files.
- `git grep -n -i -E 'audit|journal|append-only|event_log|history' -- src clients`
  — one hit, the curator prompt's "git history" at `extract.py:54`.
- `git grep -n -i -E 'valid_from|valid_to|valid_until|expires|valid_at'` — no
  match. Control `git grep -c -i -E 'status_at' -- src/hippocampus/store.py` — 19.
- `git grep -n -i -E 'arxiv|bibtex|doi[.]org|citation'` — no match. Control
  `git grep -c -i 'pytest' -- pyproject.toml` — 2.
- `git grep -n 'suggest_links'` — the definition, a docstring mention, the
  CLI at `cli.py:91-92` and the test; no server caller.
- `git grep -n -E 'quote' -- clients/claude-code/review.py` — lines 19, 58,
  111, 116, 135, 136, 153, 154: a prompt field, the non-empty check, a slice
  and prints; no comparison with the note or the evidence.
- `git grep -n -E "/api/mark" -- clients src` — `review.py:155`, posting
  `name` and no project, and the route at `server.py:153`.

## History

**2026-12-15** — [`313a1278f392563e78df0b976077e3f692488b7f`](https://github.com/marcelinollima/hippocampus/commit/313a1278f392563e78df0b976077e3f692488b7f) — first report, at 313a127 (a README commit adding the showreel, dated 22 November 2026, after the 0.4.0 pending-review release of 2 November). No mark. Screened before reading: build-time execution in `tests/conftest.py` and one unpinned surface, neither run; `SECURITY.md` asks for private reporting through GitHub advisories. Read only, with `git grep` and `sed`; nothing installed, built or run.

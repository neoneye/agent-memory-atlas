---
title: "crispy-recall"
eyebrow: "A verbatim index of Claude Code and Codex transcripts, scoped to the repository by default"
description: "A Node CLI that indexes Claude Code and Codex conversation text verbatim into SQLite with FTS5 and local embeddings, searched per repository by default."
root: ../..
page_kind: system
source_name: "TheSylvester/crispy-recall"
source_url: https://github.com/TheSylvester/crispy-recall
archive_name: "TheSylvester--crispy-recall"
revision: 7fb5d0a2bb2b9cd446a99391c73bcdd7f50547f8
revision_url: https://github.com/TheSylvester/crispy-recall/commit/7fb5d0a2bb2b9cd446a99391c73bcdd7f50547f8
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with package.json; no rider. THIRD-PARTY-LICENSES names the downloaded llama.cpp binary (MIT) and Nomic Embed Text v1.5 weights (Apache-2.0)"
size: "25,458 lines of TypeScript in 74 files under src; the memory core is db.ts (866 lines), recall/message-store.ts (1,125), recall/message-ingest.ts (574), recall/vector-search.ts (222), recall/project-key.ts (377) and cli/recall.ts (1,661)"
activity: "211 commits from 22 May to 11 September 2026 under one author name; the pin is the 0.4.0 release commit"
tests: "101 test files with 829 it and test calls by grep, 20,499 lines under vitest; CI runs the suite on Node 22 and 24 on Linux; 27 files skip some cases by platform"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "the messages index on every product search and list path, keyed on repository identity | src/recall/message-store.ts:337-358, :377-378, :870-871, src/recall/memory-queries.ts:87-88, src/cli/recall.ts:171-188, :806-817, src/hub/query.ts:82-118 | projectScopeSql appends (project_key = ? OR project_id = ?) to the FTS5 arm, the semantic arm and the session list; the CLI derives the key from the cwd's repository (root commit, else origin, else path) and only --all removes it, and on a hub the server is the sole writer of the scope flags, refusing --project from a satellite. Limits: --all is one flag the skill tells the agent to use when results are thin, reading a session or message by id applies no scope, and every hub token may pass --all | test/integration/project-key-filter.test.ts:124-160"
  negative_eval: "the project scope and the subagent class on the FTS5, semantic, grep and list reads | src/recall/message-store.ts:337-358, :409, :869, src/db.ts:695-730 | four seeded sessions all containing the query term must return exactly the two of one repository; a proxied hub query from another cwd must not contain the session that --all returns; child-only tokens must return nothing by default while a session-scoped grep finds them, and copied parent history inside a Codex child must not surface the child | test/integration/project-key-filter.test.ts:124-160, test/integration/hub-server.test.ts:336-345, test/integration/agent-cold.test.ts:170-185, :249-260"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "One row per user or assistant message of a Claude Code or Codex transcript, text only, with tool calls, tool output, thinking and images stripped and machine boilerplate dropped"
  storage: "One SQLite file, ~/.recall/recall.db, in WAL mode: messages, an FTS5 index over a view of the hot rows, q8-quantized 768-dimension vectors, session provenance and aliases, and per-file ingest watermarks"
  retrieval: "CLI search runs FTS5 BM25 and a brute-force q8 cosine scan side by side, fuses them with reciprocal rank fusion (k 60), lifts semantic-only sessions by 1.05, cuts at the largest score gap past rank 10 and groups by session; then a read by session and message id"
  write: "A Stop and SubagentStop hook ingests the finished transcript synchronously and spawns a detached embedder; every CLI query first scans transcript mtimes for missed files; install backfills what is on disk"
  update_delete: "Insert-or-ignore by message id, so stored text is kept when a transcript is rewritten or deleted; no per-session delete is reachable; forgetting is uninstall --purge, or repair --full, which rebuilds from the transcripts still on disk"
  scoping: "A repository key (git root commit, origin URL or path) and the cwd on every row; search and list filter on either by default, --all and --project widen or move it, reads by id are unscoped; subagent transcripts are a cold class kept out of default search"
  integration: "A recall CLI and a Claude Code and Codex skill telling the agent when to search; hooks in ~/.claude/settings.json and ~/.codex/hooks.json; an optional CLAUDE.md or AGENTS.md nudge; an experimental hub and satellite mode over HTTP with per-host bearer tokens"
  background: "A detached embed-pending child per turn, one per host by lockfile, that also rescans transcripts; no consolidation, summarisation or language-model call"
  trust: "None on the record: text is stored as said; the skill tells the agent that transcripts record what was believed and to check against git and disk"
  strengths: "No language model on the write path and no rewriting of what was said; a scope key derived from the repository so worktrees and clones share history; a hub that owns the scope it applies; populated must-not tests on both arms and on the subagent class"
  risks: "Nothing can be forgotten short of rebuilding or deleting the whole index, and the index deliberately outlives transcript cleanup; no redaction before indexing; the default scope is a relevance filter the agent is told to lift"
---

## 1. Executive Summary

crispy-recall is a Node CLI that copies the conversation text of Claude Code
and Codex sessions into one local SQLite file and lets the agent search it.
It stores messages verbatim, with no language model, and searches them with FTS5 and
local Nomic embeddings fused by rank. What is notable is the scope: every row
carries a key derived from the repository, so worktrees and clones of one repo
search together and other repos stay out unless `--all` is passed. The
weakness is forgetting: no path removes one session, and the index is built to
outlive the transcripts it came from.

The agent model is pull-based. A skill tells the agent to run `recall
"query"` before non-trivial work and read the matched message by id. Nothing
is injected unasked. The tool was spun out of the recall subsystem of the
author's Crispy project (`README.md`, *Project status*). Version 0.4.0 added an
experimental hub that holds the index for several machines.

The strongest part is the read path's discipline about what it returns: a
filtered FTS5 view keeps subagent transcripts out of default search, the same
class filter is repeated on the vector arm, and both have populated must-not
tests. The least proven part is the hub, whose live reboot and platform
acceptance the README calls pending. No paper exists, and LoCoMo appears only
in source comments, with no harness or result committed.

## 2. Mental Model

A memory is one message as it was said. The Stop hook reads the finished
transcript, keeps the text blocks of user and assistant entries, drops tool
calls, tool results, thinking and `isMeta` boilerplate, and inserts one row per
message (`src/recall/transcript-utils.ts:34-71`,
`src/recall/message-ingest.ts:301-332`). Nothing is extracted, summarised or
believed. The skill says so to the agent: *"Transcripts record what was
believed, not what is"* (`skill/SKILL.md.template:31-32`).

A row has one state that matters, `retrieval_class`, fixed at ingest from
evidence about where the transcript came from. `hot` is a root conversation.
`agent` is a subagent leaf, kept and readable by id but out of default search,
listing and embedding (`src/recall/session-classifier.ts:1-27`). A later
SubagentStop that proves a hot session was a child flips its rows to `agent`
and deletes their vectors (`src/recall/message-store.ts:240-254`). That is a
statement about provenance and redundancy, not about truth.

Rows do not change after they land. The insert is `INSERT OR IGNORE` keyed on
the message id (`src/recall/message-store.ts:149-153`), so a rewritten or
truncated transcript leaves the indexed text in place. A deleted transcript
leaves it too, which the README presents as the point. A message stops being
recallable only when the whole index is deleted or rebuilt.

```mermaid
%% caption: crispy-recall stores each message as said, keeps subagent leaves out of default search, scopes search by repository, and forgets only by rebuilding everything
flowchart TD
  stop["Stop / SubagentStop hook<br/>or mtime scan per query"]
  stop --> strip["Strip tool calls, output,<br/>thinking, isMeta"]
  strip --> cls{"Session classifier:<br/>root or subagent?"}
  cls -->|"root"| hot["messages row<br/>retrieval_class hot<br/>project_key, project_id"]
  cls -->|"subagent"| cold["messages row<br/>retrieval_class agent"]
  hot --> fts["FTS5 over view<br/>WHERE class = hot"]
  hot --> vec["Detached embedder:<br/>q8 vector, hot only"]
  fts --> q
  vec --> q
  q{"recall query<br/>scope from cwd repo"}
  q -->|"default"| scoped["key OR cwd predicate<br/>on both arms"]
  q -->|"--all"| everything["Every hot row"]
  scoped --> rrf["RRF, score-gap cut,<br/>group by session"]
  everything --> rrf
  rrf --> read["read session id, message id<br/>no scope, any class"]
  cold --> read
  read ~~~ forget
  forget["Forget: uninstall --purge,<br/>or repair --full from<br/>transcripts still on disk"]
```

## 3. Architecture

The package is a TypeScript bundle built by esbuild into five entry points:
`recall`, the stop hook, `embed-pending`, `push-pending` and the statusline
(`package.json`). Storage is `better-sqlite3` with WAL, `busy_timeout` and
`synchronous=NORMAL`, because the hook, embedder, CLI and backfill are
separate processes on one file (`src/db.ts:1-20`). Embeddings come from
`llama-embedding` or a resident `llama-server` running Nomic Embed Text v1.5,
downloaded at install (`src/recall/embedder.ts`, `THIRD-PARTY-LICENSES`).

Satellite mode moves the database to one hub. A satellite pushes transcript
bytes over HTTP to `recall hub serve`, which mirrors them under
`~/.recall/remote/<host>/`, ingests them through the same function and answers
forwarded queries by spawning the CLI (`src/hub/query.ts:1-11`). Each host has
one bearer token, stored as a SHA-256 hash and re-read per request
(`src/hub/tokens.ts:1-10`, `src/hub/server.ts:444-445`).

### Deployment and ergonomics

On one machine nothing resident runs: the hook, a detached embedder and the
CLI. Install is `npm install -g crispy-recall` then `recall install`, which
downloads the llama.cpp binary and the model, writes hooks and the skill, and
backfills transcripts on disk. No API key is involved and no language model is called.
The store is plain SQLite and `recall doctor` checks it; repair modes rebuild
FTS, clear vectors or re-ingest. The hub needs a private network: it speaks
plain HTTP without TLS (`README.md`, *Privacy and data*).

## 4. Essential Implementation Paths

- **Capture.** `runStopHook` resolves the transcript, derives the project key
  from the payload's cwd and calls `ingestSessionMessages`, swallowing every
  error so the hook exits 0 (`src/hooks/stop-hook.ts:131-204`). On a
  satellite it spawns a detached push and returns at once (`:155-162`). It then
  spawns `embed-pending` unless the ingest was a subagent leaf (`:213-227`).
- **Ingest.** `ingestSessionMessages` classifies first, so the canonical id
  exists before message ids are minted (`src/recall/message-ingest.ts:204-219`).
  It takes `project_id` from the hook's cwd or the transcript's own entries
  (`:266-267`), the key from the caller, a mirror sidecar or a local derivation
  (`:290-296`), and the timestamp from the entry, falling back to now
  (`:319-321`).
- **Store.** `insertMessages` runs in one `BEGIN IMMEDIATE` transaction:
  optional whole-session replace, renumbering when a sequence moved, insert or
  ignore, provenance upsert, cold reclassification, and adoption of a key onto
  rows stored without one (`src/recall/message-store.ts:104-281`).
- **Index.** `searchable_messages` is a view of hot rows, `messages_fts` is an
  external-content FTS5 table over it, and three triggers keep the index right
  across the four hot and agent transitions (`src/db.ts:695-730`).
- **Embed.** `embed-pending` takes a host-wide lockfile, drains
  `getUnembeddedMessages` in batches of 80, then rescans transcripts and drains
  once more (`src/cli/embed-pending.ts:1-25`). Messages under 50 characters are
  embedded only with the preceding turn as context
  (`src/recall/message-store.ts:990-997`).
- **Search.** `runSearch` resolves the scope and calls `dualPathSearch`
  (`src/cli/recall.ts:806-821`), which runs `searchMessagesFts` and
  `searchMessagesSemantic` with the same filters and fuses them
  (`src/recall/vector-search.ts:114-221`).
- **Read.** `runRead` resolves a session by exact id, alias or unique prefix
  and pages its messages by sequence (`src/cli/recall.ts:457-497`,
  `:1631-1640`, `src/recall/message-store.ts:661-683`).
- **Catch-up.** Every CLI query except maintenance commands runs `mtimeScan`
  first, comparing each transcript's mtime and size against
  `ingest_watermark` (`src/cli/recall.ts:1248-1266`,
  `src/recall/mtime-scan.ts:1-20`).
- **Delete.** `recall backfill --purge-meta` deletes boilerplate rows by
  re-reading their source transcripts (`src/recall/purge-meta.ts:1-19`).
  `repairFull` deletes every message, watermark, provenance and alias row and
  re-ingests (`src/installer/repair.ts:157-224`). `uninstall --purge` removes
  `~/.recall` (`src/installer/uninstall.ts:64-68`).

## 5. Memory Data Model

`messages` holds `message_id`, `session_id`, `message_seq`, `message_text`,
`project_id`, `created_at`, `message_role`, `retrieval_class` defaulting to
`hot`, and `project_key` (`src/db.ts:637-648`, `:813-823`). `message_vectors`
holds a q8 BLOB, its norm, the quantisation scale and an `embed_version`, with
`ON DELETE CASCADE` to its message (`:775-781`). `session_provenance` records
vendor, kind, parent session, depth and transcript path; `session_aliases`
maps hook agent ids to canonical ids (`:663-682`).

The scope key is the interesting field. `deriveProjectKey` returns
`git:<root commit>`, else `origin:<normalised URL>`, else `path:<folded
path>`, so a worktree, a clone and a subdirectory of one repository share a key
(`src/recall/project-key.ts:1-28`). The cwd is kept beside it, and the filter
matches either. Forks that share a root commit merge, which the module states
as accepted.

There is one time per row. `created_at` is the transcript entry's own
timestamp, or the ingest time when the entry has none
(`src/recall/message-ingest.ts:319-321`). No column records when a row was
stored, and nothing expires one.

## 6. Retrieval Mechanics

Two arms run on every query. FTS5 matches a sanitised query, with an IDF pass
dropping very common terms unless `--no-idf` is set, ranked by BM25
(`src/recall/message-store.ts:360-414`). The semantic arm selects every vector
row passing the filters and computes an approximate cosine in JavaScript
(`:902-945`). There is no ANN index, so query cost grows with the scoped
corpus.

Fusion is reciprocal rank with k 60, each arm fetching three times the limit
(`src/recall/vector-search.ts:83-86`, `:183-202`). Sessions that only the
semantic arm found get a 1.05 lift (`:204-209`). Recency is off unless
`--recent` applies `1/(1 + ageDays·0.10)` (`:96-100`). If the query embed
fails, the search degrades to FTS5 alone and says so (`:136-152`).

The CLI then cuts the list at the largest relative drop above 15% after rank
10, collapses hits by session, and prints 75 sessions a page with a tag naming
which arm found each (`src/cli/recall.ts:857-940`). `--raw-messages` prints
the unshaped per-message list. Output is for the agent to judge: the skill
warns that *"Semantic fill returns plausible rows for ANY query"*
(`skill/SKILL.md.template:26-27`).

Two failure modes follow from the shape. The CLI passes no
`excludeSessionId`, so the running session's own earlier turns can rank in its
results. And the default scope is the current repository, which misses a
decision made in another repo until the agent retries with `--all`.

## 7. Write Mechanics

Writes happen in the Stop hook, synchronously, on the agent's turn boundary.
FTS rows are searchable when the hook's transaction commits. Vectors follow
from the detached `embed-pending` child, so a message is keyword-searchable at
once and semantically searchable after the drain. The skill puts that lag at
*"a few seconds"*, and on a satellite after the push lands.

No pass rewrites the store. The embedder reads only unembedded hot rows, the
mtime scan re-ingests only changed files, and insert-or-ignore makes repeated
ingest idempotent, which `agent-cold.test.ts` asserts for both classes. A full
re-embed happens only when `EMBED_VERSION` changes, and semantic search keeps
scoring older vectors while coverage is below 95%
(`src/recall/vector-search.ts:123-128`).

Agent-generated text is stored like user text: assistant narration is the
memory. Tool results are stripped, so a `recall` command's own output, which
arrives as a Bash tool result, is not re-indexed as a new memory. Nothing
filters prompt-injected content or secrets before indexing; a search for
`redact`, `scrub` and `secret` in `src` finds nothing.

### Operational cost

The hook blocks the turn's end for one transcript parse and one SQLite
transaction. The embedder keeps one `llama-server` resident, about 1.5 GB by
its own comment, and only one per host (`src/cli/embed-pending.ts:5-7`). Each
query embeds the text through a cross-process coordinator and scans vectors in
JavaScript. Nothing is injected into the prompt unasked, so no turn pays for
memory unless the agent runs `recall`.

## 8. Agent Integration

The surface is a CLI and a skill, with no MCP server in the tree. The skill's
description tells the agent to use it *"PROACTIVELY"* before non-trivial
tasks, and its body teaches the search-then-read pattern, date flags and the
`--all` retry (`skill/SKILL.md.template:1-44`). The installer can append a
short `## Recall` block to CLAUDE.md or AGENTS.md as an opt-out item,
backing the file up first (`src/installer/claudemd-nudge.ts:1-25`).

The agent holds every verb the CLI offers: search, list, read, `--commit` and
`--blame`. `--blame` scans local transcripts for edits that match a commit's
diff by trigram, with no index (`src/git-attribution.ts:1-36`). It cannot
delete or edit a memory, because no such verb exists. The statusline shows the
session id so a person can paste it into a fresh session and say *"Recall
{id} and continue"*.

## 9. Reliability, Safety, and Trust

**The scope boundary is a relevance filter the agent is told to lift.**
Default search and list carry `(project_key = ? OR project_id = ?)` on both
arms (`src/recall/message-store.ts:337-358`, `:377-378`, `:870-871`). `--all`
returns `{}` from `resolveProjectScope` (`src/cli/recall.ts:171-173`), and the
skill tells the agent to use it when results are thin. Reading a session by id
or prefix consults no scope (`src/cli/recall.ts:457-497`). For one person's
history across their own repositories, that is the intended shape.

**On a hub the server owns the scope.** `buildHubArgv` rejects `--project`
and `--project-key` from a satellite, appends both from the request's cwd and
key unless `--all` is present, and refuses any flag outside an allowlist
(`src/hub/query.ts:75-118`, `src/hub/protocol.ts:31-38`). The allowlist
includes `--all`, so every token can read the whole hub, as the README states.
A token can upload only under its own host's mirror, and a session id already
held by another host is refused rather than merged
(`src/hub/ingest-queue.ts:86-100`).

**Forgetting is all or nothing.** No reachable path deletes one session.
`deleteSessionMessages` exists and has no caller
(`src/recall/message-store.ts:287-300`). The README says per-session deletion
is not offered. `repair --full` rebuilds from transcripts still on disk, so
removing one transcript and running it forgets that session along with every
session whose transcript Claude Code has already cleaned up
(`src/installer/repair.ts:152-200`). The index is unencrypted.

**Local and hub disagree on a rewritten transcript.** Locally a rewrite keeps
the stored rows, because the insert ignores known ids and a session whose
source lost rows keeps its indexed prefix (`src/recall/message-store.ts:172-191`).
On a hub, a satellite file whose first bytes changed triggers a reset, the
mirror copy is renamed aside, and the session is re-ingested with `force`,
replacing its rows (`src/hub/server.ts:296-306`, `src/hub/mirror.ts:142-160`,
`src/hub/ingest-queue.ts:102-116`). The same edit forgets on one topology and
not on the other.

**No state withholds a row as untrue.** `retrieval_class = 'agent'` keeps a
row out of default search, but it records where the transcript came from,
fixed at ingest from hook and path evidence, not whether its content holds.
That is why `trust_state` is withheld.

There is no mutation record either:
`stop-hook.log` records failures, the hub log records requests, and the
`.superseded-` mirror files keep old bytes, none of them a record of what
changed in the index, so `audit_log` is withheld. No value-keyed rejection
exists, and `purge-meta` recomputes its doomed set from the source transcripts
each run, so `tombstone` is withheld. The only confirmations are an operator's
yes before destructive repairs, so `human_review` is withheld.

**Concurrency is handled with care.** Every writer takes `BEGIN IMMEDIATE`,
the stem scratch tables are per-connection temp tables after a measured race
(`src/db.ts:226-251`), and an old-generation database fails closed until the
attended migration runs (`src/db.ts:79-102`, `:179-207`).

## 10. Tests, Evals, and Benchmarks

The suite is broad and mostly about storage correctness: WAL contention,
migrations, Codex re-keying, the hub protocol, installers and the statusline.
The memory-relevant cases are retrieval-shaped and populated.

`project-key-filter.test.ts` seeds four sessions, every row containing the
query term, and asserts that each of the scoped reads returns exactly the
sessions of one project (`test/integration/project-key-filter.test.ts:124-160`).
The two sessions outside the scope are present and matching, so the equality
is a must-not assertion that cannot pass on an empty result. Two of the five
functions it covers, `grepMessages` and `searchMessagesFtsMeta`, have no
product caller in `src`. The other three are the live search and list paths.

`agent-cold.test.ts` ingests real-shaped parent and child transcripts for both
vendors and asserts that child-only tokens return nothing from default FTS and
grep while a session-scoped grep finds them (`:170-176`, `:249-260`). It also
checks that copied parent history inside a Codex child never surfaces the
child (`:178-185`) and that a late reclassification removes a row from FTS
(`:274-305`). `hub-server.test.ts` runs a daemon and asserts that a query from
another cwd omits a session that `--all` returns (`:336-345`).

`fts-filtered-view.test.ts` proves the trigger design on its own copy of the
DDL, *"isolated from the production code paths"*, and shows that FTS5's
rank-less integrity check passes a view and index mismatch that the rank-1 form
catches. The project-key suites skip on Windows.

No retrieval-quality evaluation is committed. Source comments cite a LoCoMo
harness and an *"R@5-neutral"* result (`src/recall/message-store.ts:897-900`,
`:997`), and the satellite e2e script queries for *"LoCoMo recall@5 DRAGON
baseline"* as test data. Neither harness nor result is in this tree.

## 11. For Your Own Build

### Steal

- **Key scope on repository identity, not the cwd string.** Root commit, else
  origin, else path, stored beside the path and matched on either, so old rows
  and odd checkouts still scope correctly.
- **Make the server the only writer of scope on a proxied query.** Refuse the
  client's scope flags and append your own.
- **Keep a class out of the index with a view, not a query clause.** An
  external-content FTS5 table over a filtered view, with transition-aware
  triggers, then repeat the predicate on the read as defence in depth.
- **Use FTS5's rank-1 integrity check** for an external-content index; the
  rank-less form misses a view mismatch.
- **Strip tool results before indexing a transcript,** so recall output is
  never re-ingested as memory.

### Avoid

- **A store designed to outlive its sources with no way to forget one item.**
  If retention beyond the source is the feature, a per-item delete has to ship
  with it.
- **Two topologies with different forgetting semantics.** If a rewrite
  replaces rows on one path, it should on the other, or neither should.
- **Telling the agent to widen the scope when results are thin.** That turns a
  boundary into a ranking hint; say which one it is.

### Fit

This suits one developer who works across several repositories with Claude
Code or Codex and wants exact past wording back without a model deciding what
mattered. It costs a 500 MB install, a resident embedder during drains and a
brute-force vector scan. It is not a memory of facts. Nothing is ever
corrected, so a reader who needs a superseded decision to stop surfacing, or
needs to delete what a session leaked, is not served by it. The hub suits
machines one person owns on a private network, not a team.

## 12. Open Questions

- Is per-session deletion planned, and would it also reach the hub's mirror
  and its `.superseded-` copies?
- Should a local rewrite of a transcript replace rows the way a hub reset
  does, or should the hub keep them the way the local path does?
- Will the LoCoMo harness cited in `message-store.ts` be committed, and on
  which corpus is the *"R@5-neutral"* claim measured?
- Should the running session be excluded from its own searches by default?

## Appendix: File Index

- **Storage and schema:** `src/db.ts` (`RETRIEVAL_SCHEMA_DDL`, `ensureSchema`,
  `ensureStemScratch`), `src/recall/project-key.ts`.
- **Write path:** `src/hooks/stop-hook.ts`, `src/recall/message-ingest.ts`
  (`ingestSessionMessages`), `src/recall/transcript-utils.ts`,
  `src/recall/session-classifier.ts`, `src/recall/message-store.ts`
  (`insertMessages`), `src/recall/mtime-scan.ts`.
- **Retrieval:** `src/recall/vector-search.ts` (`dualPathSearch`),
  `src/recall/message-store.ts` (`projectScopeSql`, `searchMessagesFts`,
  `searchMessagesSemantic`, `readSessionMessages`), `src/cli/recall.ts`
  (`resolveProjectScope`, `runSearch`, `runRead`).
- **Background:** `src/cli/embed-pending.ts`, `src/recall/catchup.ts`.
- **Delete and repair:** `src/installer/repair.ts`, `src/recall/purge-meta.ts`,
  `src/installer/uninstall.ts`.
- **Hub:** `src/hub/query.ts`, `src/hub/server.ts`, `src/hub/protocol.ts`,
  `src/hub/ingest-queue.ts`, `src/hub/mirror.ts`, `src/hub/tokens.ts`.
- **Agent surface:** `skill/SKILL.md.template`,
  `src/installer/claudemd-nudge.ts`, `src/git-attribution.ts`.
- **Tests:** `test/integration/project-key-filter.test.ts`,
  `test/integration/agent-cold.test.ts`, `test/integration/hub-server.test.ts`,
  `test/integration/project-key-cli.test.ts`,
  `test/unit/fts-filtered-view.test.ts`.

Not read: the installer beyond uninstall and repair (`install.ts`,
`doctor.ts`, `gpu.ts`, `preflight.ts`, the migrations), the embedder's
download and server management, the Claude and Codex JSONL adapters beyond the
ingest entry, the satellite push client, the statusline and the e2e shell
scripts.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
empty result was paired with a search that matches.

- `git grep -n 'deleteSessionMessages'` — one hit, the definition at `src/recall/message-store.ts:287`.
- `git grep -n -E 'grepMessages\(|searchMessagesFtsMeta\(' -- src` — one non-definition hit, `src/recall/memory-queries.ts:161`, itself unreached; `git grep -n -E 'searchTranscriptMeta|readMessageTurn' -- src/cli` returns nothing.
- `git grep -n -i -E 'redact|scrub|secret' -- src` — no match; control `git grep -c -i 'token' -- src` matches 14 times in `src/cli/recall.ts`.
- `git grep -n -i -E 'modelcontextprotocol|McpServer' -- src package.json` — no match; control `git grep -c 'better-sqlite3' -- package.json` matches.
- `git grep -n -i -E 'tombstone|forget|rejected' -- src` — help text, `RejectedMirrorPath` and `REJECTED_POSITIONALS`; no value-keyed record.
- `git grep -n -i -E 'valid_from|valid_to|invalid_at|supersed' -- src` — mirror file renames in `src/hub/mirror.ts:102-176` and comments; no validity column.
- `git grep -n -i -E 'audit|event_log|mutation' -- src` — comments about migrations and the installer manifest; no event table.
- `git grep -n 'excludeSessionId' -- src/cli/recall.ts` — no match; control `git grep -c 'excludeSessionId' -- src/recall/message-store.ts` matches.
- `git ls-files | grep -i -E 'locomo|bench|eval'` — `src/installer/retrieval-class-migration.ts` and its test, matched on "retrieval"; no harness.
- `git grep -n -i -E 'arxiv|bibtex|doi\.org' -- . ':!package-lock.json'` — no match.

## History

**2026-12-15** — [`7fb5d0a2bb2b9cd446a99391c73bcdd7f50547f8`](https://github.com/TheSylvester/crispy-recall/commit/7fb5d0a2bb2b9cd446a99391c73bcdd7f50547f8) — first report, at the 0.4.0 release commit dated 11 September 2026. Two marks, `scope_enforced` and `negative_eval`, with the unscoped read by id and the advisory `--all` as the scope mark's limits ([section 9](#9-reliability-safety-and-trust)). Screened before reading: no auto-run surface, one build-time execution point and unpinned dependency ranges in `package.json`, `package-lock.json` present. Read with `git grep` and `sed`; nothing installed, built or run.

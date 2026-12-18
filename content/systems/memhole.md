---
title: "memhole"
eyebrow: "Verbatim coding-agent chats, searched locally, where a delete rewrites the source transcript and a restatement comes back"
description: "A local index of Claude Code, Codex, pi, opencode and Antigravity chats, searched hybrid over verbatim turns, with deletion that rewrites the source transcripts."
root: ../..
page_kind: system
source_name: "nanafy/memhole"
source_url: https://github.com/nanafy/memhole
archive_name: "nanafy--memhole"
revision: 11623fe1036e921f73e7f9196a2d4e0b4dbb6aea
revision_url: https://github.com/nanafy/memhole/commit/11623fe1036e921f73e7f9196a2d4e0b4dbb6aea
analyzed_at: 2026-12-18
licence: "Apache-2.0 in LICENSE, agreeing with package.json and NOTICE; vendored Adobe CMaps carry their own BSD-style file; no rider"
size: "14,463 lines of TypeScript and JavaScript in 126 files under core, 634 under server, 832 under hooks and 737 under integrations; 14,683 lines of tests in 85 test files plus fixtures and a sync simulator"
activity: "31 commits from 3 December to 17 December 2026, all by nanafy; each release lands as one squashed commit from a private master; version 1.20.0"
tests: "65 test files chained in npm test and 15 more in posttest, run by release.yml on each version tag and by ci.yml by hand; tests/forget-parts.test.mts is in no runner; the four hooks/*.test.ts files import claude-code/testing, Claude Code's mod test API, and no script or workflow in the tree invokes them"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "private, hidden and private-folder turns on every read tool | tests/visibility.test.mts:87, :109-110, :121, :182 | five turns that all match the query are found with no marks, then a public search must return exactly the unmarked one, private mode must return four and never the hidden one, both the dense and the BM25 lane must skip the private folder's chunks with each lane non-empty, and rerank must drop the three marked ids and count them | same; tests/no-comeback.test.mts:42-47 adds a deleted turn that must not reach the session-start timeline beside a kept one that must"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "One verbatim chat turn from a coding agent's own transcript file, chunked at 1,800 characters for search and returned whole; also note files, PDF text and tool output in separate lanes"
  storage: "One SQLite file: a docs table of turns, chunks, sqlite-vec vec0 tables that hold the vectors and contentless FTS5 tables per lane, plus sync_tomb, sync_out and file_marks; private, hidden and forget lists in config.json"
  retrieval: "Hybrid: embeddinggemma-300m vectors searched exactly by usearch over cached sqlite-vec chunk blobs, and porter BM25 over chunks, fused by RRF with k 60, collapsed to messages, synced copies of one turn collapsed to the local row, reranked by jina-reranker-v1-tiny; depth whole returns complete messages with nearby user turns under a 20 KiB budget"
  write: "No language model at write time, only the embedding encoder. Hooks sweep the agents' transcript files at session end and at most every ten minutes on a prompt; rows are keyed by sha of message id and text and skipped when already stored or tombed"
  update_delete: "rm rewrites the turn out of the Claude Code JSONL, saved tool output, history.jsonl and session dumps, tombs its hash and purges the row; forget seals a whole chat or deletes parts; copies in other chats are found by word-run overlap and removed"
  scoping: "Global by default across projects and agents; project, agent and date are optional caller filters; private turns, sessions and folders are hidden outside a private reading mode that the model itself switches on with memory_private"
  integration: "Claude Code and Codex plugins, Antigravity, pi and opencode hooks; an MCP server with 13 tools; session-start timeline, compaction hit recovery and a Stop-hook checkpoint gate"
  background: "Ingest sweeps from hooks, a queued sweep that scrubs files once a chat closes, a weekly repeats pass that has the user's own Claude draft skills and rules, and an optional self-hosted sync server"
  trust: "No state. A hit is a dated quotation with role and agent; harness-injected text, notifications and a refusal classifier keep non-conversation rows out of search"
  strengths: "Deletion that reaches the agent's own transcript files, saved outputs, prompt history and live context, with ingest refusing a tombed hash so an open chat cannot re-index it; benchmark headlines that recompute from published per-question data"
  risks: "The tomb is keyed on message id plus text, so the same words in a new chat are indexed again; the private gate is a reading mode the model is told to enter unprompted, and once on it shows every private turn from every session and folder"
---

## 1. Executive Summary

memhole indexes the chat transcripts that Claude Code, Codex, pi, opencode and
Antigravity already write to disk, and serves them to the model through an MCP
server as verbatim, dated turns. Nothing is extracted or summarised, and no
language model runs at write time. The notable part is deletion. `memhole rm` and the
`memory_forget` tool rewrite the turn out of the Claude Code JSONL, its saved
tool output, the typed-prompt history and the live context of a running chat.
The tomb they leave stops an open chat's file from re-indexing the turn. The
weak part is that the tomb hashes the message id with its text, so the same
words typed in a new chat are indexed again. Separately, the privacy tier is a
reading mode the model is told to switch on unprompted, and once on it shows
every private turn on the machine.

It is a large single-author codebase, published as one squashed commit per
release from a private repository, so the public history records versions,
not development. The retrieval stack is local: `embeddinggemma-300m` at q8
through ONNX, vectors stored in `sqlite-vec` tables and searched exactly with
`usearch`, FTS5 with the porter tokenizer, reciprocal-rank fusion and a
`jina-reranker-v1-tiny` cross-encoder. No paper is cited. The README's
LongMemEval-S headline recomputes exactly from the per-question CSV published
with the v1.13.0 release, and the benchmark page says the questions were used
during development.

**Licence.** Apache-2.0 in `LICENSE`, matching `package.json` and a `NOTICE`
naming nanafy; the 170 vendored files under `vendor/pdfjs-cmaps` carry Adobe's
own licence file. Nothing in the tree narrows the grant.

## 2. Mental Model

A memory is a turn somebody already said. A reader per agent parses that
agent's transcript format into rows of role, timestamp, session, project and
text (`core/readers/claude.ts:31`, `core/readers/codex.ts:52-54`). A row's
`hash` is the identity everything else keys on. For Claude Code it is
`sha("t:" + uuid + text)`. For Codex it is a chain over every previous turn of
the rollout, and for pi, opencode and Antigravity it is the message id plus
text. Nothing becomes a belief, so nothing carries a state. A hit is a quotation
with a date, and the tool descriptions push the model to read the dated turns
in order rather than trust the newest one (`core/memory-mcp.ts:80-150`).

A turn leaves search in four ways, from strongest to weakest:

- **`rm`** deletes the text everywhere memhole can reach and writes the row's
  hash to `sync_tomb` (`core/remove.ts:317-341`).
- **`hide`** keeps the row and lists its hash in `config.json`, so search
  never shows it in any mode.
- **`private`** lists a turn, session, project or folder, or a `memory_private`
  call marks a span. These rows show only in private mode
  (`core/visibility.ts:77-101`).
- **`forget`** names a whole session in `config.json`. Search hides it in every
  mode and ingest stores nothing more from it (`core/ingest.ts:461-482`).

The `kind` column is a fifth gate and is not about truth. Harness-injected
text, task notifications and tool output are archived without chunks, which
makes them unreachable from conversation search (`core/db.ts:164-167`).

The diagram follows a deleted turn, because that path is where the design is
strongest and where its one gap sits.

```mermaid
%% caption: A deleted turn cannot come back from its own file, because the tomb holds its hash; the same words in a new message get a new hash and are indexed
flowchart TD
  ask["rm id, or memory_forget<br/>parts after a preview"]
  ask --> plan["planRemoval: find the<br/>turn's uuid in its JSONL;<br/>refuse notes, markers,<br/>Codex, pi, opencode"]
  plan --> tomb["recordRemoval:<br/>sync_tomb gets hash =<br/>sha of uuid + text"]
  tomb --> scrub["scrub the JSONL line,<br/>saved tool output,<br/>history.jsonl, dumps"]
  scrub --> purge["purgeDocs: row, chunks,<br/>vectors, FTS entries;<br/>secure_delete on"]
  purge --> copies["cascade: other chats<br/>sharing word runs<br/>get the same treatment"]
  copies --> sweep{"next ingest sweep"}
  sweep -->|"same file,<br/>same uuid"| blocked["isNew false:<br/>hash is tombed,<br/>row not stored"]
  sweep -->|"new message,<br/>same words"| back["new uuid, new hash:<br/>indexed and<br/>searchable again"]
  sweep -->|"Codex or pi turn<br/>with sync on"| idx["index-only delete:<br/>tomb blocks re-index,<br/>source file keeps text"]
```

## 3. Architecture

Everything runs on the user's machine from one npm package, `memhole`, built
with esbuild into `dist/memhole.mjs`. The pieces:

- **CLI** (`core/cli.ts`): search by default, plus `index`, `rm`, `hide`,
  `private`, `sync` and `config`.
- **MCP server** (`core/memory-mcp.ts`, fastmcp over stdio): thirteen tools.
- **Hook scripts** behind `scripts/entry.mjs`, which the Claude Code plugin
  registers on `SessionStart`, `UserPromptSubmit`, `PostToolUse`,
  `SessionEnd` and `Stop` (`hooks/hooks.json`).
- **Claude Code mod** (`hooks/mod.ts`): runs inside Claude Code 2.1.287 or
  later. It lets the read tools run without a permission prompt, tells
  compaction to keep hit ids, starts a sweep after each turn, resolves
  `@mem:` handles, serves the `/memhole` panes, and blanks deleted text in a
  running chat's live context (`docs/REFERENCE.md:203-232`).
- **Search daemon** (`core/search-daemon.ts`): keeps the encoders warm.

Storage is one SQLite database in WAL mode with `secure_delete = ON`
(`core/db.ts:89-110`). The `docs` table holds turns. `chunks` holds 1,800-character
passages with 200 characters of overlap (`core/chunk.ts:2-3`). `vec`, `fts` and
two more pairs serve the tool-output and document lanes.

The `vec0` tables store the vectors and do not rank them. `SqliteBackend.denseKnn` calls
`denseKnnFast`, which caches each vector chunk blob and runs
`usearch.exactSearch` over it, an exact scan with no approximate index
(`core/backend.ts:95-100`, `core/dense-fast.ts:55-87`, `:133`). The reference
describes the step as nearest neighbours with sqlite-vec
(`docs/REFERENCE.md:117`); under `core/`, a sqlite-vec KNN query appears only
as the expected result in `core/dense-fast.test.mts:64`.

The FTS5 tables are
contentless with `contentless_delete = 1`, so deleting a row leaves no copy of
its text in the keyword index (`core/db.ts:15-16`). Embeddings come from
ONNX models downloaded on first start at pinned Hugging Face revisions. Code
for a GGUF path through llama-server is present for GPU use
(`core/models.ts:21-36`, `core/gpu.ts`).

The optional sync server (`server/http.ts`, `server/vault.ts`) is
self-hosted. Each vault is its own SQLite file holding a `log` of `put`, `del`
and `rule` records and a `tomb` table. Every vault route checks that the
calling machine's person is a member (`server/http.ts:117-122`). The
reference warns that the server holds private turns in plaintext and has no
end-to-end encryption (`docs/REFERENCE.md:818`).

### Deployment and ergonomics

It needs Node 22. The first start downloads the ONNX models and then indexes
every existing chat, which takes minutes. After that it needs nothing running
but the hooks and the MCP server the agent starts. No account or API key is
needed to store or search. The weekly repeats pass is the one model call, and
it uses the user's own Claude Code session. The store is a SQLite file. The
private, hidden and forget lists are plain JSON in `config.json`, readable and
editable by hand. If `config.json` stops parsing, search returns nothing
rather than guessing which turns are private (`core/visibility.ts:11`).

## 4. Essential Implementation Paths

**Capture.** `runIngest` in `core/ingest.ts` walks each reader's roots and
skips files whose size, mtime and reader fingerprint match `file_marks`.
`readFiles` then queues every row whose hash is new. A row is skipped when its
session is forgotten or inside a forget cut, when its key is waiting to be
scrubbed, or when `isNew` fails because the hash is already stored, queued or
tombed (`core/ingest.ts:458-482`). Note folders are mirrored: when a file
changes, its rows are purged and re-queued as a set (`core/ingest.ts:437-449`).
The sweep ends with `purgeRemoved`, which deletes any row whose hash is tombed,
including rows pulled from another machine (`core/ingest.ts:534-536`).

**Triggers.** `SessionEnd` runs an async ingest. `UserPromptSubmit` runs
`fresh-index`, which requests a sweep when the transcript has grown and the
last sweep was more than ten minutes ago (`core/fresh-index.mjs:6`, `:23-25`).
Codex and the other agents get the same commands through
`memhole hooks add`.

**Retrieval.** `searchWithPool` in `core/search.ts` starts the query embedding
and BM25 together. `retrievePools` takes 360 chunk candidates from each lane,
with private folders and projects excluded inside both lanes, and applies the
rest of the privacy gate to the candidates' parent messages. It collapses
rows that share one hash to the local machine's row, then keeps the best chunk
per message (`core/search.ts:32-79`). Ranks are fused by RRF with k 60, the top 32 are
hydrated, and the cross-encoder reorders them (`core/search.ts:109-134`).
`depth: "whole"` hands the ranked messages to `core/whole.ts`, which returns
complete turns with neighbouring user messages in time order under the reply
budget.

**Context injection.** `core/checkpoint-start.mjs` writes a timeline of the
previous session at `SessionStart`, capped at 1,100, 3,500 or 9,000
characters by profile (`core/checkpoint-start.mjs:15-17`). After a
compaction, `compact-hits.mjs` lists the search hits the summary dropped. It
leaves deleted hits out and lists private ones by id without their text.
`checkpoint-gate.mjs` on `Stop` blocks a `/checkpoint` turn that ran fewer
memory searches than its depth asks for, two, five or eight, and releases
after two nudges (`core/checkpoint-gate.mjs:6-7`).

**Delete.** `planRemoval` resolves each id to its uuid in the source JSONL. It
refuses a `memory_private` marker, because removing it would expose the span
it covers. It refuses a note, because notes mirror their file. It refuses Codex,
pi and opencode turns unless sync is on or `--codex-index-only` is passed
(`core/remove.ts:108-164`). `applyRemoval` records the tombs and pending
scrubs first, then rewrites each quiet file through a temp file and a
stamp-checked rename. Files still in use are deferred to the next sweep
(`core/remove.ts:243-341`). `scrubEvent` replaces the message content, tool
inputs, tool results and attachment copies keyed on that uuid
(`core/remove.ts:174-212`). `removeTurns` also drops matching lines from
`history.jsonl`, the per-project dumps and the recall log. It records live
drops for the mod and runs FTS `optimize` and a WAL truncate
(`core/remove.ts:343-373`).

**Forget.** `memory_forget` with no parts writes the session id to `forget`
in `config.json` and seals the window (`core/forget.ts:70-90`). A later sweep
deletes the transcript, its folder, its rows, its prompt history and its temp
files (`core/forget-sweep.ts`). With `about` or `minutes` it lists parts, and
with `parts` it deletes them through the same removal path
(`core/forget-parts.ts:135-138`). `core/cascade.ts` finds copies in other
chats by overlapping runs of words and removes those rows too
(`core/cascade.ts:48-60`).

**Schema.** `core/db.ts:152-229`, at schema version 5, with migrations under
`core/migrations/` that each take a `.bak`.

## 5. Memory Data Model

`docs` carries `source`, `project`, `session_id`, `role`, `ts`, `path`,
`hash`, `text`, `kind`, `agent` and `tool`, with `machine` and `key` added
for sync (`core/db.ts:154-215`). `project` is the agent's working-folder key,
such as `C--code-acme`. Aliases join renamed folders
(`core/visibility.ts:83-85`). `ts` is the event time from the transcript, or
the file mtime for a note. There is no second time axis, no version chain and
no confidence.

Privacy lives outside the database. `config.json` holds `hidden` (row
hashes), `private.turns`, `private.sessions`, `private.projects`,
`private.folders`, `forget` (session ids with a date) and forget cuts
(`core/visibility.ts:15-20`). A `memory_private` call is itself stored as a
tool row, and `spansFrom` derives private spans from those rows at read time
(`core/visibility.ts:47-60`). A marker therefore lasts as long as the
transcript does, and `rm` refuses to delete one.

Sync adds four tables: `sync_out`, an outbox with a unique index per `put`
hash; `sync_tomb`, keyed on hash; `sync_scrub`, the `(key, file)` pairs still
waiting to be rewritten; and `sync_backlog` (`core/db.ts:216-228`).

## 6. Retrieval Mechanics

Dense and BM25 retrieval run over chunks, and results are collapsed to whole
messages. That gives long turns passage-level matching without returning
fragments. BM25 queries are the query's word tokens joined with `OR`
(`core/search.ts:26-30`). Filters for project, agent and date window apply
before retrieval, so a windowed search does not lose hits to a post-filter.

The privacy gate runs in two places. Private folders and projects are excluded
inside both lanes, before the pull. `makeGate` resolves them to project keys
(`core/visibility.ts:83-85`), the keyword lane adds `project NOT IN (...)` to
its SQL (`core/backend.ts:80-83`, `:106-113`), and the dense lane skips their
vectors before ranking (`core/dense-fast.ts:110`, `:127`). They never take a
place among the 360. Hidden turns, single private turns, private sessions,
`memory_private` spans and forgotten sessions are removed after the pull and
before fusion (`core/search.ts:44-45`). Those rows can displace visible
candidates, and the pull is a fixed 360 per lane (`core/search.ts:8-9`,
`:40`), so a store with many of them can return fewer hits than asked.

The reranker is optional and the tool description says when to turn it off:
the tiny English model demotes code. Sorting by `recent` or `oldest` bypasses
the reranker. The default depth is `deep`, which returns a directive telling
the model to reformulate and search again. Several tools are built for
multi-call retrieval. `memory_timeline` takes several short queries and
returns a chronological line list. `memory_about` finds every chat mentioning
a file, line, ticket or PR. `memory_zoom` opens neighbours, and
`memory_rerank` re-scores ids the model kept.

No query rewriting runs inside memhole. The tool descriptions put that work on
the model, with measured advice ("measured 0/4 judging during search vs 4/4
judging after", `core/memory-mcp.ts:93`).

## 7. Write Mechanics

Writes are copies of what the agent harness already wrote. There is no
extraction prompt, and nothing deduplicates by content. The hash includes the
message id, so the same words under two uuids are two rows with two hashes
(`core/readers/claude.ts:31`), and a search can return both. Ingest skips a
hash that is already stored (`core/ingest.ts:458`). The copies `retrievePools`
collapses at read time are rows sharing one hash, which a pull from another
machine adds beside the local one, and it keeps the local machine's row
(`core/search.ts:46-60`, `core/backend.ts:178-184`). The refusal
shield marks a short assistant reply as a soft refusal when it matches a cue
pattern and its `embeddinggemma-300m` embedding scores at least 0.31 on a
four-axis cone (`core/refusal.ts:47-57`). Classified replies and the retry loop around them
are kept out of search, zoom and recaps. Secret redaction is a setting,
`index.redactSecrets`, off unless set to `true` (`core/config.ts:91`).

### Operational cost

Writes never block the agent. The hooks run with a 10-second timeout and
`SessionEnd` is async. While a chat is open, a turn becomes searchable at the
next sweep a prompt triggers, which is at most every ten minutes, and in any
case at session end. Embedding is local CPU work, or GPU work when configured.
Only changed files are re-read, and no pass rewrites the whole store except
the explicit `migrate:reembed`. The weekly repeats pass reads the user's typed
messages and calls the user's own Claude model to draft skill, rule or note
files. That is the only token cost.

On the read path, the session-start timeline is bounded by the profile caps
above and enters as hook output at the start of the session. Search replies
default to 20 KiB at depth `whole`.

## 8. Agent Integration

The MCP server registers `memory_search`, `memory_timeline`, `memory_about`,
`memory_zoom`, `memory_rerank`, `memory_repeats`, `memory_repeats_mark`,
`memory_private`, `memory_forget`, `memory_stats`, `memory_setup`,
`memory_refresh` and `memory_config`. The reads carry `readOnlyHint`. The
model never writes a memory, because the only content it adds is the
conversation itself. Its agency is over visibility and deletion.

- **`memory_private`** marks the chat or a span, and the description tells the
  model to call it *"WITHOUT being asked"* when the talk turns personal
  (`core/memory-mcp.ts:318-342`).
- **`memory_forget`** forgets the whole chat or chosen parts. The description
  requires a `preview` call, a stated count and the user's yes before the real
  call (`core/memory-mcp.ts:345-397`). That sequence is enforced by the
  description and not by code, which is the line the
  [rubric](../../methodology/atlas-rubric/#human-review-surface) draws for
  `human_review`.
- **`memory_repeats_mark`** stages drafts and records `saved` or `dismissed`
  verdicts. The verdict is an argument on the agent's own tool.

Claude Code gets the full surface. Codex gets twelve of the thirteen tools,
and `memory_forget` refuses on a Codex thread. pi, opencode and Antigravity
get hooks and the MCP server, with partial deletion support
(`docs/REFERENCE.md:259`). Compaction is handled directly. A `SessionStart`
hook with matcher `compact` lists the memory hits the summary removed, so the
model can re-open them by id.

## 9. Reliability, Safety, and Trust

**Deletion is the strongest part of the system.** It reaches every copy
memhole can enumerate: the transcript line, the saved tool output, the
`history.jsonl` prompt, the per-project dumps, the recall log and other chats
holding the same runs of words. It also reaches the running chat's context
through the mod. The FTS tables are contentless, `secure_delete` is on and the
WAL is truncated afterwards, so the text does not linger in free pages. An
open chat's file is rewritten only once the chat has been quiet for a minute,
and until then the tomb keeps the sweep from re-indexing the turn
(`tests/no-comeback.test.mts:42-47`, `tests/remove.test.mts:131`). Codex,
pi and opencode turns are the exception the reference states: their files
keep the text, and the delete is index-only, which sync turns into a
tombstone on every machine (`docs/REFERENCE.md:666-674`).

**The tomb is keyed on the record, not the value.** Every reader's hash
includes a message id or a chain position (`core/readers/claude.ts:31`,
`core/readers/codex.ts:52`, `core/readers/pi.ts:30`), so `isTombed` blocks
the deleted message and nothing else. If the user says the same thing in a new
chat, or the model quotes it back from an earlier answer, it is indexed under a
new hash.

The cascade does match on content, by runs of words, but only at the
moment of deletion. The one content-keyed record that persists afterwards is
the live-drop file of word-run hashes (`core/live-drop.mjs:21`, `:43-57`). It
exists to blank the running chat's context and is deleted once applied or
once the chat is no longer live (`core/live-drop.mjs:59-71`). The
[rejected-value tombstone](../../patterns/rejected-value-tombstone/) pattern
asks for the persistent, value-keyed form, so the `tombstone` mark is
withheld. For a transcript index the record-keyed tomb may be the right
choice: re-asserting a value is what a new conversation does.

**Private is a display tier, and the model holds the switch.** `privateMode`
is true for a session in a private folder or after `memory_private start` or
`chat` (`core/visibility.ts:32-35`, `core/memory-mcp.ts:337`). When it is
true, `makeGate` empties the private turn, session and project exclusions and
the span map (`core/visibility.ts:81-87`). A chat that goes private therefore
sees every private turn from every other session and every private folder, not
only its own. The description states this
(`core/memory-mcp.ts:327`) and says the purpose is text *"they would not want
shown on a screen others can see"*. As a boundary against a viewer that works.
As a boundary against the model it does not, because the model is the caller
told to enter the mode unprompted.

**Scope.** Search is global across projects and agents by design, since the
README's case is finding a fix made in another repository or another agent.
`project` and `agent` are optional caller arguments. The stored project key is
applied on the read path only as the private-project exclusion above, which
the reading model can lift. `scope_enforced` is withheld on the same reading
as [engram-mcp](../engram-mcp/)'s optional `project` argument. The sync
server's boundary is physical: one SQLite file per vault and a membership
check on each route, with no scope key on a record.

**Audit.** The vault `log` records who pushed each `del` and when. It is a
replication log, not an audit: `put` entries are deleted when the turn is
removed, replaced or its machine retired (`server/vault.ts:110`, `:115`,
`:120`, `:135`). The deletion is deliberate, since a log that kept them would
keep the deleted text. The local store has no mutation log, so `audit_log` is
withheld.

**Prompt injection.** Every turn is stored as said, including text the model
read from a web page and repeated. Nothing labels provenance beyond role and
agent. The refusal shield removes one class of poisoned turn, and the `kind`
filter removes harness-injected text. An instruction a user pasted into a chat
comes back as the user's own words.

## 10. Tests, Evals, and Benchmarks

`npm test` chains 65 test files, and `posttest` runs
`tests/refresh.test.mts`, `tests/encoder-cache.test.mts` and 13 Codex test
files. `release.yml` runs both after `npm run typecheck` on every `v*` tag,
and `ci.yml` runs the same suite only when started by hand. Its header says
the full suite runs on the developer's PC before a merge
(`.github/workflows/ci.yml:12-14`, `.github/workflows/release.yml:13-16`). The tests are plain
scripts with an `ok(cond, msg)` helper that exits non-zero on any failure.
They run against temporary homes with a fake encoder.

Five test files are outside those scripts. `tests/forget-parts.test.mts`
covers the topic and minutes forget the tool description leads with, and
nothing in the tree runs it. The four `hooks/*.test.ts` files import `expect`,
`mock` and `test` from `claude-code/testing`, the mod test API Claude Code
supplies, so they are written for Claude Code's runner and not for `npm test`.
No script or workflow in the tree invokes them.

- `hooks/mod.test.ts`: 31 tests of `hooks/mod.ts`, covering permission
  decisions, compaction instructions, the refresh after a turn, the footer,
  `@mem:` handles and the blanking of forgotten text in live context.
- `hooks/pane.test.ts`: the `/memhole` search pane.
- `hooks/repeats-live.test.ts`: the weekly repeats check and its offers.
- `hooks/saved-view.test.ts`: the saved skills and rules view.

I did not run anything: the screen found both lockfiles inside the seven-day
cooldown, and the read was static.

The memory-specific suites are strong on exclusion.
`tests/visibility.test.mts` seeds five turns that all match one query and
confirms all five come back with no marks. It then asserts set equality on the
public result, on private mode, on each lane separately and on rerank. That
non-vacuous fixture earns `negative_eval`. `tests/no-comeback.test.mts`
deletes one of three turns while its chat's file still holds it, then checks
that a new session's timeline names the kept turn and not the deleted one.
`tests/sync-sim.test.mts` and `tests/sim/world.ts` run a seeded multi-machine
simulation with invariants over tombs, marks and private turns.

The benchmark claims recompute. The LongMemEval-S table gives
888 labelled messages returned out of
896, 472 complete questions out of 479 and 487 correct answers out of 500 (`docs/BENCHMARKS.md:127-168`). The per-question
CSV attached to the v1.13.0 release gives exactly those totals, and every
per-category count matches. The evidence measure is whether a labelled message
appears anywhere in one 20 KiB `whole` reply, not a top-k recall. The README
sets it beside MemPalace's *"headline 96.6% recall"* without saying what that
figure measures. The page says *"These questions were used during
development"*, and its answers were graded by Sonnet 5.5 with no committed
human check. The MemPalace comparison CSVs (`docs/reader-scores.csv`,
`docs/reader-replay.csv`, `docs/four-tool-scores.csv`) are in the tree. The
retrieval harnesses are under `bench/`, and the run is documented as
`npm run bench:lme:index -- --limit all` followed by
`bench/longmemeval-whole.mts`.

Missing tests I would want: a restated value in a new chat after `rm`, to make
the record-keyed tomb's behaviour explicit; a private-mode search from folder
A asserting folder B's private turns stay out, if that is ever the intent; and
the forget-parts file in a runner.

## 11. For Your Own Build

### Steal

- **Delete at the source, not only in the index.** An index over files the
  agent harness owns is only as forgettable as those files. Rewriting the
  originating line, with a stamp check and a deferral while the file is in
  use, is what makes "forget that" true.
- **Make ingest consult the tomb.** When the source can still hold a deleted
  record, `isNew = !stored && !tombed` at ingest is the one line that stops the
  next sweep from undoing the delete.
- **Contentless FTS5 with `contentless_delete`, plus `secure_delete`.** A
  deleted row then leaves no text in the keyword index or in free pages.
- **Fail closed on an unreadable privacy list.** Returning nothing when
  `config.json` does not parse is better than treating an unread list as
  empty.
- **Store the privacy marker as a conversation row and refuse to delete it.**
  The span survives as long as the transcript does, and nothing can remove the
  marker while keeping what it covers.

### Avoid

- **A privacy tier the model can enter by itself.** If a reading mode widens
  what the model sees, a tool that switches it on should not sit on the model's
  own surface, least of all with an instruction to call it unprompted.
- **One pool for all private material.** Entering private mode for one project
  should not open every other project's private turns. Key the widening to the
  scope that caused it.
- **Test files outside every runner.** A test for the feature the tool
  description leads with, sitting in no script, reads as coverage and is not.

### Fit

This suits one developer who moves between coding agents on one or a few
machines and wants to ask what was said, with the original words and the date.
The bet is that verbatim recall plus a capable reader beats a summarised store,
and for that user the published numbers support it. It is the wrong choice for
anyone who needs memory to say what is currently true, since nothing here
supersedes, verifies or reconciles a fact. It is also wrong for a team that
needs a boundary between projects, or a privacy guarantee that holds against
the model. The codebase is large, fast-moving and released as squashed drops,
so an adopter takes on someone else's release train rather than a library they
can read history for.

## 12. Open Questions

- Whether the record-keyed tomb is a deliberate choice, and whether a user who
  forgets a topic expects later restatements to stay out.
- Whether private mode opening every private folder is intended, or a
  consequence of `privateOn` being a single boolean.
- How often private sessions, private turns and `memory_private` spans crowd
  the 360-candidate pool. Private folders cannot, since they are excluded
  before the pull. Answering that needs a run.
- What the private master's history contains that the squashed releases do
  not, including the review behind the deletion paths.
- What MemPalace's 96.6% measures, against which memhole's 99.11% is set.

## Appendix: File Index

- **Storage and schema:** `core/db.ts`, `core/backend.ts`, `core/lanes.ts`,
  `core/migrations/`.
- **Readers and capture:** `core/readers/claude.ts`, `codex.ts`, `pi.ts`,
  `opencode.ts`, `antigravity.ts`, `memory-notes.ts`, `shared.ts`;
  `core/ingest.ts`, `core/classify.ts`, `core/refusal.ts`, `core/chunk.ts`.
- **Retrieval:** `core/search.ts`, `core/whole.ts`, `core/timeline.ts`,
  `core/about.ts`, `core/tools.ts`, `core/dense-fast.ts`, `core/models.ts`,
  `core/encoder.ts`.
- **Visibility and deletion:** `core/visibility.ts`, `core/remove.ts`,
  `core/forget.ts`, `core/forget-parts.ts`, `core/forget-sweep.ts`,
  `core/forget-cut.ts`, `core/cascade.ts`, `core/live-drop.mjs`.
- **Hooks and injection:** `hooks/hooks.json`, `hooks/mod.ts`,
  `hooks/pane.ts`, `hooks/repeats-live.ts`, `hooks/saved-view.ts`,
  `core/checkpoint-start.mjs`, `core/compact-hits.mjs`,
  `core/checkpoint-gate.mjs`, `core/fresh-index.mjs`.
- **MCP:** `core/memory-mcp.ts`.
- **Sync:** `server/http.ts`, `server/vault.ts`, `server/accounts.ts`,
  `integrations/sync/`.
- **Tests and benchmarks:** `tests/visibility.test.mts`,
  `tests/no-comeback.test.mts`, `tests/remove.test.mts`,
  `tests/sync-sim.test.mts`, `bench/longmemeval-whole.mts`,
  `docs/BENCHMARKS.md`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root.

- `git grep -n -E 'sync_tomb|isTombed|purgeTombed|recordRemoval' -- ':!claude/plugin' ':!codex/plugin'` — the only read on the ingest path is `core/ingest.ts:458`; writers in `core/backend.ts`, `remove.ts`, `cascade.ts`, `forget-parts.ts`.
- `git grep -n -E 'hash: (sha|chain)' -- core/readers` — 6 sites, each including a message id, path or chain position.
- `git grep -n -i -E 'audit|append-only' -- core server integrations` — no match; control `git grep -c -E 'DELETE FROM log' -- server/vault.ts` — 4.
- `git grep -n -E 'bitemporal|valid_from|valid_to|validFrom'` — no match; control `git grep -c -E 'ts +TEXT' -- core/db.ts` — 1.
- `git grep -n -E 'candidate|verified|rejected' -- core/db.ts core/backend.ts` — no match; control `git grep -c -E "'conversation'" -- core/db.ts` — 2.
- `git grep -n -E 'approve|approval' -- core/memory-mcp.ts` — no match; control `git grep -c 'verdict' -- core/memory-mcp.ts` — 7.
- `git grep -n -E 'forget-parts\.test' -- package.json scripts .github` — no match; control `git grep -c -E 'visibility\.test' -- package.json` — 1.
- `git grep -n -E 'claude-code/testing|hooks/[a-z-]+\.test' -- package.json scripts .github` — no match; control `git grep -c 'claude-code/testing' -- hooks` — 1 in each of the 4 test files.
- `git grep -n -E 'embedding MATCH' -- core server integrations ':!core/*.test.mts'` — no match; control `git grep -c -E 'embedding MATCH' -- core` — 1, in `core/dense-fast.test.mts`.
- `git grep -n -i -E 'arxiv|bibtex|@article|doi\.org' -- ':!site' ':!vendor' ':!package-lock.json'` — no match; control `git grep -c -i 'longmemeval' -- docs/BENCHMARKS.md` — 20.

## History

**2026-12-18** — [`11623fe1036e921f73e7f9196a2d4e0b4dbb6aea`](https://github.com/nanafy/memhole/commit/11623fe1036e921f73e7f9196a2d4e0b4dbb6aea) — same pin, six corrections; the first four were reported by the author in [neoneye/agent-memory-atlas#46](https://github.com/neoneye/agent-memory-atlas/issues/46) and each was confirmed in the code. Dense search runs on `usearch` over cached `sqlite-vec` blobs, where the report named `sqlite-vec` alone ([section 3](#3-architecture)). Private folders and projects are excluded before the 360-candidate pull, so the pool-crowding concern applies only to turn, session and span marks ([section 6](#6-retrieval-mechanics)). The read-time collapse is of synced copies, not of repeated text, which the report had claimed against its own description of the hash ([section 7](#7-write-mechanics)). The four `hooks/*.test.ts` files use Claude Code's mod test API, and three of them test panes and repeats, not the mod ([section 10](#10-tests-evals-and-benchmarks)). Also corrected: the CLI command is `index`, not `ingest`, and the mod does more than blank live context. No mark moved.

**2026-12-18** — [`11623fe1036e921f73e7f9196a2d4e0b4dbb6aea`](https://github.com/nanafy/memhole/commit/11623fe1036e921f73e7f9196a2d4e0b4dbb6aea) — first report, at the 1.20.0 release commit on `master`, dated 17 December 2026. One mark, `negative_eval`, on the visibility suite ([section 10](#10-tests-evals-and-benchmarks)). Tombstone, scope and audit are withheld with reasons in [section 9](#9-reliability-safety-and-trust). Screened from a full clone: nine auto-run surfaces, all plugin, hook and MCP manifests that act only when installed; one build-time `prepare`; `package.json` and `package-lock.json` inside the cooldown; floating ranges under committed lockfiles. Read only; nothing installed, built or run. The LongMemEval-S totals were recomputed from the v1.13.0 release CSV.

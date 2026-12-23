---
title: "CodeGraph"
eyebrow: "A code index that refuses to answer from files it can prove changed"
description: "A local SQLite code knowledge graph served over MCP, kept current by a file watcher, that refuses answers whose source changed once watching fails."
root: ../..
page_kind: system
source_name: "colbymchenry/codegraph"
source_url: https://github.com/colbymchenry/codegraph
archive_name: "colbymchenry--codegraph"
revision: 6b9839fe13e62d8ea2836f49dbd043b0ef05b398
revision_url: https://github.com/colbymchenry/codegraph/commit/6b9839fe13e62d8ea2836f49dbd043b0ef05b398
analyzed_at: 2026-12-23
licence: "MIT in LICENSE, agreeing with package.json and codegraph-kernel/Cargo.toml; vendored tree-sitter grammars carry their own MIT or Apache-2.0 files; no rider against analysis"
size: "232,978 lines of TypeScript in 354 files under src/ and 146,817 lines of Rust in 149 files under codegraph-kernel/"
activity: "2,159 commits from 18 January to 12 December 2026 under 63 author identities, 1,927 of them by Colby McHenry under two spellings"
tests: "11,294 Vitest cases in 1,062 files under __tests__/; the release workflow runs only the kernel contract and walker-parity files"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "the code index — read tools and the degraded-watcher freshness gate | src/mcp/answer-freshness.ts:18-66, src/mcp/tools.ts:3460-3495 | `mcp-stale-refusal.test.ts` indexes four files, degrades the watcher, rewrites `alpha.ts` with its size and mtime restored, and asserts the explore answer names the file and does not contain `export function alphaOnly`, while `betaOnly` in the same session is still served; a second case refuses `codegraph_callers` once a caller's file changes and serves an unrelated search beside it. `config-secret-redaction.test.ts` indexes a `.properties` and a YAML file holding one secret, asserts the key nodes exist and the explore and node answers contain `password`, and asserts neither contains the secret value | __tests__/mcp-stale-refusal.test.ts:51-104, :126-136; __tests__/config-secret-redaction.test.ts:68-101"
stack_storage: "sqlite"
stack_retrieval: "lexical, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A node (function, class, method, route, config key) or an edge (calls, imports, extends, references, navigates) extracted from source, keyed by `sha256(filePath:kind:name:line)`, with a `files` row holding the SHA-256 of the bytes it was extracted from"
  storage: "One SQLite file per project at `.codegraph/codegraph.db` (`.codegraph-wsl` under WSL), with FTS5 over names, signatures and docstrings; a viewer writes saved trails as JSON under `.codegraph/ui/trails/`"
  retrieval: "FTS5 and name-segment lookup to seed symbols, then graph traversal for callers, callees, impact and flows; `codegraph_explore` returns verbatim source grouped by file with call paths and a blast-radius summary. No embeddings"
  write: "Extraction only: a Rust tree-sitter kernel or a portable WASM path parses files into nodes and edges, then a resolution pass binds references. A watcher syncs changed files after a 2-second quiet window; opt-in git hooks run `codegraph sync` after commit, merge and checkout"
  update_delete: "Re-extracting a file deletes its nodes, cascading to every edge in or out, then re-inserts; incoming edges from unchanged files are snapshotted and re-pointed. A sync that changes the definitions of a name re-resolves edges to that name in unchanged files. Deleted files are removed outright; no record of a removed value"
  scoping: "A physical partition: one database per project root, with no scope key on a row. `projectPath` lets a session read any indexed project; a path inside a sensitive home folder is refused, and path reads are confined to the project root, symlinks included"
  integration: "An MCP server (stdio, or a per-project daemon behind a proxy) exposing `codegraph_explore` by default and seven more tools on request, a CLI, a library, a local web viewer, an installer that configures some ten agents, and an opt-in prompt hook that injects an explore result into Claude Code and Codex prompts"
  background: "The watcher and its debounced sync; a catch-up sync each time a server opens a project; no scheduled pass rewrites the store, and a full rebuild is the user's `codegraph index`"
  trust: "Freshness only. Pending files from the watcher are named in a banner on answers that mention them; once the watcher degrades, every answer's contributing files are re-hashed and any change or deletion refuses the whole answer. A policy-disabled watcher, and the prompt hook with no daemon running, get neither check. Edge `provenance` labels synthesized edges as `heuristic`, which agent-facing reads mark but do not exclude"
  strengths: "A last-mile freshness gate that hashes bytes rather than trusting mtime, refuses rather than serving a partial check past its 200-file, 8 MiB or 250 ms budget, and keeps refused source out of the session's dedup history; a committed measurement of incremental-sync drift against a full rebuild, with a fix and a test suite that must fail under its own kill switch"
  risks: "The README says the index is never stale, while the hash gate runs only once the watcher has degraded; under `CODEGRAPH_NO_WATCH=1`, on a WSL2 `/mnt` drive, or through the prompt hook's own explore, answers reach the agent with no freshness check. The prompt hook tells the model to treat injected source as already read"
---

## 1. Executive Summary

CodeGraph is a TypeScript and Rust code-intelligence tool for coding agents. It
parses a repository with tree-sitter into a SQLite graph of symbols and the
call, import and inheritance edges between them, keeps that graph current with a
file watcher, and serves it over MCP. One tool, `codegraph_explore`, answers a
question about the code with the relevant symbols' verbatim source, the call
paths between them and a blast-radius summary. The pitch is fewer tool calls: an
agent that would otherwise grep and read files one at a time gets the answer
from the graph.

The memory is the index. It holds claims about code that stop being true the
moment the code is edited, so the part of this system the atlas compares is how
it notices that, and what it does about it. The answer is unusually careful in
one place and absent in two others.

**The careful part is a last-mile gate.** When the watcher has degraded, for
instance after running out of OS watch handles, every read tool's answer
carries the list of files it was built from. Before the answer is sent, each
file is hashed and compared with the SHA-256 stored at indexing. If any file
changed or vanished, the whole answer is refused, naming the files. The check
hashes bytes rather than trusting metadata. Past a 200-file, 8 MiB or 250 ms
budget it reports the remaining files as unchecked rather than passing them.
Refused source is kept out of the session's record of what the agent has been
shown.

**The gaps are the paths that never enter that state.** A watcher switched off
by policy is not a degraded watcher, so with `CODEGRAPH_NO_WATCH=1`, or on a
WSL2 `/mnt` drive, answers get neither the hash gate nor the per-file pending
banner. The opt-in prompt hook, when no daemon is running, opens the index
read-only, never syncs it, and injects an explore result with the instruction
to *"treat returned source as already read"*. The README says *"The index is
never stale, and there is nothing to re-run."*

The project measured its own drift and published the result in
`docs/benchmarks/index-drift-cg33.md`. In August 2026 a long-lived index was
4.3% wrong against a full rebuild of the same tree, in both directions. That
document, its fix and the suite that guards the fix are the most transferable
material in the repository. One mark, `negative_eval`, earned by two committed
cases that keep specific material out of a populated answer.

## 2. Mental Model

A node or edge becomes a belief when extraction writes it. It stops being one in
exactly one way: the file it came from is re-extracted or removed, and its rows
are deleted. Nothing marks a row as doubted, superseded or wrong. Between an
edit and the sync that follows it, the index asserts the old code.

What the agent is told in that window depends on the watcher's state, not on
the row:

- **Healthy watcher.** The file is in the watcher's pending set. Answers that
  mention it carry a banner naming it, *"pending sync"* or *"indexing in
  progress"*, and the answer is served (`tools.ts:1653-1668`).
- **Degraded watcher.** Pending events are lost, so the per-file banner cannot
  fire. Every answer gets a whole-index *"auto-sync is DISABLED"* banner, and
  the hash gate runs on the files the answer was built from
  (`tools.ts:1697`, `:3460-3495`).
- **No watcher.** Nothing is pending and nothing is degraded, so the answer is
  served as it stands. This is the state under `CODEGRAPH_NO_WATCH=1`, on a WSL2
  `/mnt` drive, and in any process that opened the index to read.

A second kind of staleness has no state at all. Resolution binds a reference to
one of the same-named definitions project-wide. Adding or removing a definition
in one file can change the right answer for a reference in a file the sync never
touches. The drift document measured that, and `resurrectStaleResolutionEdges`
re-resolves edges to every name whose definitions a sync changed.

```mermaid
%% caption: the index is corrected only by re-extraction; what the agent is told about an edit not yet synced depends on the watcher's state, and only the degraded state checks the bytes
flowchart TD
  subgraph S["what triggers a sync"]
    direction TB
    W["file watcher<br/>2-second quiet window"]
    H["git hooks, opt-in<br/>commit, merge, checkout"]
    C["codegraph sync or init<br/>and a catch-up on open"]
    W ~~~ H ~~~ C
  end
  S --> X["re-extract changed files<br/>delete their nodes,<br/>edges cascade"]
  X --> RB["rebind edges in<br/>unchanged files to names<br/>whose definitions moved"]
  RB --> DB[("codegraph.db<br/>nodes, edges, FTS5,<br/>files.content_hash")]
  DB --> T["read tool answer<br/>plus the files it used"]
  T --> Q{"watcher state"}
  Q -->|healthy| B["served, with a banner<br/>naming pending files"]
  Q -->|degraded| G["re-hash every file<br/>any change refuses<br/>the whole answer"]
  Q -->|"off or none"| N["served as it stands<br/>no check, no banner"]
```

## 3. Architecture

A user installs one npm package, `@colbymchenry/codegraph`, which ships a
prebuilt native kernel per platform and a portable WASM fallback. `codegraph
install` writes MCP server entries and an instructions block into each detected
agent's configuration. `codegraph init` in a project creates `.codegraph/`,
builds the graph and writes a `.gitignore` there that ignores everything but
itself.

At runtime the MCP entry starts `codegraph serve --mcp`. By default it is a thin
proxy to one daemon per project, so several agent sessions share one watcher and
one writer. The daemon holds the read connection on the main thread and a pool
of worker threads for CPU-heavy queries, and it owns the watcher. A file lock
and a writer lock keep a second process from writing the same database. A full
`codegraph index` rebuild in another process unlinks and recreates the file; the
daemon notices the new inode before writing and widens its next sync to a full
reconcile (`src/index.ts:1176-1215`).

Two optional surfaces sit beside it. `codegraph ui` serves a local Svelte viewer
of the graph whose only write is a saved *trail*, a named sequence of hops keyed
by qualified name, stored as JSON under `.codegraph/ui/trails/`
(`trail-store.ts:1-11`). No agent tool reads trails. Telemetry sends aggregated
daily counts of tool and command use to an endpoint whose worker code is in
`telemetry-worker/`. The installer asks about it up front with a default-on
answer, and `codegraph telemetry off`, `CODEGRAPH_TELEMETRY=0` or `DO_NOT_TRACK=1`
turn it off.

### Deployment and ergonomics

Everything is local: no service, no API key, no model call anywhere on the
indexing or query path. Node 22.12 or later is required. The operator's cost is
the first index of a large repository and a resident daemon per active project.
The setting that changes correctness is the watcher. Any environment where it
is off needs the git hooks or a manual `codegraph sync`, and the agent is not
told when it is off.

## 4. Essential Implementation Paths

| Path | Where |
| --- | --- |
| Full index | `CodeGraph.indexAll`, `src/index.ts:684` |
| Incremental sync, lock, inode follow | `CodeGraph.sync`, `src/index.ts:1176` |
| Re-extract one file, snapshot incoming edges | `src/extraction/index.ts:3585-3610` |
| Delete a file's nodes and row | `QueryBuilder.deleteFile`, `src/db/queries.ts:4678-4686` |
| Watcher start, policy check, debounce | `src/sync/watcher.ts:400`, `:426-430` |
| Watch-disable policy | `watchDisabledReason`, `src/sync/watch-policy.ts:95-111` |
| Degraded versus inactive | `CodeGraph.isWatcherDegraded`, `src/index.ts:2185-2194` |
| Answer-file hash gate | `validateAnswerFiles`, `src/mcp/answer-freshness.ts:18-66` |
| Gate call site and refusal text | `src/mcp/tools.ts:3460-3495` |
| Pending-file banner and degraded banner | `withStalenessNotice`, `src/mcp/tools.ts:3200-3290` |
| Project open and catch-up sync in the daemon | `src/mcp/project-lifecycle.ts:217-226` |
| Prompt hook | `prompt-hook` command, `src/bin/codegraph.ts:1845-1990` |
| Git sync hooks | `installGitSyncHook`, `src/sync/git-hooks.ts:228` |

## 5. Memory Data Model

The schema is `src/db/schema.sql` plus migrations up to version 17.

- **`nodes`** — one row per symbol, keyed by `sha256(filePath:kind:name:line)`,
  with kind, name, qualified name, file, line and column span, docstring,
  signature, modifiers and an `updated_at`. Because the line is in the key, any
  edit above a symbol gives it a new identity.
- **`edges`** — source, target, kind, a JSON `metadata` and a `provenance` of
  `tree-sitter`, `scip` or `heuristic` (`schema.sql:45-55`,
  `extraction/kernel/layout.ts:144`). Both endpoints cascade on node deletion.
- **`files`** — path, `content_hash`, size, mtime, `indexed_at` and a
  `generated` flag. The hash is what the freshness gate compares against; files
  over the 4 MiB limit store the hash of a size stamp instead
  (`file-limits.ts:16`, `answer-freshness.ts:40-47`).
- **`unresolved_refs`** — references awaiting resolution, `pending` or
  `failed`. A failed row is kept so a later sync can retry it when a new
  definition might satisfy it.
- **`nodes_fts`** — an FTS5 table over name, qualified name, docstring and
  signature, maintained by triggers.

There is no row for anything an agent or a person asserted. The only
human-written artifact is a viewer trail, outside the database.

## 6. Retrieval Mechanics

`codegraph_explore` parses the query for symbol names, file paths and prose
words. It seeds candidates from exact names, FTS5 prefixes over names,
signatures and docstrings, and identifier segments, expands along edges, and
allocates a byte budget across files whose tier depends on the project's size.
A per-session record of what explore
already returned suppresses repeats within one MCP session; it is never
persisted, so a new session starts clean (`explore-session-state.ts:1-20`). The
narrower tools — `search`, `callers`, `callees`, `impact`, `node`, `files`,
`status` — are unlisted by default and enabled with `CODEGRAPH_MCP_TOOLS`.

Edges marked `heuristic` are synthesized, for callbacks, framework dispatch or
C function pointers. Agent-facing reads include them, and some renderings label
them as synthesized (`graph/synthesized-hop.ts:40`). The SQL filters that skip
them, such as `AND (e.provenance IS NULL OR e.provenance != 'heuristic')` at
`queries.ts:4174`, sit on the internal re-resolution queries, because a
synthesized edge carries no reference to resolve again.

Every answer then passes through the freshness wrappers described in section 2.
The wrappers need the main thread's watched instance, so they run after a
worker returns, never inside it.

## 7. Write Mechanics

Writes never block the agent: the agent has no write tool, and syncs run on the
daemon's main thread. The lag before an edit is reflected is the watcher's quiet
window, 2 seconds by default with a shorter window for a small pending set,
plus the sync itself. The drift document measured a single-file sync on a
392-file repository at 0.183 s.

A sync re-extracts each changed file, deletes its nodes and lets the cascade
remove their edges. It then re-inserts both. Edges whose source is in an
unchanged file would be lost by that cascade. They are snapshotted first and
re-pointed to the re-extracted node matched by kind and name, then by qualified
name, signature and position (`extraction/index.ts:3596-3610`). The sync also
returns a `definitionDelta`, the names whose definitions changed, compared per
file. For each delta name, resolution edges from unchanged files are deleted and
re-queued as the references that made them, up to 500 edges a name. Failed
references under a delta name go back to pending. `CODEGRAPH_NO_REBIND=1`
switches that pass off.

Nothing rewrites the whole store in the background. A full rebuild happens only
when the user runs `codegraph index`.

### Operational cost

The README's benchmark reports 44% lower cost and 62% fewer tokens across seven
repositories, measured with the CLI blocked in both arms, and states the
offsetting cost in the same section: about 80% more retrieval context left in
the window at the end of a multi-turn session.

## 8. Agent Integration

The installer configures MCP entries for Claude Code, Cursor, Codex, OpenCode,
Gemini, Antigravity, Kiro, Copilot, Hermes and others. It writes a short
marker-fenced instructions block into `CLAUDE.md`, `AGENTS.md` or the agent's
equivalent, globally or per project (`installer/instructions-template.ts`).

For Claude Code and Codex it offers a `UserPromptSubmit` hook, opt-in with a
default of yes (`installer/index.ts:211-232`). On a prompt that names a symbol
or asks a structural question, the hook runs an explore and writes the result
into the prompt inside `<codegraph_context>`, capped at 9,000 characters. It
asks a running daemon first. If none is running it explores in-process, against
an index it opens read-only and never syncs (`bin/codegraph.ts:1922-1961`).

A session can pass `projectPath` to query any other indexed project. A path
that resolves into a sensitive home folder is refused, and file reads are
confined to the project root through `validatePathWithinRoot`, which follows
symlinks.

## 9. Reliability, Safety, and Trust

**The hash gate is the strongest freshness mechanism in the code.** It runs only
when the watcher has degraded or is recovering from lock contention
(`tools.ts:3473`). In that state it re-reads the files the answer cites and
compares SHA-256 with `files.content_hash`. A changed file, a missing file and a
file outside the root all count as stale. A timeout counts as unchecked, never
as fresh (`answer-freshness.ts:59-62`). The refusal is a successful text result,
not an error, so the agent keeps trusting the tool for other questions. The test
changes a file's bytes while restoring its size and mtime, to prove the gate
does not trust metadata.

**The gate does not cover the states where no watcher exists.**
`isWatcherDegraded` is documented as *"Distinct from `!isWatching()`: a stopped
or never-started watcher is inactive but NOT degraded"* (`src/index.ts:2185-2191`).
When `watchDisabledReason` returns a reason, the daemon writes one line to
stderr and never calls `watch()` (`project-lifecycle.ts:217-222`). The agent's
answers then carry no banner and pass no hash check. A committed case pins
the first half of that: `returns zero pending files when no watcher is active`
(`mcp-staleness-banner.test.ts:199-201`). The catch-up sync at project open
covers edits made before the session. Edits made during it are invisible until
someone runs `codegraph sync` or a git hook fires.

**The prompt hook asks for the most trust on the path with the least checking.**
When the daemon is unavailable, the hook's own explore runs against a
`ToolHandler` over a read-only instance with no watcher. The wrappers find
nothing pending and nothing degraded, and the injected note tells the model to
treat the source as already read.

**Drift is measured and partly closed.** The drift document compares a
long-lived index with a full rebuild as sets of `(source, target, kind)` triples.
It found 1,227 divergent edges out of 28,809, and showed that a raw row count
hid it (+0.7%). A rebuild-versus-rebuild control returned 0 differences. After
the ORDER BY and rebind fix, replaying 80 real commits left 361 divergent edges,
2 of them stale. The residual of 357 edges is references to names like `push`
and `join`, left unresolved by policy. The project decided `codegraph status`
should not report a drift estimate, because an honest one needs the full
rebuild it would recommend.

**Secrets in config files are indexed by key, never by value.** The config-leaf
renderers skip the on-disk line of a `key = value` node (`context/index.ts:1633`,
`tools.ts:4852`, `:5481`, `:6356`).

**Marks withheld.**

- `trust_state` — the per-file freshness is derived on each call from the
  watcher or a hash, never stored on a row. Edge `provenance` is a stored
  label, but no agent-facing read excludes `heuristic` edges; the filters that
  do sit on re-resolution queries.
- `tombstone` — deleting a file deletes its rows; a `failed` unresolved
  reference is parked for retry, not a rejected value.
- `scope_enforced` — one database per project root is a physical partition, with
  no scope key on a row.
- `audit_log` — no table or file records mutations to the index.
- `human_review` — the viewer displays the graph and saves trails; it approves
  or rejects nothing.
- `bitemporal` — only `indexed_at` and `updated_at`, both record times.

## 10. Tests, Evals, and Benchmarks

The suite is large and specific: 11,294 Vitest cases, most of them pinning one
language construct or one sync scenario to the edges it must produce. The release
workflow runs only `__tests__/kernel-*.test.ts` against the freshly built native
kernel (`.github/workflows/release.yml:179-191`); no committed workflow runs the
whole suite.

Two committed cases earn `negative_eval`, and both are non-vacuous by
construction.

- `mcp-stale-refusal.test.ts` indexes four files and degrades the watcher. It
  rewrites `alpha.ts` and asserts the explore answer names the file and does
  not contain its source, while `betaOnly` from an unchanged file is served in
  the same session. After a sync the same session receives the new source. A
  parametrised case deletes `alpha.ts` and asserts refusal across five tools.
- `config-secret-redaction.test.ts` asserts the config key nodes exist and that
  answers contain `password`. It then asserts that neither the stored node
  fields nor the explore and node answers contain the secret value.

`sync-rebuild-convergence.test.ts` compares whole edge sets, never counts. Its
header requires it to fail under `CODEGRAPH_NO_REBIND=1`, and records that an
earlier version passed under the kill switch because its rebuild helper rebuilt
nothing. That is the suite naming its own negative control.

The README's seven-repository benchmark gives medians of 4 runs per arm on
Claude Opus 4.8 and the queries used. `docs/benchmarks/` holds the measurement
notes behind it and twenty more A/B write-ups. Per-run transcripts are not in
the tree, so the medians cannot be recomputed from a committed artifact. No
paper is cited.

I ran nothing. The repository was cloned and read at the pin; no dependency was
installed and no test, build or benchmark was run.

## 11. For Your Own Build

### Steal

- **Carry the provenance of an answer to the edge of the system, and check it
  there.** Each read tool returns the files and hashes it used on a property the
  wrapper strips before the wire. One check then covers every tool, in-process
  or pooled, without any tool knowing it exists.
- **Bound the check and make overflow loud.** A file cap, a byte cap and a
  250 ms deadline, with everything past them reported as unchecked, keep the
  gate cheap without letting it pass what it did not read.
- **Measure drift as a set difference, with a rebuild-versus-rebuild control.**
  The drift document's method — edge triples, not counts, and proof the indexer
  is deterministic first — transfers to any derived store that is updated
  incrementally.
- **Give a fix a kill switch and require the suite to fail under it.**
  `CODEGRAPH_NO_REBIND=1` exists so the convergence suite can prove it tests the
  rebind.

### Avoid

- **Running the strongest check only in the failure state.** The gate is cheap
  enough to run on any answer touching a file the watcher has not confirmed, and
  the states without a watcher are where it is needed most.
- **Treating "watching disabled" as healthy.** If the reason the index can go
  stale is the absence of a watcher, the agent should hear it on the answer, not
  the operator on stderr.
- **Injecting source with an instruction to trust it, from a path that never
  syncs.**

### Fit

Use this if you want structural code context for an agent on a developer
machine where the watcher runs: macOS, Linux, or Windows outside WSL `/mnt`
drives. The index is a cache of the repository, so losing it costs a rebuild,
not knowledge. If your agents need to record what they learned about the code,
this has nowhere to put it. If they run in containers, CI or WSL `/mnt`
checkouts, plan on git hooks or explicit syncs, and on the agent not being told
when either was missed.

## 12. Open Questions

- Should a policy-disabled watcher put the project in the degraded state, so the
  banner and the hash gate apply? The code distinguishes the two deliberately;
  the reason is not written down.
- How often does the prompt hook run without a daemon in practice, and how
  stale is the index it reads then?
- Do the per-run transcripts behind the README benchmark exist outside the
  repository?

## Appendix: File Index

| Path | What it holds |
| --- | --- |
| `src/db/schema.sql`, `src/db/migrations.ts` | Nodes, edges, files, unresolved references, FTS5 |
| `src/db/queries.ts` | Every query, including `deleteFile` and the re-resolution sets |
| `src/index.ts` | `CodeGraph`: index, sync, watch, watcher state |
| `src/extraction/index.ts` | Orchestrator: per-file re-extraction and edge snapshot |
| `src/sync/watcher.ts`, `src/sync/watch-policy.ts` | Watcher, debounce, disable policy |
| `src/sync/git-hooks.ts` | Opt-in post-commit, post-merge and post-checkout sync |
| `src/mcp/tools.ts` | Tool handlers, freshness wrappers, banners |
| `src/mcp/answer-freshness.ts` | The hash gate |
| `src/mcp/explore-session-state.ts` | Per-session explore record, never persisted |
| `src/mcp/project-lifecycle.ts` | Daemon project open and catch-up sync |
| `src/bin/codegraph.ts` | CLI, including the prompt hook |
| `src/ui-server/api/trail-store.ts` | Viewer trails, the viewer's only write |
| `docs/benchmarks/index-drift-cg33.md` | Drift measurement, fix and residual |
| `__tests__/mcp-stale-refusal.test.ts`, `__tests__/mcp-staleness-banner.test.ts` | Freshness tests |
| `__tests__/config-secret-redaction.test.ts` | Secret-value exclusion |
| `__tests__/sync-rebuild-convergence.test.ts` | Sync converges to a rebuild |

### Recorded searches

Run from the tree root of a full clone at the pinned revision.

- `git grep -n -i -E 'audit_log|audit_events|CREATE TABLE[^(]*(audit|journal|history|event)' -- 'src/*' 'codegraph-kernel/src/*'` — only an Erlang extractor comment; control `git grep -c 'CREATE TABLE' -- src/db/schema.sql` — 9.
- `git grep -n -i -E 'tombstone|suppress(ed|ion)_?(list|value)|rejected_value' -- 'src/*'` — no match; control `git grep -c 'deleteFile' -- src/db/queries.ts` — 5.
- `git grep -n -i -E 'valid_from|valid_to|valid_at|invalid_at' -- 'src/*' 'codegraph-kernel/src/*'` — no match; control `git grep -c 'indexed_at' -- src/db/schema.sql` — 1.
- `git grep -n -i 'embedding' -- src/db/queries.ts src/index.ts src/mcp/tools.ts` — a Go type-embedding comment and a "no embeddings" comment only; control `git grep -n 'nodes_fts' -- src/db/schema.sql` — the FTS5 table and its triggers.
- `git grep -n -E "validateAnswerFiles" -- 'src/*'` — the definition and one call, `tools.ts:3474`, inside the degraded branch.
- `git grep -n -E "isWatcherDegraded|validateAnswerFiles" -- 'src/bin/*' 'src/context/*'` — no match, so the prompt hook relies on the `ToolHandler` wrappers; control `git grep -c 'new ToolHandler' -- src/bin/codegraph.ts` — 3.
- `git grep -n -i 'trail' -- 'src/mcp/*'` — no match, so no agent tool reads viewer trails; control `git grep -c 'saveTrail' -- src/ui-server/api/index.ts` — 2.
- `grep -n -E "vitest|npm test" .github/workflows/*.yml` — `release.yml:191`, the kernel files only.
- `git grep -n -i -E 'arxiv|bibtex|@article|@misc|doi\.org|CITATION' -- ':!package-lock.json' ':!*/package-lock.json'` — citation-metric prose in `docs/` only, no paper.

## History

**2026-12-23** — [`6b9839fe13e62d8ea2836f49dbd043b0ef05b398`](https://github.com/colbymchenry/codegraph/commit/6b9839fe13e62d8ea2836f49dbd043b0ef05b398) — first report, at the `main` tip of 12 December 2026. One mark, `negative_eval`; the other six are considered and refused in [section 9](#9-reliability-safety-and-trust). Screened before reading: one auto-run surface (`.cursor/rules/codegraph.mdc`), one build-time execution point (`codegraph-kernel/build.rs`), five unpinned surfaces, none inside the cooldown, and `AGENTS.md` and `CLAUDE.md` read as data. Read only; nothing installed, built or run.

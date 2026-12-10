---
title: "SwarmVault"
eyebrow: "A local LLM-wiki compiler whose candidate state lasts one compile"
description: "A local-first TypeScript CLI that compiles sources into a markdown wiki and graph, with candidate pages, approval bundles and an agent task ledger."
root: ../..
page_kind: system
source_name: "swarmclawai/swarmvault"
source_url: https://github.com/swarmclawai/swarmvault
archive_name: "swarmclawai--swarmvault"
revision: 6fdfbbd757f4c1494842633bd2ca43e5569181f3
revision_url: https://github.com/swarmclawai/swarmvault/commit/6fdfbbd757f4c1494842633bd2ca43e5569181f3
analyzed_at: 2026-12-10
licence: "MIT in LICENSE, agreeing with all four package manifests; no rider"
size: "54,456 lines of TypeScript in 82 engine modules, vault.ts alone 6,986; plus a 4,298-line CLI, a 6,221-line graph viewer and a 1,800-line Obsidian plugin"
activity: "201 commits from 6 April to 9 December 2026, 199 by one author; release 3.21.0; the pin merges an embedding concurrency fix"
tests: "68 Vitest files with 471 cases by grep, 55 of them engine files; not run"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "local search project filter, reached only by the viewer's /api/search route | packages/engine/src/search.ts:270-276 | searchPages project_key LIKE clause | packages/engine/test/projects.test.ts:193-224 asserts the hit list for 'Alpha' under project alpha is non-empty and that every hit carries project alpha, over a fixture whose unassigned source page 'Alpha Search Global' also matches 'Alpha'; no agent-facing search passes a project, so the boundary it guards is a viewer filter"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A wiki page in markdown with YAML frontmatter: source, module, concept, entity, output, insight or memory_task, plus graph nodes and edges in state/graph.json and an agent task record with notes, decisions and an outcome"
  storage: "Files under one vault directory: raw/ copies, wiki/ markdown, state/graph.json, compile-state.json, embeddings.json, approval bundles and session notes; a SQLite FTS5 trigram index rebuilt from the pages on every compile"
  retrieval: "SQLite FTS5 ordered by page status, then kind, then bm25; fused by RRF with cosine hits from a configured embedding provider; an optional LLM rerank; graph traversal for context packs and graph queries"
  write: "compile turns each ingested source into an analysis, heuristic or LLM, and rebuilds every page from analyses; new concepts and entities land as candidates; every query_vault answer is saved as an active output page by default"
  update_delete: "Pages are regenerated on compile; candidates are promoted or archived, archive deleting the file and its history; approval entries are accepted or rejected per bundle; supersession sets superseded_by and stale; no value-level tombstone"
  scoping: "One vault per directory; a project id per page from configured roots, filterable only in the viewer's search; memory tasks carry an agent string nothing filters on"
  integration: "CLI, a stdio MCP server with 51 tools, an HTTP graph viewer, managed rule blocks and skills for many coding agents, and a Claude Code hook that steers broad searches to the graph report"
  background: "Watch mode, scheduled jobs, and post-compile decay and consolidation passes; no daemon is required"
  trust: "Page status candidate or active, claim status and edge evidence class, a five-gate promotion scorer, approval bundles; status orders search and nothing on the agent's read path filters on it"
  strengths: "A vault that is plain markdown and JSON, readable and repairable by hand; approval bundles that stage a whole compile as a diff; tests that pin the candidate and review lifecycles as they behave"
  risks: "A candidate is promoted by the next compile with no new evidence; archive and reject are undone by the next compile; the agent holds every review verb; the viewer listens on all interfaces without authentication"
---

## 1. Executive Summary

SwarmVault is a local-first CLI and library that compiles documents, code,
transcripts and URLs into a markdown wiki plus a knowledge graph, and hands
both to coding agents over MCP, rule files and context packs. It implements
the LLM-wiki pattern: `raw/` sources, a generated `wiki/`, and a schema file
the user edits. Beside the wiki sits an agent task ledger whose notes and
decisions feed later context packs.

The notable part is how much lifecycle vocabulary it carries: candidate and
active pages, approval bundles with pending, accepted and rejected entries,
claim status, edge evidence class, decay and supersession. The weakness is
that none of it holds. A candidate becomes active on the next compile without
new evidence, archive and reject are re-derived by the next compile, and the
agent's MCP surface holds every accept and promote verb.

**Licence.** MIT, in `LICENSE` and all four package manifests. No rider, no
contributor agreement and no bundled component under other terms was found in
the tree.

## 2. Mental Model

**A memory is a page compiled from sources.** `compile` reads each ingested
source's analysis and rebuilds every source, module, concept and entity page
from the set of analyses (`syncVaultArtifacts`, `packages/engine/src/vault.ts:3077`).
A page is never edited into its next state; it is regenerated. Two kinds of
page are not regenerated: `output` pages, which are saved query answers, and
`insight` pages, which default to `managed_by: human`
(`packages/engine/src/pages.ts:269`).

**Concepts and entities enter as candidates.** A concept or entity first seen
lands under `wiki/candidates/` with `status: candidate`. On the next compile
that sees it again, `shouldPromoteCandidate` promotes it when the Jaccard
overlap between its previous and current source ids is at least 0.5
(`packages/engine/src/vault.ts:884-886`, `:3249-3251`). With an unchanged
source the overlap is 1.0, so the second compile promotes. A pending
candidate also forces that compile past the no-change early exit
(`pendingCandidatePromotion`, `packages/engine/src/vault.ts:5392`). The test
asserts exactly this: two `compileVault` calls on one unchanged file, and the
concept is active (`packages/engine/test/compounding.test.ts:378-439`).

A second promotion rule exists beside it: five gates on sources, confidence,
agreement, graph degree and age, default `minSources: 3`
(`packages/engine/src/candidate-promotion.ts:3-12`, `:48-84`). It runs inside
compile only when `candidate.autoPromote.enabled` is set
(`packages/engine/src/vault.ts:5707`). The compile-time rule above ignores it.

**A candidate stops being one in three ways, and two of them do not stick.**
`promoteCandidate` moves the file and sets `active`. `archiveCandidate`
deletes the file and deletes its `candidateHistory` entry
(`packages/engine/src/vault.ts:4950-4994`, `:4256`). The next compile builds
pages from the analyses again, so the concept comes back as a fresh candidate.
Rejecting an approval entry sets `status: "rejected"` in that bundle's manifest
and nothing else (`packages/engine/src/vault.ts:4592-4619`). No compile path
reads it. The committed test rejects a promotion, stages a new bundle, accepts
it, and asserts the rejected concept is now an active page
(`packages/engine/test/compounding.test.ts:498-568`).

**Supersession and decay mark, and do not filter.** `graph supersession` sets
`superseded_by`, `freshness: stale` and `decay_score: 0` on the older page
(`packages/engine/src/vault.ts:4854-4948`). The search table has no column for
either (`packages/engine/src/search.ts:130-141`). The decay pass passes every
page as confirmed on every compile (`confirmedPageIds: sync.allPages`,
`packages/engine/src/vault.ts:5591-5598`). `resetDecay` then sets each score
back to 1 (`packages/engine/src/freshness.ts:163-170`), so time-based decay
never accrues on a vault that keeps compiling.

**The agent task ledger is a log, not a belief store.** A task holds a goal, a
status (`active`, `blocked`, `completed`, `archived`), dated notes, decisions,
changed paths and follow-ups (`packages/engine/src/memory.ts:39-71`). Notes and
decisions only append. Nothing in a task can be marked wrong.

```mermaid
%% caption: SwarmVault's concept lifecycle: a candidate is promoted by the next compile with no new evidence, and both ways of refusing it are undone by the compile after
flowchart TD
  src["Ingested source<br/>raw/ + manifest"]
  src --> an["Analysis per source<br/>heuristic or LLM"]
  an --> agg["compile rebuilds every<br/>concept and entity<br/>from all analyses"]
  agg --> cand["status: candidate<br/>wiki/candidates/"]
  cand -->|"next compile,<br/>source Jaccard ≥ 0.5"| act["status: active<br/>wiki/concepts/"]
  cand -->|"promote_candidate<br/>MCP, CLI, viewer"| act
  cand -->|"archive_candidate"| gone["File and history<br/>deleted"]
  gone -->|"next compile"| agg
  agg ~~~ stage
  stage["compile --approve<br/>bundle entry pending"]
  stage -->|"review_decision reject"| rej["Entry rejected<br/>in that manifest only"]
  rej -->|"next --approve<br/>stages it again"| stage
  stage -->|"review_decision accept"| act
  act --> read["search_pages, query_vault,<br/>context packs: candidate<br/>ranked lower, not excluded"]
  cand --> read
  read --> out["Answer saved as<br/>active output page"]
  out --> read
```

## 3. Architecture

A pnpm monorepo of four packages. `@swarmvaultai/engine` is the library and
holds everything that matters here. `@swarmvaultai/cli` is a Commander front
end over it (`packages/cli/src/index.ts`). `@swarmvaultai/viewer` is a Vite
graph workspace served by the engine's HTTP server
(`packages/engine/src/viewer.ts`). The Obsidian plugin shells out to the CLI.

Everything durable lives in one vault directory, or under `SWARMVAULT_OUT`
when set. `raw/` holds copies of sources; `wiki/` holds pages, `log.md` and
`memory/tasks/`; `state/` holds `graph.json`, `compile-state.json`,
`embeddings.json`, `approvals/`, `sessions/`, `memory/tasks/*.json` and
`retrieval/fts-000.sqlite` (`packages/engine/src/config.ts:624-670`). The
FTS index is dropped and rebuilt from the page list on each compile
(`rebuildSearchIndex`, `packages/engine/src/search.ts:117-200`).

Providers are pluggable: a built-in offline `heuristic` provider, OpenAI
compatible endpoints, Anthropic, Gemini, local Whisper and custom modules
(`packages/engine/src/providers/`). Embeddings come from whichever configured
provider supports them and are cached in one JSON file
(`packages/engine/src/embeddings.ts:195-221`).

### Deployment and ergonomics

Nothing has to run besides Node 24 or newer, which supplies `node:sqlite`
(`packages/engine/src/search.ts:58-66`). No API key is needed to store
anything: the heuristic provider extracts offline, and without an embedding
provider the semantic arm returns no hits and search is FTS only
(`packages/engine/src/embeddings.ts:324-327`). Install is
`npm install -g @swarmvaultai/cli` and `swarmvault quickstart <path>`. The
store is markdown and JSON, readable and repairable by hand, and the search
index is a derived file. An Obsidian workspace config is written on request.

## 4. Essential Implementation Paths

**Capture.** `ingestInput` and `addInput` copy a file, directory, URL or
repository into `raw/`, run the extractor for its type, apply secret
redaction, and write a manifest (`packages/engine/src/ingest.ts`,
`packages/engine/src/redaction.ts:20-26`). The viewer's `/api/clip` route and
an inbox directory are two more entrances (`packages/engine/src/viewer.ts:645-685`).

**Compile.** `compileVault` (`packages/engine/src/vault.ts:5350`) marks sources
dirty by semantic hash, re-analyses those, then `syncVaultArtifacts` builds
every page record, the graph, contradiction edges
(`detectContradictions`, `:2101-2176`) and the candidate history
(`:3241-3314`). Without `--approve` it writes every record and removes pages
whose source is gone (`:3520-3529`, `:3556-3562`). With it, the same diff goes into an
approval bundle instead (`stageApprovalBundle`, `:3046-3075`). Decay and
consolidation passes follow on the live path only (`:5587-5622`).

**Review.** `listApprovals`, `readApproval`, `acceptApproval` and
`rejectApproval` (`packages/engine/src/vault.ts:4426-4619`).
`acceptApproval` copies staged files into `wiki/`, rewrites the graph and
compile state, and rebuilds search. Candidates are handled by
`listCandidates`, `promoteCandidate`, `archiveCandidate` and
`runAutoPromotion` (`:4621-4994`).

**Retrieval.** `searchVault` runs FTS, then the embedding arm, fuses them by
reciprocal rank, and reranks with the query provider when configured
(`packages/engine/src/vault.ts:6135-6197`). `executeQuery` feeds the top five
pages and raw excerpts to the provider (`:4022-4110`). `buildContextPack`
combines graph traversal, search hits and up to 20 memory tasks into a
token-budgeted pack (`packages/engine/src/context-packs.ts:522-600`).

**Agent ledger.** `startMemoryTask`, `updateMemoryTask`, `finishMemoryTask`
and `resumeMemoryTask` (`packages/engine/src/memory.ts:357-554`). A start
builds a context pack for the goal and links it to the task.

**Consolidation.** `runConsolidation` groups working-tier insight pages by
time window and shared nodes into episodic digests, then semantic and
procedural pages, and writes `superseded_by` into the grouped pages
(`packages/engine/src/consolidate.ts:414-431`, `:439-656`).

**Integration.** `createMcpServer` registers the tools on a stdio transport
(`packages/engine/src/mcp.ts:95-850`, `:1047`). `installAgent` writes managed
rule blocks, skills and hooks (`packages/engine/src/agents.ts`).

## 5. Memory Data Model

`GraphPage` carries `kind`, `status`
(`draft | candidate | active | blocked | completed | archived`), `freshness`,
`decayScore`, `lastConfirmedAt`, `supersededBy`, `tier`
(`working | episodic | semantic | procedural`), `managedBy`, `confidence`,
`sourceIds`, `projectIds` and `nodeIds`
(`packages/engine/src/types.ts:111-139`, `:1014-1080`). Claims carry a status
of `extracted | inferred | conflicted | stale` and a polarity; edges carry an
evidence class `extracted | inferred | ambiguous`
(`packages/engine/src/types.ts:112-114`).

**Scope.** A page's `projectIds` come from configured project roots matched
against source paths (`resolveSourceProjects`,
`packages/engine/src/vault.ts:707-726`). The index stores them as a
`|id|` key, and `searchPages` filters on it when a caller passes `project`
(`packages/engine/src/search.ts:270-276`). The one caller that passes it is
the viewer's `/api/search` route (`packages/engine/src/viewer.ts:295-318`).
MCP `search_pages` takes a query and a limit
(`packages/engine/src/mcp.ts:106-119`), and `executeQuery` and
`buildContextPack` call `searchVault`, which passes neither. The working
boundary is the vault directory itself.

**Time.** `createdAt` and `updatedAt` on every page, `lastConfirmedAt` for
decay, and `occurred_at` on email, calendar and chat sources
(`packages/engine/src/extraction.ts:1502-1512`). The last is when the source
event happened, not when a fact held. No page or claim records a validity
interval.

**Approval bundle.** A directory under `state/approvals/<id>/` with staged
`wiki/` files, a staged `graph.json` and a `manifest.json` of entries, each
with `changeType` (`create | update | delete | promote`) and `status`
(`pending | accepted | rejected`) (`packages/engine/src/vault.ts:2976-3044`).

**Agent task.** JSON in `state/memory/tasks/` and a rendered page in
`wiki/memory/tasks/` (`packages/engine/src/memory.ts:41-71`, `:320-332`). The
`agent` field is stored and displayed; `listMemoryTasks` returns every task
regardless of it (`:423-438`).

## 6. Retrieval Mechanics

FTS5 with the trigram tokenizer, the query tokens OR-ed
(`packages/engine/src/search.ts:68-72`, `:142-148`). Results order by status
(`active`, `draft`, `candidate`, the rest), then kind, then bm25
(`:300-318`). Kind order puts `source`, `module` and `output` before `concept`
and `entity`, so a saved answer outranks a promoted concept page on equal
status.

With `hybrid: true`, the default (`packages/engine/src/config.ts:466-471`),
`searchVault` asks FTS for three times the limit, takes cosine hits at or
above 0.25 (`packages/engine/src/embeddings.ts:348`), and fuses by RRF with
k = 60 (`packages/engine/src/search.ts:206-247`). The vector arm orders by
cosine alone, so after fusion a candidate the embedding favours can outrank
an active page. A configured rerank sends the top 20 to the query
provider (`packages/engine/src/vault.ts:6168-6197`).

No read path the agent reaches excludes a row by `status`, `freshness` or
`superseded_by`. Candidates are excluded from the generated section indexes
and dashboards (`packages/engine/src/markdown.ts:737-739`,
`packages/engine/src/vault.ts:1062-1063`) and from source guides
(`packages/engine/src/sources.ts:1217-1222`). Those are pages a person or an
agent browses, not the search an agent's query runs on.

Context packs are bounded by a token budget, default 8,000 for tasks
(`packages/engine/src/memory.ts:37`). Query excerpts are truncated to 1,200
characters per page and 800 per raw source
(`packages/engine/src/vault.ts:4058-4103`).

## 7. Write Mechanics

**Compile writes are synchronous and whole.** A compile rebuilds every page
record, writes those that changed, rebuilds the FTS index from all pages, and
runs decay and consolidation (`packages/engine/src/vault.ts:3530-3607`,
`:5587-5622`). With an LLM provider, cost scales with dirty sources; the
rebuild itself scales with the vault. A newly ingested source is retrievable
after the next compile, not at ingest.

**Every answer becomes a page.** `queryVault` defaults `save` to true
(`packages/engine/src/vault.ts:5742`), and so does MCP `query_vault`
(`packages/engine/src/mcp.ts:379-384`). The saved output page is written with
`status: "active"` and confidence 0.74 (`packages/engine/src/vault.ts:3844-3854`).
An answer drawn partly from candidate pages is stored active and returned by
the next search.

**Agents may write the wiki directly.** The managed rule block installed into
agent instruction files says *"Treat `wiki/` as generated markdown owned by
the agent and compiler workflow"* (`packages/engine/src/agents.ts:277`). A
direct write passes no bundle and leaves no session record.

**Consolidation rewrites human insight files.** `persistDecayFrontmatter`
skips `managedBy: "human"` pages (`packages/engine/src/freshness.ts:243`).
`markSourcePagesSuperseded` does not check it, and writes `superseded_by`
into the insight pages it groups (`packages/engine/src/consolidate.ts:414-431`,
`:513`). Insights default to human-managed (`packages/engine/src/pages.ts:269`).

**Deletion.** Removing a source removes its manifest; the next compile drops
pages whose path is no longer produced (`packages/engine/src/vault.ts:3520-3562`).
Context packs and chat sessions have delete commands. Memory tasks do not:
`archived` is a status set through `update_memory_task`.

## 8. Agent Integration

The MCP server registers 51 tools on stdio
(`packages/engine/src/mcp.ts:95-850`). Reads: `search_pages`, `read_page`,
`query_graph`, `get_node`, `shortest_path`, `build_context_pack`,
`resume_memory_task` and others. Writes: `ingest_input`, `compile_vault`,
`query_vault` (which saves), the memory task verbs, `consolidate`, and the
review verbs `promote_candidate`, `archive_candidate`,
`auto_promote_candidates` and `review_decision`
(`:691-760`).

`installAgent` writes a managed rule block into each agent's instruction file,
skill bundles where the agent supports them, and for Claude Code a hook
script (`packages/engine/src/agents.ts`, `packages/engine/src/hooks/claude.ts`).
The hook injects a graph-first note at session start, starts a detached
`swarmvault graph update` after edits, and in `deny` mode refuses the first
broad Grep or Glob of a session with a pointer to the graph report
(`packages/engine/src/hooks/claude.ts:39-109`).

The ledger is the agent-memory surface proper. `task start` builds a context
pack for the goal; `task update` appends notes and decisions; `task resume`
renders the task with its linked packs (`packages/engine/src/memory.ts:357-554`).
Every later context pack scores the 20 most recent tasks against its goal
(`packages/engine/src/context-packs.ts:568-585`).

## 9. Reliability, Safety, and Trust

**The agent clears its own review.** `review_decision` takes an approval id,
`accept` or `reject`, and a free `notes` string it echoes back, and
`promote_candidate` takes a page id (`packages/engine/src/mcp.ts:744-760`,
`:691-703`). The same
verbs are on the CLI and on the viewer's POST routes
(`packages/engine/src/viewer.ts:527-571`). Scheduled compiles default to
staging a bundle (`packages/engine/src/schedule.ts:184`), and the agent that
reads the bundle can accept it.

**The auto-promote tool skips its own switch.** The MCP description says it
*"Requires candidate.autoPromote.enabled in config"*
(`packages/engine/src/mcp.ts:733`). `runAutoPromotion` never reads `enabled`
(`packages/engine/src/vault.ts:4759-4828`); only compile's call site does
(`:5707`). The five gates still apply.

**A refusal does not persist.** Archive deletes the history that would
remember it, and reject is stored in a manifest no compile reads (section 2).
The test at `packages/engine/test/compounding.test.ts:498-568` asserts the
re-staging as intended behaviour.

**Supersession on a compiled page.** By reading, a `superseded_by` written onto
a source, concept or entity page does not survive the next compile that
rebuilds it. The page builders in `markdown.ts` read no `superseded_by`
(recorded search), and the rebuilt content is written over the file
(`packages/engine/src/vault.ts:3556-3559`). The decay pass then deletes the
key from any page object that lacks it (`packages/engine/src/freshness.ts:220-224`).
Outputs and insights, parsed from disk, keep it (`packages/engine/src/pages.ts:256`).

**The viewer server.** `startGraphServer` calls `server.listen(port)` with no
host (`packages/engine/src/viewer.ts:741`), so Node accepts connections on
every interface, and no route checks a credential (recorded search). Any host
that can reach port 4123 can read pages through `/api/page` and `/api/search`
and accept bundles through POST `/api/review`. `/api/clip` answers preflight
with `access-control-allow-origin: *` (`:687-695`), so a web page open in the
user's browser can write a source into the vault while the viewer runs,
subject to the browser's own private-network rules. `readJsonBody` parses any
body without checking its content type (`:153-163`).

**Logs are activity notes.** `recordSession` writes one markdown file per
operation under `state/sessions/` and appends a line to `wiki/log.md` by
reading the whole file and writing it back (`packages/engine/src/logs.ts:69-143`).
The log lives in the directory agents are told they own. Memory task writes
record nothing (recorded search), and consolidation swallows logging errors
(`packages/engine/src/consolidate.ts:632-651`).

**Privacy.** Built-in redaction patterns for cloud keys, tokens and private
keys run at ingest (`packages/engine/src/redaction.ts:20-26`), tested on raw
and extracted text (`packages/engine/test/ingest-redaction.test.ts:40-53`).

## 10. Tests, Evals, and Benchmarks

The engine has 55 Vitest files and about 415 cases; the four packages hold 68
files and 471 cases by grep (`it(` and `test(` at line start). I ran none.
Providers in tests are custom modules written into the temp vault, so the
lifecycle tests are deterministic.

What is tested: candidate staging and second-compile promotion, manual
promote and archive, approval staging without touching `wiki/`, per-entry
accept and reject with re-staging, supersession edges and decay lint, memory
task lifecycle, context packs, consolidation tiers, redaction, and HTML
escaping in exports (`packages/engine/test/compounding.test.ts`,
`supersession.test.ts`, `memory.test.ts`, `consolidation.test.ts`,
`ingest-redaction.test.ts`).

**The negative case.** `filters local search by project, kind, and status`
searches "Alpha" under project `alpha` over a fixture holding an alpha source
and an unassigned source titled "Alpha Search Global". It asserts the result
list is non-empty and that every hit carries project `alpha`
(`packages/engine/test/projects.test.ts:193-224`). The unassigned page also
matches the query, so the case fails if the filter leaks. It guards the
viewer's filter; no agent path uses it.

What is missing: a test that an archived candidate stays archived across a
compile, that a superseded page leaves search or survives a recompile, that
decay ever marks a compiled page stale, and that the viewer refuses a
cross-origin or remote write. `benchmark.ts` measures token reduction of
graph answers against the corpus, not recall
(`packages/engine/src/benchmark.ts:172-210`). No paper or citation block was
found (recorded search).

## 11. For Your Own Build

### Steal

- **Stage a whole compile as a reviewable bundle.** Staged files, a staged
  graph and a manifest of per-page entries with change types, accepted or
  rejected entry by entry, is a clean unit of review for generated knowledge.
- **Keep the store in files a person can open.** Markdown with frontmatter
  plus a derived, rebuildable index makes repair an editor operation.
- **Test the lifecycle as it behaves,** including the parts you may later want
  to change. The re-staging test is what makes the missing tombstone legible.

### Avoid

- **A candidate state promoted by repetition alone.** Seeing the same source
  twice is not corroboration; gate on distinct sources or on a person.
- **A refusal stored on the record it refused.** Archive and reject must leave
  something keyed on the concept that the next extraction consults.
- **Review verbs on the tool surface of the agent that produced the work.**
  Put accept and promote where only a person reaches them.
- **Confirming every page in a decay pass.** A score reset by each run measures
  nothing.
- **A local HTTP server bound to every interface with write routes and no
  credential.**

### Fit

Fit for one developer who wants a browsable, regenerable wiki and graph over
a repository or a research folder, and who reads what the compiler produced.
The lifecycle words are labels on generated pages, not commitments the read
path keeps. Anyone who needs a refusal to hold, memory that separates belief
from candidate at query time, or more than one person on a vault should treat
this as a corpus compiler and put the governance in a layer of their own.

## 12. Open Questions

- Is the second-compile promotion meant to remain once the five-gate scorer
  exists, or is `shouldPromoteCandidate` the older rule left in place?
- Should `archiveCandidate` keep a history entry with an `archived` status
  that compile consults?
- Does a `graph supersession` on a source page survive the next compile? This
  report says no by reading; running one would settle it.
- Is `confirmedPageIds: sync.allPages` intended, given the comment above it
  speaks of pages produced by this run?
- Should the viewer bind to `127.0.0.1` and require a token for POST routes?

## Appendix: File Index

- **Storage and schema:** `packages/engine/src/types.ts`,
  `packages/engine/src/config.ts`, `packages/engine/src/pages.ts`,
  `packages/engine/src/search.ts`.
- **Write path:** `packages/engine/src/ingest.ts`, `packages/engine/src/vault.ts`
  (`compileVault`, `syncVaultArtifacts`, `stageApprovalBundle`),
  `packages/engine/src/markdown.ts`, `packages/engine/src/redaction.ts`.
- **Lifecycle:** `packages/engine/src/vault.ts` (`acceptApproval`,
  `rejectApproval`, `promoteCandidate`, `archiveCandidate`,
  `runAutoPromotion`, `createSupersessionEdge`),
  `packages/engine/src/candidate-promotion.ts`,
  `packages/engine/src/freshness.ts`, `packages/engine/src/consolidate.ts`.
- **Retrieval and context:** `packages/engine/src/vault.ts` (`searchVault`,
  `executeQuery`), `packages/engine/src/embeddings.ts`,
  `packages/engine/src/context-packs.ts`, `packages/engine/src/graph-query-core.ts`.
- **Agent ledger:** `packages/engine/src/memory.ts`.
- **Logs:** `packages/engine/src/logs.ts`.
- **MCP, CLI, viewer, hooks:** `packages/engine/src/mcp.ts`,
  `packages/cli/src/index.ts`, `packages/engine/src/viewer.ts`,
  `packages/engine/src/agents.ts`, `packages/engine/src/hooks/claude.ts`.
- **Tests:** `packages/engine/test/compounding.test.ts`,
  `projects.test.ts`, `supersession.test.ts`, `memory.test.ts`,
  `freshness.test.ts`, `consolidation.test.ts`, `ingest-redaction.test.ts`.

### Recorded searches

Run with `git grep` from the tree root at the pinned revision. Each pattern
was first run against a term it ought to match.

- `git grep -n -i -E 'tombstone|blocklist|denylist|rejected_values' -- packages` — one comment in `ingest.ts:534` about file extensions; no value-level record. Control: `git grep -c -i 'redact' -- packages/engine/src` matches.
- `git grep -n -E '"rejected"' -- packages/engine/src` — `vault.ts:902` (a count), `:4598` (the write), `:4602` (guided session); no compile path reads a rejected entry.
- `git grep -n -E 'recordSession|appendLogEntry' -- packages/engine/src/memory.ts` — no match; control `git grep -c -E 'writeJsonFile' -- packages/engine/src/memory.ts` matches 2.
- `git grep -n -E 'project' -- packages/engine/src/mcp.ts` — three `target` descriptions; no tool passes a project filter to search.
- `git grep -n -E 'valid_from|validFrom|valid_until|validUntil|valid_at|validAt[^a-z]|invalid_at|invalidAt' -- packages` — no match; control `git grep -n -E 'occurred_at|lastConfirmedAt' -- packages/engine/src` matches 38.
- `git grep -n -E 'decayFrontmatterFragment' -- packages` — the definition at `markdown.ts:61` only; no caller.
- `git grep -n -i 'superseded' -- packages/engine/src/markdown.ts packages/engine/src/search.ts` — only the uncalled fragment at `markdown.ts:54-73`; no builder or index column reads it.
- `git grep -n -E 'listen\(' -- packages/engine/src` — `viewer.ts:741`, no host argument.
- `git grep -n -i -E 'authorization|bearer|x-api-key|token ===|checkAuth' -- packages/engine/src/viewer.ts` — no match; control `git grep -c -i 'content-type' -- packages/engine/src/viewer.ts` matches 49.
- `git grep -n -E 'enabled' -- packages/engine/src/vault.ts | grep -i promot` — `vault.ts:5707` only, the compile call site; `runAutoPromotion` does not read it.
- `git ls-files | grep -i -c security` — 0; no SECURITY.md in the tree.
- `git grep -n -i -E 'arxiv\.org/abs/[0-9]|bibtex|@article|@misc|CITATION' -- README.md docs CHANGELOG.md SCALE.md` — BibTeX as an ingest format and citation handling in answers; no paper.

## History

**2026-12-10** — [`6fdfbbd757f4c1494842633bd2ca43e5569181f3`](https://github.com/swarmclawai/swarmvault/commit/6fdfbbd757f4c1494842633bd2ca43e5569181f3) — first report, at the merge of pull request #30 (an embedding page-read concurrency fix), dated 9 December 2026. One mark, `negative_eval`, on the viewer's project filter ([section 10](#10-tests-evals-and-benchmarks)). Screened before reading: no auto-run hook, four build-time execution surfaces (npm lifecycle and lefthook), five unpinned surfaces, lockfile present. Read with `git grep` and `sed`; nothing installed, built or run.

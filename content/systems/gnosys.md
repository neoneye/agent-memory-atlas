---
title: "Gnosys"
eyebrow: "One SQLite brain for every project: tool reads take a project, the prompt hook reads them all"
description: "A local TypeScript MCP memory server: one SQLite brain across projects, FTS5 plus optional embeddings, supersession instead of deletion, and deletes only a person confirms."
root: ../..
page_kind: system
source_name: "proticom/gnosys"
source_url: https://github.com/proticom/gnosys
archive_name: "proticom--gnosys"
revision: d1c8f9bd1d9b3cbf7e697df3ec331061ea07e874
revision_url: https://github.com/proticom/gnosys/commit/d1c8f9bd1d9b3cbf7e697df3ec331061ea07e874
analyzed_at: 2026-12-15
licence: "MIT in LICENSE (Proticom - IT Intelligence), agreeing with package.json; no rider"
size: "56,303 lines of TypeScript in 258 files under src outside src/test; the MCP server is src/index.ts (4,829 lines) and the store src/lib/db.ts (2,160)"
activity: "665 commits from 22 March to 7 December 2026, 657 of them by Edward Tadros under two names; package version 7.0.1"
tests: "262 vitest files (39,624 lines) under src/test, run in CI on Ubuntu and macOS across three Node versions after a build; vitest.config.ts sets GNOSYS_ALLOW_MEMORY_DELETE=1 for the whole suite"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "central SQLite store, MCP read tools given a registered projectRoot | src/lib/db.ts:127-151 (`isVisibleInProject`, `visibilitySql`), :1416-1576 (`searchFts`, `discoverFts`, `hideForeignReplacements`), :1706-1716 (`getTopRecallMemories`), :1737-1741 (`getAllEmbeddings`), src/index.ts:366-390 (`projectReadVisibility`), :529-575 (`resolveToolContext`) | a registered projectRoot resolves to the project id in its gnosys.json, and every keyword, discover, wildcard and embedding read appends `AND (scope IN ('user','global') OR project_id = ?)`; a superseded hit whose replacement sits in another project keeps its status and loses the replacement id. Limits: the predicate is opt-in per call, and a call without projectRoot gets the whole brain by design, as do the per-prompt hook (src/lib/recallHookCommand.ts:79-84) and the gnosys://recall resource (src/index.ts:3014-3022), which pass no visibility; the sandbox socket's recall uses project_id as a 1.8x ranking boost (src/sandbox/server.ts:180-190, src/lib/federated.ts:140-145) | src/test/db-project-visibility-replacements.test.ts:61-84, src/test/mcp-project-root-visibility.test.ts:120-138, src/test/db-search-archive-visibility.test.ts:10-28"
  negative_eval: "central SQLite store, project-scoped search and recall, and current-only recall | src/test/db-project-visibility-replacements.test.ts:61-84, src/test/mcp-project-root-visibility.test.ts:120-138, src/test/recall-excludes-superseded.test.ts:22-27, src/test/recall-wildcard.test.ts:91-97 | exact-list assertions over populated results: searchFts and discoverFts scoped to p1 return exactly the p1 predecessor and not its p2 successor, while the unscoped call returns both; through the built MCP server over stdio, gnosys_search, gnosys_discover and gnosys_recall with projectRoot p1 return the p1, user and global notes and not p2's note, which is seeded as the strongest BM25 match; sandbox recall returns only the replacement of a superseded memory, and wildcard recall excludes an archived and a superseded row while returning three live ones | the same files"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A titled Markdown memory row with category, tags, a relevance keyword cloud, caller-set author and authority labels, a confidence float, a reinforcement count, and project, user or global scope; optional source file, page, time range and one inline binary attachment"
  storage: "One SQLite database at ~/.gnosys/gnosys.db through node:sqlite: memories with an FTS5 mirror kept by triggers, relationships, summaries, audit_log, projects, and sync tables; embeddings as a BLOB column; Obsidian export on demand"
  retrieval: "FTS5 with an AND-then-OR ladder, optional brute-force cosine over stored embeddings, RRF fusion at k=60; federated search multiplies scope, recency, reinforcement and confidence boosts; recall injects up to 8 hits, keeping 3 whatever their score"
  write: "Agent tools write synchronously with no LLM call (gnosys_add_structured); a freeform LLM-structured add exists for scripts behind an environment flag; embeddings are queued after the write"
  update_delete: "Content and fields are replaced in place; supersedes and superseded_by links retire a memory with cycle and cross-scope checks; archive sets a status; deleting a row needs a person at a terminal or an environment override, and is refused in the MCP and sandbox processes"
  scoping: "Project, user and global scope on every row; a registered projectRoot filters reads to that project plus user and global; reads without one, the prompt hook and the recall resource see every project"
  integration: "MCP over stdio or HTTP with 56 tools in three tiers the agent can switch; Claude Code SessionStart and UserPromptSubmit hooks running gnosys recall-hook; a CLI; a sandbox socket; IDE setup for several hosts"
  background: "Optional Dream mode: confidence decay, rule and LLM critique written as a summary, category summaries and LLM relationship discovery; maintain finds duplicates and, with autoApply, LLM-merges them and archives stale rows; multi-machine sync"
  trust: "None as a state. Status records replacement and lifecycle; author and authority are labels the caller supplies; confidence ranks; Dream review suggestions are advisory text and nothing waits on them"
  strengths: "A delete guard inside the storage class keyed on process role and an interactive terminal; supersession with cycle and scope checks and replacement-first ordering; project visibility carried into replacement links; populated exact-list scope tests through the real MCP server"
  risks: "The per-prompt hook and the recall resource read every project; audit_log misses CLI, sandbox, decay and merge writes and keeps no values; content is overwritten without history; Dream decay compounds on reinforced memories; the legacy NAS push compares a date with a timestamp and its replay queue has no producer"
---

## 1. Executive Summary

Gnosys is a single-user memory server for coding agents, written in
TypeScript. One SQLite file, `~/.gnosys/gnosys.db`, holds every project's
memories beside user and global ones, served over MCP (56 tools in three
tiers), a CLI and Claude Code hooks. Retrieval is FTS5 with optional local
embeddings fused by reciprocal rank. A memory is retired by a supersession
link or an archive status, not deleted. Deleting a row needs a person at a
terminal, a check placed inside the storage class itself.

The notable parts are that delete guard and the care around supersession.
`deleteMemory` cannot run in the MCP or sandbox process whatever the
environment says. Supersession links refuse cycles and, by default, cross-project
targets, and a project-scoped read keeps another project's replacement id out. Those
read boundaries have populated exact-list tests driven through the built
server.

The weak part is the automatic path. The per-prompt hook and the
`gnosys://recall` resource pass no project, so every project's memories
compete for each prompt. `audit_log` covers the MCP write tools and misses the
CLI, the sandbox socket, decay and merges. An edit overwrites content with no
earlier version kept.

## 2. Mental Model

A memory is a titled Markdown row written by the agent or a person, with tags,
a keyword cloud for search, and a scope of `project`, `user` or `global`
(`src/lib/db.ts:209-238`). The system treats what is stored as true until
something replaces it. There is no candidate state and no review queue.

**Provenance is a label the writer chooses.** `author` (`human`, `ai`,
`human+ai`) and `authority` (`declared`, `observed`, `imported`, `inferred`)
are arguments on `gnosys_add_structured` (`src/index.ts:1165-1170`). The only
reader that filters on `authority` is the `gnosys_lens` view a caller asks for
(`src/index.ts:2001`). Confidence is a float that ranks: federated search
multiplies it into the score (`src/lib/federated.ts:166-167`) and wildcard
recall orders by it (`src/lib/db.ts:1706-1716`).

**A memory stops being current in three ways.** A writer links it with
`supersedes` or `superseded_by`; `applySupersession` sets the predecessor to
`superseded`, refuses a target in another scope or project unless
`allowCrossScope` is passed, and walks the chain to refuse a cycle
(`src/lib/supersession.ts:10-80`). A writer sets `status` to `archived` or
`completed` through `gnosys_update` (`src/lib/dbWrite.ts:24`). Or
`maintain` with `autoApply` asks an LLM to merge a duplicate pair, writes the
merge, and supersedes both sources (`src/lib/maintenance.ts:465-475`).

The agent holds every one of those verbs, and `gnosys_update` with
`superseded_by: ""` unlinks a superseded memory and returns it to `active`
(`src/lib/supersession.ts:39-44`, `:59-63`). What it cannot do is delete:
`src/index.ts:100` marks the MCP process as an agent surface, and
`assertMemoryDeletionAllowed` refuses there before any other check
(`src/lib/memoryDeleteGuard.ts:71-76`).

**Superseded is withheld from recall and shown in search.** Query recall and
wildcard recall both drop it (`src/lib/recall.ts:291`, `src/lib/db.ts:1706-1716`). The search
tools default to `activeOnly: false` and return it labelled, after its
replacement (`src/lib/searchStatus.ts:1-15`, `:24-46`). Archived rows are
excluded from wildcard recall and included, marked `[ARCHIVED]`, in query
recall after the live hits, up to the limit (`src/lib/recall.ts:266-305`,
`:350-356`).

```mermaid
%% caption: Gnosys retires a memory by link or status and reserves deletion for a person at a terminal; which projects a read sees depends on whether the caller named one
flowchart TD
  write["Agent or CLI write<br/>status active"]
  write --> active["Active row<br/>project, user or global"]
  active -->|"supersedes link,<br/>update, LLM merge"| sup["superseded<br/>superseded_by set"]
  active -->|"update or<br/>maintain autoApply"| arch["archived"]
  active -->|"person types the id<br/>at a terminal"| del["Row deleted<br/>refused on MCP, sandbox"]
  sup -->|"unlink with<br/>superseded_by empty"| active
  del ~~~ reads
  reads{"Which read?"}
  reads -->|"tool given a<br/>registered projectRoot"| scoped["project_id = ?<br/>plus user, global"]
  reads -->|"tool without one,<br/>prompt hook, resource"| all["Every project"]
  scoped --> out["Recall drops superseded;<br/>search labels it"]
  all --> out
```

## 3. Architecture

Gnosys ships as one npm package with two binaries, `gnosys` and `gnosys-mcp`
(`package.json`). The store is `node:sqlite`, so it needs Node 22.16 or 24 and
no native module (`src/lib/db.ts:17-23`). Inserts, updates and deletes keep
`memories_fts` in step through three triggers (`src/lib/db.ts:397-414`).
Embeddings live in a BLOB column of `memories` and are compared by brute-force
cosine in process (`src/lib/dbSearch.ts:162-199`). They come from an optional
`@huggingface/transformers` model or an embedding API.

Five entry points open the database:

- The MCP server, over stdio or Streamable HTTP. On a non-loopback address it
  refuses to start without a bearer token (`src/lib/mcpHttp.ts:121-131`).
- The CLI.
- The Claude Code hook command, a short-lived process per prompt.
- A sandbox socket server that hosts the Dream scheduler
  (`src/sandbox/server.ts:102`, `:711-714`).
- Multi-machine sync, either a legacy NAS mirror (`src/lib/remote.ts:1-15`) or
  the v13 master and client roles with JSON staging and snapshots.

### Deployment and ergonomics

`npm install -g gnosys` and `gnosys setup` are the install path. Storing a
memory needs no API key: `gnosys_add_structured` makes no LLM call
(`src/index.ts:1151-1153`). The LLM is needed for freeform add, `gnosys_ask`,
Dream critique and relationships, and maintain merges. The store is one SQLite
file, readable with any SQLite client, and `gnosys export` regenerates an
Obsidian vault from it. The HTTP topology puts one brain on one host for several
machines. The documentation warns against placing the database on SMB or NFS.

## 4. Essential Implementation Paths

**Capture.** `gnosys_add_structured` resolves the write scope, refusing a
project write when no project identity is reachable (`src/index.ts:585-608`).
It then writes the row and any supersession in one transaction, audits, and
rebuilds the in-memory search index (`src/index.ts:1174-1245`).
`syncMemoryToDb` maps frontmatter to a row and queues an embedding
(`src/lib/dbWrite.ts:39-84`). `insertMemory` is `INSERT OR REPLACE`
(`src/lib/db.ts:1104-1129`). `gnosys_add` returns an error unless
`GNOSYS_ALLOW_FREEFORM_ADD=1` (`src/index.ts:1014-1036`).

**Update and correction.** `gnosys_update` builds an update object from its
arguments and calls `syncUpdateToDb` (`src/index.ts:1556-1645`). That function
replaces `content`, recomputes the hash and applies supersession in one
transaction (`src/lib/dbWrite.ts:89-145`). The link logic is
`src/lib/supersession.ts:10-80`.

**Retrieval.** `searchFts` and `discoverFts` run an AND query, then OR, with
an optional status filter and the visibility clause (`src/lib/db.ts:1416-1557`).
`GnosysDbSearch.hybridSearch` fuses keyword and semantic legs with RRF and
appends archived keyword hits when short (`src/lib/dbSearch.ts:76-122`,
`:204-249`). `federatedSearch` scores across scopes with boosts
(`src/lib/federated.ts:91-211`).

**Injection.** `runRecallHookCommand` reads the hook event, takes the prompt
as the query or `*` at session start, and writes the `<gnosys-recall>` block to
stdout (`src/lib/recallHookCommand.ts:68-97`). `recallFromDb` serves both the
query and the wildcard case (`src/lib/recall.ts:209-337`).

**Delete.** `GnosysDB.deleteMemory` calls `assertMemoryDeletionAllowed` first
(`src/lib/db.ts:1228-1233`). The CLI commands that delete call
`confirmMemoryDeletion`, which prompts on a TTY and grants a one-shot pass per
target (`src/lib/memoryDeleteGuard.ts:94-116`): `pref delete`, `import project
--strategy replace` and `restore`.

**Background.** `GnosysDreamEngine.dream` runs decay, embedding health,
critique, summaries and relationships (`src/lib/dream.ts:420-788`).
`DreamScheduler.checkIdle` starts a run after `idleMinutes` (default 10) of
inactivity and resets the timer afterwards (`src/lib/dream.ts:1428-1463`).
`GnosysMaintenanceEngine.maintain` defaults to a dry run
(`src/lib/maintenance.ts:117-118`).

**Schema.** `src/lib/db.ts:190-393`, with migrations to schema version 5 in
the same file.

## 5. Memory Data Model

`memories` carries the content, the labels, `confidence`, `reinforcement_count`,
`last_reinforced`, `status`, `tier`, `supersedes`, `superseded_by`, `created`,
`modified`, the embedding, source fields, an inline attachment, `project_id` and
`scope` (`src/lib/db.ts:209-238`). `scope` has a `CHECK` constraint. `status`
does not, and the update tool's schema limits it to four values
(`src/lib/dbWrite.ts:24`).

Time is `created` and `modified`. Some writers stamp them as a date
(`src/lib/dbWrite.ts:71-72`, `:151-158`, `:184-210`) and `syncUpdateToDb` as a full
timestamp (`src/lib/dbWrite.ts:129`). Nothing records when a fact held apart
from when it was written.

`relationships` holds typed edges, `contradicts` among them. The sandbox's
reflect writes one on a failed outcome, Dream's relationship discovery may
propose one, and `gnosys_traverse` walks them (`src/sandbox/server.ts:505-513`,
`src/lib/dream.ts:141`, `src/index.ts:4066-4071`). No read path excludes a
memory because it is contradicted. `summaries` holds category summaries and Dream review
suggestions keyed by scope (`src/lib/db.ts:268-276`, `src/lib/dream.ts:875-885`).

`audit_log` is an `INTEGER PRIMARY KEY AUTOINCREMENT` table of operation,
memory id, JSON details, duration and trace id (`src/lib/db.ts:279-287`). The
only writer is an `INSERT` in `logAudit` (`src/lib/db.ts:1627-1634`). No
statement in the tree updates or deletes it.

## 6. Retrieval Mechanics

Keyword search uses an FTS5 `porter unicode61` index over id, title, category,
tags, relevance, content and summary (`src/lib/db.ts:195-206`). `discoverFts`
first matches the metadata columns, then all columns, then OR, so long queries
still return something (`src/lib/db.ts:1537-1557`). Hybrid fuses the two legs
at `RRF_K = 60` (`src/lib/dbSearch.ts:204-249`). Without stored embeddings it
falls back to keyword and says so in the tool result.

Search returns history by default. With `activeOnly` false, a superseded hit
pulls its replacement into the candidates and `rankReplacements` puts the
replacement first (`src/lib/searchStatus.ts:25-45`). Each line carries
`[superseded; date; superseded by id]`. The tests pin that ordering across
hybrid and keyword fallback (`src/test/hybrid-fallback-supersession.test.ts:49-84`).

Recall is the injected path. The query form takes twice the limit from
`discoverFts` with superseded rows excluded and normalises FTS rank to 0.3 to
1.0 (`src/lib/recall.ts:68-80`, `:266-305`). In aggressive mode, the default,
the top three are kept regardless of score and the rest must reach
`minRelevance` 0.4 (`src/lib/recall.ts:350-356`). The hook caps output at 8,000
characters (`src/lib/recallHookCommand.ts:31`). A short prompt with weak FTS
matches still injects three memories.

The project boundary is a parameter. With a registered `projectRoot`,
`projectReadVisibility` returns the project id and every read appends the
clause at `src/lib/db.ts:142-151`. Without one, `resolveToolContext` sets the
boundary to `all` even when the server's write target belongs to a project
(`src/index.ts:500-527`). The tool descriptions state it: *"omit it to search
all projects"* (`src/index.ts:613`).

## 7. Write Mechanics

Writes are hot-path and synchronous. `gnosys_add_structured` blocks only on
SQLite and on `reindexAllStores`, which clears the in-memory index and reloads
every active memory after each MCP write (`src/index.ts:2962-2978`). The FTS
mirror is current when the transaction commits. The embedding is queued 25 ms
later (`src/lib/embedQueue.ts:49-63`), so semantic recall of a new memory lags
by one embedding call.

There is no write-time deduplication. The structured add reports up to three
active overlaps in its reply and writes anyway (`src/index.ts:1241-1243`). An
edit replaces `content` in place (`src/lib/dbWrite.ts:124-133`). The earlier
text survives only if the writer chose to supersede rather than update.

### Operational cost

Dream is off by default (`src/lib/dream.ts:85`). When enabled through the
sandbox, it re-runs after every idle window. Each run reads every active
memory for the decay sweep and critique, and sends at most twelve LLM calls
(`src/lib/dream.ts:98`). The per-prompt hook is one FTS query and at most
8,000 characters appended at the user turn, after any cached prefix.

**Decay compounds on reinforced memories.** `decaySweep` multiplies the stored
confidence by `e^(-0.005 × days since last_reinforced)`
(`src/lib/dream.ts:797-823`). It writes the result back and stamps
`modified`, but `last_reinforced` does not move (`src/lib/dbWrite.ts:200-210`).
A memory never reinforced counts from `modified`, so its decay is incremental.
A reinforced one counts from the reinforcement on every run, so each run
applies the whole elapsed exponent again. Reinforcing a memory makes it decay
faster.

## 8. Agent Integration

`gnosys init` writes Claude Code `SessionStart` and `UserPromptSubmit` hooks
that run `gnosys recall-hook` (`src/lib/projectIdentity.ts:266-330`). The hook
event carries a `cwd` field, which `HookEvent` declares and nothing reads
(`src/lib/recallHookCommand.ts:19-26`). The hook calls `recall` with no
visibility (`src/lib/recallHookCommand.ts:79-84`). `gnosys init` rewrites an
older hook in place, one that passed `--projectRoot "$CLAUDE_PROJECT_DIR"` to
options the test calls *"options that never existed"*. The test asserts the
rewritten hook carries no `--projectRoot` (`src/test/recall-hook.test.ts:76-106`).

The MCP surface starts on the `core` tier of 14 tools, and
`gnosys_toolset` lets the agent enable `standard` or `full` itself
(`src/index.ts:240-290`, `README.md` toolset table). Every tool, maintenance with `autoApply` and conflict
resolution included, is reachable by the agent. The descriptions steer it:
`gnosys_remote_resolve` asks the agent to present both versions to the user
first (`src/index.ts:3677-3679`).

## 9. Reliability, Safety, and Trust

**Deletion is the one human-only act.** `markAgentSurface("mcp")` runs at
module load (`src/index.ts:100`) and the sandbox makes the same call
(`src/sandbox/server.ts:672`). After that, `assertMemoryDeletionAllowed` throws
before it looks at grants or the override. Outside those processes a delete
needs the typed id at a TTY or `GNOSYS_ALLOW_MEMORY_DELETE=1` in the process
environment (`src/lib/memoryDeleteGuard.ts:63-76`). The variable is not read
from `.env` files, which `docs/memory-deletion.md` says an agent can write. An
agent with a shell tool can still set it on a CLI command. The guard covers
the verb and not its effect: superseding or archiving removes a memory from
recall just as surely, and the agent holds both.

**`scope_enforced`: awarded, with the automatic path outside it.** The
mechanism is in the evidence record. The limit is that the reads which happen
without the agent asking, the hook on every prompt and the recall resource,
carry no predicate. The sandbox's recall uses the project as a ranking boost
(`src/sandbox/server.ts:180-190`). The design calls the unscoped view the
whole brain and tests it (`src/test/mcp-project-root-visibility.test.ts:140-143`).
For one person's projects that is a relevance cost, not a breach.

**`negative_eval`: awarded.** The cases are populated and exact. In
`mcp-project-root-visibility.test.ts`, p2's note is seeded as the strongest
BM25 match so a leak would rank first, and the server under test is the built
`dist/index.js` (`src/test/mcp-project-root-visibility.test.ts:95-138`).

**`audit_log`: withheld.** The table is append-only, and the MCP write tools
record `write`, `reinforce`, `maintain` and `dearchive` (`src/index.ts:1237`,
`:1344`, `:1641`, `:2640`, `:2707`). Several paths that change memories write nothing
to it:

- the CLI's `add`, `add-structured` and `update` (`src/lib/addStructuredCommand.ts:43`, `src/lib/updateCommand.ts:68`);
- the sandbox socket's add, reinforce and reflect (`src/sandbox/server.ts:151`, `:242`, `:454`);
- Dream's per-memory decay;
- maintain's merges, which reach `audit_log` only as a run count on the MCP path and otherwise go to a JSONL file (`src/lib/maintenance.ts:251`);
- attachments and preferences (`src/lib/attachments.ts:280`, `src/lib/preferences.ts:81`).

The update record keeps the names of changed fields, not their values
(`src/index.ts:1641`), so the table cannot say what a memory said before.

**`trust_state`: withheld.** `status` records replacement and lifecycle, and
recall filters on it. Nothing holds a memory as unverified or doubted, and
the agent that superseded a memory can unlink it again. `authority` is
caller-set and read only by a lens; `confidence` ranks.

**`human_review`: withheld.** No memory waits for anyone. Dream's critique
writes suggestions into `summaries` and the memories keep serving
(`src/lib/dream.ts:826-880`). The delete prompt guards removal, not admission.

**`tombstone` and `bitemporal`: withheld.** Nothing records a rejected value,
and there is no validity time.

**Legacy NAS sync can skip writes.** `push` selects rows whose `modified` is
greater than `remote_last_synced_at` as strings (`src/lib/remote.ts:504-507`).
That value is a full ISO timestamp (`src/lib/remote.ts:747`). Add, archive and
decay stamp a bare date. `"2026-12-07"` sorts before `"2026-12-07T09:00:00Z"`,
so a memory added later on the day of a sync is not selected then or after,
until a timestamped update. The replay queue `pending_sync` is read at
`src/lib/remote.ts:584` and written by `enqueuePendingSync`, which has no
caller (`src/lib/db.ts:1909-1913`). The v13 master and client path was not
traced.

**Injection.** ADR-0010 accepts prompt injection as a bounded risk and relies
on provenance labels and SSRF guards (`docs/adr/0010-prompt-injection-threat-model.md`).
The labels are caller-set, so an agent that read hostile text can store it as
`author: human`, `authority: declared`.

## 10. Tests, Evals, and Benchmarks

The suite is large and specific: 262 test files, many named after a dated bug.
Memory-relevant ones cover project visibility through the built server and the
DB class, supersession ordering and labels, current-only recall, the delete
guard on every deleting command and on both agent surfaces
(`src/test/memory-delete-guard.test.ts:79-307`), FTS adversarial input, and a
golden top-three ranking set over a 50-memory fixture with a hash embedder
(`src/test/search-golden.test.ts`). The harness sets the delete override for
every test, and the guard tests strip it.

Three behaviours in sections 7 and 9 have no test: two Dream runs on a
reinforced memory, a legacy push after a same-day add, and project scope on
the hook. The hook test asserts the opposite of scope, that the project
argument is gone. No paper is cited, and no retrieval benchmark result is
committed. The golden set pins ranking stability, not quality.

## 11. For Your Own Build

### Steal

- **Put the delete check in the storage method, keyed on the process.** A
  process that serves agents marks itself once at load, and the row delete
  refuses there before reading any override.
- **Carry scope into derived links.** A superseded hit pulls in its
  replacement; check the replacement against the same boundary and drop only
  its id.
- **Seed the leak as the best match.** A scope test where the forbidden row
  ranks first fails loudly if the predicate goes, even under a score cutoff.
- **Rank the replacement before the replaced, and label both,** rather than
  hiding history from search.

### Avoid

- **A per-prompt injection with less scope than the tools.** The automatic
  read is the one nobody reviews; it should carry the narrowest boundary, not
  the widest.
- **Decaying from a stored value against a fixed anchor.** Either decay from
  the base value or move the anchor when you write the decayed one.
- **An audit hook per caller.** Put the audit write in the storage method
  every writer reaches, or several writers will skip it.
- **Comparing timestamps of mixed precision as strings.**

### Fit

Gnosys suits one developer who wants one memory across many repositories and
machines and is content for the agent to manage it. The delete rule is the
only line the agent cannot cross, and it is a good one. Anyone who needs a
project's memories kept out of another project's prompts should pass a
project on every read and replace the hook. Anyone who needs to reconstruct
what a memory said before an edit should look elsewhere. Teams sharing one
brain over HTTP share one undifferentiated store under one token.

## 12. Open Questions

- Is the unscoped hook a deliberate choice for the whole-brain view, or a side
  effect of replacing a hook whose options never existed? The hook event
  already carries `cwd`.
- Does the v13 sync path compare `modified` the same way as the legacy push?
- Is decay meant to compound after a reinforcement?
- Should a merge by `maintain` stamp `author: human+ai` when no person saw
  it (`src/lib/maintenance.ts:450`)?

## Appendix: File Index

- **Storage and schema:** `src/lib/db.ts` (`SCHEMA_SQL`, `insertMemory`,
  `updateMemory`, `deleteMemory`, `logAudit`, `visibilitySql`).
- **Write path:** `src/index.ts` (`gnosys_add_structured`, `gnosys_update`,
  `resolveWriteScope`), `src/lib/dbWrite.ts`, `src/lib/supersession.ts`.
- **Retrieval:** `src/lib/db.ts` (`searchFts`, `discoverFts`,
  `getTopRecallMemories`), `src/lib/dbSearch.ts`, `src/lib/hybridSearch.ts`,
  `src/lib/federated.ts`, `src/lib/searchStatus.ts`.
- **Injection:** `src/lib/recall.ts`, `src/lib/recallHookCommand.ts`,
  `src/lib/projectIdentity.ts`, `src/index.ts` (`gnosys://recall`).
- **Delete guard:** `src/lib/memoryDeleteGuard.ts`, `docs/memory-deletion.md`.
- **Background:** `src/lib/dream.ts`, `src/lib/maintenance.ts`,
  `src/sandbox/server.ts`.
- **Sync:** `src/lib/remote.ts` (legacy push and pull only).
- **Tests:** `src/test/db-project-visibility-replacements.test.ts`,
  `mcp-project-root-visibility.test.ts`, `recall-excludes-superseded.test.ts`,
  `recall-wildcard.test.ts`, `hybrid-fallback-supersession.test.ts`,
  `memory-delete-guard.test.ts`, `recall-hook.test.ts`.

Not read: the setup wizard (`src/lib/setup.ts`, 3,571 lines, and
`src/lib/setup/`), the web knowledge base (`webIngest.ts`, `webIndex.ts`,
`staticSearch.ts`), multimodal ingestion, the v13 staging, ingest and snapshot
modules, the portfolio and dashboard, and `extensions/vscode`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E "enqueuePendingSync" -- .` — the definition at `src/lib/db.ts:1909` only.
- `git grep -n -i -E "(delete from|update|drop table)[[:space:]]+audit_log" -- .` — no match; control `git grep -c -i -E "insert into audit_log" -- src/lib/db.ts` — 1.
- `git grep -n -E "audit" -- src/lib/updateCommand.ts src/lib/addCommand.ts src/lib/addStructuredCommand.ts src/lib/attachments.ts src/lib/preferences.ts src/sandbox/server.ts` — no match; control `git grep -c -E "auditToDb" -- src/index.ts` — 11.
- `git grep -n -i -E "valid_from|valid_until|valid_to|invalid_at|validFrom" -- src` — no match; control `git grep -c -E "last_reinforced" -- src/lib/db.ts` — 6.
- `git grep -n -i -E "tombstone|rejected_values|blocklist|denylist" -- src` — no match; control `git grep -c -i "superseded" -- src/lib/supersession.ts` — 11.
- `git grep -n -E "visibility|projectRoot" -- src/lib/recallHookCommand.ts` — no match; control `git grep -c -E "visibility" -- src/lib/recall.ts` — 6.
- `git grep -n -i -E "pending_review|needs_review|approv(e|ed|al)" -- src/lib src/index.ts src/sandbox src/cli` — tag-registry proposals, setup comments and portfolio prompt text; no memory approval.
- `grep -n "cwd" src/lib/recallHookCommand.ts` — the `HookEvent` field declaration at line 25 only.
- `git grep -n "contradicts" -- src ':!src/test'` — two tool descriptions in `src/index.ts`, the Dream relationship enum and prompt, and two writes in `src/sandbox/server.ts`; none is a read filter.

## History

**2026-12-15** — [`d1c8f9bd1d9b3cbf7e697df3ec331061ea07e874`](https://github.com/proticom/gnosys/commit/d1c8f9bd1d9b3cbf7e697df3ec331061ea07e874) — first report, at the commit dated 7 December 2026 (package version 7.0.1). Two marks, `scope_enforced` and `negative_eval`, with the unscoped hook as the limit of the first ([section 9](#9-reliability-safety-and-trust)). Screened before reading: no auto-run surface, two build-time scripts in `package.json`, one unpinned surface, nothing inside the cooldown. Read with `git grep` and `sed`; nothing installed, built or run.

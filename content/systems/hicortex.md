---
title: "Hicortex"
eyebrow: "A shared memory daemon for a fleet of coding agents that rewrites its own corrections overnight"
description: "A local Node daemon that distils every coding agent's sessions nightly into one SQLite memory, gated by private spaces and self-corrected by a model."
root: ../..
page_kind: system
source_name: "gamaze-labs/hicortex"
source_url: https://github.com/gamaze-labs/hicortex
archive_name: ""
revision: 7e48e2ad62b2a49a1ad34a0b66237ef382f83799
revision_url: https://github.com/gamaze-labs/hicortex/commit/7e48e2ad62b2a49a1ad34a0b66237ef382f83799
analyzed_at: 2026-12-15
licence: "Hicortex License 1.0 in LICENSE (Aironic Ventures Ltd, Finland), with EDITION-TERMS.md v1.3; source-available, for your own and your company's internal use only; no rider against analysis"
size: "64,689 lines of TypeScript in 120 files under packages/hicortex/src; the memory core is db.ts (1,120), storage.ts (1,070), retrieval.ts (1,481), reconsolidation.ts (2,315), consolidate.ts (2,470), dedup.ts (1,212), spaces.ts (586) and mcp-server.ts (4,007); 5,851 more lines in the Hermes, Pi and OpenCode clients and the one test file"
activity: "50 commits from 6 April to 11 December 2026, 46 by Mattias H, two by Hicortex Dev and two by mha33; release commits mirrored from a private repository; package version 0.30.1"
tests: "One file in the tree, hermes-plugin/test_provider.py (1,553 lines), which drives the Hermes client against fakes; the README says the project's suite is not public, and package.json's eval scripts point at a src/eval the tree does not hold"
capabilities: "scope_enforced"
capability_evidence:
  scope_enforced: "space stamp on memories.privacy, every agent-facing read | packages/hicortex/src/spaces.ts:545-551, packages/hicortex/src/retrieval.ts:1129-1130, :1177, :1185, :1237, :1348, :1416, :1462, packages/hicortex/src/storage.ts:975-998, packages/hicortex/src/recall-index.ts:837-844 | isVisiblePrivacy admits the shared pool and the requester's space ids and nothing else, applied at candidate-build time on the vector, FTS, graph pull-in and supersession-walk channels of retrieve and searchRecent, as a SQL predicate in getLessons, and before strengthening in handleMemoryGet. Limits: the requester's spaces come from an agent name the caller sends, the basename of the working directory on the Claude Code hook; the MCP tools send none and read the shared pool only; project is a ranking affinity and a similarity fence, not a filter; the one committed test of the gate drives a fake server that returns nothing by construction | none"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A distilled one-line-subject entry typed knowledge, experience, decisions or learnings, with project, space, source agent, machine and session segment; plus a hand-edited Markdown identity layer injected every session"
  storage: "One SQLite file at ~/.hicortex/hicortex.db with FTS5 and a sqlite-vec table of 384-dimension bge-small-en vectors; sidecar tables for links, tags, rewrite history, merge log, recall telemetry and the distillation queue"
  retrieval: "Per prompt, a hook posts the prompt to the daemon; vector and BM25 lists are fused by reciprocal rank, extended two hops over links, scored on strength, recency, links and project affinity, and the top five titles are injected; full text is fetched by id"
  write: "Clients read harness transcripts nightly and post segments; the daemon redacts and queues them, and a nightly LLM pass distils entries, scores importance, reflects learnings, links, resolves corrections and merges duplicates. Agents can also ingest, update and delete directly"
  update_delete: "A nightly verdict rewrites a corrected fact in place with a previously-believed footer and a history row, or marks the old one retracted or superseded; near-duplicates are absorbed; delete is a hard delete from tools, a 90-day decay prune and a 10,000-row cap"
  scoping: "Spaces are a stamp on every row derived at intake from folder patterns, agent roster or a marker key; reads admit the shared pool plus the requester's spaces; project is a soft boost and a cross-project similarity bar"
  integration: "MCP over HTTP and SSE with eleven tools, Claude Code UserPromptSubmit and SessionStart hooks, plugins for Hermes, OpenClaw, Pi and OpenCode, standing instructions for Claude Desktop, and a web console"
  background: "A launchd or systemd nightly job captures, drains the queue, then runs importance, reflection, domains, links, reconsolidation, decay, promotion and cap eviction under an LLM-call budget and a deadline"
  trust: "Statuses superseded and retracted halve a score; only superseded chains are walked to their newest member; absorbed rows lose their index entries; conflicts are a link only; no review state and nothing a person must approve"
  strengths: "One space predicate on every retrieval channel including graph and supersession walks, with consolidation that never mixes spaces; in-place correction with an auditable, newest-first rollback; exposure kept apart from use in the strength model"
  risks: "A retracted memory stays in recall at half score and the learnings block reads no status at all; the agent holds delete and an unreviewed corrects mark; deletion leaves no marker, so a recapture can re-distil a deleted segment; no public test of any memory path"
---

## 1. Executive Summary

Hicortex is a local Node daemon that gives every coding agent on a machine, or
a fleet of machines, one SQLite memory. Clients read Claude Code, Hermes,
OpenClaw, Pi and OpenCode transcripts nightly and post them. A configured LLM
distils them into typed one-line entries. A per-prompt hook pushes the top five
matching titles into context with no model call. The notable part is the
nightly reconsolidation: a judge reads each new memory against its neighbours
and rewrites a corrected fact in place, with a dated footer, a history row and
a rollback. The weak part is that the epistemic states it writes mostly rank
rather than filter. A retracted memory keeps appearing at half score, and the
session-start learnings block reads no status at all.

The space model is the strongest code in the tree. A space id is stamped on
every row at intake, and one predicate admits the shared pool plus the
requester's spaces on the vector, full-text, graph and supersession-walk
channels. Every consolidation stage keeps spaces apart. What it rests on is an
agent name the caller sends: the working directory's basename on the Claude
Code hook. No test of any memory path is public.

**Licence.** *"You may not use the software as a part of a product or service
that you provide to others"*, paid or not, and you may not pass on or publish
any copy, modified or not (`LICENSE:17-19`). A reader can study and run this
code for themselves and their company and build nothing others use on it. The
limits of each edition are not in the tree: they are *"the ones shown in the
pricing section of our website"* and *"apply whether or not your copy of the
software enforces them"* (`EDITION-TERMS.md:7-9`). The grant invites test
contributions while code contributions are *"not accepted"*, and the test
suite is withheld (`CONTRIBUTING.md:9`, `:47`). Releases before 0.30.0 keep
their earlier licence. Because the licence bars publishing any copy, the atlas
holds no archive copy of this repository; the pinned commit is checkable only
upstream.

## 2. Mental Model

A memory is a distilled sentence about a session, tagged `[K]` knowledge,
`[E]` experience or `[D]` decisions, beginning with its subject so the title
line and the embedding carry the topic (`packages/hicortex/src/prompts.ts:219-300`).
A nightly reflection stage writes a fourth type, learnings. Raw transcripts are
not stored. A memory is treated as ground truth until something marks it.

The status column holds five values (`packages/hicortex/src/reconsolidation.ts:153`,
`packages/hicortex/src/db.ts:548-582`):

```text
NULL (active) --corrects, high confidence, fact-shaped--> corrected  (rewritten in place,
                                                                     footer, history row)
NULL --corrects, low confidence or not a fact---------> retracted   (score x 0.5)
NULL --supersedes---------------------------------------> superseded (score x 0.5,
                                                                     walked to newest)
NULL --merged as duplicate, or a correction absorbed----> absorbed   (no vector, no FTS)
any  --hicortex_delete, decay below 0.01, cap eviction--> row deleted
conflicts: a link on both sides, no status change
```

Three actors move a memory. The nightly judge does, with its rewrite gated at
confidence 0.80 and only for knowledge rows
(`packages/hicortex/src/reconsolidation.ts:1517-1534`). The agent does, through
`hicortex_ingest` with `corrects` or `supersedes`, which marks the target at once
and with no model (`:592-607`), and through `hicortex_update` and
`hicortex_delete`. A person does through the `hicortex history --rollback` CLI
and the console. Nothing waits for any of them.

A corrected memory carries its past in its own text: *"previously believed …
until {date}"* is appended to the rewrite (`:505-508`). That footer is indexed
and embedded with the new value, and it is the only place a validity end is
recorded.

```mermaid
%% caption: Hicortex's nightly judge rewrites a corrected fact in place and leaves a weaker correction as a ranking penalty; only supersession is walked at read time
flowchart TD
  cap["Client reads transcripts<br/>posts a segment nightly"]
  cap --> red["/distill: redact,<br/>stamp space, queue"]
  red --> dist["Nightly drain:<br/>LLM distils entries"]
  dist --> judge{"Reconsolidation verdict<br/>per new memory"}
  judge -->|"corrects, conf 0.80+,<br/>knowledge row"| rw["Rewrite old row in place<br/>+ previously-believed footer<br/>+ memory_history row"]
  judge -->|"corrects, weaker<br/>or not a fact"| ret["Old row: retracted<br/>corrected_by link"]
  judge -->|"supersedes"| sup["Old row: superseded<br/>superseded_by link"]
  judge -->|"merge"| abs["Loser absorbed:<br/>vector and FTS dropped<br/>dedup_log row"]
  judge -->|"conflicts"| conf["Link only,<br/>both stay live"]
  rw ~~~ read
  read["Prompt hook: space gate<br/>then vector + BM25 + links"]
  read --> score["Score; superseded and<br/>retracted x 0.5"]
  score --> walk{"Belief walk<br/>superseded_by only"}
  walk -->|"superseded"| term["Replaced in its slot<br/>by chain's newest"]
  walk -->|"retracted"| stays["Stays in top five<br/>at half score"]
  term ~~~ les
  les["SessionStart learnings:<br/>type, date, space;<br/>no status read"]
```

## 3. Architecture

One npm package, `@gamaze/hicortex`, holds the daemon, the CLI and the client
hooks. The daemon is an Express server on port 8787
(`packages/hicortex/src/server-defaults.ts:9`) serving MCP over SSE, a REST
API, a console at `/dashboard` and a graph view at `/viz`. All routes sit
behind one bearer-token middleware, with a localhost bypass that self-hosted
`init` turns on by writing a marker file
(`packages/hicortex/src/mcp-server.ts:2403`,
`packages/hicortex/src/localhost-bypass.ts:1-21`).

Storage is one SQLite file with WAL, an FTS5 table kept by triggers and a
`vec0` table of 384-dimension vectors from `bge-small-en-v1.5` run on CPU
through ONNX (`packages/hicortex/src/db.ts:97-178`,
`packages/hicortex/src/embedder.ts:13-14`). Thirty migrations add sidecar
tables: `memory_links`, `memory_tags`, `memory_history`, `dedup_log`,
`distill_queue`, recall telemetry and verdicts, capture pauses and observed
agents (`packages/hicortex/src/db.ts:243-1018`).

Multi-machine installs point thin clients at one server. A client keeps no
database and no model and runs a capture-only nightly. The server holds the
distillation queue and runs consolidation.

### Deployment and ergonomics

`npx @gamaze/hicortex init` detects harnesses, picks one LLM (Ollama, the
Claude CLI or an OpenAI-compatible key), installs a launchd or systemd unit and
registers hooks and MCP tools. Storing a memory through the capture path needs
the LLM, local or remote; recall needs only the embedder. Fully offline works
with Ollama. The store is a SQLite file readable with any client, and the
console lists, merges and rolls back. A keyless install is limited to the
shared space; more spaces need a licence key checked locally against a lease
(`packages/hicortex/src/editions.ts:1-30`).

## 4. Essential Implementation Paths

- **Capture.** `capture.ts` and five transcript readers send segments keyed
  `{session}#{start-end}` to `POST /distill`. The handler redacts secrets, with
  e-mail and phone patterns added outside the shared space, and skips a segment
  whose rows already exist in `memories` or `dedup_log`
  (`packages/hicortex/src/distill-handler.ts:373-427`,
  `packages/hicortex/src/dedup.ts:1176-1212`). It queues the rest.
- **Distillation.** The nightly drain runs `prompts.distillation` over each
  queued segment and parses tagged bullets into rows through `insertMemory`,
  which stamps `created_at` from the session date and `ingested_at` from the
  clock (`packages/hicortex/src/storage.ts:101-163`).
- **Space stamp.** `deriveIntakeSpace` picks the first space whose path
  patterns match the workspace, then the first whose members include the
  source agent, then a validated marker key, else `standard`
  (`packages/hicortex/src/classification.ts:347-367`).
- **Consolidation.** `consolidate.ts` runs promotion and cap eviction, then
  importance, reflection, domains, links, reconsolidation and decay prune,
  skipping archived spaces throughout (`packages/hicortex/src/consolidate.ts:2160-2440`).
- **Reconsolidation.** `stageReconsolidation`
  (`packages/hicortex/src/reconsolidation.ts:959`) pairs each new memory with
  same-space neighbours at cosine 0.75 to 0.92, plus FTS hits a "scout" call
  finds for correction-shaped memories, and asks one verdict per pair. A merge
  at 0.92 or above is deterministic and runs last. `applyRewriteGroup` writes
  the history row, content, status, vector and links in one transaction
  (`:2035-2110`). `rollbackHistoryRow` reverses the newest row and records its
  own (`:2139-2233`).
- **Retrieval.** `retrieve` (`packages/hicortex/src/retrieval.ts:1056-1381`)
  and `searchRecent` (`:1384-1481`); `handleRecallIndex` builds the pushed
  block (`packages/hicortex/src/recall-index.ts:513-783`).
- **Learnings.** `GET /learnings` returns `getLessons` over 30 days plus a
  project index, rendered by the SessionStart hook
  (`packages/hicortex/src/mcp-server.ts:2478-2518`,
  `packages/hicortex/src/learnings-identity.ts:240-262`).
- **Tools.** Eleven MCP tools at `packages/hicortex/src/mcp-server.ts:385-832`,
  with `hicortex_learnings` and its alias `hicortex_lessons`.
- **Tests.** `hermes-plugin/test_provider.py` only.

## 5. Memory Data Model

```text
memories(id, content, base_strength, last_accessed, access_count, shown_count,
         corroboration_count, created_at, ingested_at, updated_at,
         source_agent, source_agent_id, source_session, source_machine,
         project, domain, privacy (space id), workspace_path,
         memory_type, status, importance_scored_at, promotion_last_count)
memory_links(source_id, target_id, relationship, strength, created_at)
memory_history(memory_id, old_content, new_content, prev_status, new_status,
               triggers_json, evidence_id, confidence, cause, created_at)
dedup_log(loser_id, canonical_id, source_session, content_head, merged_at)
```

The `privacy` column is the space id, despite its name: `standard` is the
shared pool, `confidential` is reserved, and any other value is a configured
space (`packages/hicortex/src/spaces.ts:473-479`). An id no configured space
claims is invisible to everyone. An unattributed delivery is stamped
`standard`, so a folder that matches no rule lands in the pool every agent
reads.

Time is `created_at`, the session's date, beside `ingested_at`. Neither is a
validity interval. Supersession is a link plus a status; correction overwrites
`content`, and the old text survives in `memory_history` and the footer.
`memory_history` records content rewrites only, by its own schema comment
(`packages/hicortex/src/db.ts:552-562`). Marks, agent edits and deletions write
no row there.

Strength is a 365-day half-life on `last_accessed`
(`packages/hicortex/src/calibration.ts:37`). Being shown in the pushed index
bumps `shown_count` and not the use clock; a fetch through `hicortex_get` is
use (`packages/hicortex/src/storage.ts:329-346`).

## 6. Retrieval Mechanics

`retrieve` embeds the query, takes three times the limit from sqlite-vec and
from fielded BM25, and filters both through the space predicate before fusion
(`packages/hicortex/src/retrieval.ts:1155-1185`). It fuses by weighted
reciprocal rank, pulls in neighbours up to two link hops away under the same
predicate (`:1218-1240`), and scores strength, recency, link degree, channel
agreement and project affinity. Two of the top slots go to never-accessed
candidates. A superseded or retracted row is multiplied by 0.5 (`:883`).

The belief walk then replaces a superseded top-k entry in its slot with the
newest memory on its `superseded_by` chain, or drops it if that memory is
already shown (`:502-582`). The walk follows `superseded_by` only. A retracted
row has a `corrected_by` link and is not walked, so it stays in the results at
half its score.

The pushed index runs this once or twice per prompt, applies a cosine floor of
0.62 to vector-only hits, and raises the bar to 0.72 for a memory from another
project (`packages/hicortex/src/recall-index.ts:259-289`,
`packages/hicortex/src/calibration.ts:95`, `:116`). It shows five titles of up
to 100 characters under a header telling the agent that newer supersedes older
and to cite `FETCHED` or `SNIPPET` (`packages/hicortex/src/recall-index.ts:767-781`).
Per-session suppression keeps a title from being re-shown for some turns.

The learnings block reads `getLessons`, which filters on type, date, project
and space and not on status (`packages/hicortex/src/storage.ts:960-998`). A
learning that a merge absorbed, or a mark retracted, is served there at full
weight.

## 7. Write Mechanics

Capture is deferred. A session reaches recall the morning after, once the
client's nightly capture and the server's drain have both run. Nothing blocks
the agent: the per-prompt hook has a one-second timeout and prints nothing on
failure (`packages/hicortex/src/recall-hook-cli.ts:1-17`). `hicortex_ingest`
writes immediately with no model and is told to be used only for explicit
requests.

The nightly pass works on the day's new and unscored rows, not the whole store,
under a default budget of 5,000 LLM calls and a deadline that defers stages to
the next night. Cap eviction and promotion run every night without a model.

Deletion is hard. `deleteMemory` removes the row, links, tags and vector
(`packages/hicortex/src/storage.ts:348-358`). It is called by
`hicortex_delete`, `POST /delete`, the decay prune for rows older than 90 days
whose strength is below 0.01, and the cap eviction above 10,000 live rows
(`packages/hicortex/src/consolidate.ts:1621-1656`, `:1872-1970`). It writes no
marker. The capture precheck counts rows in `memories` and `dedup_log` for the
segment, so a deleted memory that was its segment's only row is re-distilled
on a `--recapture-window` run. Deletion also leaves the row's `memory_history`
text in place; only space deletion and the test-memory purge clear those
sidecars (`packages/hicortex/src/spaces-store.ts:210-264`).

The rewrite is the conflict handler. A `conflicts` verdict links the pair and
changes nothing else, and both merge paths refuse a linked pair
(`packages/hicortex/src/reconsolidation.ts:1500-1514`).

## 8. Agent Integration

On Claude Code, `init` installs a UserPromptSubmit hook that posts each prompt
to `/recall-index` and a SessionStart hook that resets the session's shown-set
and prints identity and learnings. Hermes, OpenClaw, Pi and OpenCode get
plugins doing the same. Claude Desktop and other instruction-capable clients
get the MCP initialize instructions only.

The agent holds eleven tools: search, get, recent, ingest, update, delete,
learnings and its alias, identity, index and graph. It can rewrite or delete
any shared memory and retract one by ingesting a `corrects` mark. The
standing identity is hand-edited Markdown, readable by the agent and written
through the console. Learnings are fenced as *recalled reference data*, never
standing instructions (`packages/hicortex/src/learnings-identity.ts:176-182`).

Adapting it to another harness means writing a transcript reader and a hook
that posts the prompt with an agent name; the five shipped readers are the
templates.

## 9. Reliability, Safety, and Trust

**The space gate is one predicate, applied before ranking.**
`isVisiblePrivacy` admits the shared pool and the requester's space ids
(`packages/hicortex/src/spaces.ts:545-551`). `retrieve` and `searchRecent`
apply it to every candidate before any top-k slot is spent, including graph
pull-ins and supersession-walk terminals
(`packages/hicortex/src/retrieval.ts:1177`, `:1185`, `:1237`, `:1348`,
`:1416`, `:1462`). `getLessons` puts it in SQL with parameterized ids
(`packages/hicortex/src/storage.ts:975-998`), and `handleMemoryGet` refuses
before strengthening (`packages/hicortex/src/recall-index.ts:837-844`). A
hidden id answers with the same text as a missing one on update and delete.
This earns `scope_enforced`.

**The boundary reaches consolidation.** Reflection splits its cohort by space
and runs each on that space's model (`packages/hicortex/src/consolidate.ts:885-895`).
Link discovery, reconsolidation neighbours and dedup clusters are same-space
only (`packages/hicortex/src/reconsolidation.ts:815-821`). That closes the gap
the rubric names for this mark, a summary that crosses a boundary the retriever
enforces.

**The key is self-asserted.** A request's spaces come from its `agent`
parameter, and the code says so: *"The `agent` self-asserts identity"*
(`packages/hicortex/src/mcp-server.ts:272-295`). The Claude Code hook sends
the basename of the working directory, so two folders with one name are one
member (`packages/hicortex/src/learnings-identity.ts:169-174`). One bearer
token covers the whole installation. The MCP tools carry no agent and read the
shared pool only (`packages/hicortex/src/mcp-server.ts:784-787`).

**`trust_state` is withheld: the epistemic states rank and the state that
filters is a merge.** `retracted` and `superseded` are discrete and
model-written, and both reach retrieval only as a 0.5 multiplier
(`packages/hicortex/src/retrieval.ts:432-452`, `:883`). The walk rescues
superseded rows and not retracted ones. `absorbed` does withhold a memory, by
deleting its vector and FTS rows (`packages/hicortex/src/storage.ts:386-391`).
It marks a row whose content lives on in another, a merge loser or a
correction folded into its target, not one the system disbelieves. Nothing
holds a memory back from the agent because it might be false.

**Correction is auditable for one writer.** The nightly rewrite records old and
new content, prior status, triggers, evidence id and minimum confidence, and
rollback is newest-first and itself recorded
(`packages/hicortex/src/reconsolidation.ts:2073-2108`, `:2139-2233`). The same
content change made by `hicortex_update` records nothing.

**Model-written state goes straight to recall.** A distilled entry is active on
insert. The distillation prompt asks for user-confirmed decisions only and
re-tags proposals as experience, which is a request to the model. Redaction
runs before the queue, so the inbox holds no unredacted text
(`packages/hicortex/src/distill-handler.ts:373-387`).

## 10. Tests, Evals, and Benchmarks

One test file is committed: `hermes-plugin/test_provider.py`, which stubs the
Hermes base class and drives the plugin against fake clients. It checks tool
names, prompt-block framing, agent-id forwarding, redirect refusal and token
redaction. Its one check of the space gate,
`test_rostered_profile_sees_confidential_rows_nonrostered_does_not`, builds the
outsider's fake client with `results=[]` and asserts the result is empty
(`hermes-plugin/test_provider.py:1145-1163`). It passes whatever the server
does, so it is not a `negative_eval`. I ran none of it.

The README and CONTRIBUTING say the project's suite is not part of the public
repository (`README.md:80`, `CONTRIBUTING.md:47`). `package.json` defines six
eval scripts over `dist/eval`, excludes `dist/eval` from the package, and no
`src/eval` is in the tree. Code comments cite a planted-pairs harness, a decay
baseline and an injectable eval clock. Their results cannot be checked here.
No paper is cited, and no benchmark result is committed.

Before trusting this, I would want: a populated test that a retracted memory is
absent from the pushed index; a recapture test after `hicortex_delete`; and a
real-server test that one agent's space stays out of another's search, graph
and learnings.

## 11. For Your Own Build

### Steal

- **One visibility predicate, applied at candidate build.** Filter before
  fusion and before the top-k cut, and apply it to every channel that can add a
  candidate, graph edges and supersession walks included.
- **Keep consolidation inside the boundary.** Cohort reflection, linking and
  merging by the same key that gates reads, with one model per pool.
- **Answer a hidden id as a missing one,** with the caller's own error text,
  before any side effect.
- **Separate exposure from use.** Count a pushed title as shown and only a
  fetch as use, so the decay clock is not reset by the ranker's own choices.
- **Make rollback newest-first and record the rollback,** so an undo can
  itself be undone.

### Avoid

- **A demotion multiplier as the response to a correction.** If the system has
  decided a memory is wrong, take it out of recall; walk every correction edge,
  not one relationship type.
- **A second read path that skips the status predicate.** Session-start blocks
  are the read every turn depends on.
- **Hard delete without a re-ingest marker** in a system that re-distils its
  inputs.
- **Writing the rejected value into the replacement's text.** It is indexed,
  embedded and recalled with the new value.

### Fit

This suits one developer, or a small team under one owner, running several
coding agents and wanting them to share decisions without curating anything.
It assumes a nightly LLM budget and an operator who reads the console. The
spaces model is real isolation against a cooperating client and none against a
client that names another agent. The licence rules out building anything for
others on it. Teams that need correction to be reviewable by a person, or a
deleted memory to stay deleted, should look elsewhere.

## 12. Open Questions

- Does the private suite assert that a retracted memory is absent from the
  pushed index, or only that it ranks lower?
- Is `getLessons` left without a status predicate on purpose, given that
  learnings can be merge losers?
- What do the planted-pairs and decay evals measure, and on what corpus?
- Does a `--recapture-window` run after a space deletion re-stamp the
  recaptured segments into the shared pool when the folder no longer matches?
- Is per-agent authentication planned, as the visibility comment's *"per-agent
  tokens are the known future fix"* suggests?

## Appendix: File Index

- **Storage and schema:** `packages/hicortex/src/db.ts`, `storage.ts`,
  `spaces-store.ts`, `types.ts`.
- **Write path:** `capture.ts`, the transcript readers, `distill-handler.ts`,
  `distill-queue.ts`, `distiller.ts`, `prompts.ts`, `classification.ts`,
  `redact.ts`.
- **Consolidation:** `consolidate.ts`, `reconsolidation.ts`, `dedup.ts`,
  `nightly.ts`, `calibration.ts`.
- **Retrieval and injection:** `retrieval.ts`, `recall-index.ts`,
  `recall-hook-cli.ts`, `learnings-identity.ts`, `spaces.ts`.
- **API and MCP:** `mcp-server.ts`, `viz.ts` (auth middleware),
  `localhost-bypass.ts`.
- **Tests:** `hermes-plugin/test_provider.py`.
- **Not read beyond headers:** the console (`dashboard.ts`, `assets/`), the
  installer and doctor (`init.ts`, `install-questions.ts`, `doctor.ts`),
  licensing and leases (`license-*.ts`, `lease-*.ts`, `editions.ts`,
  `enforcement.ts`), backups, telemetry, the quality scoreboard and the five
  transcript readers.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git ls-files | grep -E '(^|/)(tests?|__tests__|eval)/|\.test\.|\.spec\.|(^|/)test_'` — one hit, `hermes-plugin/test_provider.py`.
- `git ls-files packages/hicortex/src/eval | wc -l` — 0; control `grep -c 'dist/eval' packages/hicortex/package.json` — 7.
- `git grep -n -E 'INSERT INTO memory_history'` — two hits, `reconsolidation.ts:2075` and `:2190`; the only writers.
- `sed -n 960,998p packages/hicortex/src/storage.ts | grep -c status` — 0 for `getLessons`; control `sed -n 900,913p` (`getRecentMemories`) — 1.
- `git grep -n -E 'status' -- packages/hicortex/src/retrieval.ts` — `:445` (the demotion set) and three `absorbed` checks at `:1232`, `:1341`, `:1454`; no read excludes `retracted` or `superseded`.
- `sed -n 348,358p packages/hicortex/src/storage.ts | grep -c -E 'INSERT|history|log'` — 0 in `deleteMemory`.
- `git grep -n -i -E 'valid_from|valid_to|valid_until|invalid_at' -- packages/hicortex/src/db.ts packages/hicortex/src/storage.ts packages/hicortex/src/types.ts` — 0; control `git grep -c ingested_at -- packages/hicortex/src/db.ts` — 8. The only tree-wide hits are the licence lease's `valid_until`.
- `git grep -n -E "'pending'|'candidate'|'approved'|\"pending\"|\"approved\"" -- packages/hicortex/src` — licence-key states in `license-status.ts` only; no memory state waits on a person.
- `git grep -n -i -E 'tombstone|rejected_value|denylist|blocklist' -- packages` — one comment in `prompts.ts:9` about an infra-name denylist.
- `git grep -n -i -E 'arxiv|bibtex|doi\.org|CITATION'` — CHANGELOG uses of "citation" for memory citing; no paper.

## History

**2026-12-15** — [`7e48e2ad62b2a49a1ad34a0b66237ef382f83799`](https://github.com/gamaze-labs/hicortex/commit/7e48e2ad62b2a49a1ad34a0b66237ef382f83799) — first report, at `7e48e2a` (a README picture commit on the 0.30.1 release that introduced the Hicortex License 1.0, dated 11 December 2026). One mark, `scope_enforced`; `trust_state`, `audit_log`, `tombstone` and `negative_eval` withheld with the reasons in [section 9](#9-reliability-safety-and-trust) and [section 10](#10-tests-evals-and-benchmarks). Screened before reading: no auto-run surface, one build-time execution point and one unpinned surface in `packages/hicortex/package.json`, and it and the lockfile inside the cooldown. Read with `git grep` and `sed`; nothing installed, built or run.

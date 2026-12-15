---
title: "amem"
eyebrow: "A TypeScript A-MEM engine whose contradiction sweep marks both sides and keeps serving them"
description: "A TypeScript A-MEM engine and OpenClaw plugin over Qdrant: linked notes that evolve, per-agent and per-person read filters, soft retirement and operator recovery."
root: ../..
page_kind: system
source_name: "amemhq/amem"
source_url: https://github.com/amemhq/amem
archive_name: "amemhq--amem"
revision: 1233204ae74e8b81dc7d1ae2ef84060217a2044e
revision_url: https://github.com/amemhq/amem/commit/1233204ae74e8b81dc7d1ae2ef84060217a2044e
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, repeated in two package directories and in every package.json; no rider"
size: "8,313 lines of TypeScript in 34 source files across three packages; the engine is memory.ts (1,413 lines) and storage.ts (1,263), the OpenClaw plugin's index.ts is 948"
activity: "345 commits from 9 May to 11 November 2026, 272 by heichaowo and the rest by Renovate, Dependabot and the release bot; @amemhq/core and openclaw-amem at 2.2.0, @amemhq/api private at 0.1.7"
tests: "638 it and it.each definitions in 67 test files, seven of them integration files that CI runs against a Qdrant service; none run for this reading"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "the plugin's search, scroll and count reads, with the agent named by the host per call | packages/amem-core/src/storage.ts:767-790, :800-817, :846-848, :992, :1043, :1144, packages/openclaw-amem/src/scope.ts:141-143, :153-167, packages/openclaw-amem/src/index.ts:316, :373-378 | `agentFilter` requires `agent_id` equal to the caller or `shared` and `is_active` not false; `queryByEmbedding` and `listNotes` send it to Qdrant and then drop what `canRead` denies. The plugin resolves the agent from `ctx.agentId`, else the session key, else config, never from a tool argument. A person scope rides on the same filter: `subjects` naming the speaker or nobody. Limits: a mode B collection drops the agent clause and relies on one collection per agent; `getNote` reads by id behind `canRead` alone; the quality scan reads the default collection whatever the plugin's `collection` setting | packages/amem-core/test/unit/read-filter.test.ts:65-70, packages/amem-core/test/integration/memory-pipeline.integration.test.ts:142-167"
  negative_eval: "a person-scoped vector search against a real Qdrant, and the readers post-filter over a stubbed one | packages/amem-core/test/integration/memory-pipeline.integration.test.ts:142-167, packages/amem-core/test/unit/read-filter.test.ts:28-33, :65-70 | The integration case stores four notes about alex, sam, both and nobody, searches as alex with a probe that matches everything, and asserts the three expected notes present and `SAM only` absent, then the mirror for sam. The unit case feeds four points through `listNotes`, `queryByEmbedding` and `getNotesByDatePrefix` and asserts exactly `legacy`, `open`, `own`, so the shared note whose readers exclude the caller is dropped beside three that stay. The agent-isolation case at :67-77 asserts an empty result and would pass on a retriever returning nothing | same"
stack_storage: "qdrant"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A note: content plus LLM-built keywords, tags, context, category and note type, an embedding, bidirectional links to other notes, an evolution history, an agent_id and owner with readers and writers, and the people it is about as subjects"
  storage: "One Qdrant collection, amem_notes by default, or one per agent in mode B, at a hard-coded localhost:6333; payload indexes on agent_id, hash, topics and subjects. An evolution counter, a nightly owed-agents file and a consolidation log are files in the data directory"
  retrieval: "Dense search with the agent and subject filter, BM25 over a scroll of the same scope built per query, reciprocal rank fusion, a small heat-and-recency boost, then a two-hop link expansion of up to eight notes gated at 0.25 cosine to the query"
  write: "Tool memory_add or the agent_end hook. The hook asks a fast-tier model for up to three NEW, UPDATE or DELETE operations against the five nearest notes. A NEW runs hash dedup, 0.85 vector dedup, note construction, linking and, every twentieth write, evolution of up to three neighbours"
  update_delete: "UPDATE overwrites content in place only in the owner's direct chat and above a 0.35 cosine plausibility floor, keeping the old text in the note's history. DELETE and merges set is_active false with retired_by and a reason. No reachable path deletes a point; an operator CLI lists, restores and reverts"
  scoping: "agent_id filter on every search and scroll in the shared collection, or a collection per agent; subjects scope reads to the host-identified speaker or to nobody in a group or with no sender, and tool arguments that name someone else are refused"
  integration: "OpenClaw plugin: five tools, an agent_end hook, a memory search manager and a provider runtime the host reads through, and an amem CLI for operators. A private HTTP and MCP service over the same engine"
  background: "A 02:30 job: same-day merge for each agent that wrote, then consolidation and a batched contradiction sweep for the default agent only, each step preempted and rerun from a fresh read when the user's run starts"
  trust: "Notes are active or retired. A contradiction sets conflict and conflicts_with on both notes, which stay in search; auto mode retires the side the model names superseded, never by write time, and not a note an operator restored"
  strengths: "Overwrites keep the replaced text and a CLI reverts them; a cosine floor stops a mis-indexed UPDATE; person scoping derived from the host's sender, with refusals that name the rule; background steps that abort before writing on a stale read"
  risks: "Detected contradictions stay retrievable and unmarked in results; nothing stops a retired value from being stored again; consolidation and the sweep reach only the default agent; reads past 10,000 notes per scope are silently truncated; no reachable delete for a user's data"
---

## 1. Executive Summary

amem is a TypeScript reimplementation of the A-MEM design (notes the model
annotates, links and rewrites as neighbours arrive) on Qdrant, shipped as an
engine, `@amemhq/core`, and an OpenClaw memory plugin, `openclaw-amem`. The
notable part is the write discipline around the model's choices. An UPDATE
lands only in the owner's direct chat and only on a note whose embedding is
plausibly about the new fact. Every rewrite keeps the text it replaced, and an
operator CLI can put it back. The weak part is what happens after detection. A
nightly sweep finds contradicting pairs and, by default, marks both and keeps
serving both, with nothing in the search result saying so.

The README names the A-MEM paper
([arXiv:2502.12110](https://arxiv.org/abs/2502.12110), NeurIPS 2025) as its
basis. This is not the paper's code: the [A-MEM](../a-mem/) report reads the
Python reference implementation, while `memory.ts` calls itself a port of an
`amem_client.py` that is not in this repository's history
(`packages/amem-core/src/memory.ts:3`). What it adds to the paper is scoping by
agent and by person, the CRUD hook, soft retirement, the contradiction sweep
and the recovery CLI.

**Licence.** MIT, with the same text in the root `LICENSE` and the two
published packages' directories, and `"license": "MIT"` in every
`package.json`. There is no rider. `SECURITY.md` asks for private reports
through GitHub's advisory form.

## 2. Mental Model

A memory is a **note**: one statement, either from the agent's `memory_add`
call or from a fact the CRUD model extracted from the last exchange. At write
time a model gives it keywords, tags, a one-line context, a category and a type
(`memory` or `knowledge`), and the embedding covers all of them
(`packages/amem-core/src/memory.ts:233`, `:137-143`). Notes link to their
nearest neighbours when a model agrees they relate, and on every twentieth
write the new note may rewrite up to three neighbours' tags and context
(`:319-360`, `:363-400`, `packages/amem-core/src/evo-counter.ts:18`, `:40-43`).
Memory is ground truth for the reader: a returned note is framed as data, not
instruction, and carries no status.

A note holds one of two lifecycle states, active or retired, as the boolean
`is_active`. Five paths retire it, named in `retired_by`: `crud-delete`,
`crud-retag`, `conflict-sweep`, `merge` and `consolidate`
(`packages/amem-core/src/storage.ts:65`, `:123-129`). Retiring keeps the text
and records when, by which path and why (`:1063-1076`). An operator's
`openclaw amem restore` reverses it, clears those three fields and stamps
`restored_at` (`:1083-1098`).

Beside the lifecycle sit flags that move nothing. `conflict`,
`conflicts_with` and `conflict_reason` record a contradiction; `pending_merge`
records a near-duplicate awaiting the nightly judge; `low_quality` and
`ephemeral` record the quality scan's view (`:105-122`, `:144-146`). None of
them is read by a search filter: the only exclusion in the query filter is
`is_active` (`:788`, `:813`).

A note dies by retirement and never otherwise on any reachable path. A value
that was retired and is said again passes hash dedup, because `findByHash`
matches active notes only, and is stored as a new note (`:887-893`). The one
record that resists an automatic decision points the other way: a note an
operator restored is flagged by a later sweep and never retired again by it
(`packages/amem-core/src/memory.ts:1342-1345`).

```mermaid
%% caption: amem's write path from one turn: the CRUD model's choices pass two gates, every overwrite keeps the old text, the nightly sweep either marks a contradiction and keeps serving it or retires the side the model names, and a retired value said again is stored afresh
flowchart TD
  turn["agent_end: last user<br/>and assistant turn"]
  turn --> crud["llmCrudDecision<br/>fast tier, 3 ops max"]
  crud -->|"NEW"| add["addMemory: hash dedup,<br/>0.85 vector dedup"]
  crud -->|"UPDATE"| gate{"Owner's direct chat<br/>and cosine 0.35+?"}
  gate -->|"no"| add
  gate -->|"yes"| over["updateNoteContent<br/>old text to history"]
  add --> active["Active note<br/>agent_id, subjects"]
  over --> active
  crud -->|"DELETE, only if<br/>crudRetire auto"| retired
  active --> night["02:30 job: merge,<br/>consolidate, sweep"]
  night -->|"review mode"| flag["conflict true on both<br/>both still served"]
  night -->|"merge, or auto<br/>with a named loser"| retired["is_active false<br/>text and reason kept"]
  retired -->|"amem restore<br/>operator CLI"| active
  retired ~~~ again
  again["Same value said again:<br/>hash dedup skips<br/>retired notes"]
  again --> add
```

## 3. Architecture

Three packages in a pnpm workspace. `@amemhq/core` is the engine: Qdrant over
`fetch`, local embeddings through Transformers.js in a worker, LLM calls to
Anthropic, OpenAI-compatible or Ollama endpoints on two tiers
(`packages/amem-core/src/storage.ts`, `embedding.ts`, `llm.ts`).
`openclaw-amem` registers the engine as an OpenClaw memory capability, five
tools, an `agent_end` hook, a nightly job and an `amem` CLI
(`packages/openclaw-amem/src/index.ts:218-310`). `@amemhq/api` is a private
Fastify service with an MCP bridge, meant as the single writer when several
processes share a store (`packages/amem-api/package.json:4`,
`packages/amem-api/src/mcp.ts:6-20`).

Everything is in one Qdrant collection, `amem_notes`, unless an agent is given
its own collection in config ("mode B", `packages/openclaw-amem/src/scope.ts:153-167`).
Structured fields, links and the evolution history are payload; the history is
a JSON string because Qdrant payloads do not nest arrays of objects
(`packages/amem-core/src/storage.ts:640-641`). The collection records which
embedding model built it, and opening it with another model of the same width
is refused rather than silently mixing geometries (`:207-230`, `:334-431`).

### Deployment and ergonomics

A Qdrant server must run on `localhost:6333`; the URL is a constant with no
setting and no API key (`packages/amem-core/src/storage.ts:159`, `:288-293`).
Embeddings run locally after a model download; every full write needs an LLM.
The episodic path, `addEpisodic`, needs only the embedder
(`packages/amem-core/src/memory.ts:515-569`), and it has no caller in the
plugin. Install is `openclaw plugins install` or the npm package. The store is
not human-readable on disk, but the CLI's `retired --json` prints retired notes,
and `amem-migrate` snapshots a collection before a cutover
(`packages/amem-core/src/storage.ts:580-586`).

## 4. Essential Implementation Paths

**Capture.** The `agent_end` hook takes the last user and assistant messages,
skips acknowledgements and anything under ten characters, searches the five
nearest notes in scope, and keeps only those visible to the speaker
(`packages/openclaw-amem/src/index.ts:612-704`). It asks `llmCrudDecision` for
at most three operations on the first 500 characters of each side
(`packages/amem-core/src/llm.ts:645-699`). The hook runs under a 30-second host
budget and stops starting LLM calls two seconds before it
(`packages/openclaw-amem/src/index.ts:74-75`, `:621`, `:820`).

**Write.** `addMemory` runs the quality gate, then exact-hash dedup, then a
0.85 vector match among notes with the same subjects, which rewrites the match
when the caller may write it (`packages/amem-core/src/memory.ts:211-264`). A
0.72 to 0.85 match is stored with `pending_merge` set (`:267-271`). The note is
saved before linking, so a failed link phase leaves it stored (`:315`,
`:493-495`).

**Update and delete.** UPDATE from any turn not attributed by the host to the
owner's own direct chat is stored as a new note instead
(`packages/openclaw-amem/src/index.ts:635-636`, `:732-738`). In the owner's
chat it must pass `isPlausibleUpdateTarget`, cosine 0.35 by default, or it is
stored as new (`:749-761`, `packages/amem-core/src/crud-guard.ts:46`,
`:65-75`). DELETE only logs unless `crudRetire` is `auto`
(`packages/openclaw-amem/src/index.ts:788-791`).

**Retrieval.** `searchMemory` runs the filtered dense search, a BM25 pass over
the scoped scroll keeping only notes that share a query term, reciprocal rank
fusion at k 60, a boost of at most a few percent for heat and recency, and a
two-hop link walk (`packages/amem-core/src/memory.ts:608-791`).

**Background.** The 02:30 job merges each owed agent's notes for each day it
wrote, then runs consolidation and the contradiction sweep on the default
scope (`packages/openclaw-amem/src/index.ts:830-882`). The engine's
`runInBackground` makes every LLM call inside it throw `BackgroundPreempted`
while the user's run is busy, before the caller writes, and the host reruns
the step from a fresh read (`packages/amem-core/src/background.ts:1-24`).

**Recovery.** `openclaw amem retired`, `restore <id>` and `revert <id>` are
registered as CLI commands, not tools, and ask on a terminal unless `--yes` is
passed (`packages/openclaw-amem/src/cli.ts:1-5`, `:40-44`, `:124-165`).

## 5. Memory Data Model

`MemoryNote` carries content, keywords, tags, context, links, embedding,
`timestamp`, `agent_id`, an MD5 `hash`, retrieval count and last access, the
evolution history, category, `is_active`, `note_type`, topics, `pending_merge`,
the conflict fields, the retirement fields, `subjects`, the quality flags, and
`owner`, `readers` and `writers` (`packages/amem-core/src/storage.ts:82-151`).

**Scope.** `agent_id` is the agent's name or `shared`; `readers` is `[agent]`
or `['*']`, and `writers` is `[agent]` (`packages/amem-core/src/memory.ts:274-275`).
`canWrite` and `canRead` are three-clause checks on owner and those lists
(`packages/amem-core/src/auth.ts:45-47`, `:61-63`). The field comment still
calls write enforcement a TODO, while `auth.ts` enforces it at every engine
write site that takes a caller (`packages/amem-core/src/storage.ts:150`).

**Who a note is about.** `subjects` is empty for a fact about the world or the
agent, one key for a person, several for a shared experience
(`packages/amem-core/src/storage.ts:130-143`). The plugin derives the key from
the host's channel and sender id, or from the operator's
`session.identityLinks` (`packages/openclaw-amem/src/scope.ts:86-94`).
Dedup, linking, evolution, merge, consolidation and the sweep all refuse to
cross subject sets (`packages/amem-core/src/memory.ts:224`, `:331`, `:377`,
`:859`, `:1042`, `:1270`).

**Time.** `timestamp` is write time and is the only time on a note. The sweep's
own comment says a note *"records when it was WRITTEN, not when the fact became
true"* (`packages/amem-core/src/memory.ts:1336-1340`).

**History.** `evolution_history` is an array inside the note's payload. A
content overwrite appends an entry with `oldContent`; neighbour evolution
appends the old and new tags and context; a revert rewrites the last entry's
action to `revert` (`packages/amem-core/src/storage.ts:955-970`,
`packages/amem-core/src/memory.ts:409-418`, `:1405-1411`).

## 6. Retrieval Mechanics

Retrieval is tool-mediated through `memory_search`, or host-mediated through
the search manager and the provider runtime. The host-facing paths pass
`worldOnly: true`, because the host gives them no sender, so they return only
notes about nobody (`packages/openclaw-amem/src/index.ts:244-252`,
`packages/openclaw-amem/src/provider.ts:27-32`).

The dense pass asks for `max(4 × topK, 20)` candidates through the scope
filter (`packages/amem-core/src/memory.ts:644-645`). The lexical pass is
`listNotes` with the same scope, tokenised with Jieba where Han characters
appear and `[\w]+` otherwise. The code notes that Korean and kana-only Japanese
yield no tokens (`:56-78`, `:651`). Fusion is RRF, and the boost is
`1 + 0.05 × ln(1 + retrieval_count) / (age_days + 1)`, skipped for knowledge
notes (`:676-696`).

The link walk adds up to eight notes within two hops, only if active, in scope
and at least 0.25 cosine to the query; they are returned after the ranked
matches with `via: "link"` (`:704-742`, `:761-764`). `topicsFilter` is applied
to the ranked matches and not to the linked additions (`:746-754`).

**Every search reads the whole scope.** `listNotes` is one scroll with
`limit: 10000` and no pagination, with vectors, so BM25 is rebuilt per query
and a scope past 10,000 notes is cut at Qdrant's scroll order without a warning
(`packages/amem-core/src/storage.ts:1034-1050`). The same call feeds merge,
consolidation and the sweep.

The result block marks notes as data and escapes tags that would close it
(`packages/openclaw-amem/src/format-memories.ts:33-46`,
`packages/amem-core/src/data-block.ts:11-17`). It carries id, subjects,
creation date, similarity and `via`; it does not carry `conflict`.

## 7. Write Mechanics

Writes are hot-path from a tool and post-turn from `agent_end`. A NEW costs one
construction call, up to five link judgements and, on every twentieth write,
up to three evolution calls (`packages/amem-core/src/memory.ts:233`,
`:322-341`, `:363-400`). The note is retrievable once its upsert returns,
inside the hook (`packages/amem-core/src/storage.ts:851-856`). Whether the host
holds the next turn for the hook is a host question; the plugin declares a
30-second budget.

**The CRUD guards are the design's best part.** The model's index into the
candidate list is checked three ways before an overwrite: the host-minted
`memoryAudience` must say owner-private on a user trigger, the target must be
visible to the speaker, and its embedding must be plausibly about the new fact
(`packages/openclaw-amem/src/index.ts:635-636`, `:749-761`). Each failure
stores the fact as a new note rather than dropping it. A fact about the speaker
aimed at an untagged note is stored tagged and the untagged note kept unless
`crudRetire` is `auto` (`:764-773`).

**Merges retire only after the merged text is written,** so a failed write
leaves both notes (`packages/amem-core/src/memory.ts:895-907`, `:997-1003`).
Consolidation keeps the longer note, rewrites it with the model's merge,
appends the replaced text to its history and retires the other
(`:1118-1175`).

**Background cost.** Merge visits only agents that wrote since the last run,
recorded in a file so restarts do not lose them
(`packages/openclaw-amem/src/nightly.ts:70-77`). Consolidation is pairwise
cosine within each category and subject set, then at most 15 LLM calls
(`packages/amem-core/src/memory.ts:1057-1077`). The sweep sends batches of 25
notes per category to the strong tier and skips a batch whose notes all carry
`conflict_scanned_at`, so a quiet night costs about one call per batch that
gained a note (`:1221`, `:1301-1304`).

**Consolidation and the sweep run for one agent.** Both are called with
`defaultScope`, while merge loops over the owed agents
(`packages/openclaw-amem/src/index.ts:834-838`, `:845`, `:863`). In a
multi-agent install, every other agent's notes are merged by day and never
consolidated or swept, and the `memory_consolidate` tool is the only way to
consolidate them (`:516-549`).

## 8. Agent Integration

The agent holds `memory_search` and `memory_add`, and optionally
`memory_list`, `memory_consolidate` and `memory_quality_scan`
(`packages/openclaw-amem/src/index.ts:313-586`). The person rules are enforced
in the tool, not asked of the model: in a direct chat a `subject` other than
the speaker is refused, in a group any subject is refused, and the refusal
names the rule so the model can retry
(`:356-367`, `:442-461`). With no sender, as in cron or a heartbeat, the
model's subject is honoured.

The agent holds no verb that retires, restores or reverts by id. Retirement
from a turn comes only through the CRUD hook, which the agent does not call.
`memory_quality_scan` writes a Markdown review batch with checkboxes for each
flagged note and pair, and tells the reader to *"ask the assistant to act on
them"* (`packages/amem-core/src/quality.ts:147-148`, `:194-200`).

## 9. Reliability, Safety, and Trust

**Detection without disposition.** In the default `review` mode a
contradiction sets `conflict`, `conflicts_with` and the model's reason on both
notes, and that is all (`packages/amem-core/src/memory.ts:1213-1218`,
`:1321-1332`). Both remain in every search, and the result block does not mark
them. The pending-merge judge's `CONFLICT` path sets `conflict` without
`conflicts_with`, so those pairs render as two unrelated entries in the review
batch, whose pairing reads `conflicts_with` (`:908-911`,
`packages/amem-core/src/quality.ts:167-205`).

**Auto mode retires on the model's wording, not on time.** It retires the side
the scan names superseded, marks only when the model returns null, and never
retires a note with `restored_at` (`packages/amem-core/src/memory.ts:1335-1363`).
The prompt tells the model the order is not chronological and to prefer null
over a guess (`packages/amem-core/src/prompts.ts:192-226`).

**The quality scan ignores the plugin's collection.** `scanLowQuality` calls
the module-level `listNotes` and `patchNotePayload`, which use
`AMEM_COLLECTION` or `amem_notes` (`packages/amem-core/src/quality.ts:26`,
`:56`, `packages/amem-core/src/storage.ts:1233-1235`). An agent on a configured
or mode B collection scans and flags the default one instead.

**Deletion.** `deleteNote` hard-deletes a point and has no caller in the tree
(`packages/amem-core/src/storage.ts:1052-1057`). Retirement keeps the text, and
an overwrite or merge keeps every earlier text in the history. A user who
asks the agent to forget gets, at most, a retirement whose content stays in
Qdrant and in `retired --json`.

**Injection.** Stored text reaches later prompts framed as data and escaped
against the marker tags, which `agent-isolation.md` says makes an injected note
easier to ignore and does not stop it (`docs/guide/agent-isolation.md:413`).
The CRUD prompt sees model-chosen text from the user's own turn, which is the
intended writer.

**Marks withheld.** `human_review` is the nearest. The `restore` and `revert`
commands are off the agent's tool surface and ask on a terminal, but they act
on notes that were already live; no memory waits for them
(`packages/openclaw-amem/src/cli.ts:71-106`). The conflict pair in `review`
mode is not held either: both notes stay in search, and the review batch hands
the decision back to the assistant. `trust_state` fails on usage: `conflict` is
a discrete flag meaning one side is false, and no read excludes on it.

`audit_log` fails because the history lives inside the mutable payload.
`updateNote` writes the whole point from an in-memory copy, and `restoreNote`
blanks the retirement fields rather than appending a restore
(`packages/amem-core/src/storage.ts:880-885`, `:1083-1098`). The one
append-only file records consolidation merges by id and length only
(`packages/amem-core/src/memory.ts:1086-1098`). `tombstone` has a mirror image
here and nothing more: `restored_at` keeps an operator's restore from being
undone by the sweep, keyed on the record. `bitemporal` fails on write time
being the only time.

**Concurrency.** Retrieval tracking patches `retrieval_count` and
`last_accessed` with `wait=false` and no read of the current value, while
`updateNote` rewrites the whole point from an in-memory copy, so concurrent
writers can drop each other's counts or history entries
(`packages/amem-core/src/storage.ts:1004-1028`, `:880-885`). The private API
exists to be the single writer for exactly this reason.

## 10. Tests, Evals, and Benchmarks

The suite is 638 `it` and `it.each` definitions in 67 files. Unit tests stub Qdrant
at `fetch` or inject a mock `StorageContext`; the seven integration files run
against a real Qdrant in CI with mocked LLM and embeddings
(`.github/workflows/ci.yml:148-196`). Coverage follows the design's own risks:
write authorisation, read isolation through link walks, subject isolation in
evolution and linking, the CRUD guard, merge history, the retire and restore
fields, and an architecture test that no API route calls a by-id primitive
(`packages/amem-api/test/unit/no-id-addressable-routes.test.ts`).

The negative assertions that earn the mark are the populated ones: the subject
search against Qdrant with present controls, and the readers post-filter over
four points (`packages/amem-core/test/integration/memory-pipeline.integration.test.ts:142-167`,
`packages/amem-core/test/unit/read-filter.test.ts:65-70`). The agent-isolation
integration case asserts an empty result and would pass on a broken retriever
(`memory-pipeline.integration.test.ts:67-77`). The subject-isolation unit cases
assert what stays out of an evolution prompt and a link list, which is a write
path, not retrieval (`packages/amem-core/test/unit/subject-isolation.test.ts:183-231`).

No test covers a contradiction pair in search results, or a retired value
written again. The smoke-test page reports a 31-question self-authored suite
and a link-walk ablation from v0.3.0; the suite and its results are not
committed (`docs/reference/smoketest.md:1-35`). The README's model-tier figures
come from external papers and blogs, which `design-rationale.md` labels as not
measurements of amem.

## 11. For Your Own Build

### Steal

- **Gate a model-chosen overwrite on cosine between the new fact and the
  target,** and store the fact as new when it fails. A wrong index then costs a
  duplicate, not a destroyed memory.
- **Let only the host's attribution, not the model, decide whose turn may
  rewrite.** A turn from anyone else appends.
- **Keep the replaced text on every overwrite and merge,** and give the
  operator, not the agent, a revert that is itself revertible.
- **Retire on the model's reading of the wording, never on write time,** and
  let a person's restore outrank the next automatic pass.
- **Abort background work before the write when the foreground moves,** and
  rerun from a fresh read rather than waiting with stale notes in hand.

### Avoid

- **A contradiction flag nothing reads.** Either filter one side, or put the
  flag in what the model sees.
- **A dedup check that only consults active rows.** Retired values come back
  through it; key a rejection on the value if it must stick.
- **Maintenance bound to a default scope** in a store built for many agents.
- **A read-everything scroll with a fixed cap** feeding both ranking and
  maintenance.

### Fit

This suits one operator running OpenClaw with a few agents and a handful of
people per agent, who wants A-MEM's linked, self-annotating notes with a
recovery path when the model rewrites something wrong. It assumes a local
Qdrant, a model on every write and someone who reads review files. It does not
suit a deployment that must prove a forgotten fact is gone, one that needs
the agent to act on a contradiction before a person looks, or one past ten
thousand notes in a scope.

## 12. Open Questions

- Is the review batch meant to be applied by the assistant, and if so through
  which tool, since none takes the batch?
- Should consolidation and the sweep loop over owed agents as merge does?
- Will `conflict` reach the result block, or a filter, before `review` stays
  the default?
- Was the smoke suite run against a version after v0.3.0, and will it be
  committed?

## Appendix: File Index

- **Storage and schema:** `packages/amem-core/src/storage.ts` (`MemoryNote`,
  `agentFilter`, `makeCrud`, `invalidateNote`, `restoreNote`, `listRetired`),
  `packages/amem-core/src/auth.ts`.
- **Write path:** `packages/amem-core/src/memory.ts` (`addMemory`,
  `addEpisodic`), `packages/amem-core/src/crud-guard.ts`,
  `packages/amem-core/src/llm.ts` (`llmCrudDecision`, `llmConflictScan`),
  `packages/amem-core/src/prompts.ts`.
- **Retrieval:** `packages/amem-core/src/memory.ts` (`searchMemory`,
  `buildBM25`, `rrfMerge`), `packages/openclaw-amem/src/format-memories.ts`.
- **Background:** `packages/amem-core/src/memory.ts` (`mergeSimilarNotes`,
  `consolidateMemories`, `conflictSweep`), `packages/amem-core/src/background.ts`,
  `packages/openclaw-amem/src/nightly.ts`, `packages/amem-core/src/quality.ts`.
- **Integration:** `packages/openclaw-amem/src/index.ts`,
  `packages/openclaw-amem/src/scope.ts`, `packages/openclaw-amem/src/provider.ts`,
  `packages/openclaw-amem/src/cli.ts`, `packages/amem-api/src/app.ts`,
  `packages/amem-api/src/mcp.ts`.
- **Tests:** `packages/amem-core/test/unit/read-filter.test.ts`,
  `packages/amem-core/test/integration/memory-pipeline.integration.test.ts`,
  `packages/amem-core/test/unit/subject-isolation.test.ts`,
  `packages/amem-core/test/unit/retire-audit.test.ts`,
  `packages/amem-api/test/unit/no-id-addressable-routes.test.ts`.

### Recorded searches

Run from the root of the checkout at the pinned revision. Each pattern was
first run against a term it ought to match.

- `git grep -n -E "deleteNote\(" -- packages` — the two definitions in `storage.ts` (`:1052`, `:1237-1238`) and nothing else; control `git grep -c -E "invalidateNote\(" -- packages/openclaw-amem/src` — 2.
- `git grep -n -i -E "tombstone|rejected_value|blocklist|denylist" -- packages` — no match; control `git grep -c -i "retired" -- packages/amem-core/src/storage.ts` — 22.
- `git grep -n -E "must_not" -- packages/amem-core/src` — `storage.ts:788` and `:813`, both on `is_active`; `git grep -n -E "key: 'conflict'" -- packages` — no match.
- `git grep -n -i -E "valid_from|validFrom|valid_at|valid_until|event_time" -- packages` — no match; control `git grep -c "timestamp" -- packages/amem-core/src/storage.ts` — 10.
- `git grep -n -i -E "audit|appendFileSync" -- 'packages/*/src/*'` — two comments in `auth.ts`, the sweep prompt, and `memory.ts:1094`, the consolidation log.
- `git grep -n -i -E "amem-review" -- 'packages/*/src/*'` — `quality.ts`, `config.ts` and the tool description; nothing reads a batch back.
- `git grep -n "next_page_offset" -- packages/amem-core/src/storage.ts` — `:490-493` and `:552-555`, the migration helpers; `git grep -n -E "limit: 10000" -- packages/amem-core/src/storage.ts` — `:1039`, `:1109`, `:1133`.
- `git ls-files | grep -c -i smoke` — 2, the workflow and the docs page; no suite or result file.
- `git log --all --format=%h -- '*amem_client.py'` — no commit.

## History

**2026-12-15** — [`1233204ae74e8b81dc7d1ae2ef84060217a2044e`](https://github.com/amemhq/amem/commit/1233204ae74e8b81dc7d1ae2ef84060217a2044e) — first report, at 1233204 (the release commit for `@amemhq/core` and `openclaw-amem` 2.2.0, dated 11 November 2026). Two marks, `scope_enforced` and `negative_eval`; `human_review`, `trust_state`, `audit_log` and `tombstone` withheld for reasons in [section 2](#2-mental-model) and [section 9](#9-reliability-safety-and-trust). Screened before reading: nothing runs on checkout, and four dependency surfaces are unpinned. Read with `git grep` and `sed`; nothing installed, built or run.

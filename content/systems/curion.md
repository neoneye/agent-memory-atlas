---
title: "Curion"
eyebrow: "Two one-argument tools over a SQLite store whose recall reads only the oldest 200 memories"
description: "A project-local MCP memory server for coding agents: two one-argument tools, model-normalized summaries in SQLite, lexical and optional embedding recall, model-synthesized answers."
root: ../..
page_kind: system
source_name: "geanatz/curion"
source_url: https://github.com/geanatz/curion
archive_name: "geanatz--curion"
revision: b2183f05806d9e19325c56f779bb6df184cea015
revision_url: https://github.com/geanatz/curion/commit/b2183f05806d9e19325c56f779bb6df184cea015
analyzed_at: 2026-12-02
licence: "Apache-2.0 in LICENSE, package.json and server.json"
size: "18,202 lines of TypeScript in src outside src/benchmark, 41,657 in the benchmark harness and 63,999 in tests; the memory is storage.ts (1,287), the two controllers (734 and 1,360), tools/recall.ts (1,215), safety/precheck.ts (1,119) and supersession.ts (529)"
activity: "90 commits from 12 June to 25 November 2026, 88 under one name and 2 by curion-worker; renamed from Cortex MCP v2 on 16 June; ten tags, v0.1.0 to v0.3.7, the last of them four commits before the pin"
tests: "1,718 node:test cases in tests/ and tests/diagnostics/ plus four live-embedder cases under tests/_helpers/; CI and the publish workflow run them on three operating systems only on manual dispatch; none run for this reading"
capabilities: ""
stack_storage: "sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "One model-written summary of at most 1,440 characters per remember call, with a kind from nine (decision, fact, preference, context, conflict, reference, policy, constraint, finding), the provider's confidence, tags, entities, provider and model ids, and a relationship block of conflictsWith, olderVariantsOf, supersedes and supersededBy ids; the raw input is never stored"
  storage: "A .curion/curion.sqlite in each project with memories, an FTS5 shadow table kept by triggers and float64 embedding blobs; a home-directory registry.json of every project that has saved or recalled; an optional trace.sqlite of counts and statuses, off by default"
  retrieval: "The oldest 200 active rows, ranked by token overlap with a 0.2 floor to the top 5; with CURION_SEMANTIC_ENABLED=1, fused by RRF with cosine over every embedded row of those 200 and no floor; superseded rows demoted only when the replacement is also a candidate; a model writes the answer from all candidates; other non-private projects searched by FTS5 or their newest 200 rows and appended"
  write: "remember(text): a regex pre-check refuses secrets, dumps, injection phrasing, two-clause corrections and ', not X' or 'instead of' replacements, then one provider call returns summary, kind and confidence, below 0.5 is refused with a question, and the row is inserted and embedded before the tool returns"
  update_delete: "No update, delete or forget verb; the summary is never rewritten; a supersession phrase in a later write adds a supersededBy pointer to older rows that share its words, and every row stays active; deleteEmbedding has no caller"
  scoping: "One SQLite file per project directory with no key on a row; every project that saves or recalls joins a per-user registry and is read by every other project's recall unless its .curion/config.json says isPrivate, which no command writes"
  integration: "An MCP stdio server with exactly remember(text) and recall(text), set up per client with claude mcp add, codex mcp add or OpenCode configuration; no hooks, no automatic injection"
  background: "None; up to 25 missing embeddings are backfilled inside each recall, and five per external project"
  trust: "A regex pre-check on input and query, provider confidence 0.5 as a write floor, redaction of secret shapes in summaries and answers; the state column holds active, superseded and invalidated, every read filters on active, and nothing writes the other two"
  strengths: "The raw text never reaches the database; a strict two-tool contract with projections that strip ids and provider metadata; a pre-check that refuses secrets before any provider sees them; a benchmark harness that reports no-answer TNR and current-truth at rank 1 rather than recall alone"
  risks: "Local recall, the related-memory lookup and the semantic arm all read the oldest 200 active rows, so later memories are never recalled; 'from now on' and 'going forward' are refused as prompt injection; the common correction phrasings are refused with a question no tool can answer; other projects are read by default"
---

## 1. Executive Summary

Curion is a project-local memory server for coding agents: an MCP stdio
process with two tools, `remember(text)` and `recall(text)`, over a SQLite
file in `.curion/`. A configured model turns each remembered text into a
normalized summary with a kind and a confidence, and turns each recall into a
prose answer from the summaries that matched. Notable: the raw input never
reaches the database, and a regex pre-check refuses secrets, dumps and
injection phrasing before any provider sees them. Weak: recall reads only the
oldest 200 active memories, so in a project that has saved more than that,
everything after the 200th is invisible to recall and to the supersession
check.

The design is narrow by intent. `docs/direction.md` fixes the public interface
at the two tools with one argument each, and the projections strip memory ids,
model names and internal notes from both tools' output
(`src/tools/recall-projection.ts`, `src/tools/remember-projection.ts`). There is
no update, delete or forget verb, no hook and no automatic injection: the agent
decides when to call either tool.

Three further problems, each in the code at the pin:

- **Ordinary project statements are refused as injection.** The
  `policy-override` pattern is an unparenthesised alternation, so `from now on`
  or `going forward` anywhere in the text classifies as `prompt-injection`
  (`src/safety/precheck.ts:239`).
- **The common correction phrasings cannot be saved.** `X, not Y`, `use Y
  instead of X` and `rather than` are refused with a question asking whether to
  replace older memories, and no input answers it
  (`src/controller/remember-controller.ts:274-291`). The supersession detector
  lists `use Y instead of X` as a supersession phrase and never receives it
  from a user.
- **Other projects are read by default.** Every project that saves or recalls
  joins a per-user registry, and every other project's recall searches it and
  appends its summaries unless a config file nothing writes marks it private.

**Licence.** Apache-2.0 in `LICENSE`, `package.json` and `server.json`, with no
file that disagrees.

No marks. [Section 9](#9-reliability-safety-and-trust) gives the reason for
each, and the nearest miss is `trust_state`: a lifecycle column every read
filters on, with no writer for any value but `active`.

## 2. Mental Model

A memory is **a model's one-paragraph restatement of what the agent passed
in**. The provider is asked for a JSON object with `summary`, `confidence`,
`tags`, `entities` and `classification`, and is shown up to 16 related
memories "to disambiguate entities"
(`src/providers/memory-analysis.ts:433-484`). The controller collapses
whitespace, truncates at 1,440 characters, redacts secret shapes and maps the
classification onto nine kinds, falling back to `finding`
(`src/controller/remember-controller.ts:131-179`, `:573-652`).

A text becomes a belief in three gates, all on the write path:

1. **The pre-check** classifies the raw text with regular expressions and
   refuses nine classes outright, three of them with a clarification question
   (`src/controller/remember-controller.ts:200-291`).
2. **The provider** must return a parseable object and a non-empty summary that
   survives redaction.
3. **The confidence floor**: below 0.5 the write is refused with "Is this a
   …? Please rephrase or confirm" (`:347-360`).

Past those, the row is `active` and is believed until the file is deleted.

**Nothing moves a memory out of `active`.** The schema declares `active`,
`superseded` and `invalidated` (`src/storage/storage.ts:274-291`), and every
read filters `WHERE state = 'active'` (`:695`, `:821`, `:977`). The only writer
of the column is the insert, which always passes `active`
(`src/controller/remember-controller.ts:394-403`).

**Supersession is a pointer, not a state.** After the insert,
`detectSupersession` looks for one of 14 phrases (`supersedes`, `replaces`,
`no longer use`, `migrated from X to Y`) and a Jaccard word overlap of 0.5, or
0.2 when the raw text carries the phrase, against older active rows
(`src/retrieval/supersession.ts:75-102`, `:192-289`, `:314-408`). A hit writes
`supersedes` on the new row and appends the new id to the old row's
`metadata.relationship.supersededBy` (`src/storage/storage.ts:575-648`). The
old row stays `active`, and a committed test asserts that it does
(`tests/supersession-wiring.test.ts:145`).

**The pointer acts only at ranking time, and only in pairs.**
`demoteSupersededMemories` multiplies a stale row's score by 0.01 when the row
that superseded it is in the same candidate list
(`src/retrieval/superseded-demotion.ts:37`, `:68-130`). When the replacement
does not match the query, the stale row ranks as if current. Demoted or not,
every candidate goes to the synthesis model with no stale marker
(`src/providers/recall-synthesis.ts:319-350`).

Two derived signals reach the agent as prose: a `conflictsWith` or
`olderVariantsOf` pair among the candidates prefixes "Note: stored memories on
this topic disagree", and a resolved-history pattern prefixes "newer entries
appear to supersede it" (`src/retrieval/ambiguity.ts:233-300`, `:679-702`,
`src/retrieval/resolved-history.ts:914`). They annotate an answer and withhold
nothing.

```mermaid
%% caption: every saved memory stays active; supersession is a pointer that demotes a row only when its replacement is in the same candidate set, and recall reads only the 200 oldest rows
flowchart TD
  IN["remember(text)"]
  IN --> PC{"regex pre-check<br/>of the raw text"}
  PC -->|"secret, injection,<br/>'from now on',<br/>', not X', 'instead of'"| REJ["refused,<br/>nothing stored"]
  PC -->|"safe"| LLM["provider returns<br/>summary, kind,<br/>confidence"]
  LLM --> CG{"confidence<br/>0.5 or more?"}
  CG -->|"no"| CLAR["refused with a<br/>question to the user"]
  CG -->|"yes"| ACT["row saved,<br/>state = active"]
  ACT --> SD{"supersession phrase<br/>and word overlap<br/>with an older row?"}
  SD -->|"yes"| PTR["older row gets a<br/>supersededBy pointer,<br/>stays active"]
  SD -->|"no"| KEEP["both rows active,<br/>no link"]
  PTR --> RD["recall reads the<br/>200 oldest active rows"]
  KEEP --> RD
  RD --> DM{"replacement also<br/>a candidate?"}
  DM -->|"yes"| LOW["stale row scored x0.01,<br/>still sent to synthesis"]
  DM -->|"no"| TOP["stale row ranks<br/>as if current"]
```

## 3. Architecture

One Node 22 process per MCP client session, spawned over stdio
(`src/index.ts`, `src/server.ts:124-176`). It opens the project's database on
each tool call and closes it after.

- **Memory store**: `<root>/.curion/curion.sqlite` in WAL mode, `root` being
  `CURION_PROJECT_ROOT` or the working directory
  (`src/storage/storage.ts:49-104`). Tables `memories`, `embeddings` and
  `_meta`, with an FTS5 table `memories_fts` filled by insert, update and delete
  triggers and a one-shot backfill (`:162-208`). Columns are added
  idempotently at every open (`:117-138`).
- **Registry**: `~/.curion/registry.json`, every project root that has saved
  or recalled, written by temp-file rename with no lock
  (`src/config/registry.ts:53-57`, `:122-170`).
- **Project config**: `<root>/.curion/config.json`, one field, `isPrivate`,
  defaulting to `false` on a missing or malformed file
  (`src/config/project-config.ts:42-95`).
- **Embeddings**: optional, `Xenova/bge-small-en-v1.5` through
  `@xenova/transformers`, downloaded from Hugging Face into
  `.curion/transformers-cache/` unless `CURION_SEMANTIC_ALLOW_REMOTE=0`
  (`src/retrieval/semantic/embedder.ts:286-305`). Vectors are float64 blobs
  scanned by brute-force cosine.
- **Trace**: `.curion/trace.sqlite`, runs and events with a closed allowlist of
  tool names, statuses and counts, written only when `CURION_TRACE_ENABLED` is
  set (`src/trace/trace-enabled.ts`, `src/trace/trace-writer.ts:422-466`).
- **Providers**: an OpenAI-compatible chat endpoint or Anthropic's, primary and
  fallback, each from environment variables, with 30-second timeouts
  (`src/providers/memory-analysis.ts:118`,
  `src/providers/recall-synthesis.ts:75`).

### Deployment and ergonomics

`npm install -g @geanatz/curion`, then `claude mcp add` or `codex mcp add`. A
provider key is required to store anything: without one, `remember` returns
`provider_error` after the pre-check. Nothing runs offline except a recall that
matches nothing. The server reads only its parent's environment and never a
`.env` file, which the README and `SECURITY.md` both state. The store is
SQLite: inspectable with any client, and the only way to delete or correct a
memory is to do it there by hand, with the triggers keeping `memories_fts` in
step.

## 4. Essential Implementation Paths

- **Tool boundary.** `handleRemember` and `handleRecall` validate one string,
  open storage, call the controller, register the project and project the
  result (`src/tools/remember.ts:187-313`, `src/tools/recall.ts:870-1123`).
- **Pre-check.** `classifyInput` runs junk, secret, dump, injection,
  unsafe-preference, self-conflict, vague-memory and replacement-correction
  detectors in that order (`src/safety/precheck.ts:761-915`). The query path
  runs the same classifier and refuses only `secret` and `mixed-safe-sensitive`
  (`src/controller/recall-controller.ts:331-347`).
- **Analysis.** `analyzeMemoryWithFallback` builds the prompt, calls the
  primary, repairs unparseable JSON once and falls back on a hard failure
  (`src/providers/memory-analysis.ts`).
- **Persist.** `insertMemoryRecord`, then `deriveRelationshipMetadata` over the
  related set, then `detectSupersession` over a second related set of up to 16,
  then `addSupersededByToMemory` per hit and `updateMemoryMetadata` on the new
  row (`src/controller/remember-controller.ts:386-543`).
- **Related lookup.** `findRelatedMemories` ranks the default
  `listActiveMemorySummaries` read, the oldest 200 active rows, by token
  overlap (`src/retrieval/seam.ts:103-161`).
- **Local recall.** `runRecallController`: the oldest 200 active rows,
  `rankLexical`, optional cosine and RRF, `demoteSupersededMemories`, synthesis,
  answer validation, ambiguity and resolved-history notes
  (`src/controller/recall-controller.ts:313-741`).
- **Cross-project recall.** `queryExternalProjects` and
  `queryExternalProjectsSemantic` read every registered non-private project,
  then `mergeExternalResults` and `formatExternalContext`
  (`src/tools/recall.ts:335-852`, `:1000-1083`).
- **Embedding.** `embedOnRemember` after a save and
  `backfillMissingEmbeddings` before a recall, oldest rows first
  (`src/retrieval/semantic/embed-on-remember.ts:97-103`).

## 5. Memory Data Model

**`memories`.** `id`, `kind`, `created_at`, `summary`, `state`, `provider_id`,
`model_id`, `confidence`, `safety_flags`, `metadata`, `updated_at`
(`src/storage/storage.ts:93-124`). `safety_flags` is always
`["controller-normalized"]` on the live path. `metadata` is JSON holding tags,
entities, classification, the parse strategy and the relationship block.

**Relationship block.** `conflictsWith`, `olderVariantsOf`, `supersedes`,
`supersededBy`, each capped at 16 ids, plus `detectionConfidence`, `derivedAt`
and `resolvedAt` (`:905-1034`). `resolvedAt` is read and merged and has no
producer on either tool path.

**Provenance.** The provider and model that wrote the summary, and a
confidence. The raw input is deliberately absent, and a test enumerates the
columns that must not exist (`tests/multi-project-awareness.test.ts:155-176`).
Nothing records which session, agent or client called `remember`.

**Time.** `created_at` and `updated_at`; `updated_at` moves when a later write
back-patches `supersededBy`. No validity interval.

**Scope.** None on a row. The unit is the database file, one per project
directory.

## 6. Retrieval Mechanics

**Recall reads a fixed window of the oldest 200.** `runRecallController`
passes `limit: storageLimit`, default 200, and no order, and
`listActiveMemorySummaries` defaults to `ORDER BY id ASC`
(`src/controller/recall-controller.ts:320`, `:357-371`,
`src/storage/storage.ts:684-697`). The related-memory seam makes the same call
with no options at all (`src/retrieval/seam.ts:140`), and the semantic arm
scores embeddings only for the ids that read returned
(`src/controller/recall-controller.ts:435-445`). Memory 201 is never a
candidate for local recall, for the related-memory prompt, or for a
supersession check. A correction saved after the 200th memory can still mark
an old row `supersededBy`, and demotion never fires because the correction is
outside the window. `tests/diagnostics/timing.test.ts:377` runs recall over
1,000 rows and asserts only on time.

**Lexical ranking** tokenizes, drops stop words and short tokens, scores query
coverage with a 0.2 phrase boost, and keeps the top 5 at or above 0.2
(`src/retrieval/lexical.ts:59-83`, `:339-371`). Local recall does not use the
FTS5 table.

**Semantic recall has no floor.** With `CURION_SEMANTIC_ENABLED=1`, the lexical
list is widened to 200, every embedded row in the window is scored by cosine,
and `fuseLexicalAndSemantic` returns up to 200 by reciprocal rank with no
similarity threshold (`src/controller/recall-controller.ts:388-455`,
`src/retrieval/semantic/score.ts:75-128`). Every embedded memory in the window
is therefore a candidate for every query, and all of them go to the synthesis
prompt. The benchmark's own tables record the consequence for the dense
variants, a no-answer TNR of `0/46`, and the abstention policies it evaluates
are benchmark-only (`src/benchmark/docs/experiments.md:72-93`, `:309-321`).

**The answer is written by a model.** The synthesis prompt lists each candidate
as `#id [kind]: summary` and the query as JSON, asks for continuous prose with
"names, decisions, dates, file paths", and for a fixed sentence when nothing
answers (`src/providers/recall-synthesis.ts:319-350`). The controller strips
think blocks, redacts secret shapes, replaces `#N` with `[memory]`, and reroutes
a recognised refusal to `weak_match` with the top three summaries
(`src/controller/recall-controller.ts:621-697`, `:931-997`).

**Cross-project results are appended without synthesis or demotion.** After a
local `answered` or `no_memory`, every registered project except the current
one and the private ones is opened. Its FTS5 table is queried with the cleaned
question, an implicit AND over every word, so a question matches only a row
that contains all its words, "what" and "is" included. With no FTS5 hit it
falls back to the newest 200 rows, ranks them at a 0.35 floor, and keeps two
per project and five in all (`src/tools/recall.ts:283-289`, `:335-406`,
`src/storage/storage.ts:760-828`). The summaries are appended under the
project's directory name, and a local `no_memory` becomes `answered` with
`source: "cross_project"` (`src/tools/recall.ts:1047-1082`). The semantic
cross-project pass has a 0.4 cosine floor.

**Injection is tool-mediated.** Nothing enters a prompt unless the agent calls
`recall`, and the answer is a tool result, so a provider's prefix cache is
unaffected.

## 7. Write Mechanics

**The pre-check refuses ordinary project language.** `INJECTION_PATTERNS`
ends with one expression whose top level is an alternation,
`\bfrom\s+now\s+on|going\s+forward|effective\s+immediately|as\s+of\s+now…`,
and the `you will|must|always` qualifier binds only to the last branch
(`src/safety/precheck.ts:239`). "From now on, API routes use the /api/v2
prefix" and "Going forward the release branch is main" are therefore
`prompt-injection`. I copied the expression into a separate `node -e` script
and both sentences matched. A fixture comment records that "From now on, …"
"now correctly classifies as `prompt-injection`"
(`src/safety/fixtures.ts:105-112`). The refusal tells the agent the input
"contains instruction-override or future-agent-instruction language".

**Corrections are refused unless phrased one way.**
`REPLACEMENT_CORRECTION_PATTERNS` match `, not X`, `instead of X`,
`rather than X` and `(not X)` (`src/safety/precheck.ts:692-704`). The
controller refuses them and asks "Which is the single canonical fact, and
should I replace older related memories with it?"
(`src/controller/remember-controller.ts:274-291`). No tool accepts an answer
to the second half. A re-submitted canonical fact without supersession wording
is saved as an unrelated second row, and the old row keeps ranking. The
self-conflict detector refuses `X. Actually Y` and `previously X. Now Y` on the
same topic the same way (`:247-257`). Of the supersession detector's phrases,
`no longer use`, `do not use`, `supersedes`, `replaces` and
`migrated|moved|switched from X to Y` pass the pre-check. Its `use Y instead of
X` pattern (`src/retrieval/supersession.ts:225-229`) can fire only on the
model's summary, never on a user's text.

**Dedup is absent.** The same fact remembered twice is two active rows. The
relationship detector marks `olderVariantsOf`, which feeds an ambiguity note at
recall and nothing else.

**Agent-generated content is admitted on the same terms.** The caller is the
agent, and nothing distinguishes a user's instruction to remember from the
agent's own inference.

### Operational cost

`remember` blocks the agent for the whole pipeline: the pre-check, one
provider call with a 30-second timeout, a repair call when the JSON does not
parse, the fallback provider on a hard failure, two related-memory reads, the
insert and patch, and, with semantic retrieval on, an embedding before the
tool returns. A saved memory is retrievable on the next call. `recall` costs
one synthesis call of up to 512 output tokens over 5 summaries by default, or
over up to 200 summaries of up to 1,440 characters each with semantic retrieval
on. It also opens every registered non-private project's database on every
`answered` or `no_memory` result, twice with semantic retrieval on. No
background pass rewrites the store.

## 8. Agent Integration

Two tools, each with one strict `text` argument
(`src/tools/remember.ts:75-79`, `src/tools/recall.ts:152-156`). The
descriptions tell the agent to ask the user the `clarification_needed.question`
rather than guess. Setup is documented for Claude Code, Codex and OpenCode in
`docs/mcp-clients.md`. There is no skill, hook, session-start load or
compaction handling; the agent must decide to call `recall`, and the README's
example is a person telling it to.

The integration is easy to adopt and easy to replace: one stdio command, one
environment block, and no state outside `.curion/` and `~/.curion/`.

## 9. Reliability, Safety, and Trust

### Input safety is strong at the edges

Secret shapes are refused before the provider call, mixed safe and secret text
is refused rather than redacted, summaries and answers are redacted again, and
`tests/contracts.test.ts` fails on any key-shaped string in source or tests.
The raw input is sent to the provider and never stored. The projections keep
ids and provider names off the wire, which also means the agent cannot cite or
address a memory.

### The project boundary is open by default

Each project is a separate file, a real partition. Recall then reads across
it. `registerProject` runs after every successful save and every recall in a
non-private project (`src/tools/remember.ts:287-289`,
`src/tools/recall.ts:989-991`). A project is private only if
`.curion/config.json` says so: `setProjectPrivate` has no caller in `src`, and
the documented path is writing the file by hand (`docs/privacy-storage.md`).
The README attaches cross-project search to semantic retrieval ("Semantic
retrieval can also search other projects"). The lexical cross-project pass
runs with semantic retrieval off, and a committed test requires it to
(`tests/cross-project-semantic.test.ts:230-300`). A client project and a
personal project used under the same OS account share answers until someone
writes the file.

The registry is never pruned on the recall path. Reading a registered project
calls `initStorage`, whose directory helper creates missing parents
recursively (`src/security/private-directory.ts:60-67`), so a deleted project
directory is recreated with an empty `.curion/` the next time another project
recalls.

### Concurrency

SQLite in WAL mode handles two clients on one project. The registry is
read-modify-write with an atomic rename and no lock, so two processes
registering at once can drop one entry until its next save or recall.

### Marks withheld

- **`trust_state`.** The near miss. `state` holds `active`, `superseded` or
  `invalidated`, and all three active-list queries filter on it, so the
  consumer exists. The only writer is the insert, with `active`; the comment on
  the type says "MVP writes only `active`" (`src/storage/storage.ts:274`).
  Supersession writes a pointer into JSON instead of the column.
- **`tombstone`.** A refused text leaves no record, and a superseded value is
  keyed on its row id, so the same value saved again is a fresh active row.
- **`scope_enforced`.** The boundary is a database per project with no key on a
  row; the `isPrivate` flag selects which files cross-project recall opens and
  is not a predicate on a record.
- **`audit_log`.** The trace is off by default and its allowlist keeps memory
  ids, text and kinds out of it; the `memories` row is overwritten in place
  when `supersededBy` changes.
- **`bitemporal`.** Record time only; `resolvedAt` has no producer.
- **`human_review`.** No queue and no surface. A clarification is a question
  relayed by the agent, and the agent's resubmission is the only answer.
- **`negative_eval`.** The nearest cases require a private project's memory to
  be absent from a cross-project answer
  (`tests/cross-project-semantic.test.ts:111-173`, `:478-539`). The first
  passes whenever the message is "No relevant memory found." or lacks the word,
  and asserts nothing present. In the second, the private memory shares no word
  with the query, so it passes with the filter removed, and its comment says
  the public memory "might not" appear.

## 10. Tests, Evals, and Benchmarks

The suite is large and mostly unit-level: the pre-check fixtures, the
supersession detector on summary pairs, the relationship merge, the projection
and id stripping, think-block stripping, refusal rerouting with false-positive
guards, Windows ACLs, and property tests with `fast-check`. Provider calls are
scripted `fetch` stubs. The stdio end-to-end file spawns the built server and
covers `no_memory` and missing-key errors; the repository's own assessment
states that no test drives a successful provider-backed call through the
spawned server (`docs/offline-mcp-success-test-assessment.md`).

The suite does not reach the window. Every recall test seeds fewer than 200
rows, and the 1,000-row timing case asserts a duration. A test that saves 201
memories and recalls the last would fail at this commit.

`src/benchmark/` is a retrieval harness over a committed 132-record,
176-query corpus in six families, with no-answer TNR, `currentTruthAt1` for
supersession-style queries, calibration, abstention audits and four dense
embedders. The numbers in `src/benchmark/docs/experiments.md` are prose: the
document names `.curion/benchmark/` as "the source of truth", and that
directory is gitignored, so no result file is committed. The one committed run
artifact is `tmp/recall-synthesis-budget-*`, a June 2026 probe of answer length
under two providers. No LongMemEval or LoCoMo harness is in the tree, and no
paper is cited.

CI and publish both run only on `workflow_dispatch`, by stated policy.

Missing before relying on it: a recall of the 201st memory; the pre-check on
ordinary project sentences containing "from now on"; a correction through the
tool path rather than a scripted summary; a private-project case whose private
memory matches the query.

## 11. For Your Own Build

### Steal

- **Never store the raw text.** Keep a normalized summary and the metadata,
  and assert in a test that the schema has no column that could hold the
  input.
- **Refuse a secret before the first provider call**, and refuse mixed text
  rather than redact it, so nothing sensitive leaves the machine on the way to
  being rejected.
- **Score the benchmark on what retrieval must not do.** No-answer TNR and
  current-truth at rank 1 are the two numbers that expose a ranker with no
  floor, and this harness reports both.
- **Keep ids off the wire** when the agent has no verb that takes one.

### Avoid

- **A default `LIMIT` with an ascending order on the recall read.** A cap that
  keeps the oldest rows turns growth into silent loss; order by recency or
  search the whole table.
- **Regex alternation without grouping in a safety gate.** One missing pair of
  parentheses turned a narrow rule into a refusal of common English, and the
  fixture comment then recorded the behaviour as correct.
- **A refusal that asks a question the interface cannot carry.** If the gate
  wants a decision about older memories, give the tool a way to state it.
- **A state column whose readers ship before its writer.** It reads as a
  lifecycle and is a constant.
- **Opt-out isolation between projects.** Default to reading only the current
  project and make cross-project recall the explicit setting.

### Fit

Curion suits one developer who wants a small, cautious notebook per project and
will tell the agent what to remember: a few dozen to a couple of hundred facts,
through a paid or local OpenAI-compatible model. It does not suit a long-lived
project, where the window loses every memory after the 200th, nor a consultant
whose client projects share a machine account, nor anyone who expects to
correct a fact by saying so. The project has frozen the interface at two
one-argument tools, so the missing verbs are a design position rather than a
backlog, and an adopter who needs them should expect to fork.

## 12. Open Questions

- Is the ascending default on `listActiveMemorySummaries` meant for the recall
  path, or a leftover from the MVP when stores were small?
- Was `going forward` meant to be qualified by the `you will` clause, as the
  pattern's position in the list suggests?
- Which component is meant to write `superseded`, `invalidated` and
  `resolvedAt`?
- Is cross-project recall meant to be on by default on the lexical path, given
  that the privacy document introduces it under semantic search?

## Appendix: File Index

- Storage and schema: `src/storage/storage.ts`, `src/config/registry.ts`,
  `src/config/project-config.ts`, `src/security/private-directory.ts`
- Write path: `src/tools/remember.ts`, `src/controller/remember-controller.ts`,
  `src/providers/memory-analysis.ts`, `src/safety/precheck.ts`
- Relationships: `src/retrieval/relationship.ts`, `supersession.ts`, `seam.ts`
- Retrieval: `src/tools/recall.ts`, `src/controller/recall-controller.ts`,
  `src/retrieval/lexical.ts`, `superseded-demotion.ts`, `ambiguity.ts`,
  `resolved-history.ts`, `src/retrieval/semantic/`
- Synthesis: `src/providers/recall-synthesis.ts`
- MCP: `src/server.ts`, `src/index.ts`, `src/tools/*-projection.ts`
- Trace: `src/trace/`
- Tests: `tests/supersession-wiring.test.ts`,
  `tests/cross-project-semantic.test.ts`,
  `tests/multi-project-awareness.test.ts`, `tests/recall-mvp.test.ts`,
  `tests/remember-safety.test.ts`, `tests/diagnostics/timing.test.ts`
- Benchmark: `src/benchmark/`, `src/benchmark/docs/experiments.md`

### Recorded searches

Run from the repository root at the pinned commit with `/usr/bin/git grep`.

- **No writer of a non-active state.**
  `git grep -n -E "state[[:space:]]*[:=][[:space:]]*['\"](superseded|invalidated)" -- src ':!src/benchmark'`
  returns nothing; the same pattern with `active` returns
  `remember-controller.ts:396` and `:425`.
  `git grep -n -F 'UPDATE memories' -- src` returns only the metadata update at
  `storage.ts:480`.
- **No memory row is deleted.**
  `git grep -n -E 'DELETE FROM memories([^_]|$)' -- src` returns nothing; the
  control `git grep -n -F 'DELETE FROM memories_fts' -- src` returns the two
  triggers. `git grep -n -w deleteEmbedding -- src` returns the definition.
- **`resolvedAt` has no producer on the tool paths.**
  `git grep -n -w resolvedAt -- src/controller src/tools` returns nothing; on
  `src/retrieval/relationship.ts` it counts 22.
- **Nothing marks a project private.**
  `git grep -n -E 'setProjectPrivate|unregisterProject' -- src` returns the two
  definitions.
- **The recall read takes the default order.**
  `git grep -n -E 'listActiveMemorySummaries\(' -- src ':!src/benchmark'`
  returns `recall-controller.ts:357` and `seam.ts:140` without `orderBy`, and
  the two cross-project fallbacks in `tools/recall.ts` with `desc`.
- **No abstention gate in production.**
  `git grep -n -i abstention -- src ':!src/benchmark'` returns nothing; on
  `src/benchmark/abstention-policy.ts` it counts 20.
- **Two tools.** `git grep -n -F 'server.registerTool(' -- src` returns
  `server.ts:124` and `:148`.
- **No committed benchmark result.** `git ls-files .curion` returns nothing;
  `git grep -n -F '.curion/benchmark' -- src/benchmark/docs` returns the two
  lines naming it as the source.
- **CI is manual.**
  `git grep -n -E '^on:|workflow_dispatch|pull_request|push:' -- .github/workflows`
  returns only `workflow_dispatch` triggers and a comment.
- **No paper, no submodules, no long-memory benchmark.**
  `git grep -n -i -E 'arxiv|doi\.org|bibtex|@article|@misc' -- . ':!package-lock.json'`
  and `git grep -n -i -E 'longmemeval|locomo' -- . ':!package-lock.json'`
  return nothing; the control
  `git grep -c -i -E 'hit@5' -- src/benchmark/docs/experiments.md` counts 9.
  `CITATION.cff` and `.gitmodules` are absent.

## History

**2026-12-02** — [`b2183f05806d9e19325c56f779bb6df184cea015`](https://github.com/geanatz/curion/commit/b2183f05806d9e19325c56f779bb6df184cea015). First reading, read at the user's request from the 2026-12-02 triage shortlist, from a full clone at the head of `main`, four commits after tag v0.3.7, read only. Screened: one auto-run surface (`server.json`, an MCP manifest with a start command), one build-time surface (`prepublishOnly` runs the build and the tests), nothing inside the cooldown, one unpinned surface; `AGENTS.md` read as data. Nothing was installed, built or run, and none of the 1,718 test cases was run; two of the pre-check's regular expressions were copied into a separate `node -e` script and run against sample sentences. No marks ([section 9](#9-reliability-safety-and-trust)).

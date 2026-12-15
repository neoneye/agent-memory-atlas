---
title: "Graphium"
eyebrow: "A local-first research notebook whose MCP server lets outside assistants read it, add notes and propose edits a person adopts"
description: "A local-first notebook that Claude, ChatGPT and other MCP clients read and write, where an assistant's edit to a note waits for the person."
root: ../..
page_kind: system
source_name: "kumagallium/Graphium"
source_url: https://github.com/kumagallium/Graphium
archive_name: "kumagallium--Graphium"
revision: 79f8774cd6edc2d25099a0dc64dd5d8c3c3acf80
revision_url: https://github.com/kumagallium/Graphium/commit/79f8774cd6edc2d25099a0dc64dd5d8c3c3acf80
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE, agreeing with package.json and src-tauri/Cargo.toml; no rider. MPL-2.0 and EPL-2.0 dependencies are listed in THIRD-PARTY-LICENSES, and the OCR models the desktop app downloads are not bundled"
size: "412,213 lines of TypeScript in 1,704 files under src, tests and stories excluded; the MCP server is src/mcp (74 files, 17,735 lines), the local server src/server, the Tauri shell src-tauri (40,068 lines of Rust)"
activity: "6,707 commits on main from 23 March to 15 December 2026, 5,934 by kumagallium and 768 by github-actions[bot]; version 0.220.3"
tests: "1,290 test files (Vitest), 57 of them under src/mcp; a knowledge-layer benchmark under bench/ with committed corpus, ground truth, probes and results dated May 2026"
capabilities: "human_review, negative_eval"
capability_evidence:
  human_review: "an outside assistant's edit to an existing human note | src/mcp/note-revision-offer.ts:310-400, :452-485, src/features/note-revision-offer/offer-file.ts:23-27, src/note-app.tsx:8520-8557 | propose_note_revision applies the edits to a copy and writes an offer file to appdata with mode 0600, leaving the note untouched; the note changes only when the person presses adopt in the app's diff panel, which saves a new version recorded as ai_revision_adopt, and dismiss or 14 days removes the offer. No MCP tool adopts, accepts or applies an offer. Limits: create_note, save_answer, submit_procedure and the claim, insight and topic tools save at once, and an MCP-written note is stored as source human | src/mcp/note-revision-offer.test.ts:78-93"
  negative_eval: "the MCP search index and its folder filter | src/mcp/search.ts:167-170, :334-364, src/mcp/vault.ts:108-112 | a folder-filtered search_notes must return the in-folder note and its derived claim and not the out-of-folder note that matches the same word, with an unfiltered control returning all three; activeNotes must drop trashed, archived and skill entries beside an active control. The trash case for MCP-created notes asserts an empty result with no control in the same case | src/mcp/search.test.ts:538-552, src/mcp/vault.test.ts:81-95"
stack_storage: "files, kv"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A note: a JSON document of BlockNote blocks with PROV labels, written by a person or by an MCP client; and knowledge pages a model derives from notes: claims, topics, insights and Q&A answers, each citing its source notes"
  storage: "One vault folder: notes/ and wiki/ hold one JSON file per document, appdata/ holds note-index.json, maintenance records, revision offers and usage logs; the app keeps embeddings and a lexical snapshot in IndexedDB"
  retrieval: "MCP: search_notes over a MiniSearch index built in-process from the vault files, trash and archive excluded, optional kind and folder filters; get_note reads any file by id. App chat: BM25 and bge-m3 embeddings fused by RRF into a 2,000-character knowledge budget and 1,600 for passages"
  write: "create_note and save_answer write a new file at once; propose_note_revision leaves an offer a person adopts in the app; claims, insights, topics and procedures are written by the client's own model through start and submit task tools and saved at once"
  update_delete: "Knowledge pages are revised, merged, archived and restored through upkeep tools, recorded per run with page copies for undo except restore_page; notes change through the app editor or an adopted offer; trash is a flag, permanent delete removes the file"
  scoping: "One vault per person, chosen by GRAPHIUM_ROOT or the app's config; folders are tags a caller may pass as an optional search filter; no user, agent or tenant key on a record"
  integration: "A stdio MCP server bundled with the desktop app and registered into Claude Desktop, Claude Code, Codex and ChatGPT from Settings; server instructions ask the model to offer to save at natural breaks and never save unasked"
  background: "None in the MCP server beyond temp-file cleanup at start; the app runs ingest, source check, auto-tidy and a 365-day purge of maintenance records"
  trust: "Claims are candidate or verified by a count of independent source notes, carry epistemic and modal labels, a source-check verdict and contradiction links; none filters a read. A note an assistant wrote is marked by generatedBy only"
  strengths: "An edit proposal an assistant cannot apply; knowledge writes recorded with page copies and undoable by run; status computed from sources rather than supplied by the model; an injection notice appended to every read; documented limits in the code's own comments"
  risks: "restore_page and consecutive set_source_date calls write no record; maintenance records expire after a year and permanent delete leaves no receipt; MCP-written notes enter as human notes; get_note reads trashed notes by id; candidate and contradicted claims stay in retrieval"
---

## 1. Executive Summary

Graphium is a local-first research notebook, a Tauri desktop app and a
browser PWA. Its bundled MCP server lets Claude, ChatGPT, Codex and other
clients search a person's notes, add new ones and maintain a derived knowledge
layer of claims, topics and insights. The notable part is the edit path: an
assistant cannot change an existing note. It can only leave a block-level
proposal that waits until the person adopts it in the app. The weak part is
the record of change. Knowledge-page operations are logged with page copies
for undo, but `restore_page` says in its own description that it is not
recorded, the records expire after a year, and notes the assistant creates
enter the vault as human notes marked only by a `generatedBy` field.

The knowledge layer is the larger design. A model, either the app's own or the
MCP client's, extracts claims from notes with citations and Toulmin-style
fields. Claims are promoted from `candidate` to `verified` when two
independent notes support them, and checked against their cited sources. These
labels rank and annotate. No read path filters on them.

**Licence.** Apache-2.0 in `LICENSE`, agreeing with `package.json` and
`src-tauri/Cargo.toml`, with no rider and no use restriction. `NOTICE` names
the copyright holder and states that the PaddleOCR models the desktop app can
download are Apache-2.0 and not bundled. `THIRD-PARTY-LICENSES` lists the
MPL-2.0 and EPL-2.0 dependencies used unmodified. Nothing in the grant limits
reading, reuse or a hosted deployment.

## 2. Mental Model

A memory is a document in the vault. There are two layers, and the MCP server
treats them differently.

**Notes are the record.** A person writes them in the editor, imports them
from files, recordings and web clips, or an MCP client writes one with
`create_note`. A note is not a belief with a status; it is what someone wrote.
It moves between active, archived (`archivedAt`) and trashed (`deletedAt`),
and leaves through permanent delete. The MCP server never rewrites a note's
body. It writes new notes, and it can propose a revision to an existing human
note that waits in `appdata/` until the person adopts or dismisses it, or 14
days pass (`src/mcp/note-revision-offer.ts:1-19`,
`src/features/note-revision-offer/offer-file.ts:23`).

**Knowledge pages are derived belief.** A claim cites the notes it was
extracted from. It is `candidate` with one supporting note and `verified`
with two independent ones, a promotion computed in code from
`derivedFromNotes` rather than supplied by the model
(`src/features/wiki/wiki-service.ts:495-507`,
`src/lib/document-types.ts:68-71`). Claims also carry an `epistemicStatus`
from speculation to established, a `modalQualifier`, rebuttal conditions and
a source-check verdict of `supported`, `contradicted`, `not-in-source`,
`unclear` or `source-missing` (`src/lib/document-types.ts:225-229`,
`:765-770`). An insight that contradicts an existing one is kept as a
separate page linked both ways through `conflictsWith`
(`src/lib/document-types.ts:594-605`).

None of those labels withholds a page. A candidate claim is, in the type's
own comment, included in search and retrieval and shown faint in the UI
(`src/lib/document-types.ts:68-70`). A contradicted source-check verdict puts
the page on a needs-review list and can trigger an automatic rewrite of the
flagged sentence (`src/features/source-check/needs-review.ts:18-20`,
`src/features/source-check/auto-fix.ts:76`). Knowledge pages leave by
archive, trash or merge; archive and merge are recorded in the maintenance
log and undoable from it.

```mermaid
%% caption: An assistant's note goes straight in and its edit to a note waits for the person; knowledge writes are recorded for undo for a year, and restore is not
flowchart TD
  client["MCP client<br/>Claude, ChatGPT, Codex"]
  client --> create["create_note<br/>save_answer"]
  create --> notes["notes/ and wiki/<br/>source: human,<br/>generatedBy marks MCP"]
  notes --> search["search_notes<br/>trash, archive excluded"]
  search --> getnote["get_note by id<br/>trash included"]
  getnote ~~~ propose
  propose["Same client:<br/>propose_note_revision"]
  propose --> offer["appdata offer file<br/>note untouched"]
  offer --> person{"Person in the app<br/>diff panel"}
  person -->|"adopt"| version["New version of note<br/>ai_revision_adopt"]
  person -->|"dismiss, 14 days"| gone["Offer removed"]
  version ~~~ tasks
  tasks["Same client:<br/>submit claims, topics"]
  tasks --> run["Maintenance run<br/>page copies, undo"]
  run --> purge["Purged after<br/>365 days"]
  purge ~~~ restore
  restore["Same client:<br/>restore_page"]
  restore -->|"no record"| flags["Trash and archive<br/>flags cleared"]
```

## 3. Architecture

The desktop app is a Tauri shell over a React editor (BlockNote) with a
Node.js sidecar, `src/server`, that runs the app's own AI features against a
configured provider. The MCP server, `src/mcp`, is a separate stdio process
bundled into a single `graphium-mcp.mjs` and shipped inside the app. It reads
and writes the vault with Node's `fs` directly and does not need the app
running for reads and note creation (`src/mcp/index.ts:1-12`,
`src/mcp/vault.ts:1-9`).

The vault is a folder, `~/Documents/Graphium` by default, overridable by
`GRAPHIUM_ROOT` or the app's `config.json` (`src/mcp/vault.ts:46-60`). It
holds `notes/` and `wiki/`, one JSON file per document, and `appdata/`, which
holds `note-index.json`, maintenance runs and page copies, revision offers and
usage logs (`src/mcp/vault.ts:62-75`). The app keeps its lexical snapshot and
its section embeddings in IndexedDB (`src/mcp/search.ts:3-4`,
`src/lib/embedding-store.ts:1-13`), out of the MCP server's reach, so the MCP server builds its own lexical index from
the files (`src/mcp/search.ts:1-9`).

Upkeep tools that rewrite knowledge pages refuse while the app is running,
because the app treats its own index as the truth and would overwrite the
change; claim and topic saves pass while it runs and skip pages open in the
editor (`src/mcp/index.ts:7-9`, `src/mcp/upkeep/guard.ts:106`, `:207`).

### Deployment and ergonomics

Nothing has to run for an MCP client to read and add notes: the bundled
server and a vault folder suffice. The desktop app registers the server into
Claude Desktop, Claude Code, Codex and ChatGPT from Settings
(`manual/mcp-server.md:30-39`). No API key is needed to store or search through
MCP; the knowledge tools use the client's own model, so Graphium spends no
provider call on them. The app's own AI features need a key, a Copilot
subscription or a ChatGPT plan. The store is JSON on disk, readable but not
pleasant to repair by hand, and a sync folder can hold it.

## 4. Essential Implementation Paths

- **Capture.** `create_note` builds a document from Markdown, stamps
  `generatedBy` with `graphium-mcp (<client>)`, a session id and the OS user,
  sets `source: "human"` and writes `notes/<uuid>.json`
  (`src/mcp/create-note.ts:149-202`, `:204-227`). It writes no document
  revision and no maintenance record. `save_answer` writes a Q&A page to
  `wiki/` with one document-provenance revision (`src/mcp/save-answer.ts:169-181`).
  Both are added to the in-process search index at once
  (`src/mcp/search.ts:240-296`).
- **Proposal.** `proposeNoteRevision` refuses AI pages, skills, trashed and
  archived notes, applies replace, insert and delete edits by block id to a
  copy, caps offers at five per note and fifty in all, and writes the offer
  atomically with mode `0600` (`src/mcp/note-revision-offer.ts:310-400`,
  `:334-340`, `:362-372`). The app's panel adopts selected changes as a new
  version recorded as `ai_revision_adopt`, then deletes the offer
  (`src/note-app.tsx:8520-8557`).
- **Extraction.** `start_claim_task` hands the client a task; `submit_claims`
  parses the client's JSON with the app's parser, promotes status from
  sources, records the page in a maintenance run before saving it, and
  removes the file if the save fails (`src/mcp/claim-tools.ts:498-565`).
  Insights take two rounds: `submit_insights` saves nothing and returns a
  review task the tool asks the client to answer in a separate context, and
  `submit_insight_review` saves (`src/mcp/insight-tools.ts:1070-1107`).
- **Retrieval.** `searchNotes` over MiniSearch with title, step and label
  boosts, optional kind and folder filters (`src/mcp/search.ts:95-110`,
  `:334-364`). `get_note` reads any id from `notes/` or `wiki/`
  (`src/mcp/tools.ts:252-292`).
- **Maintenance.** `revise_topic`, `merge_topics`, `archive_page`,
  `list_operations` and `undo_operation` run through `beginMaintenanceRun`,
  which copies each page before it changes (`src/mcp/upkeep/tools.ts:1-50`,
  `src/features/knowledge-maintenance/types.ts:69-122`). `restore_page`
  clears the trash and archive flags with no run
  (`src/mcp/upkeep/tools.ts:609-643`).
- **Registration.** `src/mcp/index.ts:76-90` registers every tool group.

## 5. Memory Data Model

`GraphiumDocument` carries `title`, `pages` of blocks with PROV labels and
links, `source` (`human`, `ai` or `skill`), `generatedBy`, `createdAt`,
`modifiedAt`, an optional `sourceDate` with a kind, and `documentProvenance`,
a per-document list of revisions with block-level content diffs and the
editing agent, each revision hashed and chained to the previous one
(`src/lib/document-types.ts:1222-1226`, `:1386-1392`;
`src/features/document-provenance/types.ts:5-14`, `:76-88`, `:219-223`).

`wikiMeta` holds the knowledge layer: `kind`, `derivedFromNotes`,
`generatedAt`, `generatedBy`, `status`, `epistemicStatus`, `hypothesisStatus`,
`conflictsWith`, `sourceCheck`, frames with a `reviewState` of extracted,
inferred or confirmed, and an `outcomeAssessment` a person sets
(`src/lib/document-types.ts:421-760`). The note index carries `deletedAt` and
`archivedAt` flags (`src/mcp/vault.ts:101-112`).

**Time.** `sourceDate` is the date of the source a note records — a paper's
publication, a meeting, an experiment — at year, month or day precision, kept
apart from `createdAt` (`src/lib/document-types.ts:1378-1392`). It is
optional, never defaults to the write clock, and is a single date, not a
validity interval. No read path filters by it.

**Scope.** One vault per person. Folders are tags in `noteContexts`; a
caller may pass one to `search_notes` and `list_topics` as a filter. No
record carries a user, agent or tenant key.

## 6. Retrieval Mechanics

The MCP read is tool-mediated. `buildIndex` reads `note-index.json`, drops
trashed, archived and skill entries, adds files the app has not indexed yet,
reads every document and indexes title, Markdown text, labels and step names
(`src/mcp/search.ts:167-200`). The index is rebuilt when `note-index.json`'s
mtime or the file counts change. An edit that rewrites a file in place is not
seen until the app rewrites the index, which the code states and a test pins
(`src/mcp/search.ts:212-213`, `src/mcp/search.test.ts:276-285`).

`get_note` has no flag check, so a trashed note stays readable by id
(`src/mcp/tools.ts:271-274`). Every read result carries a second text block
telling the model the content is data and naming the write tools it must not
call on its say-so (`src/mcp/injection-guard.ts:10-23`).

The app's own chat retrieves differently. Wiki sections go through bge-m3
embeddings and BM25 fused by reciprocal rank; note and material passages go
through BM25 alone; the result is cut to 2,000 characters of knowledge and
1,600 of passages and injected into the system prompt
(`src/features/wiki/retriever.ts:1-31`). The retriever applies no status
filter.

## 7. Write Mechanics

Writes are explicit. The server instructions ask the model to offer once per
natural break to save the conversation, to save only on a yes or a request,
and to use `propose_note_revision` rather than a new note when asked to fix
an existing one (`src/mcp/server-instructions.ts:8-21`). The instruction is a
request to the model; the code does not enforce it.

Claims, insights, topics and procedures are written by the MCP client's own
model. Graphium hands out a task, parses what comes back with the same parser
the app uses, and saves. Duplicates
are merged into an existing claim; contradictions become separate linked
insights.

**Operational cost.** `create_note` is a synchronous file write with no
model call, and the note is searchable in the same process immediately. The
app lists it at its next index refresh. Knowledge tasks cost the client's
tokens, not Graphium's. The MCP server runs no background pass. The app's
ingest, source check and auto-tidy run on its own schedule and settings.

**Delete.** Archive and trash are flags. The app's permanent delete removes
the file and its index entry, sending it to the OS trash on desktop and
erasing it at once on the web and server providers
(`src/hooks/use-file-manager.ts:2258-2338`).

## 8. Agent Integration

Thirteen tool groups are registered (`src/mcp/index.ts:76-90`). The agent
can search, read, create notes, save
answers, propose note revisions, write knowledge through task pairs, maintain
knowledge pages, set source dates, offer materials and charts that wait in the
app, and draw MCP Apps panels. It cannot rewrite a note, adopt a proposal or
bring in an offered file.

`undo_operation` undoes any recorded maintenance operation, the person's
own included, and returns an impact estimate first when later edits would be
lost, requiring `confirm: true` (`src/mcp/upkeep/tools.ts:916-935`). The
confirmation is a flag the same caller sets.

Adapting this to another agent is easy: it is a standard stdio MCP server
over a folder of JSON files.

## 9. Reliability, Safety, and Trust

**Provenance.** A note an MCP client writes records the client name, session
id, OS user and model if given (`src/mcp/create-note.ts:151-157`). It is
stored with `source: "human"` (`:181`), so it is indistinguishable from a
person's note to every path that branches on `source`, including the check
that lets `propose_note_revision` target it.

**The change record has gaps.** Maintenance runs record knowledge-page
changes with page copies and the actor (`app` or `mcp` with client and model).
Four paths sit outside it:

- `restore_page` writes no run, and its tool description says so
  (`src/mcp/upkeep/tools.ts:609-643`, `:885-899`).
- `set_source_date` appends a document revision only when the previous
  activity was not also `source_date_set`, so a second change in a row is
  written with no record of its own (`src/mcp/upkeep/source-date.ts:174-181`).
- `create_note` writes neither a run nor a revision.
- Runs older than 365 days are purged by the app shortly after it starts,
  and a permanent delete takes the note's embedded revision history with it
  (`src/features/knowledge-maintenance/types.ts:10`,
  `src/features/knowledge-maintenance/run-store.ts:210-245`,
  `src/features/knowledge-maintenance/use-knowledge-maintenance.ts:407-425`).

The run file is also rewritten whole as operations are added
(`run-store.ts:53-55`). The second record, `documentProvenance`, appends a
hash-chained revision per recorded edit with block diffs and the editing agent, but it
lives inside the document it describes and is deleted with it
(`src/features/document-provenance/tracker.ts:138-205`).

**Marks withheld, each a near miss.**

- `audit_log`: two mutation records exist, and `restore_page`, repeated
  `set_source_date` and `create_note` skip both, while expiry and permanent
  delete remove entries with no receipt.
- `trust_state`: claims carry a discrete status, but `candidate` is retrieved
  by design and no read filters on `epistemicStatus`, `hypothesisStatus` or a
  `contradicted` verdict.
- `bitemporal`: `sourceDate` is kept apart from `createdAt` and does not
  default to the write clock, but it is one document date, not a validity
  interval, and no query filters by it.
- `scope_enforced`: one vault per person; the folder filter is an optional
  argument the caller chooses.
- `tombstone`: the only tombstones are team-sharing markers keyed on an
  entry id (`src/lib/storage/shared/local-folder.ts:280-297`).

**Injection.** A proposal changes nothing until a person adopts it, which is
the right answer to a note carrying instructions. `create_note`, `save_answer`
and the knowledge tools have no such stop.

**Concurrency.** Upkeep tools take a file write lock and refuse when the app
is running, and claim saves skip pages open in the editor.

## 10. Tests, Evals, and Benchmarks

I ran nothing. The tree carries 1,290 test files; `src/mcp` has 57. Of note:

- `note-revision-offer.test.ts:78-93` asserts the note file is byte-identical
  after a proposal, the offer exists with mode `0600`, and the message says the
  note has not changed.
- `search.test.ts:538-552` asserts a folder filter returns the in-folder note
  and its claim and not the out-of-folder note that matches the same word,
  with an unfiltered control returning all three.
- `vault.test.ts:81-95` asserts trashed, archived and skill entries leave the
  search population beside an active control.
- `search.test.ts:512-523` asserts an MCP-created note disappears from search
  once trashed, but the case has no control that must still match, so it
  would pass on an empty index.

`bench/` is a regression benchmark for the knowledge pipeline — extraction,
status propagation, contradiction resolution, adversarial probes — with
corpus, ground truth and results committed, the newest dated May 2026
(`docs/BENCHMARK.md:1-16`, `bench/results/`). It measures extraction, not recall. `manual/evaluations/`
records measurements that set defaults, such as the embedding model and what
reaches the chat model (`manual/evaluations/index.md:1-30`). No paper is
cited.

## 11. For Your Own Build

### Steal

- **Give the agent a proposal verb and no apply verb.** Apply edits by block
  id to a copy, store the copy outside the document, and let only the
  person's diff view write the new version.
- **Compute a claim's status from its sources.** Promotion from candidate to
  verified here counts independent source notes in code; the model never
  supplies the state.
- **Record before you save.** `submit_claims` writes the maintenance entry
  first and deletes the file if the save fails, so nothing saved escapes undo.
- **Append a data-not-instructions notice to every read result**, naming the
  write tools.

### Avoid

- **A restore with no record.** If archive is logged, its inverse must be.
- **Collapsing repeated edits into the previous record.** Merge for display;
  store each change.
- **Storing an assistant's note under the human source value.** Mark origin
  in the field every branch reads.

### Fit

This suits one person who keeps research notes and wants several assistants
to read from and write into the same place, with the person adopting every
change to what they wrote. It is a large application, not a component: the
reusable parts are a few hundred lines each. Anyone needing several users, an
audit that survives a year, or a belief store whose doubted entries stay out
of answers should look elsewhere.

## 12. Open Questions

- Should `restore_page` write a run like `archive_page`, so that undo can
  reverse it?
- Is the 365-day purge of maintenance runs a storage decision or a privacy
  one, and should a purge leave a receipt?
- Should MCP-written notes carry a distinct `source` value so that the
  knowledge pipeline and the proposal check can tell them apart?
- Is `get_note` meant to read trashed notes by id?

## Appendix: File Index

- **Storage and schema:** `src/lib/document-types.ts`, `src/mcp/vault.ts`,
  `src/features/document-provenance/types.ts`, `tracker.ts`,
  `src/lib/embedding-store.ts`.
- **Write path:** `src/mcp/create-note.ts`, `save-answer.ts`,
  `note-revision-offer.ts`, `claim-tools.ts`, `insight-tools.ts`,
  `topic-tools.ts`, `procedure-tools.ts`,
  `src/features/note-revision-offer/`.
- **Retrieval:** `src/mcp/search.ts`, `tools.ts`, `read-tools.ts`,
  `src/features/wiki/retriever.ts`.
- **Maintenance and undo:** `src/mcp/upkeep/`,
  `src/features/knowledge-maintenance/`.
- **Integration:** `src/mcp/index.ts`, `server-instructions.ts`,
  `injection-guard.ts`, `manual/mcp-server.md`.
- **Tests and benchmarks:** `src/mcp/*.test.ts`, `bench/`,
  `docs/BENCHMARK.md`, `manual/evaluations/`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git ls-files | grep -c -E '\.test\.(ts|tsx|mjs|js)$'` — 1,290; `git ls-files | grep -c -E '^bench/'` — 207.
- `git grep -n -E '"(adopt|accept|approve|apply|dismiss)_[a-z_]+"' -- src/mcp` — no match; control `git grep -c -E '"propose_note_revision"' -- src/mcp/note-revision-offer.ts` — 1.
- `git grep -n -E 'beginMaintenanceRun|recordRevision' -- src/mcp/create-note.ts` — no match; control on `src/mcp/claim-tools.ts` — 3.
- `git grep -n -E 'deletedAt|archivedAt|status|epistemicStatus|sourceCheck' -- src/features/wiki/retriever.ts` — no match; control `reciprocalRankFusion` — 2.
- `git grep -n -E 'deletedAt|archivedAt' -- src/mcp/tools.ts` — no match; control `readNote(noteId)` — 3.
- `git grep -n -E 'userId|tenantId|user_id|tenant_id|workspaceId' -- src/mcp ':!*.test.*'` — no match; control `noteContexts` in `src/mcp/search.ts` — 2.
- `git grep -n -E 'validFrom|validTo|valid_from|validUntil|invalidAt|staleAfter' -- src ':!*.test.*'` — one comment naming `staleAfter` as future work (`src/lib/document-types.ts:620`).
- `git grep -l -i 'tombstone' -- src ':!*.test.*'` — the team-sharing store and its readers only: an unshared entry keyed on its id (`src/lib/storage/shared/local-folder.ts:280-297`).
- `grep -n -i -E 'arxiv|doi\.org|bibtex|@article' README.md docs/CONCEPT.md`; `ls CITATION.cff` — no paper.

## History

**2026-12-15** — [`79f8774cd6edc2d25099a0dc64dd5d8c3c3acf80`](https://github.com/kumagallium/Graphium/commit/79f8774cd6edc2d25099a0dc64dd5d8c3c3acf80) — first report, at the v0.220.3 release commit dated 15 December 2026. Two marks: `human_review` for note revisions an assistant proposes, and `negative_eval` for the folder and trash cases on the MCP search population; `audit_log`, `trust_state` and `bitemporal` withheld ([section 9](#9-reliability-safety-and-trust), [section 2](#2-mental-model)). Screened before reading: no auto-run hook, build-time execution in `src-tauri/build.rs` (linker flags only), three dependency files inside the cooldown and one unpinned surface. Read with `git grep` and `sed`; nothing installed, built or run.

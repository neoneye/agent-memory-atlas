---
title: "PCS (Personal Continuity System)"
eyebrow: "A Windows desktop companion whose encrypted vault keeps every memory tied to the words it came from"
description: "A Windows desktop AI companion keeping conversations and model-written memories in an encrypted local vault, with owner corrections, linked forgetting and per-activity memory approvals."
root: ../..
page_kind: system
source_name: "PCS-PersonalContinuitySystem/PCS"
source_url: https://github.com/PCS-PersonalContinuitySystem/PCS
archive_name: "PCS-PersonalContinuitySystem--PCS"
revision: 4b2f66353d125f6268f09e731515f7509c42cd36
revision_url: https://github.com/PCS-PersonalContinuitySystem/PCS/commit/4b2f66353d125f6268f09e731515f7509c42cd36
analyzed_at: 2026-12-15
licence: "GPL-3.0-only in LICENSE and COPYRIGHT (Courtney Dickson), agreeing with source/pyproject.toml; no rider. Vendored third-party components keep their own terms, listed in THIRD_PARTY.md"
size: "121,235 lines of Python in 388 modules under source/pcs and 40,092 lines of browser JavaScript; the memory core is storage.py (2,286 lines), vault_backend.py (1,830), memory_formation.py (1,412), memory_threads.py (1,170), memory.py (1,111), retrieval_index.py (913), memory_recall.py (870) and storage_memories.py (680)"
activity: "41 commits from 20 September to 15 December 2026; 40 upload the README, images and release files through the web interface, and the pin adds the PCS 1.0.0 source as one commit of 2,185 files"
tests: "1,044 Python and 224 JavaScript test files under source/tests, 9,208 Python test functions by a grep for def test_; the CI recipe sits at source/.github/workflows, a path GitHub does not run"
capabilities: "trust_state, scope_enforced, human_review, negative_eval"
capability_evidence:
  trust_state: "the opt-in Perspective store of PCS's own views, not the memories | source/pcs/perspective_store.py:26, :28, :532, :743, :768, :901, source/pcs/storage.py:1387 | each view carries a stored state (tentative, active, parked, resolved or retired) and a needs_review latch; every vault commit runs the reconciler, which sets the latch when a cited memory or turn is corrected or a cited view is itself latched, and search and the startup frontier exclude latched, parked and retired views. Limits: the store is off by default, and ordinary memories carry no such state | source/tests/test_perspective_store.py:199-218"
  scope_enforced: "story-activity scope on the conversation model's memory reads | source/pcs/activity_memory.py:186-212, source/pcs/memory_recall.py:401-421, source/pcs/session_tools.py:183-200, source/pcs/session.py:629-638, source/pcs/activity_memory.py:261-262 | an owner-approved list of exact memory revisions is stored per SHA-256 digest of the activity scope (game, book, film or series with spoiler limits); with that scope active, recall_memory skips search and returns only the approved bundle, read_memory refuses any other id, history revision or page, and read_recall_original refuses every original. Limits: the key applies only to strict story scopes, ordinary conversation has no scope key in a one-owner vault, and the formation pass reads existing memories with no reference to the scope | source/tests/test_activity_memory_approvals.py:89-95, :136-158"
  human_review: "model-suggested links and lessons in the memory-threads journal, not the memories themselves | source/pcs/memory_threads.py:1020-1088, :953-978, :570-600, source/pcs/memory_thread_routes.py:29-30, :48-60, source/pcs/provider_tools.py:113, :126 | the conversation model's one verb, suggest_memory_thread, appends a link or lesson to a suggestions list that recall, maps and lesson reads do not consult; only accept, behind the bearer-token browser API, moves it into links or lessons with origin pcs_suggestion. No accept, settle or dismiss verb is on the model's tool surface. Limits: ordinary memories are written by the formation pass with no queue, and a person reviews them only after the write | source/tests/test_memory_threads_0_9_106.py:91-109"
  negative_eval: "recall under a strict activity scope, and the memory index after a correction | source/tests/test_activity_memory_approvals.py:136-158, source/tests/test_retrieval_index.py:30-41 | with an approved and an unapproved memory in the vault, strict recall must return the approved record when one is approved and must not carry the unapproved account or its original, with unrestricted search patched to raise; after a correction, the old word and the old vector partition must return nothing while the new word returns the record | source/tests/test_activity_memory_approvals.py:136-158"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A memory record: a free-form JSON payload a model writes, linked by id to the saved conversation turns it came from, with a revision number and a writer tag of model, owner or unknown. Beside it the saved turns themselves, a prepared continuity summary, and an owner journal of links, settled marks and named lessons"
  storage: "One encrypted vault per user: an SQLite container whose rows are AES-GCM ciphertext in random slots under 256 encrypted catalogue shards, keyed by an Argon2id or scrypt passphrase. Prior revisions are kept as rows, with automated revisions past twenty pruned; deleted turns leave a text-free tombstone"
  retrieval: "BM25 over current payload words and exact cosine over stored embeddings, fused by reciprocal rank, then a memory model selects from the inspected candidates and must carry their correction dependencies. A strict story scope replaces all of it with the owner-approved bundle"
  write: "A background formation pass, at quiet moments or at Stop, sends pending saved turns and candidate memories to the chosen memory model and commits its drafts after host validators; an explicit remember request goes through an independent interpreter; the owner corrects through a previewed, digest-bound route"
  update_delete: "A revision is a new row with the predecessor kept in history; owner corrections are typed incorrect, changed or scoped and cannot be revised by formation; forget deletes the memory, its revisions, dependent reflections and, by default, its linked turns, and can take the rest of the conversation"
  scoping: "One vault per person with no scope key on records. A story activity with spoiler limits carries an owner-approved list of memory revisions keyed by a digest of the scope, applied to recall and reads; cloud disclosure of original turns needs a consent receipt bound to the provider and model"
  integration: "A FastAPI host on localhost with a bearer-token browser UI, and conversation models on Gemini, OpenAI, ChatGPT sign-in, Claude, Meta, Qwen, OpenRouter or a local Gemma runtime, each given recall_memory, read_memory, read_recall_original, remember_current_input and suggest_memory_thread"
  background: "Formation passes over pending turns, a placement check by a second model call, corrected-memory search maintenance and episode and semantic index builds"
  trust: "A writer tag says who wrote each revision and owner-written revisions are protected from automatic revision; an owner settled mark ranks a revision first; model-suggested links and lessons wait for the owner. Nothing marks a model-written memory as unverified or withholds it; only the opt-in Perspective store latches a view whose basis was corrected and leaves it out of reads"
  strengths: "Every memory names its source turns and keeps its prior wording; deletion is previewed, bound by digest and reaches revisions, derived reflections and optionally the whole conversation; an owner-approved, digest-keyed allowlist replaces search entirely under spoiler limits; the host validates every model draft against what it actually supplied"
  risks: "The memory a model writes is live at commit with no candidate state; forgetting stops at the turns it deletes, so the same fact said again is learned again; the strict scope does not reach the formation model; revision history is pruned; the published CI does not run from its path"
---

## 1. Executive Summary

PCS is a single-user Windows desktop companion that sits between a person and a
chosen conversation model, cloud or local, and keeps the conversation, the
memories a model draws from it and the person's notes in one encrypted vault on
the PC. The notable part is provenance and custody. Every memory names the
saved turns it came from and keeps its earlier wording, automated rewrites
within a twenty-revision window, and the host checks every model draft
against what it actually supplied. The weak part is belief.
A model-written memory is live the moment it is committed, and a forgotten
fact comes back the next time it is said.

The design treats the model as an untrusted writer and the host as the owner
of identity, revision and permission. Formation runs in the background through
a separately chosen memory model. Corrections are the owner's own words,
attributed to the owner, and the formation pass refuses to revise them
(`source/pcs/memory_formation.py:944`, `:489-490`). Deletion is previewed,
bound by a digest, and reaches revisions and derived reflections. Under a
story activity with spoiler limits, recall is replaced by a bundle the owner
approved for that exact scope.

The weaknesses are the ones that follow from that division. There is no
candidate state between a model's draft and a memory the next conversation
reads. The only review queue is for links and lessons between memories, not
for memories. Forgetting removes the source turns and records a text-free
tombstone keyed on the turn, so nothing stops re-extraction from a later
conversation, and the preview says so in as many words
(`source/pcs/memory_corrections.py:52`).

**Licence.** GPL-3.0-only, and the tree states that what it ships is not
enough to reproduce or test the release. The developer README names the
owner's build and test scripts and marks them *"private; these scripts are not
in the source"* (`source/docs/developer/README.md:15`), and marks its own
rebuild steps **not confirmed** where they go beyond the files
(`:35`, `:45`). The test workflow skips six suites because their
*"Frozen workspace-only controls are not part of a source checkout"*
(`source/.github/workflows/tests.yml:43-44`). That workflow sits under
`source/`, where GitHub does not run it. The whole application arrived in one
commit of 2,185 files on 15 December 2026, so no history behind any line is
public.

## 2. Mental Model

A saved turn is evidence. A memory is a model's account of some of those
turns, with a pointer back to them. Neither carries a truth status, and the
host's own docstring says it does not grade meaning (`source/pcs/memory.py:1-8`).

**How a memory comes to exist.** A turn is saved as a source record when the
conversation is a saving one. Later, at a quiet moment or at Stop, a formation
pass hands a batch of pending turns and candidate existing memories to the
memory model. The model proposes new memories or revisions, each citing source
ids it was given. The host refuses a draft that cites an id it did not supply,
cites only assistant turns, revises an owner-written memory, or shrinks an
account past a guard, and commits the rest atomically against an epoch
(`source/pcs/memory_formation.py:470-540`, `source/pcs/storage_processing.py:169-190`).
A committed memory carries the writer tag `model` with its provider and model
(`source/pcs/memory_authorship.py:69-83`).

**How it changes.** Every revision keeps its predecessor as a history row
(`source/pcs/storage.py:2083`). The owner corrects through a preview of kind
`incorrect`, `changed` or `scope`. The commit stores the owner's exact words
as the new revision under writer `owner`, recording which previous revision it
replaces and whether that account was wrong or merely historical
(`source/pcs/memory_corrections.py:65-67`, `source/pcs/storage_memories.py:557-567`).
From then on formation may cite it but not revise it.

**How it stops.** Forgetting is deletion. The memory, its retained revisions,
dependent reflections and, by default, its linked turns are removed in one
transaction. Optionally so are the other saved turns of the conversations
those turns belonged to (`source/pcs/storage_memories.py:597-659`). A deleted
turn leaves a tombstone holding its id, deletion time and conversation
position, and no text (`source/pcs/source_omissions.py:30-37`). Nothing else
ends a memory. The one function that removes memory records,
`remove_memories`, is called only by the two deletion paths, and there is no
expiry, decay or rejected state (`source/pcs/memory_dependencies.py:227`).

**A second, owner-kept layer.** The memory-threads journal holds the owner's
links between memories (`changed_into`, `because_of`), settled marks on exact
revisions and named lessons (`source/pcs/memory_threads.py:1-11`). The
conversation model can only suggest a link or lesson. A suggestion stays out
of recall until the owner accepts it in the browser.

```mermaid
%% caption: A model's draft becomes a live memory after host checks with no candidate state; the owner's corrections are protected, forgetting is keyed on turns, and only suggested links and lessons wait for the owner
flowchart TD
  turn["Saved turn<br/>source record"]
  turn --> form["Formation pass<br/>memory model drafts"]
  form --> checks{"Host validators:<br/>supplied ids only,<br/>owner revision protected"}
  checks -->|"refused"| none["Nothing committed<br/>turn stays pending"]
  checks -->|"accepted"| mem["Live memory<br/>writer: model"]
  mem --> fix["Owner correction<br/>writer: owner"]
  fix --> kept["Formation may cite<br/>but not revise"]
  kept ~~~ scope
  scope{"Story scope with<br/>spoiler limits?"}
  scope -->|"no"| search["BM25 + vector<br/>model selects"]
  scope -->|"yes"| approved["Owner-approved<br/>revisions only"]
  approved ~~~ forget
  forget["Forget: memory,<br/>revisions, turns"]
  forget --> tomb["Turn tombstone:<br/>id, time, position"]
  tomb --> again["Same fact said later<br/>is learned again"]
  again ~~~ sugg
  sugg["suggest_memory_thread<br/>link or lesson"]
  sugg --> queue["Suggestions list<br/>not read by recall"]
  queue -->|"owner Accept<br/>in browser"| lesson["Link or lesson<br/>reaches recall"]
```

## 3. Architecture

PCS is a Python 3.12+ FastAPI host started by a C# launcher, serving a
browser UI on localhost (`source/pcs/server.py`). The browser exchanges a
single-use launch code for an in-memory bearer token
(`source/pcs/launch_auth.py:1-14`). Conversation runs over each provider's
own transport: Gemini Live, OpenAI Realtime and text, ChatGPT sign-in, Claude,
Meta, Qwen, OpenRouter, or a pinned local Gemma model, downloaded separately.
A separately configurable memory model does formation and recall selection.

Everything durable is one vault file. `vault_backend.py` stores encrypted JSON
records in an ordinary SQLite container whose four tables hold only a header,
an encrypted root, 256 encrypted catalogue shards and ciphertext rows in
random slots (`source/pcs/vault_backend.py:1-12`, `:79-84`). Names are
namespaced: `memory/`, `source/`, `tombstone/` and others
(`source/pcs/storage.py:300`). The lexical and vector indexes are rebuilt in
process memory on unlock and never written as plaintext
(`source/pcs/retrieval_index.py:1-22`).

### Deployment and ergonomics

The release is a 43 MB Windows ZIP with an offline Python runtime and pinned
wheels. Storing a turn needs no key. Forming memories needs the memory model,
which is a cloud API key or the local runtime. The vault is not
human-readable; *Export everything* writes an unencrypted ZIP of plain text
that PCS cannot restore from, per the README. The backend's own docstring
states two limits: replacing the vault with an older valid copy is not
detected, and deletion removes current rows, not backups or remnants on disk
(`source/pcs/vault_backend.py:9-12`). Linux and macOS builds are archived
experiments, per the README.

## 4. Essential Implementation Paths

- **Capture.** `Vault.add_source` saves one turn with its session, role,
  origin and conversation order (`source/pcs/storage.py:1951`).
- **Formation.** `FormationWorkflow` builds a batch, asks the memory model
  under `FORMATION_INSTRUCTION` (`source/pcs/memory_contracts.py`), validates
  proposals in `_formation_proposals` (`source/pcs/memory_formation.py:459-540`),
  runs a placement check by a second model call
  (`source/pcs/memory_formation.py:638-676`, `source/pcs/formation_placement.py:1-11`),
  and commits through `commit_processing`, which refuses a stale epoch or a
  consumed turn (`source/pcs/storage_processing.py:169-190`).
- **Explicit remember.** `remember_current_input` takes no arguments; an
  independent worker interprets the current human input and commits through
  `put_requested_interpretation`, which records a `requested_revision` intent
  from the host, not from the model (`source/pcs/requested_memory.py:1-6`,
  `source/pcs/storage_memories.py:494-555`).
- **Retrieval.** `RecallWorkflow.recall` searches the index, ranks owner-settled
  revisions first (`source/pcs/memory_recall.py:543-544`), inspects candidates
  within byte and count budgets, and lets the memory model select with
  required corrections attached (`source/pcs/memory_recall.py:32-97`, `:387`).
- **Correction.** `memory_corrections.preview` and `commit`, behind
  `/api/memories/{id}/correction/preview` and `/commit`
  (`source/pcs/memory_corrections.py:40-115`, `source/pcs/memory_routes.py:160`, `:179`).
- **Forgetting.** `delete_memory` and `delete_source` require a deletion
  preview whose scope they recompute (`source/pcs/storage_memories.py:597-680`,
  `source/pcs/learning_store.py:1064`); every turn removal goes through
  `_forget_source`, which writes the tombstone (`source/pcs/storage_memories.py:18-25`),
  and the commit validator refuses a turn deletion without one
  (`source/pcs/source_omissions.py:90-92`).
- **Threads.** `MemoryThreadStore` mutations and the `suggest` queue
  (`source/pcs/memory_threads.py:868-1088`), the browser route
  (`source/pcs/memory_thread_routes.py:48-60`) and the model's tool
  (`source/pcs/memory_threads.py:1091-1170`).
- **Activity approvals.** `activity_memory.preview`, `commit`, `revoke` and
  `projection` (`source/pcs/activity_memory.py`), behind
  `/api/companion/memory-approvals/*` (`source/pcs/activity_memory_routes.py:39-123`).

## 5. Memory Data Model

```text
memory/<mem_id>   {id, revision, created_at, updated_at, payload (free JSON),
                   source_ids[], search_text, embedding, embedding_model,
                   authorship {kind: model|owner|unknown, provider, model},
                   revision_intent?, memory_dependencies?, startup_anchor?}
revisions         <mem_id>/<n>: the previous record, minus embedding
source/<src_id>   {id, revision, session_id, role, origin, text, sequence,
                   conversation_order?, created_at}
tombstone/<src>   {id, deleted_at, omission {session_id, sequence, order?}}
memory_threads    {links[], settled[], lessons[], suggestions[], operations[]}
settings          activity_memory_permissions: {scope, scope_sha256,
                   memory_refs[], closure_refs[], bundle_sha256} x 8
```

The payload has no schema; the model chooses its fields and the host never
removes them (`source/pcs/memory_output_schema.py:1-5`). An owner correction
adds an `owner_correction` envelope with the kind and previous revision
(`source/pcs/memory_corrections.py:65-67`). Timestamps are record times only,
and the recall instruction says so: *"All timestamps are saved times, not
event dates or the dates a belief applied"* (`source/pcs/memory_threads.py:68-69`).

Revision history is bounded. The original and the latest twenty predecessors
are always kept. An older automated revision is pruned when nothing depends on
it and its sources stay represented; owner and requested revisions are never
pruned (`source/pcs/revision_history.py:12-19`, `source/pcs/storage.py:2101-2105`).

## 6. Retrieval Mechanics

The index scores current payload words by BM25 and stored embeddings by exact
cosine within a model and dimension partition, and fuses the two candidate
lists by reciprocal rank. History and source text are not indexed, and the
host's owner-correction envelope is not searchable
(`source/pcs/retrieval_index.py:1-22`). The memory model then plans queries,
inspects whole candidate records with their source turns, and selects; a
selected record must bring its current correction ancestry with it
(`source/pcs/memory_contracts.py:426-445`).

Two other paths deliver memory without a tool call. *Arriving memory* adds at
most three saved memories or turns that share distinctive words with the
user's turn, by BM25 with no model call (`source/pcs/arriving_memory.py:1-25`).
It is off under any activity scope (`source/pcs/arriving_delivery.py:91-98`).
A bounded startup map and the prepared continuity summary go into each
conversation's instructions (`source/pcs/startup_context.py`).

After a correction the old wording and vectors leave the index at once
(`source/tests/test_retrieval_index.py:30-41`). The new revision has no
vector until a maintenance pass embeds it, which the correction preview tells
the owner (`source/pcs/memory_inspection.py:22-26`).

## 7. Write Mechanics

Formation does not block the conversation. It runs over saved turns at quiet
moments or at Stop, defers when a turn arrives, and leaves turns pending when
it fails, so the lag before a memory is retrievable is one quiet interval or
one session (`source/pcs/memory_formation.py:1235`). No pass rewrites the
whole store; each takes a batch of pending turns and at most eight proposals
(`source/pcs/storage_processing.py:176`).

The host's checks are mechanical and specific. A draft may cite only supplied
turn ids, may not rest on assistant turns alone, may not revise an
owner-written memory, may not repeat an update, and may not shrink an existing
account past a size guard (`source/pcs/memory_formation.py:470-540`). A
second model call checks whether new passages were filed under an unrelated
account, and its verdict is *"never evidence, never stored"*
(`source/pcs/formation_placement.py:1-11`). Deduplication is the memory
model's job: it is shown candidate memories and told to revise rather than
duplicate.

## 8. Agent Integration

The conversation model has five memory verbs: `recall_memory`, `read_memory`,
`read_recall_original`, `remember_current_input` and `suggest_memory_thread`
(`source/pcs/provider_tools.py:116-124`, `:113`, `:126`). None deletes,
settles or approves. `remember_current_input` carries no text; the host
interprets the user's own recent words in a separate call, and only that
interpretation can create or revise a memory. Writing is
otherwise the background pass's job, not the conversation model's.

Disclosure of original turns to a cloud model needs a consent receipt that
names the conversation and memory provider and model; a change of destination
voids it (`source/pcs/evidence_admission.py:18-69`). Formation itself sends
turns and candidate memories to the memory provider whenever memory is on,
and the processor's docstring treats every candidate as provider disclosure
(`source/pcs/memory.py:5-8`).

## 9. Reliability, Safety, and Trust

**Provenance holds end to end.** A memory cites turn ids the host supplied,
the writer tag is set by the host and never read from the payload, and a
memory whose turns were later forgotten reports them as unavailable rather
than dropping the link (`source/pcs/storage_memories.py:126-135`). The
instruction to every memory model repeats that an authorship field inside a
payload is unverified content (`source/pcs/memory_authorship.py:102-110`).

**Nothing withholds a model-written memory.** The writer tag distinguishes
model from owner, and the owner's settled mark ranks a revision first, but
both are used for ranking and prose framing only
(`source/pcs/memory_threads.py:489-504`). A wrong model memory is recalled
until a later pass revises it or the owner corrects or forgets it.

**The trust state lives one layer up, on PCS's own views.** The Perspective
store, off by default (`source/pcs/perspective_store.py:28`), keeps views,
interests and inquiries that PCS forms about the person, each citing the
memories or turns it rests on. Each carries a stored state and a
`needs_review` latch (`:26`). Every vault commit runs the reconciler
(`source/pcs/storage.py:1387`), which latches a view when a cited memory or
turn is corrected, and latches its descendants in turn (`:500-532`). Search
and the startup frontier leave latched, parked and retired views out
(`:768`, `:901`). That is the `trust_state` mark, and it reaches only these
views. A memory the views rest on has no such state.

**A forgotten fact can come back.** The tombstone holds the turn's id and
position so that episode reconstruction does not join passages across the gap
(`source/pcs/source_omissions.py:1-5`). It holds no value, and formation does
not consult it. The deletion preview states the limit: *"unlinked copies and
future conversations are outside this deletion"*
(`source/pcs/memory_corrections.py:52`). Owner protection is keyed on the
memory id, so a new memory restating a corrected value is admissible. This is
why `tombstone` is withheld.

**The strict scope stops at the conversation model.** `memory_formation.py`,
`memory.py`, `storage_processing.py` and `background.py` never reference the
activity scope, so a formation pass during a story session reads unapproved
memories as candidates. That pass goes to the memory model, not to the
conversation, so the spoiler boundary holds; the disclosure boundary is the
memory provider's.

**Encryption covers the device, not rollback.** Rows are AES-GCM under a key
derived from the passphrase; an older valid copy of the vault opens without
complaint (`source/pcs/vault_backend.py:9-12`).

## 10. Tests, Evals, and Benchmarks

The suite is large and specific to the mechanisms above. The memory-threads
tests assert that a suggestion leaves links and lessons empty until accepted
(`source/tests/test_memory_threads_0_9_106.py:91-109`). The activity tests
assert that no approval transfers across a changed scope field
(`source/tests/test_activity_memory_approvals.py:89-95`), and that strict
recall never enters unrestricted search and never carries an unapproved
account (`:136-158`). The deletion tests seed a name across a memory, its
conversation and a second conversation, and assert after forgetting that the
name survives only in the second (`source/tests/test_deleted_context_0163.py:74-99`).

The CI recipe runs Python on Ubuntu and Windows, the JavaScript suite, a
Playwright journey and ruff, skipping six suites
(`source/.github/workflows/tests.yml:43-53`). It lives under `source/`, so
GitHub runs none of it for this repository. I ran nothing.

`source/support/` holds evaluation harnesses with synthetic cases: memory
quality, behaviour quality, memory navigation, semantic formation and
conversation quality. They prepare prompts and blank review sheets; a pass
needs an identified reviewer (`source/docs/developer/MEMORY_QUALITY_EVALUATION.md`).
No scored run is committed, and the release notes describe live results in
prose. No paper is associated with the project.

## 11. For Your Own Build

### Steal

- **Put the writer outside the payload and let the host stamp it.** A model
  cannot relabel its draft as the owner's, and every read can tell the two
  apart.
- **Make the owner's correction a revision automatic passes may not touch.**
  Keep the replaced wording in history and record whether it was wrong or
  only out of date.
- **Bind a destructive action to the preview the person read.** Recompute the
  scope at commit and refuse on any difference.
- **Replace search, not filter it, under a hard boundary.** An approved bundle
  keyed by a digest of the scope cannot leak through a ranker, a planner or a
  paging path.
- **Give the model a suggest verb and no accept verb** for anything a person
  should own.

### Avoid

- **A tombstone keyed on the deleted record.** It answers "where was the gap"
  and not "never again"; key the rejection on the value if forgetting must
  hold across conversations.
- **A model draft that is live on commit** when the product promises that the
  person is in charge of what it remembers. A candidate state costs one
  filter.
- **A boundary that covers the conversation and not the background pass**
  without saying so to the person who set it.

### Fit

This is a finished consumer product for one person on Windows, not a memory
library. It suits a reader studying provenance, correction custody and
disclosure control in a companion, and the code is unusually explicit about
what each guarantee does not cover. It does not suit anyone wanting a
component: the memory layer is woven through a 120,000-line application, the
history is one commit, and the build and test workflow is partly private. A
team that needs memory to stay forgotten, or a review gate on what the model
believes, has to add both.

## 12. Open Questions

- Was a value-keyed refusal considered for forgetting, given that the deletion
  preview already names the gap?
- Will a candidate state for automatic memories follow the suggestion queue
  that links and lessons already have?
- Is the CI recipe run anywhere, and what do the six excluded suites cover?
- Does the formation pass need to respect a strict story scope when the
  memory provider differs from the conversation provider?

## Appendix: File Index

- **Storage and schema:** `source/pcs/vault_backend.py`, `source/pcs/storage.py`
  (`_put`, `_retention_prune`), `source/pcs/storage_memories.py`,
  `source/pcs/source_omissions.py`, `source/pcs/revision_history.py`.
- **Write path:** `source/pcs/memory_formation.py`, `source/pcs/memory_contracts.py`,
  `source/pcs/formation_placement.py`, `source/pcs/storage_processing.py`,
  `source/pcs/requested_memory.py`, `source/pcs/memory_authorship.py`.
- **Retrieval:** `source/pcs/retrieval_index.py`, `source/pcs/memory_recall.py`,
  `source/pcs/arriving_memory.py`, `source/pcs/arriving_delivery.py`.
- **Correction and forgetting:** `source/pcs/memory_corrections.py`,
  `source/pcs/learning_store.py` (`require_deletion_preview`),
  `source/pcs/memory_routes.py`.
- **Owner layer and scope:** `source/pcs/memory_threads.py`,
  `source/pcs/memory_thread_routes.py`, `source/pcs/activity_memory.py`,
  `source/pcs/companion_scope.py`, `source/pcs/evidence_admission.py`.
- **Tests and evals:** `source/tests/test_memory_threads_0_9_106.py`,
  `source/tests/test_activity_memory_approvals.py`,
  `source/tests/test_retrieval_index.py`, `source/tests/test_deleted_context_0163.py`,
  `source/support/memory_quality_eval.py`, `source/.github/workflows/tests.yml`.

### Recorded searches

Run with `git grep` from the repository root at the pin. Each pattern was
first run against a term it ought to match.

- `git grep -n -E '"name": "(accept|approve|settle|resolve|dismiss)' -- source/pcs` — no match; control `git grep -c -E '"name": "suggest_memory_thread"' -- source/pcs` — 1, in `memory_threads.py`.
- `git grep -n -i -E 'valid_from|valid_until|valid_at|occurred_at|effective_at' -- source/pcs` — `costs.py`, `cost_catalog.py` and `cost_meter.py` only, all price-card validity.
- `git grep -n -i -E 'append-only|audit log|audit trail' -- source/pcs` — prompt-assembly comments and `storage_episodes.py:70` on saved turns; no mutation log. Control `git grep -c -i -E 'tombstone' -- source/pcs/source_omissions.py` — 12.
- `git grep -n -E 'strict_scope|companion_scope' -- source/pcs/memory_formation.py source/pcs/memory.py source/pcs/storage_processing.py source/pcs/background.py` — no match; control `git grep -c -E 'strict_scope' -- source/pcs/memory_recall.py` — 2.
- `git grep -n -E 'source_tombstones"\]\[' -- source/pcs` — one writer, `source_omissions.py:36`.
- `git grep -n -E 'settled_first|settled_ids' -- source/pcs` — `memory_recall.py:543-544` for ordering and `memory_areas.py` for counts; no read excludes an unsettled record.
- `git grep -n -i -E '(^|[^[:alnum:]_])(ttl|decay|expires_at)([^[:alnum:]_]|$)' -- source/pcs/storage.py source/pcs/storage_memories.py source/pcs/memory_formation.py source/pcs/memory_recall.py source/pcs/retrieval_index.py` — no match; control with `expired` against `source/pcs/memory_threads.py` — 9.
- `git grep -n -E 'remove_memories\(' -- source/pcs` — the definition and `storage_memories.py:629`, `:674`, inside `delete_memory` and `delete_source`.
- `git ls-files | grep -E '(^|/)\.github/workflows/'` — `source/.github/workflows/linux-preview.yml` and `tests.yml` only; the root `.github` holds `FUNDING.yml`.

## History

**2026-12-15** — [`4b2f66353d125f6268f09e731515f7509c42cd36`](https://github.com/PCS-PersonalContinuitySystem/PCS/commit/4b2f66353d125f6268f09e731515f7509c42cd36) — first report, at the commit adding the PCS 1.0.0 source, dated 15 December 2026. Four marks: `scope_enforced` and `negative_eval` on the story-activity approvals, `human_review` on suggested links and lessons, `trust_state` on the opt-in Perspective store ([section 9](#9-reliability-safety-and-trust) carries the withheld ones). Screened before reading: no auto-run surface, `source/tests/conftest.py` executes under pytest, `source/pyproject.toml` inside the cooldown. Read with `git grep` and `sed`; nothing installed, built or run.

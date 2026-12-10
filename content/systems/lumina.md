---
title: "Lumina"
eyebrow: "A local desktop agent whose always-injected memory layers open only to a click in the owner's review dialog"
description: "A local-first PySide6 desktop agent whose SQLite memory admits a record to its always-injected layers only on a click in the owner's review dialog."
root: ../..
page_kind: system
source_name: "Bino5150/lumina"
source_url: https://github.com/Bino5150/lumina
archive_name: "Bino5150--lumina"
revision: 2fb456527cbcb5bbb2183487cb355e70a9be235b
revision_url: https://github.com/Bino5150/lumina/commit/2fb456527cbcb5bbb2183487cb355e70a9be235b
analyzed_at: 2026-12-10
licence: "Apache-2.0 in LICENSE, unmodified; no rider, and no manifest asserts another licence"
size: "110,239 lines of Python in 254 non-test modules; the memory is tools/palace.py (1,861 lines), tools/memory.py (415), core/palace_promotion.py (491), tools/palace_readback.py (604), tools/palace_view.py (745) and tools/pending_actions.py (198), beside core/palace_guard.py (1,116), which nothing outside tests calls"
activity: "352 commits from 12 June to 9 December 2026, authored as Bino5150 (338), Bino (10), Bino the Great (3) and Lumina AI (1)"
tests: "7,668 test functions in 372 files (162,806 lines), 355 of them in 14 tests/test_palace_*.py files; a GitHub Actions workflow runs tests/ and a PySide6 job drives the promotion dialog. Not run here"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "Memory Palace — palace_recall and the injected block | tools/palace.py:1560-1561, :1164, tests/test_search_safety_c0.py:125-139, tests/test_palace_guard_01b2_delete_propagation.py:214-221 | the fixture holds a live drawer, drawers in two withheld closets and one drawer whose closet does not exist; palace_recall must return the live drawer and must not return the other three. A second case asserts that a closet withheld after a deletion stays out of build_context_block and palace_recall | tests/test_search_safety_c0.py:125 test_palace_eligibility_and_provenance_are_source_based"
stack_storage: "sqlite, files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A flat memory row of at most 512 characters, mirrored into a verbatim Palace drawer, a segment of an abbreviation-compressed rolling closet per room and layer, and a Hall fact when the label maps to one; the model can also write drawers and Hall facts directly. Idle-time dream summaries and compaction summaries are drawers in a per-chat nightstand room"
  storage: "One SQLite file, DATA_DIR/memory/lumina.db: memories, palace_wings, palace_rooms, palace_closets, palace_drawers, palace_halls and palace_promotion_receipts. Promotion requests and staged deletions are a JSON queue with a JSONL audit file beside it"
  retrieval: "Owner sessions get Layers 0 and 1 whole, then Layer 2 closets in recency order to a token budget and an inject limit, with the current chat's closet pinned; palace_recall and search_memory are literal LIKE substring searches over drawers and flat rows. No embedding, no FTS on memory"
  write: "Model tools save_memory, palace_remember and palace_hall write at once, every one marked lower-trust; the owner adds trusted rows in Settings; Dreaming summarises an idle chat into its nightstand room by default; compaction is off by default"
  update_delete: "No update path and no supersession. Deleting a flat memory removes its linked drawer, Hall row and closet segment in one transaction, and withholds a closet that cannot be rebuilt exactly; the agent's delete_memory only stages that. palace_undo_write deletes a stamped dream or compaction drawer. A drawer written by palace_remember, or a Hall fact written by palace_hall, has no deletion path"
  scoping: "One store per installation. The whole Palace block is injected only into sessions built with owner=True; non-owner channels get a tool profile without the memory readers. Labels and wings narrow a search and grant nothing"
  integration: "A PySide6 desktop app and CLI with Telegram, Discord and Wire channels; memory reaches the model through the system prompt and six Palace tools plus four flat-memory tools; reviews happen in Settings"
  background: "Dreaming on chat idle, on by default, and owner profile curation in the same pass; context compaction off by default; manual /compact on demand"
  trust: "A per-row untrusted bit, set on every model and synthesis write, frames the text as data in the prompt and filters nothing; L0/L1 placement needs a capability only the startup seed and the owner's review click can mint; a withheld closet is excluded from every read and nothing restores it"
  strengths: "A privileged-layer boundary enforced in the writers themselves by an unforgeable capability; an owner review bound to a digest of the live record, single-use and short-lived; deletion that settles derived closets by exact rebuild or withholding instead of string surgery"
  risks: "The review gates placement, not admission; withheld closets have no review surface and the integrity scanner that would find them is not wired; model-written drawers and Hall facts cannot be deleted; rolling closets grow without bound; flat memories are cut to 512 characters without saying so"
---

## 1. Executive Summary

Lumina is a local-first desktop agent in Python and PySide6. Its memory is one
SQLite file that borrows [MemPalace](../mempalace/)'s vocabulary — wings,
rooms, closets, drawers, halls and layers 0 to 3 — and implements it in-tree,
with no MemPalace package imported or listed in `requirements.txt`. The notable
part is the boundary around the two always-injected layers: a model asking for
layer 0 or 1 gets layer 2 and a staged request, and only a click in the owner's
review dialog moves the record. The weak part is what that boundary does not
cover. The record is live at layer 2 while it waits, a drawer the model writes
directly cannot be deleted, and a closet withheld after a deletion never comes
back.

The engineering around this is unusually explicit. Deletion of a flat memory
removes every Palace copy it produced in one transaction, rebuilds a shared
closet byte for byte where its stored text still equals its drawers, and
withholds it from every read where it does not. Every write a model or a
background pass makes carries a lower-trust bit, and the prompt frames those
segments as data. The commit history names each change after an internal
campaign (`PALACE-GUARD-01B-1` to `-4`, `CASTLE-WALLS-REPAIR-03`), and the
docstrings record the defect each closed.

Retrieval is plain. Recall is a literal `LIKE` substring search, the injected
block is ordered by recency, and there is no correction primitive: the readback
tool says so and flags later entries containing correction wording instead.
No paper and no memory benchmark are in the tree.

## 2. Mental Model

A memory is text the owner or the model chose to keep. Nothing is extracted from
a conversation into facts except by Dreaming, which summarises an idle chat into
one drawer, and by compaction, which does the same for trimmed turns. Neither
merges with, contradicts or replaces an existing record.

**Two stores, one write.** `save_memory` inserts a flat row and, in the same
transaction, a verbatim drawer linked to it by `source_memory_id`, a compressed
segment appended to that room's rolling closet, and a Hall fact when the label
maps to a hall (`tools/memory.py:71-127`). The flat store is the list the owner
sees in Settings; the Palace is what reaches the prompt.

**Layer is persistence, not belief.** Layers 0 and 1 are injected into every
owner turn and exempt from the inject limit (`tools/palace.py:1204-1220`,
`:1244-1281`). Layer 2 competes for the rest of the budget by recency. Layer 3
is searchable and never injected. A record reaches layer 0 or 1 only through a
`PrivilegedAdmission`, which the generic writers do not accept at all
(`tools/palace.py:414-424`).

**Trust is provenance, and it never filters.** `untrusted` is a per-row bit.
Every model-callable writer sets it (`tools/memory.py:273-277`,
`tools/palace.py:1750-1766`), Dreaming sets it (`core/dreaming.py:173-190`),
and only the owner typing into Settings clears it
(`ui/settings/memory_tab.py:306-317`). Its one effect is framing: the segment
renders inside `tag_untrusted`'s bracket (`core/context.py:64-79`). Promotion
moves a lower-trust record to layer 1 and leaves it lower-trust
(`core/palace_promotion.py:27-30`).

**How a memory stops being one.** There is no supersession and no update. A
record dies when the flat memory it came from is deleted, or when it is a
stamped dream or compaction drawer and someone calls `palace_undo_write`. A
closet whose stored text no longer equals its drawers' render is not rewritten
on deletion: it is marked `withheld_reason` and leaves every read path, and no
code clears that mark (`tools/palace.py:738-829`). A model-written drawer or
Hall fact has no exit.

```text
                 save_memory / palace_remember / palace_hall / Dreaming
                                        │
                     ┌──────── L2 (or L3), live ────────┐
  request for 0/1 ──►│  staged pointer in pending queue  │
                     └──────────────┬────────────────────┘
       owner click, digest matches  │            source memory deleted
                                    ▼                     │
                     L0 / L1 own closet + receipt         ▼
                                              closet exact? ── yes ─► rebuilt
                                                    │
                                                    no ─► withheld (no exit)
```

```mermaid
%% caption: A model's request for a privileged layer lands at layer 2 and waits for the owner's click; deletion rebuilds a closet exactly or withholds it for good
flowchart TD
  ask["palace_remember or<br/>palace_hall, layer N"]
  ask --> strict{"N is an int,<br/>exactly 0 or 1?"}
  strict -->|"no"| l2["Written at L2<br/>or L3, untrusted=1"]
  strict -->|"yes"| staged["Written at L2,<br/>pointer staged in<br/>pending_actions.json"]
  staged --> l2
  staged --> dialog{"Owner opens review:<br/>live record, digest"}
  dialog -->|"Cancel, Enter,<br/>changed, 120 s"| l2
  dialog -->|"Approve click"| priv["Own closet at L0/L1,<br/>receipt row written"]
  priv --> inject["Owner prompt: L0, L1,<br/>then L2 by recency"]
  l2 --> inject
  inject ~~~ del
  del["Flat memory deleted:<br/>Settings, or approved<br/>delete_memory"]
  del --> exact{"Closet text equals<br/>its drawers' render?"}
  exact -->|"yes"| rebuilt["Rebuilt from<br/>the survivors"]
  exact -->|"no"| held["withheld_reason set:<br/>out of prompt and<br/>search, nothing clears it"]
```

## 3. Architecture

Lumina is a PySide6 desktop application with a CLI mode, fourteen LLM backends
and remote channels for Telegram, Discord and an optional peer protocol called
Wire. The memory modules are `tools/memory.py` (flat store and chat
persistence), `tools/palace.py` (schema, writers, injection, recall, undo,
tool registration), `tools/palace_view.py` and `tools/palace_readback.py` (the
shortened resident block and exact readback of its references),
`tools/pending_actions.py` (the staging queue), `core/palace_promotion.py` and
`ui/palace_promotion_review.py` (owner promotion), and `core/dreaming.py`.

Everything is in one SQLite database, `DATA_DIR/memory/lumina.db`
(`config.py:66`), opened through `core.db.connect` with WAL, a busy timeout
and foreign keys on (`core/db.py:21-36`). The staging queue and its audit log
are files in the same directory (`tools/pending_actions.py:24-25`). Chat
history is a separate table set with an FTS5 index; nothing in the Palace uses
FTS or embeddings.

### Deployment and ergonomics

Nothing runs besides the app and a model backend. Storing a memory needs no key
and no network; summarising one for Dreaming needs whichever backend is
configured. Install is a `pip install -r requirements.txt` and `start_lumina.sh`.
The store is ordinary SQLite, readable with any client, and repairable by hand at
the cost of everything the promotion and deletion code is careful about. Settings
offers a one-click zip backup of the data directory (`core/memory_backup.py`).

## 4. Essential Implementation Paths

**Capture.** `save_memory` truncates content to 512 characters, opens
`BEGIN IMMEDIATE`, inserts the flat row, calls `_store_in_conn` with the row's
id, adds a Hall row when `LABEL_TO_HALL` maps the label, and commits or rolls
back as one (`tools/memory.py:71-127`). The tool the model holds passes
`untrusted=True` (`:273-277`). `palace_remember` and `palace_hall` go through
`_admit_model_layer`, which accepts only a real `int`; `True`, `1.0` and `"1"`
fall back to layer 2 without staging anything (`tools/palace.py:1701-1730`).

**Privileged admission.** `_store_in_conn` and `_store_hall_in_conn` call
`_refuse_generic_privileged_layer` before writing any row
(`tools/palace.py:414-424`, `:1013-1021`, `:1131-1140`). The only functions
that place a row below layer 2 are `_insert_closet_row` and `_insert_hall_row`
presented with a `PrivilegedAdmission`, which only `_seed_l0` and the
promotion executor can mint (`:299-412`, `:475-499`).

**Promotion.** The wrapper writes at layer 2, then `stage_palace_promotion`
records a closed payload of kind, id and destination
(`tools/pending_actions.py:93-105`). The generic approval, `_apply_action`,
refuses that kind (`:159-166`). Settings routes it to
`PalacePromotionReviewDialog` built from `capture_promotion_snapshot`, a live
read digested over every bound field (`ui/settings/tools_tab.py:444-497`,
`core/palace_promotion.py:155-189`). The Approve click mints an
`OwnerPromotionApproval`; `promote_with_owner_approval` pops it from a private
registry, checks the 120-second expiry, re-captures the snapshot inside
`BEGIN IMMEDIATE`, refuses on a digest mismatch, moves the record and inserts a
`palace_promotion_receipts` row (`core/palace_promotion.py:391-491`).
`accept()` and Enter reject (`ui/palace_promotion_review.py:85-91`).

**Injection.** `ContextManager._build_system_prompt` calls
`build_resident_block` only when `self.owner` is true
(`core/context.py:258-271`). The selection is `build_context_block`'s: closets
from `load_layer`, which excludes withheld closets (`tools/palace.py:1150-1168`),
Hall rows per layer, the current chat's pinned closet, and the rest of layer 2
sorted by `decay_engine.sort_by_recency` (`:1244-1281`). Closets over 6,000
characters render their newest segments whole and older ones as references
(`tools/palace_view.py:20-24`, `:73`).

**Recall.** `palace_recall` is a literal `LIKE` over drawer content, excluding
drawers whose closet is withheld or missing, newest first, five by default and
at most twenty (`tools/palace.py:1533-1587`). `search_memory` does the same over
the flat table and does not fall through to the Palace (`tools/memory.py:143-158`).
With `ref`, `read_ref` returns one record verbatim in pages and lists later
entries of the same closet that carry correction wording
(`tools/palace_readback.py:42-49`, `:71-75`).

**Delete.** The model's `delete_memory` stages and returns
(`tools/memory.py:265-268`). The owner's Settings delete and an approved staged
delete both call `delete_memory_with_derivatives`, which settles each linked
drawer through `_remove_drawer_in_conn`, deletes linked Hall rows, then the
flat row (`tools/memory.py:182-241`, `ui/settings/memory_tab.py:326-340`).
`palace_undo_write` deletes one drawer only when `_undo_refusal` finds an
`origin` stamp, a nightstand room, matching tags, the lower-trust bit and a
layer-2 closet (`tools/palace.py:1622-1695`).

**Background.** `on_session_idle` runs the dream sweep: the last 40 messages
since the previous sweep, a summarisation call, and a `palace_store` at layer
2 with `origin="dream_sweep"`; the same pass rewrites `human_profile_curated`
from the owner's own messages only (`core/dreaming.py:104-238`).

## 5. Memory Data Model

`memories` holds `id`, `label`, `content`, `created_at` and `untrusted`
(`tools/memory.py:20-38`). `palace_drawers` holds the verbatim content, JSON
`tags`, `untrusted`, `created_at`, a nullable `closet_id`, and two later
columns: `source_memory_id`, a foreign key to `memories` with no cascade, and
`origin`, stamped only by the synthesis writers (`tools/palace.py:86-112`,
`:154-185`). `palace_closets` carries `layer`, the compressed text,
`token_est`, `ever_had_untrusted_merge`, `withheld_reason` and `admission`.
`palace_halls` carries `hall`, `compressed`, `layer`, `untrusted`,
`source_memory_id` and `admission` (`:115-122`, `:136-200`).

Layer lives on the closet, so a drawer's layer is its closet's. A layer-2
closet is a rolling merge: each new drawer in the room appends `" | "` and its
segment to the one open closet (`tools/palace.py:1068-1088`). Every column that
records provenance migrates as `NULL` and is never inferred for old rows; a
`NULL` `admission` on a layer-0 row means "legacy", not "trusted"
(`:187-200`).

There is one time field per row, `created_at`, plus `updated_at` on closets.
No column records when a fact was true. There is no user, project or agent key
on any memory row.

## 6. Retrieval Mechanics

Injection is unconditional for the owner: every turn rebuilds the system prompt
with the whole of layers 0 and 1 and as much of layer 2 as the remaining token
budget and `MEMORY_INJECT_LIMIT` allow (`core/context.py:258-271`). The
"temporal decay" is an exponential weight on `updated_at` used only as a sort
key, so it orders closets by recency and removes nothing
(`tools/temporal_decay.py:46-76`). A rolling closet is updated on every append,
so one busy room stays at the head of layer 2 however old its first segments
are.

On-demand recall is lexical and literal: `%`, `_` and `\` match themselves, and
there is no ranking beyond newest-first (`tools/palace.py:1559-1561`). Recall
returns the first 300 characters of each drawer with its wing, room, time,
recorded origin and trust, and says "owner authorship unverified" on every hit
(`:1576-1582`). Hall facts are injected but not searchable: `palace_recall`
reads drawers only.

## 7. Write Mechanics

All model writes are synchronous single transactions with no model call on the
path, so a saved memory is searchable when the tool returns and can join the
injected block at the next root turn (`tools/palace.py:1322-1342`). The flat
store silently truncates to 512 characters, and the save receipt does not say
so (`tools/memory.py:88-89`, `:126-127`).

There is no deduplication. Saving the same sentence twice yields two rows, two
drawers and two segments in the same closet. There is no conflict handling: a
correcting memory is another memory, and `read_ref` reports later entries with
words such as *no longer* or *actually* as flags, not as authority
(`tools/palace_readback.py:71-75`).

Dreaming is the one background writer on by default (`config.py:267`). It runs
on chat idle, costs one summarisation call over at most 40 messages, and writes
one drawer. Its watermark, `_last_dream_sweep`, is a module-level dict
(`core/dreaming.py:69`, `:143-145`), so after a restart the first sweep of a chat
reads its last 40 messages again and can summarise turns already summarised.
Nothing re-reads or rewrites the whole store.

## 8. Agent Integration

An owner session registers four flat-memory tools and six Palace tools
(`tools/memory.py:271-325`, `tools/palace.py:1769-1861`). `palace_review_writes`
and `palace_undo_write` are owner-only (`core/tool_profiles.py:235-238`). The
`discord_safe` profile omits every memory reader and says why in its
description (`tool_profiles/discord_safe.json:3`), and the passive Palace block
is behind the `owner` flag rather than the tool registry, a split the comment
at `core/context.py:238-244` records as found after a Discord session recited
the owner's details.

The model is expected to save explicitly; the tool descriptions say what a
layer request does. Session continuity comes from pinning the current chat's
nightstand closet into the block (`tools/palace.py:1188-1202`). Adapting the
memory to another agent means lifting `tools/palace.py` and its promotion
modules, which assume one owner, one SQLite file and a Qt settings window as
the approver.

## 9. Reliability, Safety, and Trust

**The owner review is real, and it is why `human_review` is withheld only
narrowly.** The approval is an object only a module-private
token constructs, it carries an id whose bound facts live in a private
registry, and it cannot be copied, pickled or subclassed
(`core/palace_promotion.py:340-415`). A source-scan test fails if anything but
the dialog's click handler references the mint or the executor
(`tests/test_palace_guard_01b4_owner_promotion.py:983-993`). The queue entry is
treated as a forgeable pointer, which it is: `write_file` is an owner tool and
the queue is a JSON file in the data directory. The approval is minted only by
the Settings click, bound to a digest of every field the owner was shown, spent
once and expired after 120 seconds (`ui/palace_promotion_review.py:65-91`,
`core/palace_promotion.py:391-491`).

**What it gates is placement.** The record is written at layer 2 before the
request is staged, so it is searchable and can be injected while it waits
(`tools/palace.py:1750-1757`). The mark asks that a memory wait in a state
until someone the producer cannot be resolves it, and every system credited
with it withholds the waiting item from retrieval. Here the click decides
whether a record becomes permanent in layers 0 and 1, not whether it is used,
so the mark is withheld. The module also states its own limit:
the capability *"is not a defense against hostile in-process Python or direct
database access"* (`core/palace_promotion.py:32-34`), and the agent's
`run_command` and `run_python` run as the same user as the database file.

**Withheld is a quarantine with no exit.** Readers treat any non-`NULL`
`withheld_reason` as excluded, an unknown value included
(`tools/palace.py:176-181`, `:1164`, `:1560`). The one writer sets it
(`:824-828`), and nothing clears it; a withheld closet leaves the store only
when its last drawer is deleted (`:796-805`). Settings has no list of withheld
closets. `core/palace_guard.py`, a read-only scanner that would report them and
propose remediation, has no caller outside `tests/`. This is why `trust_state`
is withheld: the field filters every read and holds nothing epistemic, since it
records that a derived render can no longer be trusted to match its sources,
and no actor moves a closet out of it. The `untrusted` bit is discrete and
stored, and no read excludes on it.

**Deletion is exact where it reaches and stops where the docs say.** A deleted
flat memory takes its linked copies; legacy rows saved before linkage are
deleted flat-only and the result says so (`tools/memory.py:176-179`, `:249-250`). The same
text survives in dream summaries, chat history and backups (`docs/memory.md:30-31`).
A drawer from `palace_remember` or a row from `palace_hall` has no
`source_memory_id` and no `origin`, so neither deletion path accepts it; the
only `DELETE FROM palace_drawers` is inside `_extract_drawer_in_conn`.

**Audit is two partial records.** `palace_promotion_receipts` is insert-only and
keyed on the approval id, so it records every promotion and refuses a replay
(`tools/palace.py:202-225`, `core/palace_promotion.py:450-484`).
`pending_actions_audit.log` appends staged, approved, rejected and refused
events for the queue (`tools/pending_actions.py:44-58`). Neither records a save,
a Settings delete or an undo, and the second is a file the agent can write. So
`audit_log` is withheld.

**Smaller defects.** The startup seed writes `STACK: lmstudio+qwen3+pyside6 |
PLATFORM: linux-mint` into every installation's layer 0 regardless of what is
installed (`tools/palace.py:488-492`). Rolling closets grow without bound; the
resident view hides that from the prompt and not from disk.

No authorisation or data-exposure vulnerability was found that would need
private disclosure. The repository has no `SECURITY.md`; `docs/security.md`
describes the trust model.

## 10. Tests, Evals, and Benchmarks

The tree carries 7,668 test functions in 372 files, and the workflow at
`.github/workflows/tests.yml:49` runs `pytest tests/`, with a separate PySide6
job for the promotion dialog (`:130-137`). I ran none of them.

The memory cases are specific and adversarial. `test_search_safety_c0.py`
seeds a live drawer, drawers in two withheld closets and a drawer pointing at a
missing closet, then asserts the live one is in `palace_recall`'s output and
the three others are not (`tests/test_search_safety_c0.py:125-139`). That is a
negative retrieval assertion with a live control, and earns `negative_eval`. The
deletion suite asserts a withheld closet's text stays out of the injected block
and recall, that a later save opens a fresh closet, and that a rebuild never
un-withholds (`tests/test_palace_guard_01b2_delete_propagation.py:214-247`).
The promotion suites cover forged, replayed, expired and stale approvals and
drive the real dialog with Qt mouse events
(`tests/test_palace_guard_01b4_owner_promotion_qt.py:180-329`).

No retrieval-quality evaluation, memory benchmark or paper is in the tree. A
test I would want: save a memory, write a drawer with `palace_remember`, then
ask whether any owner or agent path can remove the second.

## 11. For Your Own Build

### Steal

- **Make privileged placement a capability the generic writer cannot take.**
  An argument-free refusal in the shared write path beats a check in each
  caller.
- **Bind an approval to a digest of the live record the person saw,** spend it
  once inside the write transaction, and refuse on any change.
- **Treat the request queue as a pointer, never as an approval,** and render the
  review from a fresh read.
- **Settle a derived summary on deletion by exact rebuild or withholding,** never
  by splicing text out of it.
- **Default every model and synthesis write to lower trust,** and let promotion
  change layer without changing trust.

### Avoid

- **A quarantine state with no review surface.** If a state says "pending
  review", ship the reviewer, or name the state for what it is.
- **A write tool with no matching delete.** Every writer the model holds needs
  a path that removes what it wrote.
- **Sorting by `updated_at` on a container that every append touches.** The
  oldest fact in a busy room never ages.
- **A process-local watermark for a durable background writer.**

### Fit

This suits one person running a local agent who wants a small set of facts
always in front of the model, and wants to decide personally what earns that
place. The cost is a Qt window as the only approver, a lexical store, and no
way to correct a fact except by adding another. Anyone needing recall quality,
more than one user, or memory that waits for review before it is used at all
needs a different design. The promotion and deletion modules still repay a
read for the boundary alone.

## 12. Open Questions

- Is a review surface for withheld closets planned, and will `palace_guard` be
  wired to feed it?
- Should `palace_remember` and `palace_hall` writes be deletable, and by whom?
- Is the layer-0 seed string meant to describe the maintainer's machine only?
- Does the "correction primitive" the readback module anticipates
  (`tools/palace_readback.py:42-44`) mean owner-confirmed supersession?

## Appendix: File Index

- **Storage and schema:** `tools/palace.py` (`init_palace_db`, admission
  section), `tools/memory.py` (`init_memory_db`), `core/db.py`.
- **Write path:** `tools/memory.py` (`save_memory`), `tools/palace.py`
  (`palace_store`, `_store_in_conn`, `_admit_model_layer`,
  `_palace_remember_tool`, `_palace_hall_tool`), `ui/settings/memory_tab.py`.
- **Promotion and review:** `tools/pending_actions.py`,
  `core/palace_promotion.py`, `ui/palace_promotion_review.py`,
  `ui/settings/tools_tab.py`.
- **Retrieval and injection:** `tools/palace.py` (`load_layer`,
  `build_context_block`, `build_resident_block`, `palace_recall`),
  `tools/palace_view.py`, `tools/palace_readback.py`, `core/context.py`,
  `tools/temporal_decay.py`.
- **Deletion:** `tools/memory.py` (`delete_memory_with_derivatives`),
  `tools/palace.py` (`_extract_drawer_in_conn`, `palace_undo_write`).
- **Background:** `core/dreaming.py`, `core/manual_compaction.py`.
- **Unwired:** `core/palace_guard.py`.
- **Tests:** `tests/test_search_safety_c0.py`,
  `tests/test_palace_guard_01b2_delete_propagation.py`,
  `tests/test_palace_guard_01b4_owner_promotion.py`,
  `tests/test_palace_guard_01b4_owner_promotion_qt.py`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -i -E 'import mempalace|from mempalace'` — no match; control `git grep -c -E 'from tools import palace' -- '*.py'` matches in `core/palace_promotion.py` and two test files. `grep -i -c palace requirements.txt` — 0.
- `git grep -n -E 'palace_guard' -- '*.py' ':!tests'` — only `core/palace_guard.py` itself; control `git grep -c palace_guard -- tests` matches two files.
- `git grep -n -E 'SET withheld_reason' -- '*.py' ':!tests'` — one writer, `tools/palace.py:826`; no statement sets it back to `NULL`.
- `git grep -n -E 'DELETE FROM (palace_|memories)' -- '*.py' ':!tests'` — `tools/memory.py:225`, `:227` and `tools/palace.py:715`, `:777`, `:804`, `:810`, plus a comment in `core/tool_profiles.py`; the drawer delete at `:777` is reached from `delete_memory_with_derivatives` and `palace_undo_write` only.
- `git grep -n -E 'palace_promotion_receipts' -- '*.py' ':!tests'` — the `CREATE TABLE`, one `SELECT` and one `INSERT`; no `UPDATE` or `DELETE`.
- `git grep -n -E 'mint_owner_promotion_approval|promote_with_owner_approval|_apply_action\(' -- '*.py' ':!tests'` — definitions, docstrings, `ui/palace_promotion_review.py:73`, `:77` and `ui/settings/tools_tab.py:464`; no tool registration.
- `git grep -n -E 'untrusted *(=|!=|<>) *[01]' -- '*.py' ':!tests'` — matches only in `core/palace_guard.py` and display text in `core/palace_promotion.py:303`; no retrieval query filters on the bit.
- `git grep -n -i -E 'valid_from|valid_to|valid_until|invalid_at|invalidated_at|superseded_by' -- '*.py' ':!tests'` — a scheduler column and unrelated tokens; nothing on a memory table.
- `git grep -n -i -E 'tombstone' -- '*.py' ':!tests'` — no match.
- `git grep -n -i 'withheld' -- ui` — one hit, `ui/settings/memory_tab.py:345`, which reports a deletion's outcome; no view lists or clears withheld closets. Control: the same pattern over `tools` matches `tools/palace.py`.
- `git grep -n -i -E 'arxiv|bibtex|@article|@misc|doi\.org|CITATION' -- README.md docs` and `git grep -n -i -E 'locomo|longmemeval'` — no match.

## History

**2026-12-10** — [`2fb456527cbcb5bbb2183487cb355e70a9be235b`](https://github.com/Bino5150/lumina/commit/2fb456527cbcb5bbb2183487cb355e70a9be235b) — first report, at the commit routing Wire requests into Prime review intake, dated 9 December 2026. One mark, `negative_eval` on `palace_recall` ([section 10](#10-tests-evals-and-benchmarks)); `human_review` withheld, because the owner's promotion review gates placement into layers 0 and 1 while the record is already live at layer 2 ([section 9](#9-reliability-safety-and-trust)). Screened before reading: no auto-run surface, one build-time execution surface, one dependency file inside the cooldown window. Read with `git grep` and `sed`; nothing installed, built or run. The repository was examined on 2026-07-30 and excluded on the reading that its memory wrote through to the MemPalace package; at [`657677d1e50884be91e4b667cdba750d16c4db35`](https://github.com/Bino5150/lumina/commit/657677d1e50884be91e4b667cdba750d16c4db35), dated 29 July 2026, the write-through target was already the in-tree `tools/palace.py`.

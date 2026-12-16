---
title: "Huiran-cerebro"
eyebrow: "A status every read honours but one"
description: "A single-file SQLite memory hub whose fragments move through review, merge and soft-delete states by hand, honoured by every read but the semantic arm."
root: ../..
page_kind: system
source_name: "qilunuojiang9-hue/Huiran-cerebro"
source_url: https://github.com/qilunuojiang9-hue/Huiran-cerebro
archive_name: "qilunuojiang9-hue--Huiran-cerebro"
revision: a2a77c9e270c234c3619f8777c490a419c8fb832
revision_url: https://github.com/qilunuojiang9-hue/Huiran-cerebro/commit/a2a77c9e270c234c3619f8777c490a419c8fb832
analyzed_at: 2026-12-16
capabilities: "bitemporal, scope_enforced, audit_log, negative_eval"
licence: "MIT"
size: "6,464 lines of Python in 17 files; `cyber_brain.py`, which holds the schema and every memory operation, is 2,269 of them, and the test script 668"
activity: "44 commits on master by two author names, 10 September – 20 November 2026; five are merges of pull requests from the second author"
tests: "`tools/test_cyber_brain.py`, 87 checks over temporary databases, which the CHANGELOG reports passing; not run for this reading. Three Playwright smoke scripts drive a running web console"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
capability_evidence:
  bitemporal: "entity_link relation graph | cyber_brain.py:53-62, :459-506, :548-574 | each link row carries a half-open valid_from and valid_until window beside created_at as record time. link() inserts a row rather than overwriting, closes an open row at the start of a later one, and takes valid_from from the CLI --valid-from flag or the web console, so validity and record time diverge on a reachable path. neighbors(as_of) answers the valid-time question. Nothing reads created_at, a valid_until passed while a row is open adds an overlapping row instead of ending it, and the start-of-day client ledger ignores the window | tools/test_cyber_brain.py section 7"
  scope_enforced: "namespace on fragments, entities, content items and documents | cyber_brain.py:669-695, :942-984, :1299-1329, :1588-1627, mcp_server.py:95-135 | written by add_fragment, add_entity, add_content and add_document from the CLI --namespace flags and the MCP add_memory and add_content tools; applied as AND namespace=? or a row check by keyword, content, entity, knowledge-base and semantic search and by list_fragments when a namespace is passed, with a deleted target excluded from the semantic check. With no namespace every read returns every partition, and the MCP recall tool, daily_context and rolling summaries take none | tools/test_cyber_brain.py section 6"
  audit_log: "memory_mutations on the one SQLite store | cyber_brain.py:237-245, :1237-1259 | an INSERT-only table that no UPDATE or DELETE names, written after fragment, entity, content and document inserts, a content update with before and after values, a link, and every fragment transition: delete, restore, submit_review, approve, reject, merge and unmerge. delete_content, clean_zero_width_links, the importance updates in lifecycle_apply and the closing update in link() write nothing, and _log_mutation commits separately and swallows its own failure | tools/test_cyber_brain.py sections 1, 8, 9 and 10"
  negative_eval: "fragment keyword read path | tools/test_cyber_brain.py:92-96, :284-292, :485-487, :552-554, :581-583 | search_memory is asserted not to return a merged fragment while returning its identical-text active twin, not to return a default-partition fragment under namespace work while returning the work one, and not to return a soft-deleted, pending or rejected fragment, with restore and approve asserted to bring it back. One daily_context check ends in or True and cannot fail, and no case reaches search_semantic | tools/test_cyber_brain.py"
matrix:
  memory_unit: "A memory fragment — type, subject, content, entities, tags, status, soft-delete timestamp, source reference, embedding state, importance and namespace — beside content items, knowledge-base chunks and a typed entity graph whose links carry validity windows"
  storage: "One SQLite file with FTS5 trigram tokenisation for Chinese, an embeddings table, a mutation table, and no service dependency"
  retrieval: "FTS5 trigram plus `bge-small-zh-v1.5` embeddings fused by reciprocal rank, over fragments, rolling summaries and knowledge-base chunks, narrowed to one namespace when the caller passes one"
  write: "CLI subcommands, a web console, or MCP tools; every insert lands `active`, in `default` unless a namespace is passed; session check-ins skip a same-day near-duplicate; inserts and fragment transitions each write a `memory_mutations` row"
  update_delete: "A soft delete sets `deleted_at` and keeps the text, with restore; a CLI dedup previews by default and with `--apply` marks the later of two near-identical fragments `merged`, reversible by `--unmerge`; a CLI review queue moves a fragment to pending and then to active or rejected. Entity links keep closed windows. Content items are hard-deleted from the web console"
  scoping: "A `namespace` column on fragments, entities, content items and documents, set by the CLI `--namespace` flags and the MCP write tools, and applied by keyword, content, entity, knowledge-base and semantic search when a namespace is passed. Without one every read returns every namespace; the MCP `recall` tool, the start-of-day block and rolling summaries take none"
  integration: "An MCP server with a written guide for Doubao, a Flask web console, and Windows batch launchers"
  background: "Rolling summaries from event fragments, a daily brief, and lifecycle and dedup passes run by hand; the web console re-indexes vectors in a thread after each add"
  trust: "A fragment status — active, pending_review, rejected, merged — and a soft-delete timestamp, set only from the CLI. Keyword search, recall, the start-of-day block, listings, summaries and check-ins keep active, undeleted rows; the semantic arm of unified search checks the timestamp and not the status. A mutation table records inserts and transitions; content items carry an authorization reference nothing reads"
  strengths: "The status is a filter, not a label: keyword search, recall's semantic fallback, the start-of-day block and every event query read `status='active' AND deleted_at IS NULL`, and a source-text guard in the test script fails when a `memory_fragments` query lacks the delete predicate. The dedup keeps its two good decisions — mark rather than delete, keep the first writer as the information source — behind a preview-then-`--apply` command with an unmerge. Entity links keep closed validity windows and answer an `as_of` query. The test script asserts what a command changed rather than what a function returned, pairs each exclusion with a control, and opens databases built to the old schema. Around that: FTS5 trigram tokenisation for Chinese, a read-only conflict scan over MCP, a namespace exporter that self-checks for cross-partition rows, and a pre-publication scan for private terms"
  risks: "Every write lands `active` and only a CLI command moves a fragment into review, so the queue holds what a person has chosen to suspend and no agent write waits. The semantic arm of unified search, behind the MCP `search` tool and the web question box, returns a pending, rejected or merged fragment whose vector predates the transition. `link()` cannot end an open relation: a `valid_until` adds an overlapping row and leaves the open one open, and the start-of-day client ledger reads links with no validity predicate. Soft delete is keyed on the row, so re-adding deleted or rejected text creates a fresh active fragment. Web content deletes and zero-width link cleanup are hard deletes the mutation table does not see. The dedup's length prefilter bounds a character-set Jaccard by string length, so a duplicate with repeated characters can be skipped"
---

## 1. Executive Summary

Huiran-cerebro (赛博大脑, "cyber brain") is a personal memory hub and knowledge
base over one SQLite file, reached through a CLI, a web console, and an MCP
server with a written guide for Doubao. Its fragments carry a status that the
reads honour: keyword search, recall and the start-of-day block keep only rows
that are `active` and not soft-deleted. The weak point is the other end. Every
write lands `active`, and only a person at the command line moves anything out.

The engine is four layers in one file: a knowledge base of documents and chunks,
memory fragments, a typed entity graph, and an AI conversation log. Retrieval is
FTS5 with trigram tokenisation, the right choice for Chinese, which has no
spaces to tokenise on, fused with `bge-small-zh-v1.5` embeddings by reciprocal
rank.

**The release history is written against this atlas's rubric.** The CHANGELOG
entries for 1.6.0, 1.7.0 and 1.8.0 each cite the atlas report of 28 September
2026, and the later two quote it beside each change. 1.8.0 announces all seven
rubric mechanisms as landed. Four hold under the rubric's definitions at this
commit and three do not (section 9).

**What holds.** A fragment moves between `active`, `pending_review`, `rejected`
and `merged`, and a separate `deleted_at` soft-deletes it with its text kept
(`cyber_brain.py:850-940`, `:1142-1192`). `search_memory` keeps only active,
undeleted rows (`:973`), as do recall's semantic fallback (`:1283`), the three
fragment reads in `daily_context` (`:1657-1748`), `list_fragments`, and every
event query. Fragment, entity, content and document inserts and every fragment
transition append to `memory_mutations` (`:1237-1250`). A `namespace` key reaches every search when
the caller passes one. Entity links keep closed validity windows and answer an
`as_of` query (`:459-574`).

**The status has one reader that ignores it.** `search_semantic` checks
`deleted_at` on a fragment and never its status (`:1588-1655`). Indexing covers
active rows only, but a fragment indexed while active keeps its vector after it
is submitted for review, rejected or merged. Unified `search` returns those hits
in its `semantic` list (`:1313`), and that list reaches the MCP `search` tool and
the web console's question box, which puts the text into an LLM prompt
(`web_ui.py:355-357`). The web console re-indexes after every add, so the vector
usually exists.

**The review queue is filled by hand.** `add_fragment` inserts with no status
column, so every write from the CLI, the web console, MCP `add_memory` and
session check-ins lands `active` (`:833-848`). `submit_for_review` moves only an
`active` row (`:903`), and its one caller is `lifecycle --submit-review <id>`.
So a model's fragment is retrievable from the moment it is written, and the
queue holds what a person has chosen to suspend.

**The dedup is the part to take, and its prefilter is unsound.** The two
decisions in its docstring stand: mark the later duplicate `merged` rather than
delete it, and keep the earlier as 信息源, the information source. `lifecycle
--dedupe` previews and `--apply` writes (`:2170-2185`), and `--unmerge` reverses
it. The length prefilter at `:1158` skips a pair whose string lengths differ by
more than the threshold ratio. The similarity it guards is a Jaccard over
character *sets* (`:1073-1079`), so `部署失败，部署失败，部署失败` and
`部署失败，部署失败` score 1.0, and at a length ratio of 0.64 are never compared.

**Ending a relation is not expressible.** `link()` with a `valid_until` while an
open row exists inserts a second bounded row and leaves the open one open
(`:484`, `:499`). Only a later `valid_from` on the same triple closes a row.

## 2. Mental Model

A **fragment** is a small remembered thing with a type, an importance and a
status. Every write path inserts it `active` in the `default` namespace unless
the caller names another.

**Active** is the only status a search or context read returns. **Pending review** and
**rejected** withhold a fragment the way a candidate and a refuted claim would;
**merged** withholds a restatement of an earlier fragment. A **soft-deleted**
fragment keeps its row and text with `deleted_at` set. Every transition is a CLI
subcommand, and every one is reversible except reject. The CLI tells the user a
rejected fragment can be resubmitted; `submit_for_review` accepts only an active
one, and the test script asserts that it refuses a rejected one
(`tools/test_cyber_brain.py:584-586`).

The **first writer wins** a duplicate, because the first writer is the source.

An **entity link** is believed for a half-open window `[valid_from,
valid_until)`. A later start on the same triple closes the earlier row at that
date, and both rows remain.

```mermaid
%% caption: every write lands active; only CLI subcommands move a fragment out, and every read but the semantic arm keeps active, undeleted rows
flowchart TD
    W["add_fragment<br/>CLI · web console ·<br/>MCP add_memory · check-in"] --> A["active"]
    A -->|"lifecycle --submit-review"| P["pending_review"]
    P -->|"--approve"| A
    P -->|"--reject"| R["rejected, text kept"]
    A -->|"lifecycle --dedupe --apply<br/>later of a Jaccard pair"| M["merged, text kept"]
    M -->|"--unmerge"| A
    A -->|"frag --delete"| D["deleted_at set,<br/>text kept"]
    D -->|"frag --restore"| A
    R ~~~ LOG[("memory_mutations<br/>one row per arrow")]
    M ~~~ LOG
    LOG ~~~ F1["keep active, undeleted:<br/>search_memory · recall ·<br/>daily_context · listings ·<br/>summaries · check-ins"]
    F1 ~~~ F2["deleted_at only:<br/>search_semantic in unified<br/>search, MCP search and<br/>the web question box"]
```

## 3. Architecture

| File | Role |
| --- | --- |
| `cyber_brain.py` | The schema, migrations, the store, search, recall, dedup, review, summaries, and the CLI |
| `web_ui.py` | The Flask browser console |
| `mcp_server.py` | The MCP surface: seven tools, lower-frequency operations selected by a `mode` argument |
| `session_log.py`, `summarize.py`, `daily_brief.py` | Session check-ins, rolling summaries, a daily brief |
| `export_namespace.py` | Copies one namespace into a standalone database and checks it for rows from other namespaces |
| `doctor.py`, `tools/check_version.py` | Diagnostics, and a version badge kept in sync |
| `tools/check_sanitize.py` | A pre-publication scan for private terms, over the tree or the whole git history |
| `tools/test_cyber_brain.py` | The test script |

Nothing runs on a schedule. The web console starts a thread to index vectors
after each add or content update; every other pass — summaries, lifecycle, dedup, indexing — is a
command a person or a client invokes. Schema changes run at open through
`_migrate`, which prints a failed step to stderr rather than swallowing it
(`:317-328`).

## 4. Essential Implementation Paths

`cyber_brain.py:833-848` — `add_fragment`, the one insert, with no status column
and a mutation row after the commit.

`cyber_brain.py:850-940` — soft delete, restore, and the review state machine,
each a guarded `UPDATE ... WHERE status=?` that logs only when a row changed.

`cyber_brain.py:959-984` — `search_memory`, keeping active, undeleted rows in
the namespace (`:973`).

`cyber_brain.py:1142-1192` — the dedup, its length prefilter (`:1158`), the
merge write (`:1169`) and the unmerge.

`cyber_brain.py:1261-1296`, `:1299-1329` — `recall`, which re-checks status on
its semantic hits, and unified `search`, which does not.

`cyber_brain.py:1588-1655` — `search_semantic`, with the namespace check that
excludes a vector whose row is gone (`:1621`) and no status check.

`cyber_brain.py:459-506`, `:548-574` — `link()` and `neighbors(as_of)`.

`cyber_brain.py:2131-2190` — the `lifecycle` subcommand: review, dedup, unmerge
and zero-width cleanup.

`mcp_server.py:72-135` — `recall`, which takes no namespace, and `search`,
`add_memory` and `add_content`, which do.

## 5. Memory Data Model

Fragments carry a type, a subject, entities, tags, a status, a source reference,
an embedding state, an importance, a namespace and `deleted_at`
(`cyber_brain.py:191-207`). `importance` is set by type and keyword at insert and
demoted by the lifecycle pass; it ranks search results and picks the start-of-day
block's high-value list. The indexer sets `embedding_state='indexed'`
(`:1572`), and `list_unindexed_fragments`, the one reader, has no caller.

`namespace` is declared on fragments and added by migration to entities, content
items and knowledge-base documents (`:394-405`). The CLI `frag`, `entity`,
`content` and `doc` subcommands take `--namespace`, as do MCP `add_memory` and
`add_content`. The web console's add route passes none, so what it writes lands
in `default`. It is a caller-chosen label in a single-user store, not an
authorisation boundary.

Content items carry a status of draft or done, a version and a parent id, a
source type, a source tag and an `authorization_ref` defaulting to `manual`. No
query filters on the provenance fields. `update_content` logs each changed field
with its before and after values (`:603-637`). `delete_content` removes the row
outright (`:652-654`).

Entity links carry `valid_from`, `valid_until` and `created_at` (`:53-62`). A
partial unique index allows one open row per triple. `link()` defaults
`valid_from` to today (`:478`). With an open row and no `valid_until`, the same
start is an idempotent no-op, a later start closes the open row at that date,
and an earlier one is inserted as a closed row ending where the open one begins
(`:484-497`). With a `valid_until`, the open-row branch is skipped and a bounded
row is inserted beside it. `neighbors` tests the window and never reads
`created_at`. `clean_zero_width_links` deletes rows whose window is empty
(`:533-546`).

Rolling summaries carry a scope key and a checkpoint version and no namespace.

## 6. Retrieval Mechanics

`search_memory` unions FTS5 trigram hits with LIKE hits over content and tags,
fetches each row with `deleted_at IS NULL`, keeps active rows in the namespace,
and sorts by a decay key: high importance never decays, the rest decay with the
square root of age (`:959-1000`). `recall` prepends the latest rolling summaries
from every scope and appends semantic hits over fragments, each re-checked for
`status='active'` (`:1261-1296`). The unified `search` queries entities,
content, fragments, knowledge-base chunks, keyword packs and vectors, then fuses
the keyword rankings with the semantic scores (`:1299-1373`).

Namespace isolation is opt-in per call. With a namespace, the LIKE arm adds
`AND namespace=?` and each fetched row is checked; without one every partition
is returned, which the CHANGELOG records as a deliberate choice to keep old
queries working. The MCP `recall` tool, `daily_context` and the rolling
summaries take no namespace, so the start-of-day block and the summaries prepended
to a recall span every partition.

A retrieval-audit table records each query, its mode, its candidate counts and
the ids returned.

## 7. Write Mechanics

Writes are direct inserts and return when committed. A fragment is searchable at
once through FTS triggers, and semantically after the next indexing run, which
the web console starts after each add. `session_log.log` skips an event whose
subject, or whose character-set Jaccard at or above 0.85, matches an active
event written that day (`session_log.py:51-73`, `:91`). Rolling-summary upgrades
skip an exact type-and-content match among undeleted fragments
(`summarize.py:68-89`).

Nothing checks a new fragment against deleted or rejected ones, so writing
rejected text again inserts a fresh `active` row. The dedup is an explicit pass
over active rows, oldest first; a merged fragment is never compared again.

`lifecycle --apply` alone prints a preview and then writes the importance fixes
and demotions in the same invocation (`:2186-2190`). Nothing rewrites the whole
store in the background.

## 8. Agent Integration

An MCP server exposes seven tools. The Doubao guide folds twelve operations into
six, because Doubao loads a limited number of tools per connector, and the
seventh, `session_log_tool`, is for clients without that limit. `recall` in
`daily` mode returns the start-of-day block, and `stats` in `conflicts` mode
returns the read-only conflict scan. `add_memory` and `add_content` take a
namespace; `recall` does not, and `search` does. `entity` in `neighbors` mode
passes no `as_of`, so an agent sees links valid today.

No MCP tool and no web route reaches review, deletion, merge or restore. An
agent writes and reads; a person at the CLI changes a fragment's standing.

## 9. Reliability, Safety, and Trust

Four marks are awarded, each with its producer on a CLI or MCP path. The
evidence is in `capability_evidence:`. What each mark does not cover:

- **`scope_enforced`** — the filter applies only when a namespace is passed,
  and the start-of-day block, rolling summaries and MCP `recall` never pass one.
- **`audit_log`** — `delete_content`, `clean_zero_width_links`, the importance
  updates in `lifecycle_apply` and the row `link()` closes write no mutation
  row. `_log_mutation` commits after the write it records, in a separate
  transaction, and swallows its own errors (`:1237-1250`), so a crash between
  the two leaves a change with no record.
- **`bitemporal`** — validity time and record time are separate columns and
  closed windows survive. No query reads `created_at`, so "what did the store
  believe on a date" is not answerable, though the `neighbors` docstring
  describes `as_of` that way. The start-of-day client ledger reads `serves`
  links with no window predicate (`:1689-1697`), so an ended or superseded
  relation is listed, once per row.

**`trust_state` is withheld.** The status is a discrete field with producers,
and keyword search, recall, the start-of-day block, listings, summaries and
check-ins keep only `active` rows. One agent-facing read lacks the predicate:
`search_semantic` (`cyber_brain.py:1588-1655`), whose results unified `search`
returns as its `semantic` list (`:1313`), which reaches the MCP `search` tool
and the web console's question box. A fragment indexed while active and then
submitted for review, rejected or merged comes back through it. Checking status
where a fragment vector is read back would earn the mark.

**`human_review` is withheld.** No agent path writes `pending_review`: the
insert has no status, `submit_for_review` moves only an active row, and its one
caller is a CLI subcommand. The queue therefore holds fragments a person has
chosen to suspend, after they were served. Letting `add_memory` insert
`pending_review` would make the same machinery a gate on agent writes.

**`tombstone` is withheld.** The CHANGELOG calls `deleted_at` a tombstone. It is
keyed on the row, not the value; re-adding the same text, or text a person
rejected, creates a new active fragment.

`export_namespace.py` copies every row in the namespace, including soft-deleted,
rejected, pending and merged fragments with their text, into a database the
CHANGELOG describes as clean for delivery. Its self-check counts rows from other
namespaces and does not look at status.

## 10. Tests, Evals, and Benchmarks

`tools/test_cyber_brain.py` runs 87 checks over temporary databases, the count
its CHANGELOG reports passing. I read it and did not run it. Its stated method is
to assert what a command changed rather than what a function returned, and two
cases run the CLI in a subprocess.

The negative cases pair an exclusion with a control. `search_memory` must not
return a merged fragment and must return its identical-text active twin
(`:92-96`); under namespace `work` it must return the work fragment and not the
default one (`:284-292`). Soft-deleted, pending and rejected fragments must be
absent from search and from `daily_context`, and restore and approve must bring
them back (`:451-597`). Two source-text guards fail when an event query lacks
`status='active'` or a `memory_fragments` query lacks `deleted_at` within a
fixed window of characters. The CHANGELOG reports a negative control for each.

The gaps: one `daily_context` check ends in `or True` and cannot fail (`:101`).
No case reaches `search_semantic`, which needs the embedding model, and that is
where the status filter is missing. No case ends an open relation with
`valid_until`. The three Playwright scripts check that web console tabs render.
`CITATION.cff` cites the software itself; no paper is cited. Nothing was
installed or run for this reading.

## 11. For Your Own Build

### Steal

Mark, do not delete, and say so in the docstring. A duplicate marked `merged`
with its text intact can be reviewed, reversed and counted; a deleted one cannot.

Decide which side of a duplicate survives, and write down why. "Keep the first
creator, it is the information source" is a rule a reader can argue with.

Guard the predicate in source. A test that scans every `FROM memory_fragments`
for the delete predicate catches the next read someone adds, including the
context builder that returns prose rather than rows.

Test migrations against a database built to the old schema. The suite's
migration case does, and the comment beside it records an index in the base
schema that would have stopped every old database from opening.

### Avoid

A filter in the row reads and not in the vector read. A vector outlives the
transition that should have hidden its row; either check status when the vector
is read back, or delete the vector when the status leaves active.

A review state reachable only by demotion. If the writer that needs review never
enters the queue, the queue is a quarantine, not a gate.

A prefilter bound on a different quantity than the score. Bounding a set Jaccard
by string length drops exactly the restatements a dedup exists to find.

A validity API with no way to say "ended". Closing a window only by opening the
next one leaves every relation that simply stopped open forever.

### Fit

For one person on one Windows machine who wants a Chinese-first local store with
an MCP surface, it is small enough to read in an afternoon, and its read path
withholds what a person has retracted. Anyone who needs agent writes held for
review, or partitions that the start-of-day context respects, has the schema for
both and the wiring for neither.

## 12. Open Questions

Whether `submit_for_review` is meant to be fed by an extraction pass. Its
docstring names model-extracted conclusions as the reason it exists, and no
model-facing path calls it.

Whether `link()` with `valid_until` on an open relation is meant to end it. The
test for bounded rows uses a relation with no open row.

## Appendix: File Index

| Path | What to read it for |
| --- | --- |
| `cyber_brain.py:888-940` | The review state machine, guarded transitions and their mutation rows |
| `cyber_brain.py:959-984` | Keyword search keeping active, undeleted rows in the namespace |
| `cyber_brain.py:1142-1192` | Mark rather than delete, keep the first writer, the prefilter, and unmerge |
| `cyber_brain.py:1588-1655` | Semantic search, with the orphan-vector check and no status check |
| `cyber_brain.py:1657-1748` | The start-of-day block, its filtered fragment reads and unfiltered client ledger |
| `cyber_brain.py:459-574` | Link history and the `as_of` query |
| `cyber_brain.py:1237-1259` | The mutation log |
| `export_namespace.py` | Per-namespace export, including non-active rows |
| `tools/test_cyber_brain.py` | Command-level checks, negative cases and source guards |

## Appendix: Recorded Searches

Run from the clone root at the pinned revision; the result column is what each
returned.

| Claim | Check | Result at this pin |
| --- | --- | --- |
| The test script is the one test file | `git ls-tree -r --name-only HEAD \| grep -E '(^\|/)tests?/\|__tests__/\|(^\|/)test_\|_test\.\|\.test\.'` | `tools/test_cyber_brain.py` only |
| No insert sets a fragment's status | `git grep -nE 'INSERT INTO memory_fragments' HEAD` | `:840`, whose column list has no `status`, and a legacy-schema fixture in the test script |
| No MCP tool or web route reaches review, deletion or merge | `git grep -nE 'submit_for_review\|approve_fragment\|reject_fragment\|delete_fragment\|dedupe_fragments' HEAD -- mcp_server.py web_ui.py` | Nothing; the same pattern over `cyber_brain.py` returns 11 lines |
| `search_semantic` applies no status predicate | `git show HEAD:cyber_brain.py \| sed -n '1588,1655p' \| grep -c 'status'` | 0; `deleted_at` in the same span returns 2 |
| `list_unindexed_fragments` has no caller | `git grep -n 'list_unindexed_fragments' HEAD` | The definition at `:1577` only |
| The web console's add route passes no namespace | `git show HEAD:web_ui.py \| sed -n '455,489p' \| grep -c namespace` | 0; the search route at `:232` reads one |
| No test reaches `search_semantic` | `git grep -n 'search_semantic' HEAD -- tools/test_cyber_brain.py` | Nothing |
| The one test passing `valid_until` uses a relation with no open row | `git grep -n 'valid_until="' HEAD -- tools/test_cyber_brain.py` | `:345`, on `served_by`, which has no earlier row |
| Nothing runs on a schedule; the one background thread is the web console's indexer | `git grep -nE 'schedule\|cron\|Timer\(\|APScheduler\|while True\|threading\.Thread' HEAD -- '*.py' '*.bat'` | `web_ui.py:491` and `:607`, both starting `_bg_index` |
| `memory_mutations` is never updated or deleted | `git grep -nE '(UPDATE\|DELETE FROM) memory_mutations' HEAD` | Nothing; `INSERT INTO memory_mutations` returns `:1246` |
| `delete_content` and `clean_zero_width_links` log no mutation | `git show HEAD:cyber_brain.py \| sed -n '652,655p;533,546p' \| grep -c _log_mutation` | 0 |
| `add_fragment` checks no earlier value | `git show HEAD:cyber_brain.py \| sed -n '833,848p' \| grep -c SELECT` | 0 |
| The start-of-day client ledger has no window predicate | `git show HEAD:cyber_brain.py \| sed -n '1689,1698p' \| grep -c valid` | 0 |
| `neighbors` reads the window and not `created_at` | `git show HEAD:cyber_brain.py \| sed -n '548,575p' \| grep -c created_at` | 0; `valid_` in the same span returns 5 |
| MCP `recall` takes no namespace | `git show HEAD:mcp_server.py \| sed -n '72,91p' \| grep -c namespace` | 0; `search` at `:96` takes one |
| No query filters on the provenance fields | `git grep -nE 'WHERE[^"]*(authorization_ref\|source_tag)' HEAD` | Nothing |
| No paper is cited | `git grep -niE 'arxiv\|bibtex\|@article\|@misc\|(^\|[^[:alnum:]_])doi([^[:alnum:]_]\|$)' HEAD -- '*.md' '*.txt' '*.cff'` | Nothing; `CITATION.cff` cites the software |

## History

**2026-12-16** — [`a2a77c9e270c234c3619f8777c490a419c8fb832`](https://github.com/qilunuojiang9-hue/Huiran-cerebro/commit/a2a77c9e270c234c3619f8777c490a419c8fb832) — 31 commits on, releases 1.6.0 to 1.9.0, each answering the 28 September report. `lifecycle --dedupe --apply` writes the merge, `search_memory` and `daily_context` filter status, and a test script was added. Four marks awarded: `bitemporal` on link rows that keep closed windows; `scope_enforced` on namespace writes from the CLI and MCP; `audit_log` on `memory_mutations`; `negative_eval` on controlled exclusion cases. `trust_state` withheld because the semantic arm behind MCP `search` ignores status; `human_review` and `tombstone` withheld ([section 9](#9-reliability-safety-and-trust)). New findings: the dedup prefilter is unsound, and `link()` cannot end a relation ([section 1](#1-executive-summary)). Screened from a blobless clone: two files scanned, one unpinned surface, nothing auto-running, nothing inside the cooldown. Nothing installed, built or run.

**2026-11-03** — [`2f48deb24304b80c5434802a06ebfeb06d6f6c4e`](https://github.com/qilunuojiang9-hue/Huiran-cerebro/commit/2f48deb24304b80c5434802a06ebfeb06d6f6c4e) — recorded searches re-run at the same pin. One recorded search uses `\b` or `\s` under `git grep -E`, which git built on macOS's regex library cannot match, so the part of its pattern using them matched nothing. It is rewritten with `-w` or POSIX classes and re-run. It returns what its annotation states, and no claim moves.

**2026-09-28** — [`2f48deb24304b80c5434802a06ebfeb06d6f6c4e`](https://github.com/qilunuojiang9-hue/Huiran-cerebro/commit/2f48deb24304b80c5434802a06ebfeb06d6f6c4e) — The upstream re-created its history. Every commit keeps its subject, author name and date and has a new tree, none matching the pin's, each differing in a few lines of `COLLAB.md` and `requirements.txt` that named a third-party service and an internal project. The old pin is held in the [archive](https://github.com/agent-memory-atlas-archive/qilunuojiang9-hue--Huiran-cerebro/commit/08644a7edd1bff64ba46177d069287cb1daaad7a); `cyber_brain.py` is byte-identical at both pins, and three new commits add a sanitisation scan. `trust_state` is withdrawn, and was wrong at the old pin: the dedup's only caller hardcodes a dry run, and `search_memory` never filters on status ([section 1](#1-executive-summary)). The smoke scripts were miscounted (three, not two) and `namespace` was placed on entities. Screened from a full clone: one unpinned surface, nothing inside the cooldown. Nothing installed, built or run.

**2026-09-19** — [`08644a7edd1bff64ba46177d069287cb1daaad7a`](https://github.com/qilunuojiang9-hue/Huiran-cerebro/commit/08644a7edd1bff64ba46177d069287cb1daaad7a) — `trust_state` re-tested at an unchanged pin, and the record's universal claim did not survive it. Every anchor held: the column and its index, `dedupe_fragments` marking the later writer merged without deleting the text, and the filtered reads at `:708`, `:779`, `:807`, `:838` and `:1173`, with `list_fragments` defaulting to active at `:640`. Six reads filter. The seventh is `daily_context` (`:1264-1339`), which assembles the block a session opens with, and its three fragment queries carry no status predicate — iron rules by `source_ref` (`:1270`), the five most recent decisions (`:1326`) and five high-importance fragments (`:1334`), each rendered straight into the block. So a fragment marked merged is withheld from every search and returned in the summary a person reads first, which is the one thing marking it was meant to prevent. The mark stands on the six; the record now names the seventh beside it. This is the third system in one sweep where the missing predicate was in the session-start context builder rather than in a search path, which is worth saying out loud: the context builder returns prose rather than rows, so nothing about it looks like a query. Re-read from a fresh clone; nothing was installed and no suite was run.

**2026-09-16** — [`08644a7edd1bff64ba46177d069287cb1daaad7a`](https://github.com/qilunuojiang9-hue/Huiran-cerebro/commit/08644a7edd1bff64ba46177d069287cb1daaad7a) — first reading, at a commit dated 16 September 2026. Screened before opening, from a shallow clone: two files scanned, no auto-run surfaces, no build-time execution points, one unpinned surface and one dependency file inside the seven-day cooldown. Nothing was installed, built or run.

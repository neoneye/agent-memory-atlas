---
title: "Hermes Vault Memory"
eyebrow: "One Markdown note per session, found by keyword and rewritten whenever the session resumes"
description: "A Hermes Agent plugin that exports each finished session to one scrubbed Markdown note and searches the folder with SQLite FTS5 and no model."
root: ../..
page_kind: system
source_name: "roborick/hermes-vault-memory"
source_url: https://github.com/roborick/hermes-vault-memory
archive_name: "roborick--hermes-vault-memory"
revision: 112f3eba5c3fd215cbc1a74e7a67682dbaf12670
revision_url: https://github.com/roborick/hermes-vault-memory/commit/112f3eba5c3fd215cbc1a74e7a67682dbaf12670
analyzed_at: 2026-12-14
licence: "MIT in LICENSE, agreeing with pyproject.toml and plugin.yaml; no rider. SECURITY.md asks for private reports through GitHub advisories"
size: "926 lines of Python for the plugin (__init__.py and seven modules under vault_memory/); the bake-off harness beside it is 14,212 lines in 129 Python files under bakeoff/, with 18 round write-ups under report/"
activity: "43 commits from 7 to 14 December 2026: 26 by roborick, 13 by Rick Ceballos, 3 by dependabot[bot] and 1 by Roli Bosch; version 0.1.0"
tests: "41 pytest functions in six files, one parametrized twice; CI runs ruff and pytest on Python 3.11 to 3.13; none run here"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "VaultIndex.search, the read path behind the vault_search tool | tests/test_index.py:38-50, :62-67, vault_memory/index.py:123-178 | test_update_is_incremental indexes three notes, deletes one and re-indexes, then asserts the deleted note's word returns nothing while the same index in the same test returns the edited note for its new word; test_search_filters asserts an exact one-note list for a query whose other match is excluded by date. Limits: the deletion case's empty result is backed by a positive control on another query rather than a populated result for the same one, and the symlink and exclude-glob cases (:76-87) assert an empty result with no positive search in the test | tests/test_index.py"
stack_storage: "sqlite, files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "One Markdown note per finished Hermes chat or Kanban session: front matter with date, source, session id and title, then the scrubbed user and assistant turns; plus any other Markdown in the vault, including nightly digests the agent writes from a blueprint"
  storage: "A vault folder of Markdown files under Sessions/YYYY/MM, a SQLite FTS5 index and an export-state JSON file under the Hermes home's cache/vault-memory; Hermes's state.db is read with mode=ro"
  retrieval: "vault_search: query keywords minus stop words, each quoted and OR-combined into an FTS5 MATCH, ranked by bm25 with the title weighted 4 to 1, optional kind and since filters, 1 to 20 notes with the densest excerpt window of each"
  write: "A throttled background export after turns and a forced one at session finalize render every finished session whose last activity moved, write the note whole through a temp file and rename, then refresh the index by mtime and size; no model"
  update_delete: "A session that continues is re-rendered and overwrites its note, a title change unlinks the old file, and a note deleted by hand leaves the index at the next refresh; no delete verb, no history, and the source transcript stays in state.db"
  scoping: "One vault per Hermes home and configuration; no user, project or agent key; kind and since are filters the model chooses, and exclude_globs drops paths from the index"
  integration: "Hermes plugin: vault_search and vault_activity tools, on_session_end and on_session_finalize hooks, a skill telling the agent to search before answering about past work, a CLI, and nightly-digest and morning-brief blueprints; not a memory provider and no automatic injection"
  background: "A daemon thread runs the export at most every 15 minutes after a turn, and at once on finalize; the index refreshes inside each export and at most every 60 seconds before a search"
  trust: "None: a transcript, a model-written digest and the user's own notes rank by the same BM25 with no status; the skill's prose says the newest note wins"
  strengths: "No model on capture or recall; injected recall from other memory providers is stripped before a note is written, with committed tests; notes written atomically and readable in Obsidian; an index that only reads changed files and drops deleted ones"
  risks: "A note is a projection of state.db, so a person's edit is overwritten when the session continues and a deletion holds only while the export state does; two locks guard one index; the digest is unmarked model output searched beside transcripts"
---

## 1. Executive Summary

Hermes Vault Memory is a plugin for [Hermes Agent](../hermes-agent/) that
copies each finished chat and Kanban session from Hermes's `state.db` into one
Markdown note, and gives the agent `vault_search`, an SQLite FTS5 search over
that folder. No model runs on capture or on recall. The notable decision is
the scrubber: it removes other memory providers' injected recall before a note
is written, so the vault does not store one system's memory as the user's
words. The weakness is that a note is a projection. Whatever a person edits is
overwritten when the session resumes, and a deletion holds only as long as a
cache file remembers it.

The repository was one week old at the pin: its first commit is dated
7 December 2026 and the pinned one 14 December 2026. Most of it is a
bake-off comparing Hermes memory products on the owner's own history, with
the plugin as its outcome; section 10 reads the bake-off as evidence. The
plugin owns a store and a read path of its own, and it does not use Hermes's
memory-provider interface: the manifest says it *"Pairs with any memory
provider; it is not one itself"* (`plugin.yaml:14`).

**Licence.** MIT, and the grant is not the problem; the evidence behind the
README's headline is. The bake-off corpus and the raw answers are private
(`REPORT.md:5-7`), so the published scores can be checked against committed
per-question grades and not recomputed from inputs. The round 10 and round 10b
scorecards cite pre-registration commits `f392129`, `9684163` and `af16da5`
(`report/round10_scorecard.json:9`, `report/round10b_scorecard.json:10`), and
none of them is an object in this repository.

## 2. Mental Model

A memory is a session's transcript. Nothing is extracted, summarised or
believed by the plugin. A session becomes a note once Hermes has ended it, or
once it has been idle for `quiet_minutes`, 10 by default
(`vault_memory/sessions.py:31-59`). The note holds the user and assistant
turns only. Tool results never enter it, except the summary, reason, body or
result argument of a Kanban outcome call (`vault_memory/sessions.py:68`,
`:102-120`).

Three other kinds of file share the vault and the index. A nightly digest is
written by the agent itself, from a blueprint prompt asking for Done, Decided,
Still open and Tomorrow sections (`__init__.py:72-83`). A morning brief reads
it back (`__init__.py:84-90`). And the user's own notes are indexed if the
vault points into an Obsidian folder. All of it ranks together under one BM25
score, and nothing distinguishes a transcript from a model's summary of it
except the folder name.

A note stops being current in three ways. If the session continues, the
exporter renders it again from `state.db` and replaces the file
(`vault_memory/exporter.py:87-104`). If a person deletes the file, the next
index refresh drops it (`vault_memory/index.py:149-152`). If a person edits
it, the index picks up the edit by mtime and size, until the session next
continues. Contradiction is left to the model: the skill's rule is *"When
notes disagree, the newest one wins; say that the value changed"*
(`skills/vault-memory/SKILL.md:21`).

```mermaid
%% caption: a vault note is a projection of Hermes's session table; a person's edit or deletion holds only until the exporter renders the session again
flowchart TD
  db["Hermes state.db<br/>user and assistant turns<br/>opened read-only"]
  db --> fin{"Session finished?<br/>ended, or idle<br/>10 minutes"}
  fin -->|"no"| later["Left for a<br/>later export"]
  fin -->|"yes"| seen{"export-state.json:<br/>last activity<br/>already exported?"}
  seen -->|"yes"| keep["Note left as is"]
  seen -->|"no, or state lost"| scrub["Scrubber drops injected<br/>recall, base64, compaction<br/>and key-shaped strings"]
  scrub --> note["Sessions/YYYY/MM/<br/>date-title-id.md<br/>replaced whole"]
  note --> idx["FTS5 index<br/>re-reads files whose<br/>mtime or size changed"]
  idx --> search["vault_search:<br/>BM25, title x4,<br/>kind and since filters"]
  keep ~~~ person
  person["Person edits or deletes<br/>a note in Obsidian"]
  person -->|"until the session<br/>continues"| idx
  person ~~~ digest
  digest["Nightly digest:<br/>the agent writes<br/>Daily/date.md"]
  digest -->|"no marker,<br/>same ranking"| idx
```

## 3. Architecture

The plugin is a Hermes plugin package, `kind: standalone`, requiring Hermes
0.23.0 or newer (`plugin.yaml:1-16`). `register` adds two tools, two hooks, a
skill, a CLI command and two automation blueprints, each behind a `hasattr`
check on the host context (`__init__.py:170-201`). It has no runtime
dependencies (`pyproject.toml`, `dependencies = []`).

Everything durable sits under the Hermes home unless configured otherwise
(`vault_memory/config.py:24-64`):

- the vault, `vault/` by default, with notes under `Sessions/YYYY/MM/`;
- `cache/vault-memory/index.sqlite`, a WAL-mode SQLite file with a `files`
  table and an FTS5 `notes` table (`vault_memory/index.py:87-96`);
- `cache/vault-memory/export-state.json`, mapping session id to last exported
  activity and note path (`vault_memory/exporter.py:78-108`).

`state.db` is opened as `file:...?mode=ro` (`vault_memory/sessions.py:21-24`).
Every optional column is probed before use, because the schema is Hermes's own
(`vault_memory/sessions.py:1-4`, `:27-28`).

### Deployment and ergonomics

Nothing has to run besides Hermes. No API key is needed to store or search,
and nothing leaves the machine. Install is `hermes plugins install` and
`enable`, then an optional `export --days 30` to backfill (`README.md:287-293`).
The store is plain Markdown that Obsidian or any editor opens, and the index
can be deleted and rebuilt from it. The export state cannot: deleting the
cache re-exports every session in the look-back window, including notes a
person removed. Every setting also reads from a `VAULT_MEMORY_<KEY>`
environment variable (`vault_memory/config.py:67-78`).

## 4. Essential Implementation Paths

- **Capture.** `on_session_end`, which the plugin's comment says fires after
  every turn, calls `_export_in_background`; `on_session_finalize` calls it
  with `force=True` (`__init__.py:162-167`). It returns unless
  `auto_export` is on and 15 minutes have passed or it is forced, and skips if
  an export is already running (`__init__.py:140-159`). The export runs in a
  daemon thread under the exporter's own lock (`vault_memory/exporter.py:69-72`).
- **Selection.** `list_sessions` takes top-level sessions whose last activity
  falls inside `export_window_days`, 2 by default, excluding sources `cron`,
  `subagent`, `oneshot` and `tool`, and skipping any still active
  (`vault_memory/sessions.py:31-59`, `vault_memory/config.py:28-32`).
- **Message cleaning.** `messages` keeps live rows and rows compacted out of
  the window, drops replay copies and `_compressed_summary` rows, dedupes by
  `message_uid`, skips compaction-summary text and scrubs each turn
  (`vault_memory/sessions.py:62-99`).
- **Rendering and write.** `render` builds front matter and a speaker-labelled
  body, and names the file from the start date, a 60-character title slug and
  the session id's last eight characters (`vault_memory/exporter.py:40-66`).
  `_export` skips a session whose last activity is already recorded, unlinks
  the old file when the title changed, writes a `.md.tmp` and renames it, then
  records state and refreshes the index (`vault_memory/exporter.py:75-110`).
- **Retrieval.** `handle_search` clamps `limit` to 1 to 20 and
  `excerpt_chars` to 300 to 6,000, refreshes the index at most every
  `index_refresh_seconds`, and calls `VaultIndex.search`
  (`__init__.py:110-128`, `vault_memory/index.py:158-178`).
- **Context assembly.** None automatic. `format` returns each hit's title,
  absolute path, date and kind with its excerpt, for the model to open with
  `read_file` (`vault_memory/index.py:180-186`). `vault_activity` builds one
  day's material for the digest straight from `state.db`, capped at 70,000
  characters (`vault_memory/activity.py:16-55`).
- **Update and delete.** Re-render on continuation and unlink on title change
  (`vault_memory/exporter.py:87-104`); index removal of files no longer seen
  (`vault_memory/index.py:149-152`). No tool deletes.
- **Tests.** `tests/test_exporter.py`, `test_index.py`, `test_scrub.py` and
  `test_plugin.py` for the plugin; `test_bakeoff_sample.py` and
  `test_sdk_proxy.py` for the harness.

## 5. Memory Data Model

A session note's front matter carries `date`, `time`, `source`, `session_id`,
`title`, `kanban_task` when there is one, `messages` and
`tags: [hermes/session]` (`vault_memory/exporter.py:54-58`). The body is one
block per turn, labelled with the configured user label, `Hermes` or
`Kanban dispatcher` and a time (`vault_memory/exporter.py:59-63`,
`vault_memory/sessions.py:94-98`).

The index has two tables. `files(path TEXT PRIMARY KEY, mtime REAL, size
INTEGER)` records what was read; `notes` is FTS5 over `title` and `body`,
with `path`, `date` and `kind` unindexed, tokenized `porter unicode61`
(`vault_memory/index.py:91-95`). `kind` is the note's `source` or `kind` front
matter, else its top folder (`vault_memory/index.py:143`). Front matter is
parsed as plain `key: value` lines (`vault_memory/index.py:62-75`).

There is no scope key. A vault belongs to whichever Hermes home and
configuration point at it, which is a physical boundary rather than a
predicate. There is no status, confidence, validity interval or version.
The one temporal field is `date`, the session's start date in the configured
time zone, so a session that runs across days is dated by its first.
Provenance is the `session_id` in a note's front matter; a digest's link to
its sources is an Obsidian wikilink the prompt asks for (`__init__.py:79-80`).

## 6. Retrieval Mechanics

Lexical only. `keywords` takes tokens of letters, digits, `_`, `.`, `#` and
`-`, strips edge punctuation, drops a fixed stop list and anything shorter than
two characters, and dedupes (`vault_memory/index.py:20-40`). `fts_query`
quotes each and joins them with `OR` (`vault_memory/index.py:43-45`), which
makes punctuation safe and means any single keyword qualifies a note.
Ranking is `bm25(notes, 4.0, 1.0)`, the title weighted four times the body,
with optional `kind = ?` and `date >= ?` filters (`vault_memory/index.py:163-172`).

The excerpt is the window of `chars` characters holding the most keyword
occurrences, scanned in steps of a quarter window
(`vault_memory/index.py:48-59`). At the tool's defaults a call returns at most
6 excerpts of 2,500 characters; at its ceiling, 20 excerpts of 6,000 characters. The tool
description and the skill tell the model to query with identifiers rather
than sentences, and to retry with other keywords on a miss
(`__init__.py:41-46`, `skills/vault-memory/SKILL.md:17-19`).

Two failure modes follow from the design, and the README measures both. A
question that shares no words with the note misses: the README reports 30% on
the paraphrased half of a new question set (`README.md:17-19`). And BM25 has
no recency term, so an old value and its replacement rank on wording alone.
The README reports the changed-fact score falling from 93% to 64% at about 54
times the history (`README.md:20-23`).

## 7. Write Mechanics

Writes are mechanical and off the turn. The export thread renders, scrubs and
writes; no model is called, and the plugin imports no network client (recorded
search below). Deduplication is by `message_uid` within a session; across
sessions nothing is merged.

The scrubber is the write path's one judgement. It removes whole blocks that
Hermes or common plugins inject into user turns: `<memory-context>` recall,
`<omh-context>` route hints, `<system-reminder>`, phone-integration banners,
system notes, Kanban "Recent work" sections, base64 payloads, and long base64
runs (`vault_memory/scrub.py:16-29`). Its docstring gives the reason: injected
blocks would make search return boilerplate everywhere *"and could copy one
memory system's recall into another"* (`vault_memory/scrub.py:3-6`). It then
replaces credential-shaped strings from a fixed list of patterns with
`[REDACTED]` (`vault_memory/scrub.py:38-44`). The README says it *"can't catch
everything"* (`README.md:282`).

Updates are whole-file. A session that continues gets a new note body from
`state.db` (`vault_memory/exporter.py:87-104`); the skill tells the agent
*"Never write to the session notes folder: the exporter regenerates it"*
(`skills/vault-memory/SKILL.md:23-24`). There is no delete, no TTL and no
conflict handling in code. Agent-generated text is stored exactly as the
assistant said it, beside the user's turns, under the speaker label `Hermes`.

### Operational cost

- **Blocking.** None. The hook starts a daemon thread and returns
  (`__init__.py:151-159`).
- **Lag.** At finalize the export is forced, unless another export is already
  running, in which case the forced one is dropped (`__init__.py:144-147`).
  Otherwise a session becomes a note at the first turn-triggered export at
  least 15 minutes after the previous one and after 10 idle minutes. The index
  is refreshed inside the same export (`vault_memory/exporter.py:109`).
- **Whole-store passes.** Every index refresh walks the vault and stats every
  `.md` file, reading only those whose mtime or size changed
  (`vault_memory/index.py:105-148`). Nothing rewrites the store.
- **Read cost.** Up to 15,000 characters per call at defaults, returned as a
  tool result rather than injected, so it does not touch the prompt prefix.
  The digest and brief blueprints are the only model use: two scheduled agent
  runs a day if enabled (`README.md:326-330`).

## 8. Agent Integration

The agent holds two read-only tools, `vault_search` and `vault_activity`
(`__init__.py:172-175`). It writes to the vault only through Hermes's own file
tools, which the digest blueprint asks it to use and the skill tells it not to
use on `Sessions/` (`__init__.py:73-75`, `skills/vault-memory/SKILL.md:23-24`).
Nothing is injected automatically: the registered skill's description is
*"Use for questions about past work. Search the vault first."*
(`__init__.py:177-178`), and its rules ask the model to search before answering
from injected provider memory, which it calls *"a summary and can be stale or
vague"* (`skills/vault-memory/SKILL.md:13-16`).

It is designed to sit beside a memory provider, not in its slot: the README's
own setup pairs it with [Honcho](../honcho/) (`README.md:88-104`). The index
module is generic over any Markdown folder; the exporter is bound to Hermes's
`sessions` and `messages` tables and probes their optional columns, so
adapting it to another agent means rewriting `sessions.py`.

## 9. Reliability, Safety, and Trust

**Correction lives in a file the exporter owns.** A person who fixes a wrong
statement in a session note has fixed it until the session continues; then
`render` rebuilds the note from `state.db` and the fix is gone
(`vault_memory/exporter.py:87-104`). A deleted note stays deleted only because
`export-state.json` still records the session's last activity
(`vault_memory/exporter.py:87-89`). If the session resumes, or the cache
directory is lost and an export runs over that window, the note returns. The
README's privacy note states the other half: deleting a note does not touch
`state.db`, so Hermes's `session_search` still finds it (`README.md:280-283`).

**The digest is model output with a transcript's standing.** The nightly
digest is written by the agent into `Daily/` and indexed beside transcripts
with the same ranking and no field marking it as derived
(`__init__.py:72-83`, `vault_memory/index.py:143`). A misreading in a digest's
Decided section is as findable as the session it misread.

**Two locks guard one index.** `handle_search` refreshes the index under
`__init__.py`'s `_lock` (`__init__.py:36`, `:120-123`); the export thread
refreshes it under `exporter.py`'s `_lock` (`vault_memory/exporter.py:22`,
`:71`, `:109`). Both can run `update` at once. `files` is keyed on path and
the FTS table is not (`vault_memory/index.py:91-95`), and `update` reads
`known` before its first write (`:126`). A note new to both runs can
therefore be inserted twice, and returned twice until the file next changes.
That is an inference from the code; no test covers concurrent refreshes.

**The export state is written in place.** Notes go through a temp file and a
rename (`vault_memory/exporter.py:100-102`); `export-state.json` is written
with `write_text` (`:107-108`). An interrupted write leaves a file that
`json.loads` rejects at `:79`, and each later export then fails and is logged
as a warning (`__init__.py:154-155`). This too is an inference, untested.

**Deleted bytes.** The index never runs `VACUUM` (recorded search below). The
README's own forgetting round found eight hits for deleted facts in the index
file's free pages (`report/ROUND7.md:258`).

**Scope reads are bounded to the vault.** `iter_notes` skips dot folders and
any `.md` file that resolves outside the vault, and `os.walk` does not follow
directory links (`vault_memory/index.py:105-120`). The `kind` and `since`
arguments are bound parameters (`vault_memory/index.py:165-170`).

Uncertainty cannot be represented. A note says what was said, and the store
holds no notion of whether it was true.

## 10. Tests, Evals, and Benchmarks

I ran nothing. The tree holds 41 pytest functions in six files, and CI runs
`ruff check` and `pytest` on Python 3.11, 3.12 and 3.13
(`.github/workflows/ci.yml`).

The plugin's tests are behavioural and use a fixture `state.db` built per test
(`tests/helpers.py:13-75`). `test_exports_finished_top_level_sessions_only`
asserts that cron, child and still-active sessions, injected recall,
compaction summaries and inactive replay rows are all absent from the written
notes, and that a compacted-out turn is present (`tests/test_exporter.py:13-25`).
That is a negative assertion on the write path, not on retrieval.
`test_incremental_and_rewrite_on_continue` asserts the rewrite-in-place that
section 9 describes (`tests/test_exporter.py:40-51`).

The retrieval cases that earn `negative_eval` are in `tests/test_index.py`.
`test_update_is_incremental` indexes three notes, deletes one, edits another,
re-indexes, and asserts the edited note is found by its new word and the
deleted note's word returns nothing (`:38-50`). `test_search_filters` asserts
an exact one-note result where the other `deploy` note is excluded by date
(`:62-67`). The symlink and exclude-glob cases assert empty results with no
positive search in the same test (`:76-87`), so they would pass on an index
that returned nothing. The scrubber has eleven cases, including credential
redaction and the `<memory-context>` removal (`tests/test_scrub.py`).

**The bake-off** measures question answering, with Claude Haiku as reader and
judge and a GPT model as second judge. Its main set is 42 frozen questions on
the owner's own 30 days of Hermes history (`REPORT.md:1-7`); later rounds add
20 new questions, 24 decision-application items, six forgetting probes and the
500 LongMemEval-S questions (`README.md:106-191`). Per-question grades and
scorecards are committed under `report/`; the corpus and raw answers are not.
Round 6's harness scripts and scorecard arrive together in `af9e112`, dated
8 December 2026. No scorecard records the
harness commit that produced it, and the round 10 and 10b design commits it
cites are not objects here (recorded search below).

The vault arm the headline numbers describe is not the plugin's default
configuration. `run_baselines.py` writes one note per corpus episode and
returns the top 8 notes with 6,000-character windows through `VaultIndex`
(`bakeoff/run_baselines.py:11-13`, `:28`, `:122-125`). The tool defaults to 6
and 2,500. The README's round 3 table lists the index at 78% and the plugin
at its `vault_search` defaults at 69% (`README.md:206`, `:209`). The forgetting
round found no deleted fact in any vault answer (`report/ROUND7.md:239`).

A long-term shadow test started on 8 December 2026 re-asks frozen weekly
questions at 0, 1, 4 and 12 weeks. It publishes only aggregates, and the
question hashes are committed to a private repository
(`report/long-term-shadow/README.md:1-20`). No paper accompanies the
repository; the one arXiv citation in the tree is a vendor's
(`report/ROUND8D.md:86`).

Three tests are missing before this can be trusted as memory. One pins what
happens to an edited session note when the session continues. One keeps a
deleted note out after the cache is cleared. One runs two `update` calls at
once and expects one row per note.

## 11. For Your Own Build

### Steal

- **Strip other memory systems' injected recall before you store a
  transcript.** Otherwise a provider's summary is filed as the user's words
  and comes back as evidence for itself.
- **Probe the host's schema instead of pinning it.** Every optional column is
  checked with `PRAGMA table_info` before it enters a query.
- **Index by mtime and size, and drop what you no longer see.** A
  human-editable folder stays the source and the index stays a cache.
- **Write the note through a temp file and a rename,** so a crash never leaves
  half a transcript for the next search.

### Avoid

- **A projection a person is invited to edit.** If the export can regenerate a
  file, either keep the person's edits in a separate file or make the exporter
  refuse to overwrite one whose hash it did not write.
- **A deletion remembered only by a cache.** If forgetting matters, keep the
  forgotten id in a durable list the exporter reads, separate from
  resumable state.
- **Model-written summaries in the same index as the evidence, unmarked.**
  Give derived notes a field the ranker or the reader can see.
- **Two locks around one index.** One process-wide writer, or a unique key on
  the FTS row.

### Fit

This suits one person who runs Hermes, keeps an Obsidian vault and wants
exact identifiers from past sessions without paying for a model at write
time. It is a search index over transcripts, and the README's own numbers say
it is as good as anything it compared on that one history. It is not a place
to correct what the agent believes, because nothing here believes anything.
Anyone who needs corrections to hold, more than one user, or memory the agent
updates should treat it as a recall tool beside a memory, which is how its
author runs it.

## 12. Open Questions

- Is the rewrite of an edited session note intended, and would the author
  accept a hash check before overwrite?
- Should a deleted note's session id be kept outside the cache, so a cleared
  cache does not restore it?
- Do the pre-registration commits `f392129`, `9684163` and `af16da5` survive
  in a branch or another repository, and do they match the committed
  `DESIGN.md` files?
- Which harness commit produced each round's scorecard?
- Does Hermes call `on_session_end` after every turn, as the plugin's comment
  says, at the versions `requires_hermes` admits?

## Appendix: File Index

- **Storage and schema:** `vault_memory/index.py` (`VaultIndex._con`,
  `update`), `vault_memory/config.py` (`Settings`), `plugin.yaml`.
- **Write path:** `__init__.py` (`_export_in_background`, `on_session_end`,
  `on_session_finalize`), `vault_memory/exporter.py` (`render`, `_export`),
  `vault_memory/sessions.py` (`list_sessions`, `messages`),
  `vault_memory/scrub.py` (`Scrubber`).
- **Retrieval:** `vault_memory/index.py` (`keywords`, `fts_query`,
  `best_window`, `search`, `format`), `__init__.py` (`handle_search`).
- **Context and digests:** `vault_memory/activity.py` (`day_material`),
  `__init__.py` (`DIGEST_PROMPT`, `BRIEF_PROMPT`),
  `skills/vault-memory/SKILL.md`, `templates/cron/`.
- **CLI:** `vault_memory/cli.py`.
- **Tests and evals:** `tests/`, `bakeoff/run_baselines.py`,
  `bakeoff/README.md`, `REPORT.md`, `report/ROUND7.md`,
  `report/long-term-shadow/`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -i -E 'vacuum|secure_delete' -- vault_memory __init__.py` — no match; control `git grep -c -i 'PRAGMA' -- vault_memory` matches `index.py` and `sessions.py`.
- `git grep -n -E 'unlink|os\.remove|rmtree' -- vault_memory __init__.py` — `vault_memory/exporter.py:99` only, the title-change move.
- `git grep -n -i -E 'openai|anthropic|litellm|requests|urllib|httpx|socket' -- vault_memory __init__.py` — no match; control `git grep -c -i -E 'sqlite3' -- vault_memory` matches.
- `git grep -n -i -E 'status|verified|confidence|trust' -- vault_memory __init__.py skills` — no match; control `git grep -c -i 'source' -- vault_memory` matches.
- `git grep -n -i -E 'user_id|tenant|agent_id|project' -- vault_memory __init__.py` — `__init__.py:79`, the digest prompt's "grouped by project", only.
- `git grep -n -i -E 'audit|journal|append' -- vault_memory __init__.py` — list appends and `PRAGMA journal_mode=WAL` only; no event record.
- `git grep -n 'register_tool' -- __init__.py` — `:172` and `:174`, `vault_search` and `vault_activity`.
- `git grep -n 'threading.Lock' -- vault_memory __init__.py` — `__init__.py:36` and `vault_memory/exporter.py:22`.
- `git grep -n -E 'UNIQUE|PRIMARY KEY' -- vault_memory/index.py` — `:91`, the `files` table only.
- `git cat-file -t f392129`, `git cat-file -t 9684163`, `git cat-file -t af16da5` — each not a valid object name; `git log --all --oneline | wc -l` returns 43.
- `git grep -n -i -E 'arxiv|bibtex|doi\.org'` — `report/ROUND8D.md:86` and `report/round8d_scorecard.json:420`, both a vendor's paper.

## History

**2026-12-14** — [`112f3eba5c3fd215cbc1a74e7a67682dbaf12670`](https://github.com/roborick/hermes-vault-memory/commit/112f3eba5c3fd215cbc1a74e7a67682dbaf12670) — first report, at `112f3eb` (the long-term shadow aggregate update, dated 14 December 2026), one week after the repository's first commit. One mark, `negative_eval`, on the index's deletion and filter cases ([section 10](#10-tests-evals-and-benchmarks)). Screened before reading: `tests/conftest.py` as the one auto-run surface and two dependency files inside the cooldown. Read only; nothing installed, built or run. `SECURITY.md` asks for private reports through GitHub advisories.

---
title: "CROW (llm-wiki-v2)"
eyebrow: "An LLM wiki whose remember is a journal write and whose forget zeroes the bytes"
description: "A Python LLM wiki and MCP memory that journals each remember, files it into Markdown notes by classifier, and forgets by zeroing every copy."
root: ../..
page_kind: system
source_name: "crow-hq/llm-wiki-v2"
source_url: https://github.com/crow-hq/llm-wiki-v2
archive_name: "crow-hq--llm-wiki-v2"
revision: f61bada346dad16136a545107feeb3f8d6462205
revision_url: https://github.com/crow-hq/llm-wiki-v2/commit/f61bada346dad16136a545107feeb3f8d6462205
analyzed_at: 2026-12-14
licence: "AGPL-3.0-or-later in LICENSE, agreeing with pyproject.toml, CITATION.cff and REUSE.toml; files carried over from Google's Open Knowledge Format stay Apache-2.0. No rider. A CLA lets the two owners relicense contributions on proprietary terms"
size: "28,103 lines of Python in 69 files under src; the memory is memory.py (988 lines), filer.py (1,485), bundle/journal.py (1,601), wiki.py (2,676) and bundle/store.py (2,148)"
activity: "90 commits from 14 August to 13 December 2026, most by Marco Sassarini and Federico Cesarini; tags v1.0.5 to v2.0.3"
tests: "About 3,470 pytest functions in 218 test files under tests/wiki (64,573 lines), run by CI on Ubuntu and Windows with Python 3.11 to 3.14; not run for this report"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "the BM25 and vector search index read by search, recall and the MCP tools | tests/wiki/test_search_forget.py:46-67 | test_after_a_purge_no_file_of_the_cache_holds_a_word_or_the_title_of_the_note files six plain notes and one holding a unique word, asserts search finds the word, purges that note by its text key, then asserts search('rivers') still returns notes and no hit of search(WORD) is the purged note, and that no cache file holds the word. Further cases: test_search_pending.py:359-383 (a remembered memory's pending id absent after delete_note, delete_folder or clear) and test_remember_queue.py:581-599 (a purged secret absent from search and from every file of the bundle). Limit: those two have no populated control on the same query | tests/wiki/test_search_forget.py::test_after_a_purge_no_file_of_the_cache_holds_a_word_or_the_title_of_the_note"
stack_storage: "files, sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A Markdown note with OKF-derived YAML frontmatter (id, title, description, tags, generated stamp, sources with hashes, optional fields, update arcs changes and changed_by, checked_on), filed from a remembered text or a document; before it is filed, a journal entry shown as pending:id"
  storage: "A folder bundle: notes in topic folders with index.md, raw source copies under raw, superseded bodies under .archive, an append-only log.md; .llmw2/journal holds 16 MiB preallocated segments for remember; a SQLite BM25 index, a SQLite passage index and vector files under .llmw2/cache"
  retrieval: "search: BM25 over whole notes, fused by Reciprocal Rank Fusion with an embedder when one is set, plus journal entries not yet filed, with source passages per hit; recall: the classifier reorders the first 16 hits, reads up to 8 notes with the notes that later documents changed, and an LLM answers with citations"
  write: "remember appends the text to the journal and returns once fdatasync completes; one filer thread per bundle, holding a lease, files entries through CROW: LLM summary, classifier route, match and link, LLM merge or write; documents go through ingest, remember_file and sync_folder"
  update_delete: "A remember with a known key revises the note its earlier text made and archives the old body; a later document writes amends, replaces or withdraws arcs on both notes; forget and purge delete notes, raw copies and archived versions, refile co-cited documents, redact log lines and zero the journal segments; rebuild and clear empty log.md"
  scoping: "One bundle per wiki and no search across wikis; an optional where filter on note fields that the docs call a filter, not an access control; the MCP remember takes no fields; log lines carry a declared, unverified author"
  integration: "MCP server over stdio (llmwiki2 mcp, twenty tools) or Streamable HTTP at /mcp (eighteen), including remember, recall, search, read_note, forget and delete_note; setup adds lines to the user's CLAUDE.md or Codex AGENTS.md; a FastAPI page and HTTP API; a CLI; the llmw2 Python library"
  background: "The filer thread files the journal, rehearses the next entry's model calls ahead of time, seals and reuses segments, and completes purge tombstones; the search and passage indexes build in the background on first use"
  trust: "None as a state. Update arcs label a read note as amended, replaced or withdrawn in the answer prompt, and a classifier question adds a hint when the notes read disagree; nothing is filtered by either, and search and read_note show no label"
  strengths: "A remember that is durable in milliseconds and visible to every process before filing; a forget that removes the text from notes, raw copies, archives, both indexes, vectors, WALs, the undo log and the journal, with byte-level tests; a crash-consistent undo log per write section; a preregistered MultiHop-RAG run with its outputs committed"
  risks: "Nothing stops a forgotten value from being remembered again, since the tombstone is keyed on the key's hash and lets a later entry through; superseded notes are labelled, not withheld, and search shows them unlabelled; rebuild, an agent tool, empties the mutation log; no authentication on the HTTP memory"
---

## 1. Executive Summary

CROW, published on PyPI as `llmwiki2`, is a Python LLM wiki that also serves as
long-term memory for Claude Code, Codex and other MCP clients. A `remember` is
appended to an on-disk journal and acknowledged after one `fdatasync`. A
background filer then turns it into a Markdown note: a small typed classifier
picks the folder and the merge target, and an LLM writes the prose. The
durability engineering is unusually careful for this category, and the forget
path removes the text from every file the bundle holds, with tests that check
at byte level. The weakness is epistemic. A forget leaves no value-keyed
record, superseded notes are labelled rather than withheld, and the one
mutation log is emptied by `rebuild`, which the agent can call.

The project began as a fork of Google's
[Open Knowledge Format](../open-knowledge-format/), whose specification and
reference agent were removed; the on-disk format derives from OKF v0.2
(`NOTICE`). The CROW method is described in a Zenodo preprint, *CROW:
Classifier-Routed Organization of LLM Wikis*
([doi:10.5281/zenodo.22898752](https://doi.org/10.5281/zenodo.22898752),
Cesarini and Sassarini, record dated 9 October 2026, v5). It covers filing and
retrieval, not remember or forget.

**Licence.** AGPL-3.0-or-later binds everyone except the two owners. `CLA.md`
section 2 has every contributor grant them an irrevocable, sublicensable
licence *"under any licence terms the Owners choose, open source or
proprietary, commercial or not"*. Section 6 lets them transfer that right to
*"a company the Owners form"* with no further consent. `NOTICE` records that
versions up to 0.2.0 were Apache-2.0. Every module also carries
`NOTICE_FOR_AI_AGENTS` (`src/llmw2/__init__.py:56-75`), which restates the
AGPL's duties to coding agents and says it *"adds no restriction to the
licence"*.

## 2. Mental Model

A memory is a text the agent hands to `remember`, optionally with a `key`.
It becomes a note, or part of one, and the note is the unit that is read. The
classifier may merge several texts and documents into one note on a subject,
so one note can hold many memories.

**The life of an entry.** An entry is written to the journal as an `E`
record and is *queued*. It is found at once by `search` and `recall` as
`pending:<id>` (`src/llmw2/wiki.py:446-471`). The filer moves it to *filing*,
writes `F` (filed) inside the write section's commit, and `D` (done) after any
folder split. Three failures that belong to the entry write `X` (given up),
and given-up entries count against the queue until someone purges them
(`src/llmw2/filer.py:1-20`, `:66`). A text equal to one already filed returns
the first receipt with action `unchanged`.

**The life of a note.** A note is *created* or *merged into*. A later text
under the same `key`, or a revision of the one document a note cites, makes it
*revised*. With `revisions = "replace"`, the default
(`src/llmw2/config.py:337`), the old body goes to `.archive` and the new body
says what changed (`src/llmw2/agents/revisions.py:4-9`). When the classifier
judges above `TAU = 0.6` that a new document amends, replaces or withdraws an
earlier one, both notes get an update arc in their frontmatter
(`src/llmw2/agents/arcs.py:1-31`, `:59-67`).

**How a note stops being acted on.** It does not, short of deletion. At answer
time the researcher reads each note followed by the notes that changed it, and
the answer prompt carries a status line such as *"which is no longer in
force"* (`src/llmw2/agents/researcher.py:186-188`,
`src/llmw2/agents/arcs.py:253-259`). The withdrawn note is still read and
ranked, and `search` and `read_note` return it unlabelled, as the memory guide
says (`docs/wiki/memory.md:324-326`). A note dies through `forget`, `purge`,
`delete_note`, `rebuild` or `clear`.

**The `trust_state` mark is withheld for that reason.** The arc types are
discrete and stored in the note, which is the shape the mark asks for. No read
path excludes a note on them, so they inform the answer and never withhold.

```mermaid
%% caption: A remember is durable before any model is called and visible to every process as pending; forget writes a key-hash tombstone and zeroes every copy, and a later remember of the same key is a new memory
flowchart TD
  rem["remember text, key?"]
  rem --> jr["Journal E record<br/>fdatasync, then receipt"]
  jr --> pend["search and recall<br/>show pending:id"]
  pend --> filer["Filer holding the lease<br/>one entry per section"]
  filer --> crow["Classifier: route,<br/>match, links<br/>LLM: summary, merge"]
  crow --> note["Note in its folder<br/>F record, log.md line"]
  note --> arcs{"Later document<br/>changes it?"}
  arcs -->|"above TAU"| lab["changed_by arc:<br/>labelled in answers,<br/>still read and ranked"]
  arcs -->|"no"| live["Read as it is"]
  live ~~~ fg
  fg["forget key or id,<br/>confirm=true"]
  fg --> tomb["Tombstone: hash<br/>of the key only"]
  tomb --> gone["Notes, raw copies,<br/>archives, indexes,<br/>vectors deleted;<br/>log lines redacted"]
  gone --> seal["Journal sealed,<br/>segments zeroed"]
  seal --> again["Same key remembered<br/>later: a new memory"]
  again --> jr
```

## 3. Architecture

`llmw2` is a library with four front ends: an MCP server
(`src/llmw2/memory.py`), a FastAPI page and HTTP API (`src/llmw2/server.py`),
a CLI (`src/llmw2/cli.py`) and the `Wiki` class itself (`src/llmw2/wiki.py`).
Everything durable is inside one bundle folder, `~/llm-wiki` by default:

- notes in topic folders, each folder with an `index.md`, plus `log.md`;
- `raw/`, one Markdown copy per source with its hash and, when given, `event_at`;
- `.archive/`, superseded note bodies (`src/llmw2/bundle/store.py:92`);
- `.llmw2/journal/`, 16 MiB segments for `remember`, and the undo log
  (`src/llmw2/bundle/journal.py:84-85`, `src/llmw2/bundle/txn.py`);
- `.llmw2/cache/`, a SQLite BM25 index, a SQLite passage index and vector
  files, all rebuildable (`src/llmw2/searchindex.py:61`,
  `src/llmw2/passageindex.py`);
- `.llmw2/proposals.json`, the queue of proposed areas.

Concurrency is multi-process on one machine. Writes take the bundle's file
lock, and each locked section is a transaction whose prior images go to an
undo log that `recover` replays after a crash (`src/llmw2/bundle/txn.py`).
One process at a time holds `filer.lock` and files every process's entries
(`src/llmw2/filer.py:13-14`). The journal uses group commit, with a shared
flush hint in `/dev/shm` where available (`src/llmw2/bundle/journal.py:31-40`).

Models are pluggable: OpenRouter, OpenAI-compatible servers, Gemini, Ollama,
and a typed classifier, Jev by TypeSafe AI by default. With
`mcp_models = "client"` or `"hybrid"`, the server hands its model calls back to
the MCP client as requests that the client answers through `reply`
(`src/llmw2/memory.py:31-39`, `docs/wiki/memory.md:141-203`).

### Deployment and ergonomics

Nothing beyond the Python process has to run. Storing a `remember` needs no
key, since the journal write precedes any model call. Filing needs a writer
and, in the default CROW mode, a classifier, or the MCP client's own models.
Install is `uv tool install "llmwiki2[mcp]"` then `llmwiki2 setup`; a Docker
image and compose file exist. Notes are Markdown, readable and fixable by hand;
the journal and caches are binary. Everything can run locally through Ollama.

## 4. Essential Implementation Paths

**Capture.** MCP `remember` (`src/llmw2/memory.py:217-265`) calls
`Wiki.remember` (`src/llmw2/wiki.py:446-632`). It checks room under the
journal's admission lock, refuses with `QueueFull` after `REMEMBER_WAIT`, and
keeps an eighth of `QUEUE_LIMIT = 256` for writers with few entries open
(`src/llmw2/filer.py:66`, `:106-112`). It then calls `append_entry` and
returns a `Receipt`. Without a `key`, the key is `text:<sha256>`.

**Extraction and consolidation.** The filer thread calls `_prepare_entry`
outside the lock for the model calls, then files inside one locked section
(`src/llmw2/wiki.py:769-779`). The librarian's flow is fixed: summarize,
route, match, consolidate, merge or write, relate, link
(`src/llmw2/agents/librarian.py:4-9`). CROW's steps hand route, match and
linking to the classifier (`src/llmw2/agents/steps_crow.py`). Update arcs are
written at the end of the same flow (`src/llmw2/agents/librarian.py:368-372`).
`Librarian.rehearse` asks the next entry's model calls ahead of time and
reuses an answer only for a byte-identical request (`src/llmw2/agents/ahead.py`).

**Retrieval.** `Wiki.search` (`src/llmw2/wiki.py:1469-1532`) and `Wiki.ask`
(`:1439-1467`); section 6.

**Context assembly.** `Researcher.ask` selects notes and then appends the
notes that changed them (`_with_updates`,
`src/llmw2/agents/researcher.py:536-560`). It adds archived versions when the
question asks about the past (`_with_history`, `:187`), status lines, source
passages and an optional conflict hint, and fits the whole to the model's
window.

**Update, delete and forget.** `Wiki.purge` (`src/llmw2/wiki.py:2239-2379`)
is behind MCP `forget` and CLI `purge`. `Wiki.delete_note` (`:2092`) is behind
MCP `delete_note` and `DELETE /note`. `Wiki.clear` and `Wiki.rebuild`
(`:2196-2236`) empty the bundle.

**Storage.** `WikiStore` (`src/llmw2/bundle/store.py`) for files,
`OKFDocument` for frontmatter, `Journal` (`src/llmw2/bundle/journal.py`) for
the segments, and `Hub` and `Filer` (`src/llmw2/filer.py`) for the entry state.

**MCP surface.** Twenty tools registered in `Memory.__init__`
(`src/llmw2/memory.py:198-574`); `remember_file` and `sync_folder` exist only
over stdio.

## 5. Memory Data Model

A note's frontmatter holds `type`, `id`, `title`, `description`, `tags`, a
`generated` block (`by`, `at`, `body_hash`), `sources` with resource, title,
hash and the steps' hash, optional `fields`, and optional `changes`,
`changed_by` and `checked_on`
(`src/llmw2/demo/operations/procedures/procedure-op-104-alarm-response.md:1-30`).
A revised note carries `previous_version`.

A raw copy records `event_at` and `event_day` only when the caller passed `at`
(`src/llmw2/bundle/store.py:1167-1187`). A journal entry carries id, key,
content hash, title, origin, fields, author, a record stamp `at` and the
optional `event_at` (`src/llmw2/filer.py:166-177`).

**Time.** Two clocks exist: the record stamp of an entry or a note's
`generated.at`, and `event_at`, *"when the thing the text tells of happened"*
(`src/llmw2/wiki.py:467-471`). An arc's `on` is the new document's
`event_day`, else its filing day (`src/llmw2/agents/arcs.py:26`). The
`bitemporal` mark is withheld. `event_at` is one instant on a raw copy, not a
validity period on the note that is read, and no read path selects by it:
`ask(at=)` only tells the answering model the date, and *"The search reads the
question as it is"* (`src/llmw2/wiki.py:1443-1444`). It is reachable through
the Python API only; the MCP, HTTP and CLI surfaces never pass it.

**Scope.** One bundle is one wiki, with no search across wikis
(`docs/wiki/memory.md:348-369`). `fields` is free-form; the `where` filter
reads it on search and ask, and differing values keep a note and a document
from merging (`src/llmw2/agents/base.py:60-64`). The `scope_enforced` mark is
withheld. `fields` is not a scope key, the guide calls `where` *"a filter, not
an access control"* (`docs/wiki/memory.md:92`), and the MCP `remember` takes
no fields, so agent memories never carry one.

**Authorship.** A memory's identity is its key. Each `log.md` line ends with
an author taken from an `X-Author` header, the MCP client's name or the
`User-Agent`, documented as *"Declared, not verified"*
(`src/llmw2/memory.py:832-846`).

## 6. Retrieval Mechanics

`search` is BM25 over a note's title, summary and body, kept in a shared SQLite
index that updates incrementally from file stamps. With an embedder, word and
meaning rankings are fused by Reciprocal Rank Fusion by default
(`src/llmw2/wiki.py:1469-1502`, `src/llmw2/search.py`). Unfiled journal
entries are scored by their words and returned as `pending:<id>` hits. Each
hit carries up to 3,000 characters of matching passages from its raw copies,
unless `search_passages` is off. No model is called.

`recall` runs `Wiki.ask`. In CROW mode the classifier reorders the first 16
search hits, and the answer reads up to `k = 8` notes
(`src/llmw2/config.py:267`). It also reads up to two later notes per changed
note, the status lines, and passages of the sources. A classifier question
adds a hint when the notes read disagree (`src/llmw2/agents/conflicts.py:4-9`).
When search finds nothing, the researcher walks the folder tree.

Context is bounded by a character room fitted to the model's window, and
composed again smaller when a prompt is over it. The answer cites notes as
`[path.md]`. The project's MultiHop-RAG run reports a CROW answer at 4.9 to
6.9 times the cost of a BM25 answer with the same reader
(`benchmarks/README.md:393-404`).

Failure modes the code admits: a first search on a large wiki may return a
partial list while the index builds, flagged in `partial`
(`src/llmw2/wiki.py:1486-1500`). Search ranks superseded notes like current
ones. The MultiHop-RAG run records 18.4% to 18.9% confident wrong answers for
CROW against 4.6% to 12.8% for BM25 (`benchmarks/README.md:397-399`).

## 7. Write Mechanics

**Synchronous part.** `remember` blocks only for the journal append and its
flush; the project reports about 8 ms median over MCP with cloud models
(`docs/reliability.md:30-32`). Filing is deferred.

**Lag.** A memory is searchable at once as `pending:<id>`. It is in a note
after the filer's model calls, 10 to 60 seconds with the wiki's models
according to the guide (`docs/wiki/memory.md:75`). With the client's models it
is filed only when the client calls `reply` at a pause, and stays pending
until then.

**Dedup and conflicts.** The same key and text return the first receipt. The
classifier decides whether a text merges into an existing note, and the LLM
rewrites the note. In the default `replace` mode, a revision of a note's one
source keeps the old body in `.archive`. A contradicting remember without a
key is merged by the LLM, and no rule decides which value wins.

**Delete.** `forget(key|id, confirm)` first writes a tombstone holding only
the hash of the key, *"durable before anything is deleted"*. It deletes the
raw copies, archived versions and every note citing them, and refiles the
other documents those notes held. Each `log.md` line naming them becomes
`[purged]` in place, and a `Purged` line with a 12-character digest of the
key is appended. Finally the journal is sealed and each earlier segment zeroed
(`src/llmw2/wiki.py:2251-2265`, `:2496-2536`, `src/llmw2/filer.py:1313-1345`).
`delete_note` writes a journal tombstone of its own, so the text of a memory
filed into the deleted note leaves the journal too
(`src/llmw2/wiki.py:2148-2170`).

**Background rewrites.** None over the whole store in normal running: the
filer files one entry per section and compacts journal segments. `rebuild`
refiles every raw copy, and only on request.

**Agent-generated input.** The tool description asks the model to remember
*"on your own when something durable is settled"* and never to store secrets
(`src/llmw2/memory.py:98-116`). With client models, document text travels to
the client inside a prompt marked as data, and the guide calls that *"an
instruction, not a sandbox"* (`docs/wiki/memory.md:387-393`).

**The `tombstone` mark is withheld.** The purge tombstone is keyed on the
key's hash and exists to finish the purge across processes and crashes. The
filer's docstring says *"an entry of the same key written after it is a new
memory"* (`src/llmw2/filer.py:390-394`). `forgets()` is read only by the
purge and the filer's completion code, and `Wiki.remember` does not consult
it. A forgotten value remembered again, under any key, is filed again.

## 8. Agent Integration

`llmwiki2 setup` registers the stdio server with `claude mcp add --scope user`
or `codex mcp add`. It offers to add lines to `~/.claude/CLAUDE.md` or
`~/.codex/AGENTS.md` telling the client to use the memory
(`docs/wiki/memory.md:21-34`). The server's instructions tell the model to
recall before answering about the user's work and to remember on its own
(`src/llmw2/memory.py:98-116`). Retrieval is tool-mediated; nothing is injected
automatically.

The agent holds the whole surface: remember, forget, delete_note, move_note,
rename_area, merge_areas, rebuild and the area proposals. Destructive tools
refuse unless the caller passes `confirm=true` (`src/llmw2/memory.py:278`,
`:466`, `:484`, `:531`), which guards against a slip, not a decision.

**The `human_review` mark is withheld.** `propose_area` and `confirm_area`
are registered on the same MCP server (`src/llmw2/memory.py:355-399`). The
description asks the model to confirm *"only with the user's explicit
answer"*, which is prose. Codex's per-tool approval prompt belongs to the
client, not the system.

Adapting it to another agent is easy: it is a standard MCP server with plain
JSON replies and no session state.

## 9. Reliability, Safety, and Trust

**Durability is the strong part.** Journal records carry a CRC over the
segment's salt, so a record from an earlier generation is never read as new.
Reading stops at the first invalid record, and a fault before a declared
`synced` offset is reported rather than skipped
(`src/llmw2/bundle/journal.py:1-30`). Write sections are undone after a crash
from an undo log whose trash files are erased (`src/llmw2/bundle/txn.py`). The
reliability document reports 200 kills, 648 confirmed memories and none lost,
using test fakes on one laptop (`docs/reliability.md:30-38`). It lists what
that does not show, such as a power cut and untested filesystems (`:166-191`).

**Forget is thorough at the file level.** The purge zeroes SQLite rows with
`secure_delete`, truncates WALs, zeroes the undo log and journal segments, and
erases the undo log's trash files. The guide states the limits: a process that
read the note keeps it in memory, and a paraphrase a model wrote into another file is
not found (`docs/reliability.md:146-164`).

**The mutation log comes close and does not hold.** `log.md` gets one line per
mutation, written by code: Created, Merged and Revised with the source and
model (`src/llmw2/agents/librarian.py:373-381`), Moved, Deleted note, folder
operations and Purged. Appends never rewrite the file
(`src/llmw2/bundle/store.py:1531-1550`), and a purge redacts in place with a
receipt line (`src/llmw2/bundle/logfile.py:22-25`). The `audit_log` mark is
withheld because `WikiStore.clear` rewrites `log.md` to its title
(`src/llmw2/bundle/store.py:1881-1904`). Both `clear` (`DELETE /wiki`) and
`rebuild` call it, and `rebuild` is an MCP tool the agent holds. The project's
own test asserts *"a rebuild empties the log, then files again"*
(`tests/wiki/test_author.py:99-111`). Authors in the log are declared.

**Auth.** The HTTP API and `/mcp` have no authentication. A server bound to
localhost answers only requests addressed to a loopback host and refuses
cross-site origins (`docs/wiki/memory.md:379-385`). Any local process gets
every tool.

**Injection.** A remembered text is filed by an LLM that may follow
instructions in it. `src/llmw2/agents/prompts/shared/untrusted.md` frames
document text as data, and the guide states the limit.

**Uncertainty.** The store cannot say "I have this on record and do not
believe it". The nearest things are the arcs' labels and the conflict hint,
both read by the answering model only.

## 10. Tests, Evals, and Benchmarks

I ran nothing; this section describes committed code and artifacts.

The suite is large and aimed at mechanisms: about 3,470 test functions in 218
files. Subprocess helpers kill writers mid-section (`tests/wiki/journal_child.py`,
`purge_child.py`, `txn_child.py`). Tests cover the journal and its compaction,
undo recovery, multi-process filing, the search index, and forget at byte
level.

**Negative retrieval assertions.**
`test_after_a_purge_no_file_of_the_cache_holds_a_word_or_the_title_of_the_note`
files seven notes and asserts the unique word is found. It purges that note by
its text key, then asserts that `search("rivers")` still returns notes and
that no hit of `search(WORD)` is the purged note
(`tests/wiki/test_search_forget.py:46-67`). That earns `negative_eval`. Two
more cases assert absence after a delete or purge, without a populated control
on the same query: `never_again` in `tests/wiki/test_search_pending.py:359-383`
and `test_a_purge_is_never_held_by_a_full_queue`
(`tests/wiki/test_remember_queue.py:581-599`). No test asserts that a
withdrawn or replaced note is left out, because nothing leaves it out.

**Benchmarks.** The README's headline compares CROW with the library's own
classic mode: 63% fewer LLM tokens per document, and the right note ranked
first 92% of the time against 73%. It is one run per mode and corpus, and
eight corpora can be rebuilt from the scripts (`README.md:104-120`,
`benchmarks/README.md:216-265`). The MultiHop-RAG comparison with BM25 fixes
its analysis in advance, uses 222 questions not used in development, and
commits its per-answer outputs (`benchmarks/mhrag/outputs.jsonl`, 1,554
lines). It reports 81.8% against 74.5%, and a net score of −0.6 with an
interval spanning zero once wrong answers are penalised
(`benchmarks/README.md:366-392`). No benchmark measures correction or the
return of a forgotten value.

**The paper.** I read only the Zenodo record's abstract. It describes the
classifier routing and a 525-document benchmark, and does not cover remember,
forget or the journal.

Tests I would want: a forgotten value remembered again under a new key; a
recall whose notes include a withdrawn note, asserting what the answer may
cite; and `log.md` surviving a rebuild.

## 11. For Your Own Build

### Steal

- **Acknowledge a write when it is durable, not when it is understood.** A
  journal append plus `fdatasync`, with the entry searchable as pending,
  takes extraction off the agent's turn without losing the write.
- **Zero on reuse and prove deletion by bytes.** Seal, copy forward what is
  open, zero the old segment, `secure_delete` the index rows, truncate the WAL,
  and test that no file holds the token.
- **Redact a log line in place at the same length, and append a receipt.**
  Every other line keeps its position.
- **Reserve queue places for light writers,** so one busy agent cannot fill the
  queue for a person.
- **Rehearse the next model call and accept it only for a byte-identical
  request,** so the decision stays what it would have been.

### Avoid

- **A tombstone that only finishes the delete.** If forget is a product
  promise, keep a value-keyed record that the write path consults, or the next
  remember restores what the user removed.
- **Supersession as a label in the prompt.** Leave the replaced note out of
  default reads and offer it on request; a status the answering model reads is
  advisory.
- **A history file the reset path recreates.** Keep the mutation log outside
  what `clear` and `rebuild` delete, or have them append to it.
- **`confirm=true` on a tool the model calls** as the only gate before an
  irreversible delete.

### Fit

This is a document wiki that grew an agent-memory front end. Durability and
deletion are engineered at the storage layer, and belief management is left to
the answering model. It suits one person or a small team on one machine who
want a readable, citable memory they can open and fix, and who trust their
agents not to rebuild or forget unasked. Anyone who needs corrections that stay
corrected, or more than one tenant, needs more than this. The AGPL and the
CLA's asymmetry matter to anyone embedding it in a closed product.

## 12. Open Questions

- Is a re-remember after forget intended, or would the owners accept a
  write-path check against the purge tombstones?
- Should `rebuild` keep `log.md`, given that it refiles the same raw copies?
- Will `search` and `read_note` gain a supersession filter, given that the
  guide says they return replaced notes unmarked?
- Does the preprint measure remember latency or forget? Only the record page
  was read.
- How does the loopback guard behave behind the reverse proxies the guide
  mentions for `X-Author`?

## Appendix: File Index

- **Storage and schema:** `src/llmw2/bundle/store.py` (`WikiStore`,
  `append_log`, `scrub_log`, `clear`, `read`), `src/llmw2/bundle/journal.py`,
  `src/llmw2/bundle/txn.py`, `src/llmw2/bundle/logfile.py`,
  `src/llmw2/bundle/document.py`, `src/llmw2/bundle/tree.py`.
- **Write path:** `src/llmw2/wiki.py` (`remember`, `_prepare_entry`,
  `_settle`), `src/llmw2/filer.py` (`Hub`, `Filer`, `_tombstone`,
  `close_forget`), `src/llmw2/agents/librarian.py`,
  `src/llmw2/agents/steps_crow.py`, `src/llmw2/agents/revisions.py`,
  `src/llmw2/agents/arcs.py`.
- **Retrieval and context:** `src/llmw2/search.py`, `src/llmw2/searchindex.py`,
  `src/llmw2/passageindex.py`, `src/llmw2/agents/researcher.py`,
  `src/llmw2/agents/conflicts.py`.
- **Forget:** `src/llmw2/wiki.py` (`purge`, `delete_note`, `_mark_journal`,
  `clear`, `rebuild`).
- **MCP, API, CLI:** `src/llmw2/memory.py`, `src/llmw2/server.py`,
  `src/llmw2/cli.py`, `docs/wiki/memory.md`.
- **Tests and evals:** `tests/wiki/test_search_forget.py`,
  `tests/wiki/test_search_pending.py`, `tests/wiki/test_remember_queue.py`,
  `tests/wiki/test_author.py`, `benchmarks/README.md`, `benchmarks/mhrag/`,
  `docs/reliability.md`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -F 'forgets()' -- src` — `filer.py:1104`, `:1302`, `:1325`,
  `:1453` and `wiki.py:2295`, `:2362`, `:2368`, `:2378`: the filer's
  completion and the purge; none inside `Wiki.remember` (`wiki.py:446-632`).
- `git grep -n -E 'event_at|event_day|at=' -- src/llmw2/memory.py src/llmw2/server.py src/llmw2/cli.py`
  — two hits, both `logging.basicConfig(... format=...)` in `cli.py`; control:
  `git grep -c -E 'event_at' -- src/llmw2/wiki.py` returns 21.
- `git grep -n -E 'fields' -- src/llmw2/memory.py` — no match; control:
  `git grep -c -E 'where' -- src/llmw2/memory.py` matches.
- `git grep -n -F 'write_atomic(self.root / LOG' -- src` — `store.py:312`
  (`init`, only when no log exists) and `store.py:1902` (`clear`).
- `git grep -n -E 'withdrawn|no longer in force' -- src` — `arcs.py:65`,
  `:67`, the classifier prompt `update.md:16`, and demo content; no filter.
- `git grep -n -E 'CHANGED_BY' -- src` — the `arcs.py` writers,
  `researcher.py:540`, `:547` (`_with_updates`, which adds notes) and
  `tree.py`; no read path drops a note on it.
- `git grep -n -E 'def (confirm_area|propose_area|forget|delete_note|rebuild)\(' -- src/llmw2/memory.py`
  — all five, at `memory.py:267`, `:355`, `:379`, `:472`, `:515`, inside
  `Memory.__init__`.

## History

**2026-12-14** — [`f61bada346dad16136a545107feeb3f8d6462205`](https://github.com/crow-hq/llm-wiki-v2/commit/f61bada346dad16136a545107feeb3f8d6462205) — first report, at `f61bada`, the 2.0.3 release commit dated 13 December 2026, with the Zenodo record of the CROW preprint read for its abstract only. One mark, `negative_eval`; `audit_log`, `tombstone` and `trust_state` are near-misses ([section 9](#9-reliability-safety-and-trust), [section 7](#7-write-mechanics), [section 2](#2-mental-model)). Screened before reading: `server.json` is an MCP registry manifest, the agent instruction files were read as data, and two dependency files are inside the cooldown. Read with `git grep` and `sed`; nothing installed, built or run.

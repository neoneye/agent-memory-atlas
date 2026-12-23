---
title: "Inhabyt"
eyebrow: "A desktop agent's SQLite journal, recalled in ranked excerpts into a 10,240-token window, with a retraction filter nothing writes"
description: "A local Linux voice agent keeping a SQLite journal, Markdown notes and editable skills, recalled by BM25 and embeddings into a 10,240-token window."
root: ../..
page_kind: system
source_name: "munch2u-a11y/Inhabyt"
source_url: https://github.com/munch2u-a11y/Inhabyt
archive_name: "munch2u-a11y--Inhabyt"
revision: 2b3b91153d5270307935d2339f038ecabcf96484
revision_url: https://github.com/munch2u-a11y/Inhabyt/commit/2b3b91153d5270307935d2339f038ecabcf96484
analyzed_at: 2026-12-23
licence: "Apache-2.0 in LICENSE, agreeing with the README; no manifest declares a licence; no rider against analysis"
size: "4,417 lines of Python in 19 files, a 109-line shell installer and a 16-line launcher; 999 lines of Markdown under README.md and docs/, most of it a line-anchored source audit"
activity: "One commit, 'Initial public release of Inhabyt for Linux', dated 22 December 2026; docs/sources.md names a private development history (3aa2f21, b083ce8) that the repository does not carry"
tests: "None committed; .gitignore admits release files by name and keeps test output out"
capabilities: "audit_log"
capability_evidence:
  audit_log: "the events journal | agent.py:106-129, :173-175, :455-503, :385-404, :610-613, skills.py:338-343, maintenance.py:172-181 | one append-only `events` table in journal.db receives every user input, model input and output, tool call and tool result through `log`, which only inserts; each memory write the agent performs leaves a row: a tool call and its result for `remember` and `save_skill`, a `preference` event naming the note, the user event it came from and the line written, `learned` and `starter` events for super-tools, an `answer` event linking each history row to its session and source, and the `maintenance` event that is the published skill plan; no UPDATE or DELETE statement exists in the tree | none"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A question-and-answer pair in `history`, linked by an `answer` event to its session and source; a line in a Markdown note; a generated guide section; a skill as SKILL.md with YAML metadata, optionally carrying a replayable super-tool"
  storage: "One profile directory: journal.db (SQLite: events, history, a text-keyed vector cache), notes/*.md, skills/*/SKILL.md, SELF.md and profile.json; three temporary views rebuilt on every connection"
  retrieval: "Four routes per turn: recent pairs in one page; one earlier pair from this session by vector, BM25 and exact-clue score; older questions, notes and guide sections by cosine over 0.48 or a TF-IDF-reranked BM25 hit; and a recall worker over both speakers in every session, dispatched by the model or by a 600M classifier's evidence check"
  write: "Synchronous and model-free on the hot path: every input and output is journalled, the history row follows the answer, a regex appends explicit preferences to Markdown; the agent writes notes with `remember` and skills with `save_skill`, and verified read-only runs become super-tools"
  update_delete: "Append-only: no delete, no forget verb, conflicting preferences coexist; a `memory` view nulls an answer named by a `retracted_answer` event, and nothing in the tree writes that event; Markdown and skills are edited by hand, and the shell tool reaches every file"
  scoping: "Physical: one profile directory per agent, set by INHABYT_DATA; a `branch` column filtered to personal and hands-free, with every writer passing personal; a session id narrows one route and is not a boundary"
  integration: "A GTK window, a terminal mode and voice through Whisper and Piper, over local Ollama; the agent holds `recall`, `remember`, `save_skill` and `use_skill` beside desktop, file, browser, mail and shell tools; no MCP, no HTTP API"
  background: "A 03:00 systemd user timer runs maintenance: embeds new questions and notes, recounts conversational styles, proposes shortcuts and lossless skill splits bound to each skill's source digest, and publishes one snapshot only if nothing changed while it ran"
  trust: "No state on a memory; past assistant replies keep their speaker label in recall; action receipts carry verified, unverified or failed for one turn; the retraction view is the only exclusion, and it has no producer"
  strengths: "Context fitting that measures Ollama's rendered template and drops whole items in a fixed order; recall that keeps both speakers and source order; shortcuts compiled only from read-only, argument-free steps; skill plans invalidated by any edit to the Markdown"
  risks: "The retraction filter has three readers and no writer, so a wrong answer cannot be withdrawn; nothing deletes; the vector cache is keyed on text alone; the recall worker re-embeds and re-indexes the whole profile on every call; no test and no committed benchmark artifact"
---

## 1. Executive Summary

Inhabyt is a local voice and text agent for the Linux desktop, built to run
Qwen3.5 9B in a 10,240-token window on one consumer GPU. Its memory is a
per-profile SQLite journal of every exchange, Markdown notes and editable
skills. Each turn draws a ranked slice of that history into the prompt by four
separate routes. The notable part is the budgeting: excerpts are packed against
the token count of Ollama's own rendered template and dropped whole. Recall
keeps both speakers and source order, so a later correction reads as later. The
weak part is correction itself. The `memory` view hides any answer that a
`retracted_answer` event names, and nothing in the tree writes one. Nothing
deletes, and the repository commits no tests.

The README reports 70/100 fresh LoCoMo questions answered fully correctly,
scored by hand. The run used a private development revision, and no result
file is committed. No paper is cited.

## 2. Mental Model

A memory here is something that happened, kept as it happened. `ask` journals
the user's input as an `events` row before anything else runs, and after the
answer it inserts the pair into `history` with an `answer` event that names the
turn, the session and the source event (`agent.py:531`, `:610-613`). Nothing
extracts facts from a conversation. Past exchanges are evidence that is ranked
and shown, never a claim to be verified or a belief to be revised.

Three other kinds of memory sit beside the journal:

- **Preferences.** `learn_preferences` scans the user's sentences for explicit
  wording — *"from now on"*, *"I prefer"*, *"by default"* — and skips
  questions, hypotheticals, one-offs and anything mentioning a password or
  token. A match is appended as one line to `notes/preferences.md`, or to
  `notes/style-preferences.md` when it is about replies (`agent.py:385-404`).
  An exact duplicate line is skipped. A contradicting one is appended beside
  it.
- **Notes.** The agent's `remember(topic, note)` appends to
  `notes/<topic>.md`, with the topic reduced to word characters and hyphens,
  and reads the file back to verify (`agent.py:377-383`).
- **Skills.** A skill is `skills/<name>/SKILL.md`, a YAML header with a
  description and tool list over a Markdown method (`skills.py:164-177`). During
  a lesson, `save_skill` stores the user's own teaching request as the method
  and ignores whatever the model drafted (`skills.py:153-154`). A super-tool is a
  replayable step list in the same header, learned only from verified playback
  or from read-only, argument-free steps (`skills.py:14-30`, `:288-336`).

A pair can leave the model's view in one way by design. The `memory` view
returns `NULL` as the answer of any turn that a `retracted_answer` event names,
and keeps the question searchable (`agent.py:116-120`). Every read path is
built on that view. Recent dialogue, session recall and the recall worker read
`exchanges`, which selects from it (`agent.py:124-128`). Maintenance only
learns routines from turns whose answer survives (`maintenance.py:47-53`). The
persona discards its learned style counts if a retraction postdates the last
review (`persona.py:60-64`).

That state has no producer. `retracted_answer` appears on three lines of
Python, all of them reads. Every call to `log` names its kind with a string
literal, and no other statement inserts into `events` (Recorded searches). The design was carried through every
consumer, and no tool, command, button or script at this commit records a
retraction. A wrong answer stays in recent dialogue until it ages out, and stays
recallable after that.

```mermaid
%% caption: How an exchange reaches a later prompt. Every route reads through the memory view, whose retraction branch has no writer at this commit
flowchart TD
  u["user input<br/>events: kind user"]
  u --> pref{"explicit preference,<br/>no secret, not a<br/>question?"}
  pref -->|"yes"| note["line appended to<br/>notes/preferences.md<br/>events: preference"]
  u --> ans["answer generated"]
  ans --> h["history row<br/>events: answer with<br/>turn, session, source"]
  h --> view{"memory view:<br/>a retracted_answer<br/>event names the turn?"}
  ret["retracted_answer<br/>no writer in the tree"] -.-> view
  view -->|"no"| pair["question and answer<br/>both readable"]
  view -->|"yes"| qonly["question only,<br/>answer NULL"]
  pair --> routes["recent page,<br/>one session pair,<br/>older questions"]
  note --> routes
  routes --> d1{"D1 600M:<br/>evidence missing?"}
  d1 -->|"yes"| worker["recall worker:<br/>both speakers,<br/>every session"]
  d1 -->|"no"| fit["fit to the rendered<br/>template, drop whole<br/>items in fixed order"]
  worker --> fit
```

## 3. Architecture

One flat Python tree run from the checkout. `./inhabyt` runs the setup wizard
on first launch, then `app.py`, which opens a GTK window or, with `--chat` or
a question, a terminal (`inhabyt`, `app.py:334-352`). The agent is one class,
`Agent` in `agent.py`, holding one SQLite connection in autocommit mode and the
tool objects from `actions.py`, `skills.py`, `browser.py`, `desktop.py`,
`services.py` and `reader.py` (`agent.py:95-136`).

Models run elsewhere:

- **Ollama on localhost** for chat (`INHABYT_MODEL`, default `qwen3.5:9b`), the
  delegated worker (`INHABYT_WORKER`, defaulting to the chat model), and
  embeddings with `qwen3-embedding:0.6b` (`agent.py:26-36`, `:181-193`).
- **LiquidAI D1 Omni 600M**, loaded in-process through Transformers at a pinned
  Hugging Face revision, `local_files_only`, for tone and evidence decisions
  (`memory.py:17-43`). `INHABYT_EVIDENCE_MODEL` can swap it for an Ollama model
  or switch the check off (`memory.py:20`, `:88-91`).
- **Whisper and Piper** on the CPU for speech (`voice.py`).

The token counter is built from the running model's own vocabulary.
`tokenizer` reads `tokenizer.ggml.tokens` and merges from Ollama's `show`
endpoint and builds a BPE tokenizer with no separate download, for two
pre-tokenizer families only; any other model falls back to bytes
(`context_window.py:14-30`). `fit` asks Ollama to render the full chat
template with `_debug_render_only` and counts that, so role markers and tool
schemas are measured (`context_window.py:76-77`).

Maintenance is a separate process. `setup` installs a systemd user timer for
03:00 daily, and `./inhabyt --maintain` runs it by hand (`setup:80-106`). It
holds a non-blocking `flock` on `.maintenance.lock`, which serialises
maintenance runs and nothing else (`maintenance.py:189-192`).

### Deployment and ergonomics

Everything runs locally: Ollama, a CUDA GPU for the intended configuration,
PipeWire, GTK and Firefox or Playwright for the browser tools. No API key is
needed to store anything. The external AI and Gmail tools are opt-in
(`services.py:73-83`). Install is the checkout plus `./inhabyt`, which creates a
virtual environment from a `requirements.txt` with ten unpinned entries.

The store is readable by hand. Notes and skills are Markdown files a person can
edit, and an edit to a skill takes effect on the next refresh, because derived
plans are discarded when the file's digest changes (`skills.py:91-95`). The
journal is plain SQLite with JSON payloads. The profile directory is created
under `os.umask(0o077)`, so only the owner can read it (`agent.py:22-25`).

## 4. Essential Implementation Paths

**Capture.** `Agent.ask` logs the user event and takes its id as the session id
on the first turn of a new `Agent` (`agent.py:526-533`). A pasted input over the
reader's size limit is summarised into an overview, and the original is kept in
the user event and in `history` (`agent.py:534-536`, `:610-612`). Preference
learning runs before generation (`agent.py:564-571`). The history insert and the
`answer` event follow the reply, and `Skills.learn` runs after both
(`agent.py:610-622`).

**Recent dialogue.** `ask` walks `exchanges` newest first and adds complete
pairs until their characters exceed one page, `PAGE`, a third of the context by
default (`agent.py:544-561`, `:30`). The pair that crosses the line marks
`through`, the newest turn outside recent dialogue. A pair with a `NULL` answer
goes to the older pool.

**Session recall.** `session_turn` scans this session's pairs older than
`through`, newest first, within a 65,536-token scan allowance, and keeps pairs of
at most 800 tokens (`agent.py:195-215`). It scores each side separately: cosine
plus up to 0.2 of BM25 plus a recency term plus 0.3 for an exact clue. An exact
clue is a capitalised name, a number or a quoted phrase. A side below 0.48
cosine with no exact clue is skipped (`agent.py:216-234`). The best side brings
its whole pair in as a user and assistant message labelled *Earlier in this
session* (`context_window.py:33-42`).

**General recall.** `focus` embeds the query against tool-group descriptions,
note fragments, generated guide sections and older questions
(`agent.py:236-265`). For the speaker it also runs `lexical_memory`, BM25 over
the whole query and over each content word, with the union reranked by
log-frequency TF-IDF cosine (`memory.py:126-157`). A candidate qualifies on
cosine over 0.48, a lexical hit, or being a style note. Notes get a random
`gammavariate(2, .025)` bonus, and entries are packed into one page of
characters (`agent.py:293-312`). Every candidate is logged with its scores and
whether it fitted (`agent.py:305-316`).

**The evidence check and the recall worker.** `check_evidence` hands the
candidate passages, the session pair and recent dialogue to D1. A probability
over 0.5 that more is needed dispatches `recall` with the question
(`memory.py:67-80`, `:88-118`, `agent.py:588-596`). `Recall.__init__` splits
every exchange's user and assistant sides, every note, every skill description
and every document overview into labelled passages of a fifth of a page
(`memory.py:197-228`). `evidence` scores BM25, normalised by its peak, plus
cosine, and packs complete passages into twice the reader budget
(`memory.py:230-257`). `topic_order` subtracts the result set's mean vector and
groups passages by positive residual similarity to every member. It then sorts
each group by turn (`memory.py:259-279`). The worker answers in its own loop,
with `search_memory` and `ask_document` as its only tools
(`memory.py:286-320`).

**Context assembly.** `fit` appends notes as *My reference material* and older
requests as *Earlier requests I recall* to the system message. It inserts the
session pair and recent dialogue before the current request, then renders and
counts (`context_window.py:45-83`). Over budget, it drops in a fixed order: the
session pair (restoring the excerpts it had covered), the oldest recent pair,
the lowest-ranked excerpt, the oldest tool step (archived as a reopenable
receipt), then all recent dialogue. If that is not enough it refuses rather than
truncate (`context_window.py:84-101`).

**Skill learning and maintenance.** `Skills.match` loads one skill when the
query names it or its description scores over 0.60 and above the best tool
group (`skills.py:242-274`). `learn` writes a super-tool after verified video
playback, or after two or more read-only steps from different tools
(`skills.py:288-336`). `maintain` embeds new material, then groups error-free
runs of each unchanged skill by its source digest. It proposes a shortcut when
every use took identical argument-free steps, and a section split when the
worker judges the sections independent (`maintenance.py:47-110`). It publishes
the plan as one `maintenance` event inside `BEGIN IMMEDIATE`. If the event
cursor or the file digest moved during the run, it aborts instead
(`maintenance.py:172-181`).

**Correction.** There is no correction path in code beyond the unwritten
retraction view in [section 2](#2-mental-model). Hand edits to Markdown are the
correction surface for notes and skills.

## 5. Memory Data Model

`journal.db` holds three tables, created by `executescript` on every start
(`agent.py:107-129`):

- `events(id, stamp, branch, kind, payload)`: the journal. `payload` is JSON
  and `kind` is a free string. The kinds written at this commit include `user`,
  `input`, `output`, `call`, `result`, `retrieval`, `answer`, `preference`,
  `learned`, `starter`, `skill`, `document`, `memory_search`,
  `evidence_check`, `tone_decision`, `persona` and `maintenance`. Two kinds
  are read and never written: `retracted_answer`, and `viewpoint`, which a
  comment attributes to older journals (`persona.py:69-70`).
- `history(id, branch, question, answer)`: one row per completed turn.
- `vectors(text PRIMARY KEY, vector BLOB)`: a float32 cache keyed by the exact
  text, filled by `INSERT OR IGNORE` (`agent.py:181-193`).

Three temporary views sit on top. `conversation` keeps branches `personal` and
`hands-free`. `memory` nulls retracted answers. `exchanges` joins each pair to
its `answer` event for the session and timestamp, and to the user event for the
local day sent (`agent.py:114-128`). Pairs from before the `answer` event
carried a session are kept with a `NULL` session, which `Recall` labels
`session unknown` (`memory.py:212-217`).

Time is record time only. One read-time derivation separates the time an event
happened from the time it was stored: `conversation_day` reads a date from a
transcript header such as *"Conversation on 7 May 2023"* in the question text.
It uses that date in place of the import day, and `chat_date` attaches it to an
excerpt only when the query asks about time (`memory.py:160-194`). Nothing
stores it.

**Scope** is the profile directory, `INHABYT_DATA`, defaulting to `data/`
beside the code (`agent.py:23`). One directory is one agent and one owner.
The `branch` column is filtered on every read and written as `personal` by both
writers (`agent.py:174`, `:611`). `hands-free` has no writer, and the hidden
`--branch` argument is accepted and ignored (`app.py:336-337`). The session id
narrows session recall and is an optional filter in `search_memory`. Automatic
recall and the recall worker read every session.

## 6. Retrieval Mechanics

Retrieval is automatic on every turn and tool-mediated on demand. The speaker
sees `recall(query)` and, once results have been archived, `recall(receipt)`
(`agent.py:669-677`). The delegated worker can also call
`recall(search=...)`, a case-insensitive substring match over every remembered
pair, note and `SELF.md` (`agent.py:517-524`).

What each route can see differs, and the difference matters:

| Route | Sees | Selection |
| --- | --- | --- |
| Recent dialogue | Newest complete pairs | Character page |
| Session pair | Both sides, this session only | Cosine, BM25, recency, exact clue |
| General recall | Older user questions, notes, guide | Cosine over 0.48 or lexical hit |
| Recall worker | Both sides, every session, notes, skills, documents | BM25 by peak plus cosine |

General recall embeds only the user side of older pairs (`agent.py:257-262`).
A name the assistant introduced in an earlier session is reachable only
through the recall worker, which is why the D1 check exists. If D1 judges the
excerpts sufficient, the worker is not called.

Two properties make ranking hard to reproduce. Notes carry a random bonus with
mean 0.05 on a cosine scale, so the same query can pack a different set of
notes on two runs (`agent.py:297-298`). The `retrieval` event records each
candidate's scores and whether it was selected, so a given turn can be
reconstructed afterwards (`agent.py:305-316`).

The recall worker's cost grows with the profile. Each `Recall` re-reads every
exchange, note and document overview, re-splits them and rebuilds BM25. It then
fetches a vector for every passage, one `SELECT` per distinct text
(`memory.py:212-228`, `agent.py:183-186`). Nothing caches the index between
calls.

The packed context leads with a stable voice and instructions, and the system
message then states the current time to the second before the excerpts are
appended (`agent.py:597-602`, `context_window.py:61-70`). Any prefix reuse in
Ollama ends at that line.

## 7. Write Mechanics

Writes are synchronous and on the turn's thread. Journal rows are autocommitted
one at a time (`agent.py:106`, `:173-175`). Preference learning is a regex
before generation, with no model call. A history pair is retrievable on the
next turn, because recall reads `history` directly and embeds any text missing
from the cache on demand. Maintenance pre-embeds new questions and notes
(`maintenance.py:128-147`), which moves cost off the next turn and changes
nothing about what is retrievable.

There is no extraction, deduplication beyond exact preference lines, or
conflict handling. Preferences accumulate. Two contradicting defaults are both
retrieved, and the speaker is told to follow the current request when it
differs (`agent.py:601`).

Agent-generated content is kept as the agent's. Past assistant replies enter
the recall worker labelled `assistant`, and the worker is told to keep each
speaker with their words (`memory.py:202-217`, `:308`). Tool output is never
written to notes or history. It lives only in `result` events, reopenable by
receipt from the `personal` and `hands-free` branches (`agent.py:508-513`).

Deletion does not exist in code. The only removal reachable from the agent is
the `command` tool, a general `bash -c` in the work folder, with the user's
permissions over the whole profile (`actions.py:85-91`).

### Operational cost

- **Turn latency.** A turn with prior history makes at least one D1 call for
  tone and one for evidence, and a recall worker run when D1 judges the
  evidence short. That run is a full nested model loop
  (`persona.py:101-115`, `agent.py:588-596`).
- **Background.** The nightly pass re-embeds every note fragment through the
  cache and recounts styles over the whole journal. New embedding work is only
  for text not already cached (`maintenance.py:133-147`).
- **Injection.** At most one page of characters of excerpts, one session pair
  of at most 800 tokens, and twice the reader budget for a worker answer, all
  re-measured against the rendered template before each call.

## 8. Agent Integration

There is no MCP server and no HTTP API. The memory is internal to one agent
loop. The speaker holds `plan_task` and `recall`, and `read_file` and
`next_page` when relevant (`agent.py:668-681`). The delegated worker holds
`remember`, `save_skill` and `use_skill` beside the tool groups it loads, and
the tool list is pruned to the active groups and pinned tools
(`agent.py:660-667`).

The model is told that clear preferences are saved automatically and that
relevant notes are brought in (`agent.py:601`). The generated `SELF.md` tells
it where the journal and notes live (`identity.py:115-118`).

Session boundaries are process boundaries. A new `Agent` starts a new session
on its first input, even over the same journal and window (`agent.py:532-533`).
Adapting the memory to another agent means lifting `focus`, `session_turn`,
`Recall` and `fit` out of a class that also holds the browser, desktop and
tool registry.

## 9. Reliability, Safety, and Trust

**Retraction is designed and unwired.** The view, the routine filter and the
persona reset all honour a `retracted_answer` event, and no path produces one
([section 2](#2-mental-model)). This is the mark-relevant finding. A
withdrawn-answer state that every read respects would be the start of a
`trust_state`, and with no writer it earns nothing. The project's own
`docs/05-memory.md` describes the view as hiding retracted answers without
saying how one is retracted.

**`audit_log` is awarded on the journal.** `log` only inserts, and every
memory write the agent makes leaves a row. That covers a tool call and result
for `remember` and `save_skill`, a `preference` event carrying the source user
event and the line written, `learned` and `starter` events for super-tools,
the `answer` event for each history row, and the `maintenance` event that is
the published plan (`agent.py:173-175`, `:400-403`, `:455-503`, `:613`,
`skills.py:338-343`, `maintenance.py:177`). No UPDATE or DELETE statement exists
in the tree. Three writes bypass it. Hand edits to Markdown are invisible to it.
`SELF.md` is regenerated without an event (`identity.py:146-149`). A shell
command's effect on a file is recorded only as the command text.

**Four marks are withheld.** `scope_enforced` is not carried: the profile directory is a physical partition, the `branch`
predicate excludes values nothing writes, and the session predicate selects a
candidate pool for one route while two others read every session.
`bitemporal` is not carried: the transcript-header date is derived per query
from text and never stored. `human_review` is not carried: a person edits files
and nothing waits for them. `tombstone` is not carried: the retraction is keyed
on a turn, not a value, and is unwritten.

**Prompt injection.** Retrieved excerpts and tool output are framed as evidence
by a sentence in the task prompt (`agent.py:652`, `memory.py:308`). A pasted
long message gets an extra instruction that requests inside it are context
(`agent.py:603-604`). Nothing else separates stored text from instructions.
The memory layer writes only the user's own words and the agent's replies into
notes, through `remember` and the preference regex. Tool output reaches memory
only through the agent choosing to call `remember` with it.

**Stale vectors.** The vector cache key is the text alone. A changed embedding
model leaves old vectors under identical keys, and a dimension change would
make `q @ v` fail or mis-rank (`agent.py:181-193`). The project's own audit
says so (`docs/05-memory.md`). Maintenance hashes `EMBED` into its inventory and
does not invalidate the cache (`maintenance.py:15-21`).

**Concurrency.** The GUI, a terminal session and maintenance can open the same
journal. Ordinary writes are single autocommitted inserts. Maintenance
publishes optimistically and aborts if the cursor or files moved. Notes are
appended with plain `open('a')` and no lock (`agent.py:381-382`).

**Privacy.** The journal keeps every model input in full, including retrieved
excerpts and tool results (`agent.py:328-329`), so a note deleted by hand
survives in old `input` and `result` rows. The preference regex refuses
sentences mentioning passwords, secrets, API keys or tokens (`agent.py:387`).
That is the only content filter on a memory write.

## 10. Tests, Evals, and Benchmarks

I read the tree statically. Nothing was installed, built or run, and I make no
claim that any behaviour holds beyond what the code states. The screen found no
auto-run surface and no build-time execution, and one floating
`requirements.txt` inside the seven-day cooldown.

No test, fixture or eval harness is committed. `.gitignore` excludes everything
and re-admits release files by name, and its header says test output stays
ignored. `pyflakes` in `requirements.txt` is the only checking tool named.

The README and `docs/memory-results.md` report a LoCoMo subset: the first nine
sessions of each conversation, 150 questions, of which 50 were used in
development and 100 held out. They report 108/150 fully correct and 70/100
on the held-out set, graded manually. The per-category table sums to its
totals. The run used private revision `b083ce8`, which predates the public
release, with Qwen3.5 9B, Qwen3 Embedding 0.6B and D1 on CUDA, and the document
states that private profiles and raw journals are excluded. Nothing in the
repository lets the figure be recomputed. The question list, the grades, the
answers and the harness are all absent. The document's own limits are candid:
the development set was reused to compare designs, and open-domain inference
scored 0/10 on fresh questions.

`docs/` carries a fifteen-chapter source audit with line-anchored links and
SHA-256 digests of each file as reviewed. Each chapter ends in an acceptance
check marked *pending*, a proposed manual check with no recorded result.

No paper is cited.

Tests I would want: a retracted turn absent from recent dialogue, session
recall and the recall worker, with an unretracted control pair returned; the
fit order exercised on an over-budget prompt; a super-tool refused for a step
outside `READS`; a skill plan discarded after the Markdown changes.

## 11. For Your Own Build

### Steal

- **Count the rendered template, not your message list.** Asking the inference
  server to render the prompt and counting its tokens catches role markers and
  tool schemas, and a fixed drop order of whole items never cuts a passage
  mid-sentence.
- **Keep both speakers in recall, labelled.** The name a user needs later is
  often in the assistant's reply. Indexing both sides, and labelling the
  assistant's as the assistant's, finds it without promoting it to fact.
- **Order recalled passages by source within a topic.** Grouping on residual
  similarity and sorting each group by turn lets the model see a suggestion
  before its correction.
- **Bind derived plans to the digest of their source.** A shortcut or split
  computed from a skill applies only while the file hashes the same, so a
  person's edit wins without any invalidation logic.
- **Compile shortcuts only from read-only steps.** An allow-list of tools whose
  results can be read back, and no arguments, keeps the learner from replaying
  a write, a message or a shell command from the log.
- **Store a lesson in the user's words.** Saving the teaching request as the
  skill's method, rather than the model's paraphrase, keeps the instruction
  exactly as given.

### Avoid

- **A read filter with no writer.** A status every consumer honours is a design
  decision half done. Ship the verb that sets it, or the filter tells readers
  the system can do something it cannot.
- **A cache keyed on text alone.** Put the model and dimension in the key, or
  clear the cache when they change.
- **Random noise in a ranking you cannot replay.** If diversity is the goal,
  seed it per query or log enough to reproduce it, as this one does.
- **A recall path that rebuilds its index per call.** Rebuilding the index on
  every call is fine at a few hundred turns, and a cost that grows with every
  conversation kept.

### Fit

This suits one person who wants a capable local agent on their own Linux
machine and GPU, and who is comfortable reading SQLite and editing Markdown
when the agent remembers something wrong. The memory design is careful about
what fits in a small window and careless about what happens after a mistake. A
reader needing withdrawal, deletion or more than one person per store should
take the context budgeting and recall ordering and build correction
separately. The agent itself runs with full desktop permissions, which is a
larger decision than any memory choice here.

## 12. Open Questions

- Whether a retraction verb exists in the private development tree and was
  left out of the release by the `.gitignore` allow-list, or was never built.
- What produced `hands-free` rows in older journals, and whether the hidden
  `--branch` argument once selected a branch.
- How the LoCoMo questions were selected from each conversation, and whether
  the grades could be published beside the figure.
- How large a profile has to grow before a recall worker call costs more than
  its answer saves. Answering that needs a run.

## Appendix: File Index

- **Storage and schema:** `agent.py` (`Agent.__init__`, `log`, `vectors`).
- **Write path:** `agent.py` (`ask`, `remember`, `learn_preferences`),
  `skills.py` (`save_skill`, `write`, `learn`, `shortcut`).
- **Retrieval:** `agent.py` (`focus`, `session_turn`, `recall`), `memory.py`
  (`lexical_memory`, `Recall`, `check_evidence`, `conversation_day`),
  `reader.py` (`BM25`, `terms`).
- **Context assembly:** `context_window.py` (`fit`, `tokenizer`,
  `SessionTurn`), `agent.py` (`generate`, `task_tools`, `run_task`).
- **Persona memory:** `persona.py` (`recall`, `prepare`).
- **Background:** `maintenance.py`, `setup` (timer).
- **Guide:** `identity.py` (`guide`).
- **Docs:** `README.md`, `docs/05-memory.md`, `docs/08-maintenance.md`,
  `docs/memory-results.md`, `docs/architecture.md`, `docs/sources.md`.

Not read in full: `browser.py`, `desktop.py`, `writer.py`, `documents.py`,
`voice.py`, `launcher.py` and most of `app.py` and `reader.py`, beyond the
lines cited.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root.

- `git grep -n 'retracted_answer'` — `agent.py:119`, `maintenance.py:26` and `persona.py:62`, all reads, and no other file; control `git grep -c "kind='answer'" -- agent.py` — 2.
- `git grep -n -E '\.log\([^'"'"'"]' -- '*.py'` — no match, so every `log` call passes a literal kind; control `git grep -c -E "\.log\('" -- agent.py` — 14.
- `git grep -n -E 'INSERT|UPDATE|DELETE|DROP' -- '*.py'` — the three inserts at `agent.py:174`, `:192` and `:611`; no UPDATE, DELETE or DROP; control `git grep -c 'CREATE TABLE' -- agent.py` — 3.
- `git grep -n -i -E 'retract|forget|undo' -- '*.py'` — only the three `retracted_answer` lines; control `git grep -c 'def remember' -- agent.py` — 1.
- `git grep -n 'hands-free' -- '*.py'` — five read predicates, no writer; control `git grep -n "VALUES ('personal'" -- agent.py` — two lines.
- `git ls-files | grep -i -E 'test|eval|bench|locomo'` — no match; control `git ls-files | grep -c -E '\.py$'` — 19.
- `git grep -n -i -E 'arxiv|bibtex|@article|doi\.org'` — no match; control `git grep -c -i 'locomo' -- docs/memory-results.md` — 1.
- `git grep -n -i -E 'valid_from|valid_to|valid_at|event_time' -- '*.py'` — no match; control `git grep -n 'sent_day' -- agent.py memory.py` — 13 lines.

## History

**2026-12-23** — [`2b3b91153d5270307935d2339f038ecabcf96484`](https://github.com/munch2u-a11y/Inhabyt/commit/2b3b91153d5270307935d2339f038ecabcf96484) — first report, at the repository's only commit, dated 22 December 2026. One mark, `audit_log`, on the events journal ([section 9](#9-reliability-safety-and-trust)). The retraction view is reported as declared and unwired, and earns nothing. Screened before reading: no auto-run surface, no build-time execution, one unpinned `requirements.txt` inside the seven-day cooldown. Read only; nothing installed, built or run.

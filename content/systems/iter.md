---
title: "Iter"
eyebrow: "A self-reprogramming agent loop whose memory is a folder it must keep under 3,000 characters"
description: "A self-reprogramming agent loop whose memory is a capped folder of files, with an overlay branch adding a Chroma store revised by NAL truth values."
root: ../..
page_kind: system
source_name: "patham9/iter"
source_url: https://github.com/patham9/iter
archive_name: "patham9--iter"
revision: e1bdd30fad9fb90a48ff4919e22768fad727b6c8
revision_url: https://github.com/patham9/iter/commit/e1bdd30fad9fb90a48ff4919e22768fad727b6c8
analyzed_at: 2026-12-23
licence: "MIT in LICENSE, agreeing with the README; no manifest declares a licence; no rider against analysis"
size: "2,822 lines of Python in 13 files on master, 1,796 of them the curses interface; the omega overlay branch adds 3,748 lines in 26 Python files"
activity: "94 commits on master from 11 August to 20 December 2026 under 7 author identities, 88 of them by Patrick Hammer and Peter Isaev; omega carries 23 more, to 22 December"
tests: "None on master or on the omega branch; no requirements file pins openai or chromadb"
capabilities: ""
stack_storage: "files, chroma"
stack_retrieval: "vector"
stack_source: "reviewed"
matrix:
  memory_unit: "On master, a file under `memory/` the agent writes with its own shell or Python tool, inlined whole into the system prompt; on omega, a Chroma document with a write time, a provenance label, an optional MeTTa formalization, a NAL (strength, confidence) pair and a list of linked episode timestamps"
  storage: "`memory/` and `skills/` directories, `experience.json` (the rolling message window) and `transcript.txt` beside the code; omega adds `~/PeTTa/chroma_db`, monthly `history_MM_YYYY.metta` files in MeTTaClaw's memory directory, and `~/iter/metta/space.metta`"
  retrieval: "No search on master: every non-underscore file in `memory/` is pasted into the system prompt each step while the folder stays under 3,000 characters, and only the paths are listed once it does not; omega adds `chroma_query`, a top-k embedding query with no filter, and timestamp lookups into the history files"
  write: "Only by tool call. On master the agent edits files with `shell` or `python`; on omega, `remember` embeds text with a provenance label after refusing an exact whitespace-normalised duplicate, and `history.py` appends every new message as a MeTTa atom each step"
  update_delete: "Files are edited or removed by the agent. On omega, `memory_update` replaces text and embedding keeping metadata, `support` and `contradict` revise the truth value against a linked episode the history must contain, and `forget` hard-deletes the Chroma row while its formalization stays in `space.metta`"
  scoping: "None. One working directory per agent, one Chroma collection named `memories` at a fixed home-directory path, no scope key on any record"
  integration: "A Python loop calling an OpenAI-compatible endpoint, reloading tools, channels and context transformations from disk every step, each run in its own subprocess with a 180-second limit; the agent can write new ones, and a curses terminal interface shows the activity log"
  background: "No scheduler. A prompt injected after each task asks the agent to consolidate memory; transformations run before every model call and on omega rewrite `space.metta`, append history and fire alarms"
  trust: "A provenance label of observed, inferred or model_estimated set at write and never read by a filter; a NAL (strength, confidence) pair moved by support and contradict, shown in query results and copied into the reasoning space, never used to exclude a row"
  strengths: "A hard character budget on always-loaded memory whose overflow drops the content and tells the agent to fix it; support and contradict refuse an episode timestamp that is not a real entry in the history"
  risks: "The memory engine lives on a branch fetched unpinned by a script; writers and readers on omega build their paths differently, so a checkout outside `~/iter` silently breaks episode checks and the reasoning space; forget leaves the formalized atom behind; nothing is tested"
---

## 1. Executive Summary

Iter is a Python agent loop by Patrick Hammer and Peter Isaev in which the
agent rewrites its own harness while it runs. Tools, communication channels and
*context transformations* — functions that rewrite the message list and tool
list before every model call — are Python files the loop rediscovers on each
step, so a file the agent writes takes effect on the next call without a
restart. Memory is one more thing the agent is expected to build. The README
says the core *"can incorporate Omega's sophisticated cognitive operations"*
and *"develop its own memory mechanisms"*.

**On the default branch, long-term memory is a directory the model must keep
small.** `prompt.txt` tells the agent it *"can create memories as .txt files in
./memory/"*, and `load_memory` pastes every file not starting with `_` into the
system prompt. Once the folder passes `MAX_MEMORY_CHARS`, 3,000 by default, the
contents are replaced by a path list and the step carries
*"[MEMORY FOLDER TOTAL CHARACTER CAPACITY … EXCEEDED BY N CHARS. FIX THIS
FIRST.]"* (`iter.py:262-272`, `:375-378`). The budget is enforced by taking the
memory away, not by trimming it, so consolidation is the agent's problem and it
is told so on every step until it solves it.

**The memory engine the README advertises is on a separate branch.** `omega`
holds no core, only tools and transformations, and `get_omega_extensions.sh`
overlays them onto a running checkout from `origin/omega`, whatever that branch
says on the day. Read at
[`b738816719f998c621cc7bb8d1f4030d93a699ec`](https://github.com/patham9/iter/commit/b738816719f998c621cc7bb8d1f4030d93a699ec),
it adds a Chroma store whose items carry a NAL truth value — a
(strength, confidence) pair from Non-Axiomatic Logic. `support` and `contradict`
revise that value with one unit of evidence each, and only against an episode
timestamp the history files contain. That closes a gap in
[MeTTaClaw](../mettaclaw/), the same author's earlier agent, whose NAL
tool had no truth-valued memory item to work on.

**The weak point is that nothing joins the stores.** `forget` deletes the
Chroma row and leaves its formalized atom in `space.metta`. A contradicted
item's old truth value stays there beside the new one. And the omega files
compose their paths in two different ways, from the code's own location and
from `~/iter`, so the system works only when cloned to that exact path. There
are no tests on either branch, and no capability mark is earned at either
commit.

## 2. Mental Model

Three stores sit on master, and they differ in who decides what survives.

- **`memory/`** is curated by the agent and loaded whole. It is the only store
  the model sees without asking, and its size is the agent's responsibility.
- **`skills/`** is indexed rather than loaded. `transformations/skills.py`
  appends each file's path and first-line `DESCRIPTION` to the system message.
  The header tells the agent to keep *"knowledge that is not needed every
  cycle"* there (`skills.py:32`).
- **`experience.json`** is the message history, saved after every step and
  reloaded at start, so a restart resumes the conversation. It is a window and
  not an archive: at 100 messages it is cut to the last 30, and past 1,000,000
  characters the oldest messages go first (`iter.py:317-326`).

`transcript.txt` is a fourth, smaller record: the last ten delivered user and
`send` lines, appended to the system message by a second transformation
(`transcript.py:117-119`, `transcript_to_context.py`).

On omega, one claim becomes three artifacts that are never reconciled. A
`remember` call writes a Chroma document. `formalize_metta` attaches a MeTTa
statement to it, and `atom_space_update.py` copies that statement, with the
item's truth value, into `space.metta` whenever it appears in the context.
`history.py` separately appends every message, including the tool call, to a
monthly history file. Correction moves through the first store only.

```mermaid
%% caption: every write is a model tool call; the memory folder is pasted whole into the prompt or withdrawn once it passes 3,000 characters, and on omega support, contradict and forget reach the Chroma store but not the space.metta copy derived from it
flowchart TD
  M["Model tool call"]
  M --> F["memory/*.txt<br/>written by shell or python"]
  F --> CAP{"folder under<br/>3,000 chars?"}
  CAP -->|yes| SYS["Whole files pasted<br/>into the system prompt"]
  CAP -->|no| WARN["Paths only, plus<br/>FIX THIS FIRST"]
  SYS ~~~ W
  subgraph W["omega overlay: Chroma writes"]
    direction TB
    R["remember<br/>exact-duplicate guard,<br/>provenance label"]
    SC["support or contradict<br/>cite a real episode,<br/>revise stv"]
    FG["forget<br/>deletes the row"]
    R ~~~ SC ~~~ FG
  end
  W --> C[("Chroma memories<br/>stv default 1.0, 0.5")]
  C --> Q["chroma_query<br/>top k, no filter"]
  Q --> AU["atom_space_update<br/>copies formalization<br/>and current stv"]
  AU --> SP[("space.metta<br/>dedup by whole line,<br/>cap 500, no item id:<br/>forget and contradict<br/>never reach it")]
```

## 3. Architecture

`iter.py` is one 449-line loop. Each step loads tools from `tools/*.py` (at most
30), transformation descriptions from `transformations/*.py` (at most 30),
channel names from `channels/*.py` and the memory folder, all from disk. It then
builds the request and passes it through every active transformation in
alphabetical order (`iter.py:363-383`). Every dynamic file — a tool's `run`, a
channel's `receive`, a transformation's `transform`, even reading a module's
`DESCRIPTION` — runs in a fresh Python subprocess. That subprocess gets a JSON
payload file and a 180-second limit, and its process group is killed on timeout
(`invoke_dynamic`, `iter.py:78-115`). A broken file costs one error message in
the next prompt (*"Repair {path} if needed."*), not the loop.

The model is reached through `utils.py` and the OpenAI client at `BASE_URL`,
with streaming watchdogs for first-token and stall timeouts and a backup model
on refusal or error. Tool calls are required by default. A reply with text and
no tool call is retried with a message saying it was not delivered, because
the only path to the user is the `send` tool.

The omega overlay needs more infrastructure than master. `remember`,
`memory_update` and `chroma_query` call `OpenAI()` with no arguments for
`text-embedding-3-large` embeddings, so they read the OpenAI client's own
environment variables rather than the loop's `BASE_URL` and `AI_API_KEY`. Chroma
must be importable. The history and reasoning tools expect a PeTTa checkout at
`~/PeTTa` and a MeTTaClaw checkout at `~/PeTTa/repos/mettaclaw`.

### Deployment and ergonomics

No package, no manifest, no lockfile: the README asks for Python 3 and the
`openai` package, and omega adds `chromadb` without saying so. Runtime state is
written into the code checkout (`memory/`, `skills/`, `experience.json`,
`loop_state.json`, `transcript.txt`), and the README warns against `git clean`
for that reason. The curses interface owns the terminal; the agent sets a
pinned side panel through the `tui_panel` tool, which is display only and kept
out of the context.

## 4. Essential Implementation Paths

- **Step assembly.** `iter.py:379` builds the system message from `prompt.txt`,
  the channel list, the transformation descriptions and `MEMORY`, then appends
  `experience` and the step's temporary control messages, which are never
  saved.
- **Memory load.** `load_memory` (`iter.py:262-272`) walks `memory/`
  recursively, skips any path with a `_`-prefixed part, and returns either the
  contents or the bare path list with the overshoot.
- **Experience trim.** `iter.py:296-326` truncates old tool results and drops
  reasoning fields once per bucket of 70 messages, cuts to 30 at 100, enforces
  the character budget, and never lets the window start on a tool message.
- **Autonomous consolidation prompt.** After a `nop` ends a task, the next step
  carries *"NOW QUERY FOR AND PICK A TASK BASED ON YOUR GOALS, PREFERABLY MEMORY
  CONSOLIDATION: FINDING EPISODES WHICH SUPPORT / CONTRADICT LTM ITEMS, LINKING
  EPISODES, PROMOTING USEFUL MEMORIES"* (`iter.py:347`). The verbs name omega's
  tools; on master alone they name nothing the agent has.
- **Omega write.** `tools/remember.py:39-68` validates the provenance label,
  refuses a whitespace-normalised exact duplicate through a `$regex` document
  filter, embeds, and adds the row with `time` and `provenance_type`.
- **Omega revision.** `tools/support.py` and `tools/contradict.py` call
  `check_episode`, append the timestamp to `linkedEpisodes`, and revise the
  item's truth value with `(1.0, 0.5)` or `(0.0, 0.5)`.
- **Omega reasoning space.** `transformations/atom_space_update.py:97-244`
  rebuilds `space.metta` before every model call.

## 5. Memory Data Model

On master a memory is a file, and the agent chooses its name, its format and
whether it nests. `start_new_task` on omega shows the intended use: it
overwrites `memory/tasks/current_tasks.txt` with the person, channel, task and
completion criterion, so the current task is always in the prompt
(`start_new_task.py:7`).

An omega Chroma item has an id (a UUID), the document text, an embedding and
metadata. The metadata holds `time` (write time), `provenance_type`, and
optionally `formalization`, `strength`, `confidence` and `linkedEpisodes`
(`remember.py:67`, `contradict.py:51-66`, `formalize_metta.py:71`). Truth
values are absent until the first revision, and readers default them to
`(1.0, 0.5)`. `chroma_query` also prints `linked_episodes` and `episodes`
fields written in an older format (`chroma_query.py:64-86`).

A history entry is one line, `("<write time>" "<KIND>: <text>")`, with KIND one
of `HUMAN_MESSAGE`, `ASSISTANT`, `TOOL_CALL` and `TOOL_RESULT`
(`history.py:62-93`). The time is when the transformation ran, not when the
message was sent. The message text carries its own `Step <time>:` prefix from
the loop, and `_episode_check` accepts either.

`space.metta` holds `(statement (stv f c))` lines with base atoms from
`~/iter/memory/metta/space.metta` first, then this step's harvest, then the
existing lines. It is deduplicated on the whole line and cut at 500 lines
(`atom_space_update.py:229-244`).

## 6. Retrieval Mechanics

Master has no retrieval: the memory folder is in every prompt or none of it is,
and the skills index lists paths for the agent to open with a tool. The cost of
a memory is paid on every step, which is why the cap exists.

On omega, `chroma_query(query, k=5)` embeds the query and calls
`collection.query` with no `where` clause. It then prints each hit's distance,
id, write time, formalization, truth value, provenance and linked episodes
(`chroma_query.py:9-91`). The truth value and the provenance label are shown to
the model and decide nothing. A memory contradicted ten times is returned in the
same position as before.

`episodes(time_string, k=10)` binary-searches the monthly history file for the
entry nearest a timestamp and returns ten lines either side. `search_transcript`
is a case-insensitive substring search over `~/iter/transcript.txt`, which
`transcript.py` holds at ten lines, so the search reaches only the last ten
messages. The reasoning space is queried with MeTTa through `tools/metta.py`,
which imports every `.metta` file under the checkout's `metta/` directory as a
named space.

## 7. Write Mechanics

Every write is a tool call inside the step, so it blocks the agent for as long
as the subprocess runs and is visible on the next step. On master the next
step re-reads `memory/` from disk. On omega a remembered item is queryable as
soon as `collection.add` returns. No background pass rewrites the Chroma store,
but `atom_space_update.py` rewrites the whole of `space.metta` before every
model call. `history.py` appends to the monthly file on every call and records
what it has written as hashes in `memory/_history_state`.

Deduplication in `history.py` drops entries. User, assistant and tool messages
are keyed by role and content, which the timestamp prefix makes nearly unique.
Tool calls are keyed by `tool_call:{name}:{args}` alone (`history.py:80-85`).
A second `forget` of the same id, or a second identical `send`, is therefore
never written to the history, and the history is not a complete record of what
the agent did.

### Operational cost

Master costs one completion per step plus a subprocess per tool, channel and
transformation file, several times per step. Omega adds an embedding call per
`remember`, `memory_update` and `chroma_query`, and a full read and rewrite of
`space.metta` plus a scan of every message in the window on each step.

## 8. Agent Integration

The agent's tool surface on master is `send`, `shell`, `python`, `nop` and
`tui_panel`. `python` imports every other tool and exposes its `run` as a
function, so a snippet can chain tools without the model in between
(`tools/python.py:28-45`). `shell` runs any command with `shell=True`. Both
reach every file the loop reads, including `prompt.txt` and `iter.py` itself.
The limit on self-modification is one line of the prompt, *"Only do so if the
user explicitly asks for a new feature!"* (`prompt.txt:7`).

Channels are the input side. A channel's `receive` returns text or an
OpenAI-style user message, and an optional `user_task: False` records an
observation without changing task mode. `channels/_example.py` shows the daemon
pattern for persistent connections, an inbox and outbox directory polled by the
loop.

## 9. Reliability, Safety, and Trust

**Marks.** None at the pinned commit, assessed against all seven, and none
would be earned by the omega overlay either.

- `trust_state` — withheld. The provenance label is discrete and set once at
  write; the NAL pair is a score. Neither is read by a filter
  (`chroma_query.py:26-30`), so no state withholds a memory from being treated
  as true.
- `tombstone` — withheld. `forget` is `collection.delete(ids=[item_id])`
  (`forget.py:23`), and the duplicate guard in `remember` looks only at live
  rows, so the same text can be remembered again the moment it is forgotten.
- `audit_log` — withheld. The monthly history is append-only, but it records
  the conversation rather than mutations of the store. It drops repeated
  identical tool calls, and changes made through `shell` or `python` appear only
  as the code that was run. It is also not at the pinned commit.
- `scope_enforced`, `bitemporal`, `human_review`, `negative_eval` — no scope
  key, one time field (write time), a display-only interface and dashboards, and
  no tests.

**Support and contradict are grounded in episodes, and the grounding is
real.** `check_episode` requires the timestamp to parse, then anchors a `grep`
at the start of a line in the month's history file, the legacy `history.metta`
or the transcript. A timestamp merely quoted inside another entry does not
count (`_episode_check.py:14-43`). A model cannot raise a memory's confidence by
naming an episode that never happened. The revision rule is NAL's, with one
choice that matters: `c = min(0.99, max(max(c, c1), c2))` (`contradict.py:23`)
never lets confidence fall. Contradiction lowers strength and raises
confidence that the lowered strength is right.

**Forgetting and contradiction do not reach the reasoning space.**
`atom_space_update.py` keeps every existing line of `space.metta` that still
parses, wrapping new harvests with the item's current truth value. Deduplication
compares whole lines, so `((--> a b) (stv 1.0 0.5))` and
`((--> a b) (stv 0.5 0.667))` are kept as two atoms once the item is contradicted
and queried again. `forget` touches only Chroma, and an orphaned atom stays
until 500 newer lines push it off the end (`atom_space_update.py:229-241`).
MeTTa reasoning over `&space` sees both truth values, and sees statements whose
source memory is gone.

**Writer and reader paths diverge on omega.** `transcript.py` writes
`transcript.txt` beside the code, while `search_transcript` and
`_episode_check` read `~/iter/transcript.txt` (`transcript.py:21-22`,
`search_transcript.py:4`, `_episode_check.py:11`). `atom_space_update.py`
rewrites `~/iter/metta/space.metta`, while the dashboard and `metta.py` read
`metta/` beside the code (`atom_space_update.py:100`,
`z_dashboard_atomspace.py:9-10`, `metta.py:13`). Cloned anywhere else, episode
checks consult only the history files, the transcript search finds no file, and
the reasoning space the agent queries is not the one the transformation
maintains.

**The overlay is the supply chain.** `get_omega_extensions.sh` runs
`git fetch origin omega` and `git restore --overlay --source=origin/omega`, so
whatever the branch holds at that moment becomes code the loop executes on its
next step, and running the script again moves it. The self-programming design
already gives the model a general shell, so the overlay adds no capability the
agent lacks, only a second author.

## 10. Tests, Evals, and Benchmarks

There are no tests, evaluation cases or benchmark artifacts on master or on
omega, and no CI workflow. The README cites a chapter, *Iter: Iterative
Transformation through Experience-guided Reprogramming*, in the Springer
*Lecture Notes in Networks and Systems* proceedings of MCT4SD 2026, marked in
press with *"volume number, pages and DOI to be added"*. No preprint is linked
and one web search found none, so the paper was not read and its claims are not
compared with the code here.

I ran nothing. The repository was read at the pin and the omega branch was
extracted with `git archive` and read; no dependency was installed and no agent
was started.

## 11. For Your Own Build

### Steal

- **A character budget on always-loaded memory, enforced by removal.** When the
  folder overflows, the contents disappear from the prompt and a message names
  the overshoot. An agent that wants its memories back has to consolidate them,
  and nothing silently truncates a file mid-sentence (`iter.py:262-272`,
  `:375-378`).
- **Two tiers by load policy, not by store.** `memory/` is loaded every step,
  `skills/` is listed by path and description, and the prompt tells the model
  which knowledge belongs where.
- **Evidence revision gated on a real episode.** Requiring `support` and
  `contradict` to cite a timestamp the history contains, anchored at line
  start, is a cheap check that keeps a model from inventing its own evidence.

### Avoid

- **Copying a store's content into a second store with no back-reference.**
  `space.metta` has no item id, so neither `forget` nor a truth-value revision
  can find the atom it should replace. Key the derived line on the source id,
  or rebuild the derived store from the source each time.
- **Mixed path roots.** Derive every path from one configured root; here half
  the files use the code's location and half assume `~/iter`.
- **A confidence floor in a contradiction rule.** If confidence can only rise,
  a store has no way to say it is less sure than it was.

### Fit

Iter is a research instrument for one question: how far an agent gets when its
context management is code it writes itself. As that, it is small, readable and
hard to break, since every dynamic file is isolated in a subprocess. As a
memory system to adopt, it is not one. The useful memory is on an unpinned
branch tied to two other checkouts at fixed home-directory paths. Nothing is
tested, and the agent holds a general shell over its own harness. Take the
memory budget and the episode-gated revision as ideas, and build the store
around them yourself.

## 12. Open Questions

- Whether the Springer chapter evaluates the omega memory tools or only the
  master loop, and what it reports.
- Whether `z_dashboard_upload.py`, which three dashboard files name as the new
  home of their upload step, exists on another branch.
- Which `chromadb` version the deployment runs, given that `linkedEpisodes` is
  stored as a list and `chroma_query` still decodes a JSON-string form.

## Appendix: File Index

At `e1bdd30` (master):

- **Loop, memory load, experience window:** `iter.py` (`invoke_dynamic`,
  `load_memory`, `save_experience`, main loop).
- **Prompts:** `prompt.txt`, `reprogramming.txt`.
- **Transformations:** `transformations/skills.py`,
  `transformations/transcript.py`, `transformations/transcript_to_context.py`.
- **Tools:** `tools/send.py`, `tools/shell.py`, `tools/python.py`,
  `tools/nop.py`, `tools/tui_panel.py`.
- **Model client:** `utils.py`. **Overlay script:** `get_omega_extensions.sh`.

At `b738816` (omega):

- **Long-term memory:** `tools/remember.py`, `tools/chroma_query.py`,
  `tools/memory_update.py`, `tools/forget.py`, `tools/support.py`,
  `tools/contradict.py`, `tools/link_episode.py`, `tools/unlink_episode.py`,
  `tools/_episode_check.py`, `tools/formalize_metta.py`.
- **Episodic history:** `transformations/history.py`, `tools/episodes.py`,
  `tools/search_transcript.py`.
- **Reasoning space:** `transformations/atom_space_update.py`, `tools/metta.py`.
- **Tasks:** `tools/start_new_task.py`.

Not read in full: `tui.py`, the four `z_dashboard_*.py` files,
`transformations/alarms.py`, `transformations/tool_reliability_tracker.py` and
`tools/tool_reliability.py`, beyond the lines cited.

### Recorded searches

Run from the tree root of a full clone at the pinned revision; `origin/omega`
resolved to `b738816`.

- `git ls-files | grep -i -E 'test|eval|bench'` — no match; control `git ls-files | grep -c -E '\.py$'` — 13.
- `git ls-tree -r --name-only origin/omega | grep -i -E 'test|eval|bench'` — no match; control `git ls-tree -r --name-only origin/omega | grep -c -E '\.py$'` — 26.
- `git ls-files | grep -i -E 'requirements|pyproject|setup\.py|Pipfile|lock'` — no match; control `git ls-files | grep -c -E 'LICENSE|README'` — 2.
- `git grep -n -i -E 'user_id|tenant|namespace|scope' HEAD origin/omega -- '*.py'` — only the `exec` namespace in `tools/python.py`, a comment in `tui.py` and an `X-APC-Tenant` request header in `utils.py:26`; no scope key on a stored record.
- `git grep -n -E 'where=|where_document' origin/omega -- '*.py'` — only the duplicate guard at `tools/remember.py:25`; control for the query call `git grep -c 'collection.query' origin/omega -- tools/chroma_query.py` — 1.
- `git grep -n -i -E 'valid_from|valid_to|valid_at|expires' HEAD origin/omega -- '*.py'` — no match; control `git grep -c '"time": ts' origin/omega -- tools/remember.py` — 1.
- `git grep -n -i -E 'tombstone|blocklist|suppress' HEAD origin/omega -- '*.py'` — no match; control `git grep -n -E 'collection\.delete' origin/omega` — `tools/forget.py:23` only.
- `git grep -n 'space.metta' origin/omega -- '*.py'` — `atom_space_update.py` and `z_dashboard_atomspace.py` only, so no deletion or revision path writes the reasoning space.
- `git grep -n -i -E 'arxiv|doi|bibtex' HEAD -- README.md` — the `bibtex` block and its in-press note only.

## History

**2026-12-23** — [`e1bdd30fad9fb90a48ff4919e22768fad727b6c8`](https://github.com/patham9/iter/commit/e1bdd30fad9fb90a48ff4919e22768fad727b6c8) — first report, at the master tip of 20 December 2026, with the omega overlay read at [`b738816719f998c621cc7bb8d1f4030d93a699ec`](https://github.com/patham9/iter/commit/b738816719f998c621cc7bb8d1f4030d93a699ec). No marks at either commit, each considered and refused in [section 9](#9-reliability-safety-and-trust). Screened before reading: NOTHING SCANNED, because there is no manifest of any kind; the one shell script, `get_omega_extensions.sh`, was read by hand and fetches a moving branch. Read only; nothing installed, built or run.

---
title: "Jarvis (sunnyhuihui)"
eyebrow: "A local Markdown vault whose agents propose and whose recall withholds drafts, conflicts and overdue notes"
description: "A local Markdown vault and MCP server where agents propose notes for review and recall returns one scope's confirmed, current, unconflicted notes."
root: ../..
page_kind: system
source_name: "sunnyhuihui/jarvis"
source_url: https://github.com/sunnyhuihui/jarvis
archive_name: "sunnyhuihui--jarvis"
revision: 143e7263c59ccadaa5be3c5424dd87ae72772525
revision_url: https://github.com/sunnyhuihui/jarvis/commit/143e7263c59ccadaa5be3c5424dd87ae72772525
analyzed_at: 2026-12-14
licence: "MIT in LICENSE (Copyright 2026 Jarvis contributors), agreeing with pyproject.toml; no rider. Thirteen bundled provider icons are Lobe Icons under MIT, noticed in web/public/LOBE_ICONS_LICENSE.txt"
size: "7,488 lines of Python in 27 modules under jarvis/; the memory is store.py (456 lines), engine.py (340), capture.py (259), mcp_server.py (245) and memory.py (220); a 6,011-line React client under web/src"
activity: "17 commits, all on 13 December 2026 between 21:42 and 22:16 (+0800), by one author, tagged v0.7.4; the repository was one day old when read. CHANGELOG.md describes releases 0.1.0 to 0.7.3 that the public history does not contain"
tests: "273 pytest functions in 28 files (5,766 lines) under tests/, which CI runs on Linux and macOS across Python 3.11 to 3.13; none of them run here"
capabilities: "tombstone, trust_state, scope_enforced, negative_eval"
capability_evidence:
  tombstone: "agent suggestions — an archived draft refuses its own exact return | jarvis/capture.py:184-206, jarvis/engine.py:290-295 | capture without confirmation walks the scope's notes and returns action dismissed, writing nothing, when an archived suggested note has the same kind, title, body and occurrence date; suggest_memory and the CLI capture without --confirmed both reach it. Limits: the key is exact title and body after line-ending normalisation, in one scope; a confirmed write (remember_memory, CLI capture --confirmed) skips archived rows and creates a new active note; restoring the archived draft lifts the block; daily summaries key on day and scope instead | tests/test_capture.py:54-73, :213-227"
  trust_state: "note status — needs-review withheld from every agent read and from answers | jarvis/store.py:49, jarvis/capture.py:143-155, jarvis/journal.py:31-37, jarvis/memory.py:21-26, jarvis/mcp_server.py:98-103, jarvis/engine.py:290-319 | status is one of active, needs-review, archived, superseded and source in each note's frontmatter; agent suggestions and daily summaries are written needs-review with evidence inferred, a hand-written file without full frontmatter reads as needs-review, and eligible() admits status active only, so recall_context, find_notes, read_note, related_notes, daily_brief and the web answer path all skip it; a web confirm moves it to active and stamps reviewed_at, archive moves it to archived. Limits: the finer ready, due, future and conflict states are derived per read and gate recall_context and answers only; find_notes and read_note return due and conflicted notes | tests/test_mcp.py:114-120, tests/test_capture.py:31-48"
  scope_enforced: "recall_context, the agent's resume path | jarvis/memory.py:102-118, :131-138, jarvis/mcp_server.py:112-120 | context() resolves exactly one scope from an explicit scope, a project short name, or a scope name found in the query, returns nothing when two match, and ranks only notes whose scope equals it; conflicts and practices are computed inside that scope. Limits: find_notes takes scope as optional, read_note and related_notes take an id from any scope, the web answer path and daily_brief span every scope, and SECURITY.md says scope only filters | tests/test_memory.py:34-54, :224-231, tests/test_mcp.py:174"
  negative_eval: "recall_context and the answer path | tests/test_memory.py:34-54, :193-221, :243-249, tests/test_capture.py:31-48, tests/test_mcp.py:143-178 | populated fixtures assert that other scopes' bodies, an overdue note's text, a pending suggestion and a corrected note's old wording stay out of the result, each beside a present note that must come back: the scope case checks the studio note is the one item while global and studio-dev bodies are absent; the correction case asserts the old phrase absent and the new one present | same"
stack_storage: "files, sqlite"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A Markdown note with YAML frontmatter: type (fragment, profile, preference, event, decision, knowledge, method, project, todo, source), status, scope, evidence, sources and timestamps, plus optional as_of, fact_key, agent, capture_mode, reviewed_at, memory_mode and review_after"
  storage: "Plain Markdown files in five layer folders of one vault directory, imported originals under 90-sources/originals, a before-image per edit under 99-archive/revisions, and a write lock in .cache; answer history in one SQLite file per vault outside it"
  retrieval: "Hand-written term and Chinese-bigram matching over 260-character windows with title, alias and tag boosts, an optional local ONNX embedding pass over the same eligible notes, and wiki-link and tag neighbours; recall_context ranks one scope's ready notes and returns verbatim excerpts with reasons"
  write: "Agents write through MCP or the CLI: suggest_memory and save_daily_summary create needs-review drafts, remember_memory at the capture tier writes active; the person captures, imports and distils through the web client or CLI; every edit is optimistic on the file's SHA-256 under a vault lock"
  update_delete: "No delete path for notes: edits replace the file after writing the prior version to 99-archive/revisions, archive and restore move status, and restore from any revision is a versioned write; single-value facts are corrected only against the current hash"
  scoping: "A scope string on every note; recall_context resolves exactly one scope and filters on it, find_notes filters only when given one, read_note and the web answer path ignore it; SECURITY.md says scope filters and does not limit access"
  integration: "Local MCP stdio server with five read tools and opt-in suggest and capture tiers, a JSON-over-stdin CLI for agents, a loopback web client and macOS window, a shipped Skill, and generated registration for Codex, WorkBuddy, Claude Code and Claude Desktop"
  background: "A watched-folder thread imports new files every ten seconds while the server runs; contradiction checks with a local model run only on request; daily summaries are scheduled in the agent client, not by Jarvis"
  trust: "Stored status (needs-review is withheld everywhere an agent or answer reads) plus a per-read ladder: muted, future, due after a per-type interval, and conflict when two ready notes in a scope disagree by title, key-value line or polarity rule, all withheld from recall_context and answers"
  strengths: "Drafts and contradictions are withheld rather than ranked down; a person's verification is bound to a hash of the text and dates so any later edit voids it; extraction lets a model choose sentence numbers but never write text; writes are atomic, hash-checked and leave a before-image"
  risks: "The capture tier and the documented CLI flag let an agent confirm its own pending draft; find_notes returns due and conflicted notes the resume path withholds; the vault is plain files that any process can write with status active; the dismissal block is exact text only"
---

## 1. Executive Summary

Jarvis is a local-first knowledge vault: Markdown files with YAML
frontmatter, a loopback web client, a CLI and an MCP server that Codex,
WorkBuddy, Claude Code and Claude Desktop share. Its notable part is how it
withholds. An agent's proposal is a `needs-review` draft no agent read and no
answer sees. The resume tool, `recall_context`, returns only one scope's notes
that are confirmed, current, unmuted and uncontradicted. Its weakness is that
review is enforced per MCP tier, not per agent. A capture-tier client, or the
CLI flag the shipped Skill documents, confirms a pending draft by writing it
again.

The design is careful in the places that usually go wrong. Verification is a
hash of a note's text and date, so any edit voids it. A rejected draft keeps
its file, and the same draft suggested again is refused. A model asked to
distil a document may only choose sentence numbers. The code was published in
17 commits on 13 December 2026, and the judgement here is of that code. The
CHANGELOG's account of earlier releases cannot be checked from this
repository.

## 2. Mental Model

A memory is a note: one Markdown file whose frontmatter carries `type`,
`status`, `scope`, `evidence` and `sources` (`jarvis/store.py:25-49`). Facts,
preferences, decisions, methods and events are all notes; there is no separate
extraction table, profile or embedding store. Imported documents are notes too,
with `status: source`, and never answer anything until a person distils them.

**Two layers of state.** The stored one is `status`, five values
(`jarvis/store.py:49`). `active` is believed. `needs-review` is a candidate:
an agent's suggestion, a daily summary, or a hand-written file without full
frontmatter, which `_parse` reads as an unclassified fragment in that state
(`jarvis/store.py:124-140`). `archived` is retired, `superseded` marks a
revision snapshot, and `source` an imported original. The derived one is
computed on every recall by `_state` and `_records` (`jarvis/memory.py:39-88`).
An active note is `muted` if a person paused it and `future` if its `as_of` is
ahead. It is `due` if it is inferred, badly dated or past a per-type review
interval: 14 days for a todo, 90 for a project or event, 180 for a decision.
It is `conflict` if another ready note in its scope disagrees. Only `ready`
reaches an agent's resume call or an answer.

**How a thing becomes a belief.** Three ways. A person writes it (web capture,
CLI `remember`), and it is `active` with `evidence: user-stated`. An agent at
the capture tier is asked to remember it, and it is `active` with
`conversation-derived` (`jarvis/capture.py:143-155`). Or an agent suggests it,
and a person confirms it in the web client's *待确认* list, which stamps
`reviewed_at` and sets `evidence: user-reviewed` (`jarvis/engine.py:311-319`).
A direct write of a profile, preference or fact needs `user_stated=true` at
the capture tier, and a fact cannot be suggested at all
(`jarvis/capture.py:135-140`).

**How it stops being one.** A person archives it, directly or by resolving
a conflict in favour of the other note (`jarvis/engine.py:324-340`), or mutes
it. Its review interval lapses, or a contradiction appears. Or an edit replaces
the text, and the old version goes to `99-archive/revisions` as `superseded`
(`jarvis/store.py:352-382`). Nothing is deleted.

```mermaid
%% caption: Agent drafts wait in needs-review, a dismissed draft refuses its own return, and the resume path admits only what a per-read ladder calls ready — while find_notes admits more
flowchart TD
  subgraph writers [" "]
    direction TB
    sugg["suggest_memory,<br/>CLI capture, daily summary"]
    hand["Hand-written file<br/>without full frontmatter"]
    sugg ~~~ hand
  end
  writers --> nr["status: needs-review<br/>evidence: inferred"]
  nr -->|"web confirm"| act["status: active<br/>reviewed_at stamped"]
  conf["remember_memory or<br/>CLI capture --confirmed"]
  conf -->|"same title and body<br/>as the pending draft"| act
  nr -->|"archive"| arch["status: archived"]
  arch --> again{"Same kind, title,<br/>body, scope suggested?"}
  again -->|"yes"| refuse["action: dismissed<br/>nothing written"]
  act -->|"edit"| rev["Before-image in<br/>99-archive/revisions"]
  act --> gate{"Per read: muted,<br/>future, due, conflict<br/>or ready"}
  gate -->|"ready, one scope"| recall["recall_context"]
  gate -->|"ready, all scopes"| ask["Web answers,<br/>daily_brief"]
  gate -->|"anything not muted"| find["find_notes, read_note"]
```

## 3. Architecture

One Python package, `jarvis-local-kb`, with four entry points over the same
`Engine` and `Store`: `jarvis serve` (FastAPI on `127.0.0.1:7731` plus a built
React client), `jarvis mcp` (stdio MCP server), JSON-over-stdin CLI verbs for
agents, and a Swift macOS window that loads the same loopback client
(`macos/`). The vault is the only durable state for knowledge
(`jarvis/engine.py:1`): five layer folders (`01-inbox` to `05-projects`),
`90-sources` for imported originals and their extracted text, and
`99-archive/revisions` (`jarvis/store.py:19-21`).

Outside the vault sit per-vault model settings and answer history: a JSON file
and one SQLite database under `~/Library/Application Support/Jarvis` or
`~/.config/jarvis`, which refuse to live inside the vault and never feed
retrieval (`jarvis/models.py:233-260`, `jarvis/conversations.py:1-21`). API
keys go to the macOS Keychain, or stay in process memory on Linux.

Writes from every client serialise on an `fcntl` lock at
`.cache/write.lock` plus an in-process `RLock` (`jarvis/store.py:216-234`). A
new file is linked into place so it cannot overwrite; an update rechecks the
file's SHA-256 after writing the revision and before `os.replace`
(`jarvis/store.py:153-178`). The store refuses symlinks inside the vault and
stops if the vault directory is replaced under it (`jarvis/store.py:191-214`).
All timestamps are in UTC+8 (`jarvis/store.py:50`).

### Deployment and ergonomics

Nothing runs but the process. Search, recall, the graph and excerpt answers
work offline with no key; models are optional (a local OpenAI-compatible
server, DeepSeek, or Codex and WorkBuddy through their clients), as is a
local ONNX embedding model (`semantic` extra). Install is one `pip install`
of a release wheel; from source it needs Node 24 and `uv`. The store is plain
Markdown that Obsidian or an editor can open and repair. A file edited outside
Jarvis is read back on the next scan, revision-free. The server has no
authentication: it checks `Host`, `Origin` and an `X-Jarvis: 1` header, and
SECURITY.md says any local process can call it (`jarvis/api.py:191-217`,
`SECURITY.md:3`).

## 4. Essential Implementation Paths

- **Agent write.** `capture(store, agent, item, confirmed)`
  (`jarvis/capture.py:128-221`), reached from `suggest_memory` and
  `remember_memory` (`jarvis/mcp_server.py:189-201`) and from
  `jarvis capture [--confirmed]` (`jarvis/cli.py:217-230`). It rejects secrets
  by regex (`:29-33`), dangling wiki links (`:83-95`) and unconfirmed personal
  claims, then deduplicates against the scope: exact active duplicate, archived
  suggestion (`dismissed`), pending suggestion (`duplicate`, or `confirmed`
  when the call is confirmed), else `store.create`.
- **Fact correction.** A `fact` is stored as a `preference` with
  `fact_key = title`; a second value under the same key needs the current
  SHA-256 as `expected` and the existing value to be user-stated
  (`jarvis/capture.py:167-182`). `Store._check_fact` refuses two active notes
  with one key in a scope (`jarvis/store.py:294-307`).
- **Agent correction.** `correct` revises only active agent-created notes,
  never imported text, facts or hand-written notes (`jarvis/capture.py:238-259`).
- **Person's write.** `Engine.capture`, `edit`, `ingest` and `resolve`
  (`jarvis/engine.py:158-340`), behind `POST/PATCH /api/notes`,
  `/api/import`, `/api/resolve` (`jarvis/api.py:477-505`).
- **Resume recall.** `memory.context` (`jarvis/memory.py:121-183`) behind
  `recall_context` (`jarvis/mcp_server.py:112-120`) and `jarvis context`:
  resolve one scope, compute states, rank `ready` notes with `recall.rank`
  (`jarvis/recall.py:132-152`), attach recurring practices.
- **Search and read.** `find_notes`, `read_note`, `related_notes` over
  `active()` (`jarvis/mcp_server.py:98-174`).
- **Answers.** `memory.available` (`jarvis/memory.py:91-95`) feeds the web
  answer path (`jarvis/api.py:377-393`) and `daily_brief`
  (`jarvis/digest.py:31-43`).
- **Conflicts.** `Engine._issues` merges `insights.issues` (same title, key:
  value lines, near-duplicate text) with `distill.contradictions` (polarity
  rules, plus model-judged pairs when a person runs `/api/analyze`), minus
  pairs a person accepted (`jarvis/engine.py:115-156`,
  `jarvis/insights.py:333-374`, `jarvis/distill.py:185-250`).
- **Manual controls.** `memory.manage`: pin, unpin, mute, resume, verify,
  schedule (`jarvis/memory.py:186-220`), at `PATCH /api/notes/{id}/memory`
  and, for agent notes minus resume and verify, `manage_memory` at the capture
  tier (`jarvis/mcp_server.py:210-239`).
- **History.** `Store.history`, `restore` and `timeline.timeline`
  (`jarvis/store.py:384-405`, `jarvis/timeline.py:142-155`).
- **Tests.** `tests/test_memory.py`, `test_capture.py`, `test_mcp.py`,
  `test_store.py`, `test_timeline.py`, `test_digest.py` among 28 files.

## 5. Memory Data Model

```text
<vault>/0N-layer/<title>-<id tail>.md
  ---
  id, title, type, status, scope, evidence, sources[], created, modified, permalink
  tags[], aliases[]                         optional
  as_of (YYYY-MM-DD), fact_key, agent, capture_mode (explicit|suggested)
  reviewed_at, last_editor, memory_mode (normal|pinned|muted)
  review_after, memory_checked_at, memory_checked_key
  before_archive, replaced_by, reviewed_pairs{other_id: [sig, sig]}
  source_ref, original_file, content_sha256, digest_day
  ---
  body
<vault>/99-archive/revisions/<id>/<YYYYmmddTHHMMSSffffff>.md
  the prior note with status superseded, original_id, original_status, recorded_at
```

`evidence` is provenance as a word: `user-stated`, `user-reviewed`,
`conversation-derived`, `inferred`, `source-derived`, `document-snapshot`,
`unclassified-file`. `sources` is a list of labels such as `agent:codex` and a
caller-supplied one-line source; `public_sources` masks local paths before an
agent sees them (`jarvis/memory.py:14-18`).

Time has three fields. `created` and `modified` are record time, stamped by
the store. `as_of` is the date a statement applies to, supplied by the caller
and optional (`jarvis/capture.py:44-46`). `recorded_at` on a revision is when
it was replaced. There is no end of validity. A person's edit of an agent
note's text clears `as_of` (`jarvis/engine.py:278-283`), and so does an agent
correction that omits it (`jarvis/capture.py:231-234`).

`memory_checked_key` is `sha256(signature(note) + as_of)`, where the signature
hashes title, scope and body (`jarvis/memory.py:34-36`,
`jarvis/engine.py:27-28`). A verification is honoured only while the key still
matches, so a change made anywhere, including in another editor, returns the
note to its interval (`tests/test_memory.py:95-96`).

`reviewed_pairs` records a person's "keep both" on a conflict as the two
notes' signatures (`jarvis/engine.py:331-334`). The acceptance holds until
either text changes, at which point the pair is flagged again
(`jarvis/engine.py:147-156`).

## 6. Retrieval Mechanics

Retrieval is deterministic and local. `recall._lexical` scores 260-character
windows stepped every 200 characters by term overlap, where `_terms` yields
words and Chinese character bigrams. Title, alias and tag hits count apart, and
`#tag` and quoted phrases are hard filters (`jarvis/recall.py:26-75`). A
conversational query is stripped of question words and filler. A partial match
passes only with at least three hits and a four-character Chinese anchor in one
field (`jarvis/recall.py:54-61`). Ties go to pinned notes, then context types,
then user-stated evidence, then recency (`jarvis/recall.py:78-85`). With no
query, `_overview` takes one note per type first (`:88-98`).

The semantic pass is optional. It encodes passages with a local ONNX model in
process, caches vectors per note hash, keeps hits within 0.06 of the best, and
re-encodes nothing persisted (`jarvis/semantic.py:89-128`). Its hits are
labelled `语义相近，需核对原文` and admitted only if the excerpt is literally in
the note's body (`jarvis/recall.py:121-128`). It never satisfies a tag or
phrase filter.

`recall_context` returns at most 12 items of verbatim excerpts with reasons,
`as_of`, `checked_at` and `review_after`, plus at most two recurring practices
that share a hit (`jarvis/memory.py:150-175`). Nothing is generated. An
ambiguous or unknown project returns an empty list with a warning, not the
global scope (`jarvis/memory.py:116-117`, `:141-144`).

The withholding is on the resume path and the answer path, not on search.
`find_notes` and `read_note` read `active()`, which drops only non-eligible
and muted notes (`jarvis/mcp_server.py:98-103`). An overdue note, a future one
and both sides of an unresolved conflict come back there. The server's
instructions ask the model not to use raw search to get around an empty or
withheld context (`jarvis/mcp_server.py:87-93`), which is a request.

## 7. Write Mechanics

Every write is synchronous and model-free. A capture parses the vault, checks
duplicates and conflicts, writes one file and reads it back for a receipt with
its new SHA-256 (`jarvis/capture.py:98-116`). A note is retrievable by the next
read; nothing is queued. Each read walks the vault and re-parses changed files,
cached on inode, mtime, ctime and size (`jarvis/store.py:236-245`), and
recomputes the scope's conflicts. That scan cost grows with the vault, and
nothing indexes it.

Extraction is a person's act. `distill.propose` splits an imported document
into sentences and, with a local model, asks only for line numbers and a kind
per line. Any tag must occur in a chosen quote, and anything else raises and
falls back to rule-based picks (`jarvis/distill.py:88-157`). The draft is
returned to the web client; saving it is a separate capture with
`source_ref` and the source's hash (`jarvis/engine.py:194-202`).

Daily summaries are an agent's job on the agent's schedule. `daily_brief`
returns ready notes changed in the last 24 hours. `save_daily_summary` takes
the summary text and the `id` and `sha256` of each note it used, refuses any
reference not in that set at that hash, and writes one `needs-review` note per
scope and day (`jarvis/digest.py:46-128`).

The only background work is the optional watched folder: a thread scans every
ten seconds and imports files whose size and mtime held still for one pass,
as `source` notes (`jarvis/watcher.py:92-119`). Nothing rewrites the store.

## 8. Agent Integration

The MCP server has three tiers, fixed per process by `--access`
(`jarvis/mcp_server.py:65-241`). `read` registers five read tools:
`recall_context`, `find_notes`, `read_note`, `related_notes` and
`daily_brief`. `suggest` adds `suggest_memory` and `save_daily_summary`.
`capture` adds `remember_memory`, `correct_memory` and `manage_memory`. The
`agent` label comes from the server's launch arguments, not from a tool
argument. The docs say it cannot prove who is acting (`docs/agents.md:75`).

The web client's *连接助手* page checks each client's user-level MCP
configuration and, after the person confirms, adds a `jarvis` entry without
replacing an existing one (`jarvis/connections.py:241-283`). `jarvis mcp
--config <client>` prints the same registration without writing it. The
shipped Skill (`skills/jarvis/SKILL.md`) tells the agent to resume with
`recall_context`, to suggest at most one reusable item per task, and, where MCP
is unavailable on a trusted client, to use `jarvis capture`, adding
`--confirmed` only when the user explicitly asks (`:29`).

Context is pulled, not injected: nothing hooks a session start or a
compaction. The agent decides when to call `recall_context`, prompted by the
server's instructions.

## 9. Reliability, Safety, and Trust

**The draft gate is real at the suggest tier.** A suggest-tier server
registers no verb that confirms, and `remember_memory` there raises
(`tests/test_mcp.py:121-122`). The only writers of `reviewed_at` are the
confirmed branch of `capture` and the web confirm (`jarvis/capture.py:212`,
`jarvis/engine.py:314`). Until then the draft is outside every agent read and
answer, and the tests pin it on a populated vault (`tests/test_capture.py:36`,
`tests/test_mcp.py:120`).

**It is not a per-agent gate, and `human_review` is withheld for that.**
Confirmation is "the same draft written again with `confirmed=True`": the
branch at `jarvis/capture.py:203-217` promotes a matching pending suggestion
to `active` with `reviewed_at` set. A capture-tier server carries both
`suggest_memory` and `remember_memory`, so one agent can propose and then
confirm its own draft. The suite asserts that path between two capture-tier
servers (`tests/test_mcp.py:143-161`).

The CLI has no tier at all. `jarvis capture --confirmed` is a flag the caller sets
(`jarvis/cli.py:63-64`), the module calls itself the engine *"from an agent
or shell"* (`jarvis/cli.py:1`), and the shipped Skill documents the flag to
the agent with a prose condition (`skills/jarvis/SKILL.md:29`). The Skill also
says not to bypass review through the CLI or files (`:16`). That is a request
to the model. The vault itself is files: a note written by any process with
complete frontmatter and `status: active` is believed on the next read.

**Withholding is strong on one path and absent on its neighbour.** Mute,
future, due and conflict gate `recall_context`, answers and `daily_brief`
through one function, `memory.available` (`jarvis/memory.py:91-95`). They do
not gate `find_notes` or `read_note` (section 6). An agent told to look
something up by keyword gets the overdue note and both sides of the
disagreement, with `review_after` but no state.

**A contradiction suppresses both sides, and anyone with write access can
cause one.** Two ready notes in one scope with the same title and different
bodies, or a `key: value` line with two values, are both `conflict` until a
person resolves them (`jarvis/insights.py:333-374`,
`jarvis/memory.py:80-88`). Drafts and muted notes cannot trigger it
(`tests/test_memory.py:148-152`). A capture-tier agent writing an active note
with an existing title can, so a correct note can go dark until someone opens
the conflict view.

**Scope is a filter, as documented.** SECURITY.md says so in as many words
(`SECURITY.md:24`), and the read tools other than `recall_context` treat
scope as optional or ignore it. One vault is one trust domain. SECURITY.md
recommends a separate vault for anything sensitive.

**Provenance is labels.** `sources` and `evidence` are set by the write path
from the tier and arguments; `user_stated` is the caller's claim, refused only
for unconfirmed writes (`jarvis/capture.py:135-140`). The secret regex blocks
obvious keys and passwords in agent writes and saved answers, and SECURITY.md
says it can miss.

**Durability is careful.** Atomic temp-file writes with `fsync`, a revision
written before the replacement, a recheck of the file hash after both, and a
stop when the vault directory is swapped (`jarvis/store.py:153-203`). Backups
are a plain ZIP or, with the `crypto` extra, an Argon2id-keyed AES-GCM archive
restored only into a new directory (`jarvis/backup.py`,
`jarvis/encrypted.py`).

**Near-misses on the other marks.**

- `audit_log` — withheld. Every edit writes the prior version to
  `99-archive/revisions/<id>/` through `os.link`, which refuses to overwrite,
  and no code path deletes one (`jarvis/store.py:163`, `:376-381`). The
  timeline rebuilds created, confirmed, corrected, archived and restored
  events by diffing those versions (`jarvis/timeline.py:52-66`). That is a
  version history of each note, not an event record. Creation leaves no
  entry, the actor is a `last_editor` field on the successor, and an edit
  made outside Jarvis leaves nothing.
- `bitemporal` — withheld. `as_of` is a caller-supplied applies-from date
  beside store-stamped `created` and `modified`, and it gates the `future`
  state and the review interval. It has no end, edits clear it, and no read
  asks what held at a past date.
- `human_review` — withheld, as above. The web confirm is a person's
  surface, and the capture tier and the CLI flag give the producing agent the
  same transition.

## 10. Tests, Evals, and Benchmarks

The suite is 273 pytest functions across 28 files, with CI on Ubuntu and
macOS for Python 3.11, 3.12 and 3.13, a wheel check, an installed-CLI smoke
test and a macOS app build (`.github/workflows/ci.yml`). I read it and ran
none of it.

The memory tests are populated and assert both directions:

- `test_dynamic_scope_resolution_does_not_fall_back_to_other_projects` puts
  notes in `studio`, `studio-dev`, `global` and a Chinese-named scope, and
  asserts the single `studio` item while the global and `studio-dev` bodies
  are absent, for three ways of naming the scope (`tests/test_memory.py:34-54`).
- `test_only_ready_notes_reach_semantic_and_behavior_matching` asserts the
  embedding pass receives only the two ready notes, and that an overdue
  note's text is absent while the verified note is first
  (`tests/test_memory.py:193-221`).
- `test_cross_session_context_tracks_edits_and_respects_manual_controls`
  asserts a corrected note's old phrase is absent and its new one present, a
  pending draft is invisible to another agent until confirmed, and a muted
  note is gone from both `recall_context` and `find_notes`
  (`tests/test_mcp.py:143-178`).
- The dismissal is asserted twice, including for a recurring event whose
  third occurrence was rejected while a fourth is still accepted
  (`tests/test_capture.py:54-73`, `:213-227`).

What is missing: no test sends a pending draft through `jarvis capture
--confirmed` from the same agent and asserts a refusal, because none would
pass. No test asserts that `find_notes` withholds a due or conflicted note,
for the same reason. There is no retrieval-quality evaluation, no benchmark
and no paper; the README makes no benchmark claim.

## 11. For Your Own Build

### Steal

- **Bind a verification to a hash of what was verified.** Store the hash of
  text, scope and applicable date with the check; honour the check only while
  it matches. External edits then void it with no hook.
- **Withhold both sides of a contradiction from automatic use,** and record a
  person's "keep both" as the pair of content hashes, so the acceptance lapses
  when either side changes.
- **Let the model select, never write, when extracting.** Number the source
  sentences, accept only numbers and a kind, and require every tag to occur in
  a chosen quote.
- **Make the daily summary cite versions.** Take each reference as id and
  hash, and refuse any reference not in the window at that hash.
- **Resolve exactly one scope per resume call and return nothing on
  ambiguity,** rather than falling back to a global set.

### Avoid

- **Confirming a draft by writing it again.** If the tier that writes active
  can also match and promote a pending draft, review is per tier, not per
  agent. Give confirmation its own surface that the agent's tools do not
  reach.
- **Documenting a `--confirmed` flag to the agent.** A prose condition beside
  it does not change what the flag does.
- **Gating one read tool and not its neighbour.** If the resume path withholds
  due and conflicted notes, the keyword search the same agent holds should
  carry the state at least, or apply the same filter.

### Fit

This suits one person on one machine who wants several coding assistants to
share a vault they can also read and edit by hand, and who will open the
review list. It is a strong small design at that scale. The full-vault scan
per read and the absence of any index set a ceiling that a few thousand notes
will find. It is the wrong choice for more than one user, for anything that
needs an access boundary between scopes, and for a deployment where agents
hold a shell and the human gate must hold against them. The capture tier then
gives the agent the gate.

## 12. Open Questions

- Is the capture tier's promotion of a pending draft intended as a second
  reviewer, as the cross-client test suggests, or a convenience? Would a
  separate `confirm` surface outside MCP and the agent CLI be acceptable?
- Should `find_notes` and `read_note` carry the derived state, or filter
  `due` and `conflict` as `recall_context` does?
- The CHANGELOG describes releases from 0.1.0. Is the earlier history
  published anywhere, and do the tests predate 13 December 2026?
- How does the per-read scan behave at ten thousand notes, and is an index
  planned?

## Appendix: File Index

- **Storage and schema:** `jarvis/store.py` (`Store`, `_parse`,
  `_atomic_write`, `_replace`, `history`, `restore`), `docs/storage.md`.
- **Write path:** `jarvis/capture.py` (`capture`, `correct`, `_revise`),
  `jarvis/engine.py` (`capture`, `edit`, `ingest`, `resolve`),
  `jarvis/digest.py` (`save`), `jarvis/distill.py` (`propose`),
  `jarvis/ingest.py`, `jarvis/watcher.py`.
- **State and retrieval:** `jarvis/memory.py` (`eligible`, `_state`,
  `_records`, `available`, `context`, `manage`), `jarvis/recall.py`,
  `jarvis/retrieval.py`, `jarvis/semantic.py`, `jarvis/insights.py`
  (`issues`, `graph`), `jarvis/practices.py`, `jarvis/timeline.py`.
- **Answers:** `jarvis/assistant.py`, `jarvis/models.py`,
  `jarvis/conversations.py`.
- **Agent surface:** `jarvis/mcp_server.py`, `jarvis/cli.py`,
  `jarvis/connections.py`, `skills/jarvis/SKILL.md`, `docs/agents.md`.
- **Web:** `jarvis/api.py`, `web/src/Agents.tsx`, `web/src/panels.tsx`.
- **Tests:** `tests/test_memory.py`, `tests/test_capture.py`,
  `tests/test_mcp.py`, `tests/test_store.py`, `tests/test_timeline.py`.

### Recorded searches

Run from the tree root of the checkout at the pinned revision. Each pattern
was first run against a term it ought to match.

- `git grep -n -i -E 'valid_until|valid_to|validity|expires_at|valid_from'` — no match; control `git grep -c -E 'as_of' -- jarvis` — 13 in `capture.py`.
- `git grep -n -i -E 'audit|activity\.log|events\.jsonl|append-only' -- jarvis` — no match; control `git grep -c -E 'recorded_at' -- jarvis` — matches in `engine.py`, `store.py`, `timeline.py`.
- `git grep -n -E 'unlink|rmtree|os\.remove|\.rmdir|os\.replace' -- jarvis` — the temp-file cleanup and replace in `store.py:176-178`, and two lines in `encrypted.py`'s restore; no call removes a note or a revision.
- `git grep -n -E 'reviewed_at' -- jarvis` — assigned only at `capture.py:212` and `engine.py:314`; read at `memory.py:25`, `timeline.py:47`, `engine.py:306`.
- `git grep -n -E 'confirmed=' -- jarvis` — `cli.py:228` (from `--confirmed`) and `mcp_server.py:201` (`remember_memory`); the only callers of the confirmed branch.
- `git grep -n -E 'def (approve|confirm|promote)' -- jarvis` — no match; control `git grep -n -E 'def capture' -- jarvis` — `capture.py:128`, `engine.py:158`.
- `git grep -n -E 'dismissed' -- jarvis tests` — `capture.py:202`, `tests/test_capture.py:70`, `:227`.
- `git grep -n -i -E 'arxiv|bibtex|@article|doi\.org|CITATION'` — no match; control `git grep -c -i -E 'citation' -- jarvis/assistant.py` — matches.

## History

**2026-12-14** — [`143e7263c59ccadaa5be3c5424dd87ae72772525`](https://github.com/sunnyhuihui/jarvis/commit/143e7263c59ccadaa5be3c5424dd87ae72772525) — first report, at the v0.7.4 commit that adds the README story and workflows, dated 13 December 2026, the last of the day's 17 commits made that evening. Four marks: `tombstone`, `trust_state`, `scope_enforced`, `negative_eval`; `human_review` withheld because the capture tier and the CLI's `--confirmed` let an agent promote its own draft ([section 9](#9-reliability-safety-and-trust)). Screened before reading: `AGENTS.md`, read as data, and four dependency files inside the cooldown window. Read with `git grep` and `sed`; nothing installed, built or run.

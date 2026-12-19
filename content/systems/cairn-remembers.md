---
title: "Cairn Remembers"
eyebrow: "One append-only SQLite vault for every coding agent on a machine, where nothing is deleted and a void leaves an audit row"
description: "A local Python vault capturing Claude Code, Codex and Antigravity turns and notes in one append-only SQLite file, searched hybrid and injected by hooks."
root: ../..
page_kind: system
source_name: "CairnRemembers/cairn"
source_url: https://github.com/CairnRemembers/cairn
archive_name: "CairnRemembers--cairn"
revision: 29e3bac8670d5e6571860ec54d88bcd37e60ec2e
revision_url: https://github.com/CairnRemembers/cairn/commit/29e3bac8670d5e6571860ec54d88bcd37e60ec2e
analyzed_at: 2026-12-19
licence: "Business Source License 1.1 in LICENSE, agreeing with pyproject.toml and NOTICE; production use free for one person's own work or noncommercial use, a commercial licence needed for a business rollout to two or more people or any product or hosted service; each version becomes MIT on 8 July 2030 or four years after its release, whichever is first; no rider against analysis"
size: "38,025 lines of Python in 65 files under cairn, 11,536 of them in dashboard.py and garden.py with embedded HTML and JavaScript; the bundled Workspace 1.5.0 adds 30,875 lines of Python in 131 files and 3,634 of JavaScript in 20, not read beyond headers; 19,692 lines of tests in 91 files"
activity: "57 commits from 12 July to 11 December 2026, 49 under James Wescott Maitland IV and 8 under jwmaitland; version 0.4.4, tagged v0.4.4 at d9188ac, with one README commit after the tag"
tests: "1,087 test functions in 90 files under tests; ci.yml runs pytest on Windows and Ubuntu with Python 3.11 and 3.12 against pinned test dependencies, offline, for pull requests and pushes to main and release branches"
capabilities: "audit_log, negative_eval"
capability_evidence:
  audit_log: "void and supersede on the nodes table | cairn/vault.py:599-662 (immutable_nodes triggers), :1457-1503 (Vault.void), cairn/__main__.py:213-246 (cmd_note supersede), cairn/backfill.py:235-266 (reset_session) | void sets status void and writes one void_audit node naming target and code path in the same transaction, rolling the void back if that write fails; a CLI supersede writes its successor tagged supersedes and the target's void in one transaction; the backfill reset writes one bulk audit node; triggers refuse any content UPDATE and every DELETE on nodes, so audit rows cannot be edited. Limits: flag, tier and stability changes are unlogged | tests/test_void_audit.py:45-150, tests/test_supersede_zero_mutation.py:101-118"
  negative_eval: "account and as_of filter on fetch_pack | cairn/retrieval_scope.py:6-50 (scope_clause, scoped_hits) | under account B the pack must hold the account B note and must not hold the account A note or the review author, which an unscoped fetch returns in the same file; under as_of the day-3 note must be absent and the day-2 note present | tests/test_recall_context.py:81-97, :129-140"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "One immutable node: a captured conversation turn with its tool calls, an agent note of a fixed kind such as decision, warning or open_item, a consolidated insight, or a distilled claim"
  storage: "One SQLite WAL file at ~/.cairn/cairn.db: nodes with an embedding blob and a gist, sessions carrying an account label, derived edges, an attention ledger, use receipts and insert-only owner tier pins; PROTOCOL.md, PAGE_ONE.md and BOOK.md compiled out to files"
  retrieval: "Composite of cosine over all-MiniLM-L6-v2 vectors, keyword coverage, importance by kind and recency, plus a lexical union of up to four unembedded rows; fetch adds correction targets and strong graph neighbours under a byte budget; wander walks weak semantic edges"
  write: "No language model at write time. The Stop hook writes every nonempty user and assistant turn, agents write notes through cairn note or cairn_note, secrets are scrubbed at one write gate, and embedding runs at session end or in the nightly sleep"
  update_delete: "No delete: triggers refuse DELETE and any UPDATE of content. void sets status void with an audit node; a CLI supersede voids the target; corrects, narrows and conflicts-with annotate without retiring"
  scoping: "One vault for every agent and account on the machine; a session carries an account label; cairn_fetch takes an optional account argument applied to each of its arms, while search, recent, logs, wander and hook injection read the whole vault"
  integration: "Claude Code hooks for SessionStart, UserPromptSubmit, PostToolUse, Stop, PreCompact and SessionEnd; Codex and Antigravity hooks; a hand-written stdio MCP server with nine tools; a CLI; a loopback Garden dashboard"
  background: "Nightly sleep: embed pending nodes, consolidate clusters into insight or procedure nodes, demote stale warm nodes, rebuild edges and communities, compile the book, run a structural audit; stability grows on compile inclusion and term overlap"
  trust: "Binary active or void; a trust integer only lowers importance; distilled claims carry a stance tag that no read consults; relation claims are rendered as claims, and a proposed project feeds fetch's project context like a blessed one"
  strengths: "Immutability enforced by SQLite triggers with every void audited in its own transaction; a secret scrubber that fails closed at the single write gate; exposure damping in the injection scheduler; scope and as_of tests that pair absence with presence"
  risks: "Nothing can be forgotten: a void hides text and keeps it, consolidated insights keep a voided member's gist, and wander shows voided gists until the next edge rebuild; the account filter is the caller's choice and hook injection is global"
---

## 1. Executive Summary

Cairn Remembers is a local memory vault for coding agents. Hooks in Claude
Code, Codex and Antigravity write every conversation turn into one SQLite file,
agents add typed notes through a CLI or an MCP server, and hooks push a few
remembered decisions back into the context during work. No language model runs
at write time. The project is distinct from [Cairn](../cairn/)
(`oritera/Cairn`), from [Cairn (dsh-memory)](../dsh-memory/) and from
[Cairn (jimovonz)](../jimovonz-cairn/).

The notable mechanism is that the store cannot forget by construction. SQLite
triggers refuse every `DELETE` on `nodes` and any `UPDATE` that changes a
content column, so the only change to whether a node counts is a one-way
`active` to `void` (`cairn/vault.py:599-662`). `Vault.void` writes a
`void_audit` node in the same transaction and rolls the void back if that write
fails (`cairn/vault.py:1457-1503`).

The weakness is the other side of that design. A void hides a row and keeps its
text, its embedding and its gist. A consolidated insight that quoted a voided
member keeps the quotation, and `cairn_wander` returns voided gists until the
next edge rebuild ([section 9](#9-reliability-safety-and-trust)). There is no
trust state beyond `active` and `void`, and the account boundary applies only
when the caller names an account.

Two marks: `audit_log` and `negative_eval`. Withheld: `tombstone`,
`trust_state`, `bitemporal`, `scope_enforced` and `human_review`.

The repository cites no paper of its own. `NOTICE` records a U.S. provisional
patent application filed on 7 July 2026 covering portions of the software.

**Licence.** Business Source License 1.1, so production use is licensed only
inside the Additional Use Grant: *"for noncommercial use"* or *"for one natural
person's own work"*. A for-profit business that *"specifically directs use of,
supplies, pays for, or centrally manages"* it for two or more people needs a
commercial licence. So does any product or service that *"incorporates or
installs"* it or gives external users access to it, paid or free. No price or
terms for that licence are published. Each version converts to MIT on
8 July 2030 or on the fourth anniversary of its first public release, whichever
is first. `CONTRIBUTING.md` requires a CLA granting inclusion in commercially
licensed versions; its text is not in the tree. No clause concerns analysis.

## 2. Mental Model

A **node** is one immutable row. Captured conversation turns are nodes of kind
`conversation_turn` carrying the turn's tool calls as metadata
(`cairn/vault.py:800-842`). Notes are nodes of a fixed kind, and the kind sets
an importance from 2 for `interrupt` to 9 for `warning`
(`cairn/vault.py:263-281`). Each node stores a verbatim text, a heuristic gist
of about twelve words and, later, an embedding (`cairn/vault.py:325-376`).

A node has two states. `active` is the default. `void` is set by `Vault.void`
or by the CLI supersede, is never undone, and moves the node to the cold tier
(`cairn/vault.py:1480-1483`, `cairn/__main__.py:222-225`). What `void` means is
left to the caller. It is used for a superseded note, an open item marked done
in Garden, a re-indexed file chunk and a distilled claim replaced by a backfill
reset (`cairn/garden.py:2186`, `cairn/retrieve.py:121-122`,
`cairn/backfill.py:235-266`).

Relations live in tags because tags are immutable. `supersedes:<id>` retires the
target and `resolves:<id>` clears a warning on the Desk view. `corrects:`,
`narrows:`, `applies-after:` and `conflicts-with:` annotate the target and leave
it active, and fetch renders each as a *"relation claim"*
(`cairn/vault.py:1505-1513`, `cairn/retrieve.py:619-626`). Over MCP only
`corrects` is accepted, through its own argument; any other relation tag is
refused (`cairn/mcp_server.py:589-601`, `:608-624`).

Beside the state there is scheduling. A **tier** of hot, warm or cold decides
injection, and a **stability** in days decides how soon a node is due again. A
person's tier choice is an insert-only pin that automatic demotion respects
(`cairn/vault.py:574-597`, `:1658-1677`).

```mermaid
%% caption: Every writer passes one gate into rows that cannot change; void is the only state change and writes its own audit row; the copies that consolidation and the edge graph make do not follow it
flowchart TD
  subgraph writers [Writers]
    direction TB
    hooks["Stop hook: every<br/>user and assistant turn"]
    notes["cairn note CLI,<br/>cairn_note MCP tool"]
    hooks ~~~ notes
  end
  writers --> gate["Vault.write:<br/>scrub secrets,<br/>warn on near-duplicate"]
  gate --> row["nodes row: INSERT;<br/>triggers refuse content<br/>UPDATE and DELETE"]
  row --> reads["fetch, search, recent,<br/>hook injection:<br/>status != void"]
  row --> sleep["nightly sleep:<br/>consolidate copies<br/>medoid and member gists"]
  sleep --> insight["consolidated insight:<br/>active, warm tier"]
  insight --> reads
  row --> voidop{"void: CLI, Garden,<br/>supersede, re-index,<br/>backfill reset"}
  voidop --> retired["status void, tier cold:<br/>text and vector kept"]
  retired --> audit["void_audit node in<br/>the same transaction"]
  retired -.->|"not propagated"| insight
  retired --> wander["cairn_wander: shown as<br/>retired until the<br/>next edge rebuild"]
```

## 3. Architecture

`cairn/vault.py` is the store: schema, triggers, the write gate, void, tier and
stability setters and `query_episodic`. `cairn/retrieve.py`,
`cairn/retrieval_scope.py` and `cairn/recall_context.py` assemble fetch packs.
`cairn/inject.py` is the hook-side injector. `cairn/consolidate.py`,
`cairn/edges.py`, `cairn/schedule.py`, `cairn/compile.py`, `cairn/book.py` and
`cairn/audit.py` are the nightly stages. `cairn/mcp_server.py` is the MCP
server, written against JSON-RPC over stdio with no SDK
(`cairn/mcp_server.py:1-10`). `cairn/__main__.py` is the CLI.

**Processes.** Nothing runs between calls. Each Claude Code hook is a short
Python process: `SessionStart` runs `cairn orient`, `UserPromptSubmit` runs
`prompt_hook.py`, `PostToolUse` runs `hook.py`, `Stop` runs `turn_hook.py`,
`PreCompact` runs `compact_hook.py` and `SessionEnd` runs `stop_hook.py`
(`cairn/__main__.py:1684-1689`). The MCP server is one serial process per
client. `cairn dashboard` serves Garden on loopback port 7331 with FastAPI.

**Store.** One file, `~/.cairn/cairn.db`, in WAL mode with a five-second busy
timeout (`cairn/vault.py:1197-1230`). Tables: `nodes`, `sessions`,
`position_records`, `spark_dismissed`, `archived`, `snoozed`, `edges`,
`attention_ledger`, `node_use_events`, `atlas_meta`, `owner_tier_pins` and
`node_identities` (`cairn/vault.py:381-597`, `:666-672`). Compiled
`PROTOCOL.md` per session, `PAGE_ONE.md` and `BOOK.md` are written beside it.

**Embedder.** The default is `all-MiniLM-L6-v2`, pinned to one HuggingFace
revision. Before loading, every file in the snapshot is checked against a
pinned SHA-256, and links, code files and unlisted files are refused; a custom
model is loaded unverified (`cairn/backends/embed.py:43-64`, `:172-330`,
`:411-422`). Vectors are scored in process with numpy through `EmbeddingIndex`,
which rebuilds when the count or highest rowid of active embedded nodes changes
(`cairn/index.py:55-75`).

**Workspace.** `cairn/assets/workspace/1.5.0` is a bundled multi-agent chat room
for Claude, Codex and Gemini CLIs, hosted by `cairn/workspace_host.py`. Its
memory module enrols a binding to an account and project and opens the vault
read-only (`cairn/assets/workspace/1.5.0/preview/m2d_memory.py:1-31`). It was not
read further.

### Deployment and ergonomics

The install is `pip install cairn-remembers`, with `[embeddings]` for
sentence-transformers and `[dashboard]` for FastAPI and uvicorn
(`pyproject.toml:38-67`). The base dependency is numpy alone. Without
embeddings, search falls back to a `LIKE` match (`cairn/vault.py:2141-2151`).
`server.json` registers the PyPI package for `uvx`. Nothing was installed for
this report.

The store is one SQLite file a person can open and read. It cannot be repaired
by hand in the usual sense, because the triggers refuse edits; removing a
secret that got past the scrubber means dropping the triggers.
`Vault.backup` takes an online SQLite backup and checks its integrity
(`cairn/vault.py:1235-1250`).

## 4. Essential Implementation Paths

**Turn capture.** `turn_hook.py` reads the Claude Code transcript from a
per-session cursor at each `Stop` and saves every user-channel entry and each
assistant entry with text, keyed by the entry's uuid in a `src:` tag
(`cairn/turn_hook.py:13-35`, `:89`). `PostToolUse` appends tool calls to
`~/.cairn/pending_tools/<session>.jsonl`, and the Stop sweep bakes them into the
assistant turn (`cairn/pending.py:1-13`). Codex and Antigravity have their own
readers under `cairn/codex_*.py` and `cairn/antigravity_hook.py`, which were
read only by their headers.

**Write gate.** `Vault.write` scrubs `query`, `output_preview`, the full text,
tool calls and tags through `redact.scrub`. If the redactor cannot load, the
text is replaced with a suppression marker rather than stored
(`cairn/vault.py:1346-1381`). It sets importance by kind, prints a warning for a
near-duplicate decision, open item or warning, inserts the row and stamps the
session's account (`cairn/vault.py:1383-1455`).

**Notes.** `cairn note` takes a kind and optional `--supersedes` or relation
flags, validates each target, and writes the note and the target's void in one
transaction (`cairn/__main__.py:165-246`). `cairn_note` takes text, kind, tags
and `corrects`, adds an `mcp` tag and a project tag, and refuses reserved
relation and review tags (`cairn/mcp_server.py:565-653`).

**Void.** `Vault.void` runs `UPDATE nodes SET status='void', memory_tier=2`
guarded on the current status, then writes the audit node and commits
(`cairn/vault.py:1480-1503`). Callers are `cairn void`, Garden's done, undo and
void routes, the register cleanup and file re-indexing
(`cairn/__main__.py:269-277`, `:1912`, `cairn/garden.py:2186`, `:2232`,
`:3146-3152`, `cairn/retrieve.py:121-122`).

**Fetch.** `cairn_fetch` calls `fetch_pack` with the query, a token budget and
the optional account (`cairn/mcp_server.py:512-525`). `fetch_pack` builds a
scope clause, takes scoped semantic hits plus up to four unembedded lexical
rows, hydrates incoming relations two hops deep, adds up to six strong semantic
neighbours, and fits everything into a cap of four bytes per budgeted token
(`cairn/retrieve.py:443-597`).

**Injection.** `run_inject` is called from `hook.py` after every tool call and
checks four triggers: a heartbeat every 25 calls, a struggle on an empty or slow
result, a file touched in an earlier session, and topic drift by keyword
Jaccard (`cairn/hook.py:255-257`, `cairn/inject.py:570-639`).

**Sleep.** `cairn sleep` runs embed, consolidate, prune, edges, book, compile,
audit and registry as separately reported stages (`cairn/__main__.py:2051-2130`).

## 5. Memory Data Model

The `nodes` table (`cairn/vault.py:381-407`) holds id, session, kind, tool,
query, output preview, parent, agent id, model, role, speaker, tier, status,
flagged, trust, timestamp, tags, episodic text, embedding, importance,
stability and last injection time, and the gist. Migrations add a topic
community, map coordinates, token counts and tool calls
(`cairn/vault.py:1012-1061`).

**What can change.** `_node_guard_sql` lists the mutable columns: status,
flagged, embedding, tier, gist, importance, stability, last injection,
community and coordinates. Every other column, present or added later, is
frozen. Within the mutable set the trigger admits a one-way void, a one-way
flag, a first embedding, a tier change, scheduling and a first gist
(`cairn/vault.py:599-652`). `node_identities` refuses a second row with a used
rowid or id, so `INSERT OR REPLACE` cannot swap a node
(`cairn/vault.py:662-726`).

**Scope.** `sessions.account` is a label resolved per session from
`CAIRN_ACCOUNT`, a channel prefix map, the Claude Desktop session folder, the
client's login file or a handle in `me.json`. A proven label is marked locked
and a guess is not (`cairn/vault.py:135-190`). No node carries a scope column.
Projects are tags, derived from `CAIRN_PROJECT` or the folder name
(`cairn/mcp_server.py:603-605`).

**Time.** One `timestamp` per node. Distilled claims are stamped with the
source session's start rather than the write time (`cairn/distill.py:93-97`,
`:124-125`).

**Provenance.** `model` is the client label for MCP writes and the distiller
name for claims, `agent_role` is `curator` for consolidation and distillation,
and `speaker` separates user from agent turns (`cairn/mcp_server.py:570`,
`cairn/consolidate.py:219-229`, `cairn/distill.py:113-123`).

**Set-aside state.** `archived`, `snoozed` and `spark_dismissed` remove a node
from the human dashboard and leave it active for the agent
(`cairn/vault.py:441-458`, `:1909-1913`).

## 6. Retrieval Mechanics

**Scoring.** `query_episodic` scores each active embedded node as a weighted sum
of cosine, recency, keyword coverage and importance. A query with a temporal cue
such as *latest* or *status* uses 0.45, 0.25, 0.15 and 0.15; any other uses
0.50, 0.05, 0.25 and 0.20, with recency decaying at 0.07 a day
(`cairn/vault.py:2187-2218`). Keyword coverage is the share of query words of
four or more letters found in the text (`cairn/vault.py:2203-2213`). The
vectorised path computes the same formula through `EmbeddingIndex`
(`cairn/vault.py:2315-2345`).

**Fresh union.** Embedding runs at session end and in the nightly sleep, so new
nodes are not in the vector arm. `scoped_hits` adds up to four unembedded rows
from a 256-row lexical scan (`cairn/retrieval_scope.py:31-50`).

**Fetch extras.** Two hops of incoming relations are hydrated, up to eight
targets, so a correction travels with the note it corrects. Up to six strong
semantic neighbours are added under the same scope
(`cairn/retrieve.py:470-503`, `:396-411`). Agent relay messages sort after other
hits unless the query looks like a relay lookup (`cairn/retrieve.py:465-466`,
`cairn/recall_context.py:26-41`).

**Project context.** When the query names one registered project, fetch adds
the project's reviewed evidence and a chronology of six matching notes,
labelled as reviewer claims and *"not membership"*
(`cairn/recall_context.py:123-216`). It is omitted whenever any scope argument
or `as_of` is set (`cairn/recall_context.py:127-130`).

**Hook injection.** The heartbeat ranks active decision-like nodes from other
sessions by days since last shown over stability, times importance. That is
divided by one plus a twenty-fifth of lifetime showings and doubled for hot
tier; three are shown in full and six as gists (`cairn/inject.py:36-37`,
`:296-327`). The drift trigger needs two of the new keywords in a candidate and
stays silent otherwise (`cairn/inject.py:553-558`). None of the four triggers
reads an account (`cairn/inject.py:308-313`, `:374-375`, `:442-443`,
`:529-530`).

**Wander.** `drift_pack` seeds from five search hits and walks semantic edges,
favouring weak ties that cross topic communities (`cairn/retrieve.py:237-300`).

## 7. Write Mechanics

Writes are hot-path and model-free. Each nonempty user and assistant turn is a
node: `_salient` returns true for any nonempty text, and the pleasantry and
harness-prefix filters defined above it are not called
(`cairn/turn_hook.py:52-62`, `:104-110`). Notes are written by agents at the
request of the instruction files the setup installs.

**Deduplication.** `_check_near_duplicate` compares a new decision, open item or
warning with every active node of the same kind by keyword Jaccard and prints a
warning; it never blocks (`cairn/vault.py:1273-1331`, `:1386-1391`). Its
docstring gives the threshold as 0.60 and the code uses 0.45
(`cairn/vault.py:1279`, `:1326`).

**Consolidation.** The nightly pass clusters active embedded meaning nodes at
cosine 0.65 and keeps clusters of three or more spanning two sessions
(`cairn/consolidate.py:60-62`, `:163-171`, `:187`). It writes one insight or
procedure node whose text is the medoid's query and whose preview lists each
member's gist (`cairn/consolidate.py:204-229`). Members gain stability and drop
from warm to cold (`cairn/consolidate.py:233-243`).

**Distillation.** `distill.EXTRACT_PROMPT` asks the connected agent for claims
with a kind, keywords, entities, evidence ids and a stance of asserted,
rejected, open or superseded. `write_claims` stores each as a node and the
stance as a `stance:` tag (`cairn/distill.py:39-56`, `:99-131`). The agent drives
it through `cairn.backfill.ingest` (`cairn/backfill.py:271-274`).

**Correction.** A note can supersede another only through the CLI; through MCP a
note can only annotate with `corrects`. Annotation leaves the old note active
and ranked, with *"corrected by"* beside it in fetch (`cairn/retrieve.py:619-626`).

### Operational cost

A Stop hook writes rows with no model call under a 15-second hook timeout. A
note reaches `cairn_logs` and `cairn_read` at once and `cairn_fetch` through the
lexical union. `cairn_search` sees it only after `SessionEnd` or the nightly
sleep embeds it (`cairn/stop_hook.py:64-77`). Consolidation clusters every
active embedded meaning node pairwise each night, which grows with the square
of the store (`cairn/consolidate.py:98-126`). Edges are deleted and rebuilt from
all active nodes on each run (`cairn/edges.py:270-320`). The heartbeat adds at
most three full nodes and six gists every 25 tool calls. It drops to hot tier
only once warm blocks sent pass a limit scaled to the model's context window
(`cairn/inject.py:73-81`, `:251`, `:273`). It is appended as
`additionalContext` after a tool result, behind the cached prefix.

## 8. Agent Integration

The MCP surface is nine tools: `cairn_fetch`, `cairn_wander`, `cairn_search`,
`cairn_note`, `cairn_orient`, `cairn_recent`, `cairn_read`, `cairn_logs` and
`cairn_project_review`, with `cairn_drift` dispatched as an unlisted alias
(`cairn/mcp_server.py:53-226`, `:940`, `:954-965`). There is no void or
supersede tool. The CLI has both, and the instruction block written into
`AGENTS.md`, `GEMINI.md` and `.cursorrules` tells agents to work through the
CLI, so an agent with a shell holds every verb.

`cairn_orient` returns the live `PAGE_ONE` summary with counts scoped to the
session's account, sleep and capture health, the last audit report and the
newest `PROTOCOL.md` (`cairn/mcp_server.py:656-724`). `cairn_read` returns
voided nodes by id with a banner, on purpose (`cairn/mcp_server.py:757-763`).

`cairn_project_review` lets the agent list emerging tag families, fetch their
evidence, and record a review with an optional project nomination
(`cairn/mcp_server.py:923-938`, `cairn/project_review.py:113-200`).

Adapting the design to another agent means writing a transcript reader and a
hook; the vault and the MCP server do not depend on Claude Code.

## 9. Reliability, Safety, and Trust

`SECURITY.md` describes a local-first vault with no account or telemetry and
asks for private reports through GitHub's advisory form or e-mail. It puts the
dashboard, the hooks and the MCP server in scope and attacks needing prior
control of the machine out of it.

**`audit_log`: awarded.** Content rows cannot be updated or deleted, which the
triggers enforce for every column outside the mutable set
(`cairn/vault.py:599-662`). The one change to whether a memory counts is `void`.
`Vault.void` writes a `void_audit` node naming the target, the code path, the
time and a declared provenance, in the same transaction
(`cairn/vault.py:1480-1503`). Its docstring names the two other void paths. The
CLI supersede writes its successor, tagged `supersedes:<id>`, atomically with
the void (`cairn/__main__.py:185`, `:213-246`). The backfill reset writes one
bulk audit node per reset (`cairn/backfill.py:235-266`). The limit is that
`flag`, tier changes and stability are unlogged (`cairn/vault.py:1606-1629`,
`:1658-1677`, `:1685-1718`). Provenance in the audit is a declaration, as each
audit node's text says.

**`negative_eval`: awarded.** See [section 10](#10-tests-evals-and-benchmarks).

**`trust_state`: withheld.** Status has two values, and `void` covers a wrong
note, a finished task, a stale file chunk and a replaced claim alike. The
`trust` column only lowers importance when negative, and no writer sets it
negative (`cairn/vault.py:1266-1268`). The nearest thing to an epistemic state
is a distilled claim's `stance:rejected` or `stance:superseded` tag. It is read
only by lists that hide machine tags from display, so a rejected claim is
retrieved and injected like an asserted one (`cairn/distill.py:107-110`,
`cairn/book.py:88`, `cairn/garden.py:194`).

**`tombstone`: withheld.** A void is keyed on the node id. A restatement of the
voided text, by a note or a later turn, is a new active node, and the
near-duplicate check compares only active nodes and only warns
(`cairn/vault.py:1308-1311`).

**`bitemporal`: withheld.** Each node has one `timestamp`. `as_of` in
`scope_clause` cuts on that column, so it answers what had been written by a
date (`cairn/retrieval_scope.py:6-20`).

**`scope_enforced`: withheld.** When the caller names an account, `fetch_pack`
applies the predicate to semantic and lexical hits, relation hydration and
graph neighbours, and drops project context (`cairn/retrieval_scope.py:6-50`,
`cairn/retrieve.py:463-503`, `cairn/recall_context.py:127-130`). The caller is
the model, the argument is optional on `cairn_fetch`, and the CLI `fetch`
cannot pass it (`cairn/__main__.py:1101-1122`). Search, recent, logs, wander and
all four injection triggers read the whole vault (`cairn/mcp_server.py:542-552`).
One vault across accounts is the design. [Gnosys](../gnosys/) carries the mark
on an opt-in predicate of this shape. Here one of nine tools takes the argument
and no automatic path does, the reading under which [memhole](../memhole/) was
refused.

**`human_review`: withheld.** The project registry is the only queue. An agent
can nominate a project through `cairn_project_review`, and a person blesses,
passes or archives it in Garden (`cairn/registry.py:85-133`,
`cairn/garden.py:1449-1466`). The queue holds nothing back: fetch's project
context accepts `proposed` rows exactly as it accepts `blessed` ones
(`cairn/recall_context.py:144`). The Garden route passes `by="human"` as a
literal, and the dashboard admits any local request that sends no `Origin`
header (`cairn/dashboard.py:255-263`). A registry row describes a project and
not a memory, so it would not be the mark's subject even with a gate.

**What a void leaves behind.** The text, gist and embedding of a voided node
stay on disk, and the scrubber's own header says a secret written once
*"lives forever"* (`cairn/redact.py:1-5`). The consolidation pass copies the
medoid's query and each member's gist into a new active node. `Vault.void`
touches only its target, so voiding a member leaves its words in the insight at
warm tier (`cairn/consolidate.py:204-229`, `cairn/vault.py:1480-1483`).
`drift_pack` resolves ranked neighbours regardless of status and labels voided
ones *"retired"*. Edges are rebuilt from active nodes only, so a voided node
stays reachable through wander until the next sleep
(`cairn/retrieve.py:306-318`, `:372-379`, `cairn/edges.py:270-279`).

**Injection.** Hook injection writes `last_injected` and an attention-ledger row
for every surfaced node (`cairn/inject.py:189-212`). The module header says
there are *"no DB writes during injection"* (`cairn/inject.py:24`); the code
writes both.

**Concurrency.** Hooks, the MCP server and the dashboard each open the same WAL
file. Supersede and relation writes re-check their targets inside the write
transaction, and `set_tier_auto` conditions its update on the tier it read
(`cairn/__main__.py:213-240`, `cairn/vault.py:1658-1677`).

## 10. Tests, Evals, and Benchmarks

I read the test files statically. Nothing was installed, built or run, so no
test is claimed to pass.

There are 1,087 `test_` functions in 90 files under `tests/`. `ci.yml` runs
`pytest tests` on Windows and Ubuntu with Python 3.11 and 3.12, in a temporary
home, offline, with pinned test dependencies (`.github/workflows/ci.yml:17-63`).
`test_deep.py` and `test_multi_agent.py` at the root are scripts with their own
pass counters. `eval_rotation.py` and `eval_scale.py` are a placement simulation
and a timing script. CI runs none of the four.

**Negative retrieval assertions.** `tests/test_recall_context.py` seeds account
A notes, account B notes, a project review and a registry proposal
(`tests/test_recall_context.py:15-27`).

- `test_explicit_scopes_do_not_expose_global_review` fetches under
  `account='B'`. It asserts that the account B note is present and that the
  account A note and the reviewer's name are absent
  (`tests/test_recall_context.py:81-88`).
- `test_historical_scope_hides_future_evidence_and_registry` fetches with an
  `as_of` on day 2 and asserts that the day-3 note and the proposal are absent
  and the day-2 note present (`tests/test_recall_context.py:90-93`).
- `test_caller_is_not_retrieval_scope_and_receipts_include_context` shows the
  account A note in an unscoped fetch, which keeps the first case from passing
  on an empty pack (`tests/test_recall_context.py:95-97`).
- `test_allowed_mask_applies_before_semantic_and_fallback_limits` asserts that
  `query_episodic` with an allowed set returns exactly that id on the fallback,
  the vector and the pure-Python paths (`tests/test_recall_context.py:129-140`).

The fixture replaces `query_episodic` with a lambda that returns the first `k`
non-void rows by id and ignores the allowed set. The first three cases
therefore test the post-filter in `scoped_hits` and the lexical union, not
ranking (`tests/test_recall_context.py:18`, `cairn/retrieval_scope.py:28-31`).

**Audit and immutability.** `tests/test_void_audit.py` asserts one audit node per
void, none for a no-op, a rollback of the void when the audit write raises, an
immutable audit node, a bulk audit for the backfill reset and an atomic Garden
done and undo (`tests/test_void_audit.py:45-210`).
`tests/test_supersede_zero_mutation.py` covers missing and void targets, the
guarded update and a two-connection race
(`tests/test_supersede_zero_mutation.py:68-260`).

**What is missing.** No committed case asserts that a voided node is absent
from `cairn_search` or hook injection, and none voids a member and checks its
consolidated insight. No retrieval quality benchmark is committed.
`eval_rotation.py` models a U-shaped attention curve and says it *"measures
placement fairness, not live model recall"* (`eval_rotation.py:14-15`).

## 11. For Your Own Build

### Steal

- **Immutability in the database.** A `BEFORE UPDATE` trigger that freezes every
  column outside a named mutable set, new columns included, plus an identity
  table that defeats `INSERT OR REPLACE`, makes the append-only claim hold
  against code that forgets it (`cairn/vault.py:599-726`).
- **The audit in the mutation's transaction.** Write the audit row with the
  change and roll the change back if the audit fails
  (`cairn/vault.py:1480-1503`).
- **One write gate that fails closed.** Scrub every text field in the single
  insert path, and store a suppression marker when the scrubber cannot load
  (`cairn/vault.py:1346-1381`).
- **Exposure damping.** Divide a node's due pressure by its lifetime showings
  so a few early nodes cannot hold the injection slots
  (`cairn/inject.py:296-313`).
- **A relation is a claim.** Render corrections and conflicts as labelled
  claims beside the note rather than as overrides
  (`cairn/retrieve.py:604-626`).

### Avoid

- **Append-only without erasure.** If a store can never delete, a secret or a
  regretted note can only be hidden. Plan the erasure path before the triggers.
- **Copies that do not follow a retirement.** A summary that quotes its
  members needs to be voided or rebuilt when a member is.
- **One state meaning four things.** `void` for *wrong*, *done*, *stale* and
  *replaced* leaves nothing to filter on when only *wrong* matters.
- **A stance nobody reads.** A `rejected` stance stored as a tag and consulted
  only by display code looks like a trust state and is not one.

### Fit

Fits one developer who wants every coding agent on a machine to share one
lossless record and accepts that nothing ever leaves it. The licence fits the
same reader: one person's work, or noncommercial use. It does not fit a team
rollout by a business without a commercial licence, a deployment where accounts
must be kept apart, or anyone who must be able to delete what was captured.

## 12. Open Questions

- How large the vault grows per month of captured turns, and when the nightly
  pairwise clustering and full edge rebuild stop fitting in a night.
- Whether the Codex and Antigravity readers preserve the same one-row-per-entry
  identity as the Claude Code sweep. They were read only by their headers.
- What the Workspace bundle reads from the vault and whether its account and
  project binding is applied on every read. It was not read.
- Whether anything in practice writes a negative `trust`. No writer was found.

## Appendix: File Index

| Path | Lines | Role |
| --- | --- | --- |
| `cairn/vault.py` | 2,455 | schema, triggers, write gate, void, tiers, `query_episodic` |
| `cairn/mcp_server.py` | 1,119 | the nine MCP tools |
| `cairn/__main__.py` | 3,639 | CLI: note, void, supersede, sleep, hook setup |
| `cairn/retrieve.py` | 630 | `fetch_pack`, `drift_pack` |
| `cairn/retrieval_scope.py` | 50 | scope clause, fresh lexical union |
| `cairn/recall_context.py` | 270 | project context in fetch |
| `cairn/inject.py` | 639 | hook injection triggers |
| `cairn/consolidate.py` | 253 | nightly clustering into insights |
| `cairn/distill.py` | 131 | claim prompt and writer |
| `cairn/backfill.py` | 312 | agent-driven distillation, reset |
| `cairn/compile.py` | 625 | `PROTOCOL.md`, stability credit |
| `cairn/schedule.py` | 319 | golden-angle placement, cold demotion |
| `cairn/edges.py` | 886 | edge graph and communities |
| `cairn/audit.py` | 226 | nightly structural audit |
| `cairn/registry.py` | 234 | project registry ledger |
| `cairn/redact.py` | 407 | secret scrubber |
| `cairn/turn_hook.py`, `stop_hook.py`, `prompt_hook.py` | 1,023, 128, 30 | Claude Code hooks |
| `cairn/garden.py`, `dashboard.py` | 7,063, 4,473 | Garden routes and the origin guard, read in part |
| `tests/test_recall_context.py`, `test_void_audit.py`, `test_supersede_zero_mutation.py` | 166, 234, 266 | tests read |

Read in part or by header: `cairn/project_review.py`, `cairn/pending.py`,
`cairn/book.py`, `cairn/index.py`, `cairn/backends/embed.py`, `cairn/capture.py`,
`cairn/importer.py`, `cairn/codex_*.py`, `cairn/antigravity_hook.py`,
`cairn/workspace_host.py`, `tests/test_mcp_read.py`,
`tests/test_relation_annotations.py`, `tests/test_orient_scope.py`. Not read:
the Workspace bundle under `cairn/assets/workspace/1.5.0` beyond
`m2d_memory.py`, `cairn/accounts.py`, the dashboard and Garden JavaScript,
`install.ps1` and `install.sh`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root.

- `git rev-parse 'v0.4.4^{commit}'` resolves to `d9188ac`; `git diff --stat d9188ac 29e3bac` — one file, `README.md`, 3 insertions and 3 deletions.
- `git grep -n -E "UPDATE nodes" -- cairn ':!cairn/assets'` — the lines that set `status='void'` are `cairn/vault.py:1482`, `cairn/__main__.py:224` and `cairn/backfill.py:242`, `:246`; the rest set embedding, community, coordinates, last injection, importance, gist, flag, tier or stability.
- `git grep -n -i -E 'tombstone|denylist|blocklist|never_again|rejected_value|forget' -- cairn ':!cairn/assets'` — no value-keyed record; the hits are tag-display lists and comments. Control: `git grep -c -E "status='void'" -- cairn/vault.py` — 1.
- `git grep -n -F 'stance:' -- cairn ':!cairn/assets'` — the writer at `cairn/distill.py:109` and machine-tag prefix lists in `book.py`, `garden.py` and `dashboard.py`; no read filters on it.
- `git grep -n -E 'trust *[<>=!]|\.trust|"trust"|trust=' -- cairn ':!cairn/assets'` — the importance rule at `cairn/vault.py:1267`, the insert, and unrelated `trust` keys in `work_status.py` and `garden.py`.
- `git grep -n -i -E 'valid_from|valid_to|valid_at|valid_until|event_time|bitemporal|invalid_at|effective_(from|at)|applies-after' -- cairn ':!cairn/assets'` — `event_time` in the Codex readers is the message time written as the node `timestamp`; `applies-after` is a relation tag; no validity column.
- `git grep -n -E 'fetch_pack\(' -- cairn ':!cairn/assets'` — two callers, `cairn/mcp_server.py:520` with an account and `cairn/__main__.py:1121` without.
- `git grep -n -E 'registry\.act\(|[^_a-z]act\(|isatty' -- cairn ':!cairn/assets'` — `act` is called at `cairn/garden.py:1466` only; the two `isatty` checks at `cairn/__main__.py:1612` and `:3064` are outside the review paths.
- `git grep -n -E '_PLEASANTRY|_HARNESS_USER' -- . ':!cairn/assets'` — the two definitions at `cairn/turn_hook.py:52` and `:62`, no use. Control: `grep -c '_salient(' cairn/turn_hook.py` — 4.
- `git grep -n -i -E 'arxiv|bibtex|@article|@inproceedings|doi\.org|CITATION' -- . ':!cairn/assets'` — arXiv ids appear only in comments citing other work, `eval_rotation.py:8` and `cairn/inject.py:42`; no project paper. Control: `grep -c -i 'patent' NOTICE` — 1.
- `git grep -c -E '^[[:space:]]*def test_' -- 'tests/*.py'` — 1,087 in 90 files; the same pattern over `test_deep.py` and `test_multi_agent.py` matches nothing.

## History

**2026-12-19** — [`29e3bac8670d5e6571860ec54d88bcd37e60ec2e`](https://github.com/CairnRemembers/cairn/commit/29e3bac8670d5e6571860ec54d88bcd37e60ec2e) — first report, at the commit dated 11 December 2026: the `v0.4.4` tag plus one README commit, checked by diff. Two marks, `audit_log` and `negative_eval`; `scope_enforced` and `human_review` are withheld with the reasons in [section 9](#9-reliability-safety-and-trust). Screened before reading: two auto-run surfaces, `.cursorrules` and `server.json` launching a `uvx` package, one unpinned `pyproject.toml`, and three files addressed to agents, read as data. Read only; nothing installed, built or run.

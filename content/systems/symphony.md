---
title: "Symphony"
eyebrow: "A local-mesh coding harness whose agent keeps per-workspace notes it may also delete"
description: "A Rust local-mesh coding harness whose agent saves key-addressed notes per workspace in SQLite and gets the six newest injected into every run."
root: ../..
page_kind: system
source_name: "Knoir-0/symphony"
source_url: https://github.com/Knoir-0/symphony
archive_name: "Knoir-0--symphony"
revision: dd1d63820f975d6d555ae5edb8f8d9ebfaf4dc48
revision_url: https://github.com/Knoir-0/symphony/commit/dd1d63820f975d6d555ae5edb8f8d9ebfaf4dc48
analyzed_at: 2026-12-16
licence: "MIT OR Apache-2.0 at the user's option, in LICENSE-MIT and LICENSE-APACHE, agreeing with the workspace Cargo.toml and package.json; no rider"
size: "73,606 lines of Rust in 91 files across eight crates and the Tauri shell, plus 20,724 lines of TypeScript in 42 files under apps/symphony-app/src; the memory is store/skills.rs (250 lines), three tool handlers in agent_loop/tool_dispatch.rs and eight lines of agent_loop/mod.rs"
activity: "70 commits by one author, Knoir-0, from 8 to 16 December 2026; version 0.1.0"
tests: "178 Rust test attributes in 24 files; one test touches the memory, a positive save-and-list in agent_loop/tests.rs; not run for this report"
capabilities: "scope_enforced"
capability_evidence:
  scope_enforced: "workspace_memories, the agent's note table | crates/symphony-core/src/store/skills.rs:132-143, crates/symphony-orchestrator/src/agent_loop/mod.rs:476-483, crates/symphony-orchestrator/src/agent_loop/tool_dispatch.rs:423-430 | list_workspace_memories applies WHERE workspace_id = ?1 in SQL before the optional substring match, on the system-prompt injection, on recall_memory and on the daemon and Tauri list routes. The id comes from AgentLoopConfig.workspace, which the harness fills from the goal's registered workspace (crates/symphony-mesh/src/agent_chat.rs:1056-1074, crates/symphony-orchestrator/src/engine/pipeline.rs:695-709); no memory tool takes a workspace argument (crates/symphony-skills/src/registry.rs:661-709). Limits: the loopback HTTP route lists by the workspace in its path with no authentication, deleting by id ignores the path's workspace, and the boundary is also per device, because memories are never replicated | none"
stack_storage: "sqlite"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A workspace memory note: a short key, free text content and optional tags, written by the agent as a convention, architecture note or gotcha for later runs in the same registered workspace"
  storage: "The workspace_memories table in the node's own symphony.db (SQLite, WAL), unique on workspace_id and key, cascading on workspace deletion; one id and an updated_at per row"
  retrieval: "Two paths, both scoped to the workspace: the six notes with the newest updated_at are written into the system prompt at the start of every agent loop, and recall_memory returns every note whose key, content or tags contain the query as a case-insensitive substring"
  write: "The agent's save_memory tool upserts on workspace and key, last writer wins, synchronously inside the tool call; no extraction, no deduplication beyond the key, no model in the write path"
  update_delete: "save_memory overwrites a key in place; the agent's delete_memory removes a row by key; the daemon's loopback DELETE route and a Tauri command remove one by id; removing the workspace or unpairing its owner cascades. No history, no tombstone"
  scoping: "workspace_id from the harness's loop configuration, applied in SQL on every read; per device as well, since the mesh replicates chats and workspace records but not memories"
  integration: "Three built-in agent tools, save_memory, recall_memory and delete_memory, offered to every role and withheld from Plan mode except recall; automatic injection into the system prompt; a list and delete pair on the daemon HTTP API and Tauri, which the shipped frontend never calls"
  background: "None"
  trust: "None. A note carries no status, source or author, and any agent run in the workspace may overwrite or delete any note"
  strengths: "A scope key the model never supplies; recall offered even in read-only Plan mode while writes are withheld there; a tool-level permission check that refuses a call the role was not offered"
  risks: "Agent-written notes reach every later system prompt in the workspace with no review and no provenance; the agent deletes as freely as it writes; a deleted note survives in tool_invocations.arguments_json, which replicates to every paired device; the loopback API carries no authentication and answers any origin; one positive test"
---

## 1. Executive Summary

Symphony is a Rust agentic code harness that spreads LLM inference across a
user's own Macs, Linux machines and Android phones over an mTLS mesh, with a
Tauri app and a headless daemon. Its memory is small: one SQLite table of
agent-written notes per registered workspace, keyed by a short name. The agent
writes and deletes them with two tools, and every later run in that workspace
starts with the six newest in its system prompt. What is notable is the scope:
the workspace id comes from the harness, never from the model. What is weak is
everything else around a note. It has no source, status or history. The agent
that is told to save conventions may also delete them. A deleted note's text
survives in the tool-call log, which travels to every paired device.

The rest of what persists is orchestration state. Chats and their messages,
task graphs, leases, runs, tool-call traces and a `domain_events` log are
stored and replicated so any device can follow a running goal. None of it is
recalled into a later run as knowledge, except a chat's own messages when that
chat continues. The report reads the note table as the memory and places the
rest on the other side of the line in [section 5](#5-memory-data-model).

**Licence.** MIT or Apache-2.0 at the user's option. Both texts are the
standard ones with "Symphony Contributors" as copyright holder, and the
workspace `Cargo.toml` and `apps/symphony-app/package.json` say
`MIT OR Apache-2.0`. The README's tree lists `third_party/llama.cpp` as
vendored source; it is gitignored (`.gitignore:34`) and cloned at build time
from upstream at tag `v1.1.1` by `scripts/build-android-arm64.sh:109-115`, so
its terms are llama.cpp's and are not in this tree.

## 2. Mental Model

A memory is a note an agent chose to keep: `key`, `content`, `tags`, scoped to
one workspace (`crates/symphony-core/src/domain.rs:1287-1296`). The tool
description frames it as *"an important workspace convention, architecture
note, or gotcha"* (`crates/symphony-skills/src/registry.rs:661-678`). It is
ground truth on arrival: nothing extracts it, checks it, or marks it doubtful.

The state machine has one live state. A note exists, or it does not.

- **Born** when an agent calls `save_memory(key, content, tags)`. The store
  upserts on `(workspace_id, key)` (`crates/symphony-core/src/store/skills.rs:94-130`).
- **Changed** when any later call uses the same key. Content, tags and
  `updated_at` are overwritten; the old text is gone from the table.
- **Dead** by one of four routes, all hard deletes: the agent's
  `delete_memory(key)`, whose description invites it to remove *"an outdated
  or incorrect workspace memory note"* (`registry.rs:694-709`); the daemon's
  `DELETE /v1/workspaces/{workspace_id}/memories/{memory_id}`; the matching
  Tauri command; or a cascade when the workspace row goes.

Control is the agent's. Every role is offered all three tools, and the only
restriction is Plan mode, where the read-only filter withholds the two writers
and keeps `recall_memory` (`crates/symphony-skills/src/registry.rs:127-129`).
A person can delete a single note only by calling the daemon or Tauri directly: the
frontend defines `listWorkspaceMemories` and `deleteWorkspaceMemory`
(`apps/symphony-app/src/api/skills.ts:155-186`) and no component calls either.

```mermaid
%% caption: A Symphony workspace note is written, overwritten and deleted by the agent, read back into every later run's system prompt, and leaves its text in a tool-call log that replicates to paired devices
flowchart TD
  save["save_memory<br/>key, content, tags"]
  save --> up{"Same workspace<br/>and key exists?"}
  up -->|"no"| row["workspace_memories row<br/>this node's symphony.db"]
  up -->|"yes"| over["Content and tags<br/>overwritten in place"]
  over --> row
  row --> inject["Next run_agent_loop:<br/>6 newest by updated_at<br/>into system prompt"]
  inject ~~~ recall
  row --> recall["recall_memory query:<br/>substring over key,<br/>content and tags"]
  recall ~~~ del
  del["delete_memory key<br/>any role but Plan"] --> gone["Row deleted,<br/>no record kept"]
  http["Loopback DELETE by id,<br/>no auth, any origin"] --> gone
  ws["Workspace removed<br/>or owner unpaired"] -->|"ON DELETE CASCADE"| gone
  save -.-> trace["tool_invocations row:<br/>full arguments_json"]
  trace --> peers["Goal bundle sync<br/>to every paired device"]
```

## 3. Architecture

Eight crates and a Tauri v2 app. `symphony-core` holds the domain types, the
SQLite store and the mTLS certificate authority. `symphony-mesh` does mDNS
discovery, pairing, transport and replication between devices.
`symphony-orchestrator` runs the agent loop, conductor election and the task
planner. `symphony-exec` runs file and shell tools inside git worktrees.
`symphony-skills` holds the tool registry, the `SKILL.md` loader and an MCP
client. `symphony-inference` supervises `llama-server` or a JNI llama.cpp build.
`symphony-daemon` serves a loopback HTTP API. The app embeds a runtime of its
own and talks to it through Tauri commands, or to the daemon over HTTP.

Every node keeps one SQLite file, `data/symphony.db` under the user's data
directory (`crates/symphony-core/src/config.rs:88-90`), opened in WAL mode with
foreign keys on (`crates/symphony-core/src/store/mod.rs:68-70`). The schema is
one squashed migration (`crates/symphony-core/src/store/migrations.rs:9-257`).
The note table is one of twenty in the base schema.

### Deployment and ergonomics

The memory needs nothing beyond the process: no model call, no embedding, no
service. Storing a note needs no key. Running the agent that writes one needs a
local GGUF model under `llama-server`, or an external provider configured in
the app. Install is a Rust and Node build, or the platform scripts under
`scripts/`. The store is a plain SQLite table a person can read and edit with
`sqlite3`; the shipped app offers no view of it.

## 4. Essential Implementation Paths

- **Write.** The model emits `save_memory`; `dispatch_single_tool` refuses any
  tool not in the role's filtered set (`crates/symphony-orchestrator/src/agent_loop/tool_dispatch.rs:48-56`),
  trims key and content, refuses either empty, and calls
  `upsert_workspace_memory` with `config.workspace.id` (`:91-133`). The raw
  argument may be up to 128 KiB, the ceiling given to bulk write tools
  (`crates/symphony-inference/src/supervisor.rs:1919-1938`); the store adds
  no cap.
- **Read, automatic.** `run_agent_loop` calls `list_workspace_memories(id,
  None)` once, before the first turn, and appends up to six as
  ``- `key`: content`` under *"Workspace Memory Notes:"* in the system prompt
  (`crates/symphony-orchestrator/src/agent_loop/mod.rs:476-483`). The SQL
  orders by `updated_at DESC` (`crates/symphony-core/src/store/skills.rs:138-143`).
- **Read, on request.** `recall_memory(query)` lists the workspace's notes and
  keeps those whose key, content or a tag contains the lowercased query
  (`skills.rs:158-165`, `tool_dispatch.rs:423-450`). It is dispatched
  concurrently with other read tools (`mod.rs:1015-1017`), and its output is
  capped like any tool result to a share of the context window
  (`crates/symphony-orchestrator/src/agent_loop/background_jobs.rs:1310`,
  `context.rs:773-780`).
- **Delete.** `delete_memory(key)` runs `DELETE … WHERE workspace_id = ?1 AND
  key = ?2` (`tool_dispatch.rs:135-166`, `skills.rs:178-185`). The daemon's
  `handle_delete_workspace_memory` takes `(_workspace_id, memory_id)` and
  deletes by id alone (`crates/symphony-daemon/src/skills_api.rs:256-267`);
  the Tauri command parses the workspace id and discards it
  (`apps/symphony-app/src-tauri/src/commands/skills.rs:216-231`).
- **Call sites.** Two: workspace chat (`crates/symphony-mesh/src/agent_chat.rs:1093-1106`)
  and autonomous goal tasks (`crates/symphony-orchestrator/src/engine/pipeline.rs:718-725`).
  Both pass the node's own store.
- **Trace.** Every finished tool call, memory tools included, is written to
  `tool_invocations` with its full `arguments_json` and an output preview
  capped at 4,000 characters (`background_jobs.rs:1271-1279`,
  `crates/symphony-core/src/store/skills.rs:11-62`).
- **Tests.** One: `multi_turn_react_loop_loads_skill_reads_edits_and_persists_invocations`
  (`crates/symphony-orchestrator/src/agent_loop/tests.rs:200-275`).

## 5. Memory Data Model

```text
workspace_memories
  id            TEXT PRIMARY KEY       uuid v7, fixed at first insert
  workspace_id  TEXT NOT NULL          REFERENCES workspaces(id) ON DELETE CASCADE
  key           TEXT NOT NULL          UNIQUE(workspace_id, key)
  content       TEXT NOT NULL
  tags_json     TEXT NOT NULL DEFAULT '[]'
  updated_at    TEXT NOT NULL          index (workspace_id, updated_at DESC)
```

(`crates/symphony-core/src/store/migrations.rs:159-168`.) There is no
`created_at`, no author, no goal or task id, no status and no validity time.
The upsert's `ON CONFLICT` sets content, tags and `updated_at` and keeps the
stored id (`skills.rs:113-119`), while the returned struct carries a freshly
minted one (`:103-110`). So on an overwrite, `save_memory` tells the model it
saved a note under an id that is not in the table (`tool_dispatch.rs:122-126`).

**The scope is the registered workspace.** A workspace row is owned by a node
and unique on `(owner_node_id, root_path)` (`migrations.rs:19-29`). Peers learn
each other's workspaces from announcements and upsert them locally
(`crates/symphony-mesh/src/peer_sync.rs:733-767`), so one workspace has one id
across the mesh.

**What else persists, and which side of the line it is on.**

- `goals` and `messages` are chats and their turns. A continued chat reloads
  its own messages as history (`crates/symphony-mesh/src/agent_chat.rs:925`),
  and they replicate to every online peer as a `GoalDetailBundle`
  (`peer_sync.rs:203-238`, `crates/symphony-core/src/domain.rs:1158-1168`).
  Session history, not recalled across chats.
- `deleted_goals` is a delete-sync marker keyed on the goal id, written by
  `delete_goal` and checked by `sync_goal_bundle` so a stale peer cannot
  resurrect a deleted chat (`crates/symphony-core/src/store/goals.rs:227-251`,
  `:521-541`). Keyed on a record, about chats.
- `domain_events` is an append-only log of goal, task, message, artifact,
  model, workspace and peer events (`migrations.rs:113-119`). No memory event
  is among its eighteen event types.
- `tool_invocations` records every agent tool call per goal, cascading when
  the goal is deleted (`migrations.rs:146-157`).
- `tasks`, `leases`, `runs`, `artifacts`, `automations`, `automation_runs`
  and `peer_model_profiles` are orchestration and scheduling state.
- `recall_context` archives, added at the pin, live in process memory for one
  loop run (`crates/symphony-orchestrator/src/agent_loop/context.rs:10-24`).
  Context-window management.
- `SKILL.md` playbooks are procedural memory a person writes: built-in, global
  under the data directory, or `<repo>/.symphony/skills/`
  (`crates/symphony-skills/src/loader.rs:80-106`). The agent's file tools
  refuse any path through `.symphony` (`crates/symphony-exec/src/tools.rs:89-95`).

## 6. Retrieval Mechanics

Retrieval is two lists over one predicate. Injection takes the six notes with the
newest `updated_at`, whatever the task. Recall takes the whole query as one
substring, so `"test setup"` does not match a note that says *setup of tests*,
and returns every match with no limit beyond the tool-output cap. There is no
ranking, no tokenisation, no embedding and no model call on the read path.

The cost is predictable. A workspace with seven notes always hides the oldest
from the prompt, and a note that is rewritten to fix a typo jumps ahead of one
that matters more. Each injected note is unbounded: one 128 KiB `save_memory`
argument lands whole in every later system prompt in that workspace.

The block is built once per `run_agent_loop`, so the system prompt is stable
within a run. It is rebuilt at every chat turn, beside auto-matched skills that
already vary with the user's prompt (`mod.rs:441-459`), so a save changes the
next turn's prefix rather than the current one.

## 7. Write Mechanics

Writes happen on the hot path, inside the tool call, synchronously, with one
`INSERT … ON CONFLICT` under the store's mutex. There is no extraction, no
summarisation and no background pass. A note is readable by the next
`recall_memory` in the same run and by the next run's injection.

Deduplication is the key and nothing else. Two notes saying the same thing
under different keys both persist; two different notes under one key leave
the later. Two loops running in the same workspace at once overwrite each other with no
conflict signal. Nothing filters what is saved: text the agent read from a file or a
web page can become a note, and from then on it is part of every system prompt
in the workspace.

Correction is overwrite or delete. The model is told to delete notes it judges
*"outdated or incorrect"*, and nothing stops it re-saving the same text later.

## 8. Agent Integration

The three memory tools sit in the built-in registry with `allowed_roles:
all_roles()` (`registry.rs:661-709`). `tools_for_filter` drops writers when
`read_only` is set, which workspace chat sets in Plan mode, mapping it to the
Researcher role (`agent_chat.rs:1056-1074`). Goal tasks pass the task's own
role and read-only flag (`pipeline.rs:695-709`). The built-in
`codebase-explorer` skill lists `recall_memory` among its tools
(`crates/symphony-skills/src/builtin_skills.rs:12`).

Injection is automatic; the agent is not told to recall before working, and is
not told when to save beyond the tool description. Adapting the mechanism to
another harness is a matter of copying one table and three handlers.

## 9. Reliability, Safety, and Trust

**No provenance on a note.** The row does not say which goal, task, role or
model wrote it. The only link is the `tool_invocations` row for the
`save_memory` call, keyed on the goal, which is deleted when the chat is.

**Deleting a note does not delete its text.** The `save_memory` call's
`arguments_json` keeps the content in full (`skills.rs:28-34`), and a later
`recall_memory` output keeps up to 4,000 characters of every note it
returned. Both are in the goal bundle (`goals.rs:493-517`) and replicate to
every paired device with `INSERT OR IGNORE` (`goals.rs:704-722`). The note
table itself never leaves the node: nothing in `symphony-mesh` names it (see
Recorded searches). So a note deleted on one device is gone from recall there,
and its text sits in chat traces on every other.

**Memory is per device, and the split is reachable.** A chat in a workspace
owned by another node is normally run on the owner
(`crates/symphony-mesh/src/chat_routing.rs:297-320`). When the owner answers
404 to `/mesh/v1/chat/agent`, the loop runs on the requesting node with remote
exec (`agent_chat.rs:1443-1467`), so its notes are read from and written to the
requester's store under the same workspace id. When the owner later drops the
workspace or is unpaired, `prune_peer_workspaces` deletes the local workspace
row and the cascade takes those notes (`crates/symphony-core/src/store/workspaces.rs:144-173`,
`peer_sync.rs:1625-1644`).

**The daemon API has no authentication and answers any origin.** It binds
`127.0.0.1` on port 51741 by default (`crates/symphony-daemon/src/http_api.rs:81-90`,
`crates/symphony-core/src/protocol.rs:22`), mounts `GET /v1/workspaces`,
`GET …/memories` and `DELETE …/memories/{memory_id}` (`http_api.rs:372-375`,
`:501-508`), and a middleware sets `Access-Control-Allow-Origin: *` and allows
`DELETE` on every response, preflight included (`:514-534`). A web page open
in the user's browser can therefore list workspaces, read every note, and
delete them, to the extent the browser's private-network rules let a page
reach loopback. The repository has no `SECURITY.md`, so the finding is stated
here. The same exposure covers the rest of the API, which this report did not
trace.

**Prompt injection becomes permanent.** An instruction the agent reads in a
file or a fetched page, saved as a note, is replayed into every later run in
the workspace, Plan mode included, with no marker that it came from the
model. The agent's delete tool is the only cleanup, and the person has no UI.

## 10. Tests, Evals, and Benchmarks

One test exercises the memory. A scripted model saves a note during a
four-call run, and the test asserts that `list_workspace_memories(ws.id,
Some("math"))` returns one row with key `math-module`
(`crates/symphony-orchestrator/src/agent_loop/tests.rs:200-275`). A second
asserts only that `delete_memory` is registered
(`crates/symphony-skills/src/lib.rs:79`). Nothing tests the upsert overwrite,
delete by key, the read-only refusal of `save_memory`, the six-note
injection, or that a note in one workspace stays out of another.

The nearest negative assertion is on chats:
`deleted_goal_tombstone_blocks_bundle_resurrection` asserts a stale bundle
cannot restore a deleted goal (`crates/symphony-core/src/store/mod.rs:210-226`).
It guards a sync write, not a retrieval, and not the note table.

No paper, benchmark or eval harness is in the tree. I ran nothing.

## 11. For Your Own Build

### Steal

- **Take the scope from the harness, not the tool call.** The memory tools
  have no workspace argument; the loop configuration supplies it, so a model
  cannot ask for another project's notes.
- **Offer recall in read-only modes and withhold the writers there.** A
  planning agent gets the conventions without the means to change them.
- **Refuse a tool call the role was not offered,** at dispatch, with the role
  and mode in the error. A model that invents a tool name gets a refusal it
  can read.

### Avoid

- **Giving the writing agent an unreviewed delete.** A tool described as
  removing *"incorrect"* notes is a correction channel with no record and no
  second actor.
- **Injecting agent-written text into the system prompt with no source and
  no size cap.** Bound each note and the block, and mark where each came from.
- **Logging full tool arguments in a replicated trace when one of the tools
  writes memory.** The log outlives the delete and spreads further than the
  store.
- **An unauthenticated loopback API with a wildcard CORS header.** Loopback is
  not a trust boundary against the browser on the same machine.

### Fit

The note table suits one developer running Symphony on their own devices, who
wants an agent to remember a test command or a module layout and does not
mind finding a stale note by opening the database. It is a feature of a
harness, not a memory system, and its weight is in the mesh and the agent
loop. Anyone who needs to know why the agent believes something, to keep a
correction from being undone, or to share memories across devices should take
only the scoping idea.

## 12. Open Questions

- Is the frontend's unused `listWorkspaceMemories` and `deleteWorkspaceMemory`
  pair waiting for a view, or left from one that was removed?
- Should notes follow the workspace across the mesh, as chats and workspace
  records do, or stay with the device that wrote them?
- Does the daemon's wildcard CORS header serve a browser build of the app, and
  could it be narrowed to that origin with a token?
- Should `save_memory` return the stored id on overwrite?

## Appendix: File Index

- **Storage and schema:** `crates/symphony-core/src/store/migrations.rs`,
  `crates/symphony-core/src/store/skills.rs` (`upsert_workspace_memory`,
  `list_workspace_memories`, `delete_workspace_memory`,
  `delete_workspace_memory_by_key`, `record_tool_invocation`),
  `crates/symphony-core/src/domain.rs` (`WorkspaceMemory`, `GoalDetailBundle`).
- **Agent tools and dispatch:** `crates/symphony-skills/src/registry.rs`
  (`save_memory`, `recall_memory`, `delete_memory`, `tools_for_filter`),
  `crates/symphony-orchestrator/src/agent_loop/tool_dispatch.rs`
  (`dispatch_single_tool`, `execute_recall_memory`).
- **Context assembly:** `crates/symphony-orchestrator/src/agent_loop/mod.rs`
  (`run_agent_loop`), `crates/symphony-orchestrator/src/agent_loop/context.rs`.
- **Call sites:** `crates/symphony-mesh/src/agent_chat.rs`
  (`run_workspace_agent_turn_on_node`, `run_remote_workspace_agent_turn`),
  `crates/symphony-mesh/src/chat_routing.rs`,
  `crates/symphony-orchestrator/src/engine/pipeline.rs`.
- **Replication:** `crates/symphony-mesh/src/peer_sync.rs`,
  `crates/symphony-core/src/store/goals.rs`,
  `crates/symphony-core/src/store/workspaces.rs`.
- **API and UI:** `crates/symphony-daemon/src/http_api.rs`,
  `crates/symphony-daemon/src/skills_api.rs`,
  `apps/symphony-app/src-tauri/src/commands/skills.rs`,
  `apps/symphony-app/src/api/skills.ts`.
- **Tests:** `crates/symphony-orchestrator/src/agent_loop/tests.rs`,
  `crates/symphony-core/src/store/mod.rs`, `crates/symphony-skills/src/lib.rs`.

### Recorded searches

Run with `/usr/bin/git grep` in the checkout at the pin, from the tree root.
Each was paired with a control the same pattern ought to match.

- `git grep -n -E '"memory\.' -- crates` — no match; control `git grep -c '"goal.deleted"' -- crates` — 1 in `goals.rs`.
- `git grep -n -i -E 'workspace_memor|WorkspaceMemory' -- crates/symphony-mesh` — no match; control `git grep -c 'GoalDetailBundle' -- crates/symphony-mesh` — six files.
- `git grep -n -E 'listWorkspaceMemories|deleteWorkspaceMemory'` — the two definitions in `apps/symphony-app/src/api/skills.ts` only; control `git grep -n 'listSkills'` — `App.tsx:42`, `:940` and `SkillsView.tsx`.
- `git grep -n -i -E 'tombstone|suppress' -- crates` — `deleted_goals` in `goals.rs` and its test, and idle, inference and parser hits; nothing on the note table.
- `git grep -n -i -E 'status|state|verified|confidence' -- crates/symphony-core/src/store/skills.rs` — no match; control `git grep -c -i 'status' -- crates/symphony-core/src/store/goals.rs` — 27.
- `git grep -n -E 'save_memory|delete_memory|recall_memory|list_workspace_memories|delete_workspace_memory' -- 'crates/*/src/tests.rs' 'crates/*/src/*/tests.rs' 'crates/symphony-skills/src/lib.rs' 'crates/symphony-core/src/store/mod.rs' 'crates/symphony-core/src/lib.rs' 'crates/symphony-daemon/src/tests.rs'` — `agent_loop/tests.rs:175`, `:271` and `symphony-skills/src/lib.rs:79` only.
- `git grep -n -i -E 'embedding|cosine|fts5|bm25' -- crates apps` — provider model-list filters and model-architecture comments only; control `git grep -c -i sqlite -- crates/symphony-core/src/store/mod.rs` — 8.
- `git grep -n -i -E 'authorization|bearer' -- crates/symphony-daemon` — the CORS allow-headers string at `http_api.rs:531` only; control `git grep -c -i mtls -- crates/symphony-mesh/src/transport.rs` — 17.
- `git grep -n -i -E 'arxiv|bibtex|doi\.org|CITATION'` — no match; control `git grep -c -i license -- README.md` — 5.
- `git ls-files | grep -c -i security` — 0; control `git ls-files | grep -c -i readme` — 1.

## History

**2026-12-16** — [`dd1d63820f975d6d555ae5edb8f8d9ebfaf4dc48`](https://github.com/Knoir-0/symphony/commit/dd1d63820f975d6d555ae5edb8f8d9ebfaf4dc48) — first report, at `dd1d638` (*Add recallable archives for compacted tool output*, the head of `main`, dated 16 December 2026), read at the maintainer's request. One mark, `scope_enforced`, on the note table ([section 5](#5-memory-data-model)). Screened before reading: no auto-run surface, six manifests inside the seven-day cooldown (`Cargo.lock` and five `Cargo.toml` files), one build-time execution point (`apps/symphony-app/src-tauri/build.rs`) and one unpinned surface (`apps/symphony-app/package.json`, 14 floating ranges with a lockfile). Read only, with `git grep` and `sed`; nothing installed, built or run.

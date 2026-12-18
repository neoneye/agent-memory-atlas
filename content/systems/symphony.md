---
title: "Symphony"
eyebrow: "A local-mesh coding harness whose agent keeps per-chat and per-workspace notes it may also delete"
description: "A Rust local-mesh coding harness whose agent saves key-addressed notes per chat or workspace in SQLite, the newest injected into every run."
root: ../..
page_kind: system
source_name: "Knoir-0/symphony"
source_url: https://github.com/Knoir-0/symphony
archive_name: "Knoir-0--symphony"
revision: 112054cdbc6e0d9582c10ac58d1f63fdcf8a1e4e
revision_url: https://github.com/Knoir-0/symphony/commit/112054cdbc6e0d9582c10ac58d1f63fdcf8a1e4e
analyzed_at: 2026-12-18
licence: "MIT OR Apache-2.0 at the user's option, in LICENSE-MIT and LICENSE-APACHE, agreeing with the workspace Cargo.toml and package.json; no rider"
size: "74,765 lines of Rust in 91 files across eight crates and the Tauri shell, plus 22,228 lines of TypeScript in 44 files under apps/symphony-app/src; the memory is store/skills.rs (451 lines, two tests among them), three tool handlers in agent_loop/tool_dispatch.rs, seventeen lines of agent_loop/mod.rs and a memory manager in the app"
activity: "75 commits by one author, Knoir-0, from 8 to 17 December 2026; version 0.1.0"
tests: "183 Rust test attributes in 25 files; five touch the memory and all are positive: three in agent_loop/tests.rs and two store tests in store/skills.rs; none asserts that a note stays out of another chat or workspace; not run for this report"
capabilities: "scope_enforced"
capability_evidence:
  scope_enforced: "workspace_memories and conversation_memories, the agent's two note tables | crates/symphony-core/src/store/skills.rs:132-143,:234-245, crates/symphony-orchestrator/src/agent_loop/mod.rs:476-492, crates/symphony-orchestrator/src/agent_loop/tool_dispatch.rs:492-577 | list_workspace_memories applies WHERE workspace_id = ?1 and list_conversation_memories WHERE goal_id = ?1 in SQL before the optional substring match, on the system-prompt injection, on recall_memory and on the daemon and Tauri list routes. Both ids come from AgentLoopConfig, which the harness fills from the chat's goal and its registered workspace (crates/symphony-mesh/src/agent_chat.rs:1056-1074, crates/symphony-orchestrator/src/engine/pipeline.rs:695-709); the memory tools take a scope that picks between the two tables and no id of either (crates/symphony-skills/src/registry.rs:661-724). Limits: the loopback HTTP routes list by the workspace or goal in their path with no authentication, deleting by id ignores the path's workspace or goal, and the boundary is also per device, because neither table is replicated | none"
stack_storage: "sqlite"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A note: a short key, free text content and optional tags, written by the agent either to the current chat as working memory (the default) or to the registered workspace as a convention, architecture note or gotcha for later chats"
  storage: "Two tables in the node's own symphony.db (SQLite, WAL): workspace_memories, unique on workspace_id and key and cascading on workspace deletion, and conversation_memories, unique on goal_id and key and cascading on chat deletion; one id and an updated_at per row"
  retrieval: "Two paths, both scoped: the six newest workspace notes and the eight newest chat notes by updated_at are written into the system prompt at the start of every agent loop, the chat notes again into a compacted context, and recall_memory returns every note in either or both scopes whose key, content or tags contain the query as a case-insensitive substring"
  write: "The agent's save_memory tool upserts on chat or workspace and key, last writer wins, synchronously inside the tool call; no extraction, no deduplication beyond the key, no model in the write path"
  update_delete: "save_memory overwrites a key in place; the agent's delete_memory removes a row by key; the app's memory manager and /memory commands, the daemon's loopback routes and Tauri commands set, delete by id or clear a whole scope; deleting the chat, removing the workspace or unpairing its owner cascades. No history, no tombstone"
  scoping: "goal_id or workspace_id from the harness's loop configuration, applied in SQL on every read; per device as well, since the mesh replicates chats and workspace records but neither note table"
  integration: "Three built-in agent tools, save_memory, recall_memory and delete_memory, offered to every role and withheld from Plan mode except recall; automatic injection into the system prompt; list, set, delete and clear on the daemon HTTP API and Tauri, called by a memory manager and /memory slash commands in the chat composer"
  background: "None"
  trust: "None. A note carries no status, source or author, and any agent run in the workspace may overwrite or delete any note"
  strengths: "A scope key the model never supplies; recall offered even in read-only Plan mode while writes are withheld there; a tool-level permission check that refuses a call the role was not offered"
  risks: "Agent-written notes reach every later system prompt in the workspace with no review and no provenance; the agent deletes as freely as it writes; a deleted note survives in tool_invocations.arguments_json, which replicates to every paired device; the loopback API carries no authentication and answers any origin; no negative test"
---

## 1. Executive Summary

Symphony is a Rust agentic code harness that spreads LLM inference across a
user's own Macs, Linux machines and Android phones over an mTLS mesh, with a
Tauri app and a headless daemon. Its memory is small: agent-written notes keyed
by a short name, in two SQLite tables. One holds working notes for the current
chat, the default, and the other holds conventions for the registered
workspace. The agent writes and deletes them with two tools, and every later
run starts with the eight newest chat notes and the six newest workspace notes
in its system prompt.

What is notable is the scope: the chat and workspace ids
come from the harness, never from the model. What is weak is everything else
around a note. It has no source, status or history. The agent that is told to
save conventions may also delete them. A deleted note's text survives in the
tool-call log, which travels to every paired device.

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
vendored source; it is gitignored (`.gitignore:34`). The Android build takes
Google's LiteRT-LM as a Gradle dependency
(`apps/symphony-app/src-tauri/gen/android/app/build.gradle.kts:83`), and the
Linux Flatpak builds `llama-server` from upstream llama.cpp, so the runtimes'
terms are their own and are not in this tree.

## 2. Mental Model

A memory is a note an agent chose to keep: `key`, `content`, `tags`, scoped to
one chat or one workspace (`crates/symphony-core/src/domain.rs:1287-1311`). The
tool description sends *"working notes, plans, hypotheses, or decisions scoped
to this chat"* to the chat, which is the default, and *"durable repo
conventions, architecture notes, or gotchas"* to the workspace
(`crates/symphony-skills/src/registry.rs:661-684`). A note is ground truth on
arrival: nothing extracts it, checks it, or marks it doubtful.

The state machine has one live state. A note exists, or it does not.

- **Born** when an agent calls `save_memory(key, content, tags, scope)`. The
  store upserts on `(goal_id, key)` or `(workspace_id, key)`
  (`crates/symphony-core/src/store/skills.rs:197-232`, `:95-130`).
- **Changed** when any later call uses the same key. Content, tags and
  `updated_at` are overwritten; the old text is gone from the table.
- **Dead** by one of three routes, all hard deletes. The agent's
  `delete_memory(key, scope)` is invited by its description to remove an
  outdated or incorrect note (`registry.rs:705-724`). The person has the app's
  memory manager and the `/memory delete` and `/memory clear` commands, which
  reach the daemon's loopback `DELETE` routes or the matching Tauri commands,
  by id or a whole scope. A cascade removes the rest when the chat or the
  workspace row goes.

Control is shared. Every role is offered all three tools, and the only
restriction is Plan mode, where the read-only filter withholds the two writers
and keeps `recall_memory` (`crates/symphony-skills/src/registry.rs:128-130`).
A person sees both scopes in a memory manager opened from the chat composer,
and can set, delete or clear notes there or with `/memory` slash commands
(`apps/symphony-app/src/components/orchestrate/MemoryManagerModal.tsx`,
`apps/symphony-app/src/components/orchestrate/SlashCommandMenu.tsx:15-60`).
Nothing marks which notes the person wrote.

```mermaid
%% caption: A Symphony note goes to the chat's table by default or the workspace's on request, is read back into every later run's system prompt, is deleted by the agent or the person, and leaves its text in a tool-call log that replicates to paired devices
flowchart TD
  save["save_memory<br/>key, content, tags, scope"]
  save -->|"scope conversation<br/>(default)"| crow["conversation_memories<br/>keyed on goal_id + key"]
  save -->|"scope workspace"| wrow["workspace_memories<br/>keyed on workspace_id + key"]
  crow --> inject["Next run_agent_loop:<br/>8 newest chat notes +<br/>6 newest workspace notes<br/>into system prompt"]
  wrow --> inject
  crow --> comp["Compacted context<br/>keeps the chat notes"]
  inject ~~~ recall["recall_memory query, scope:<br/>substring over key,<br/>content and tags"]
  del["delete_memory key, scope<br/>any role but Plan"] --> gone["Row deleted,<br/>no record kept"]
  ui["Memory manager, /memory,<br/>loopback routes: no auth,<br/>any origin"] --> gone
  casc["Chat deleted, workspace<br/>removed, owner unpaired"] -->|"ON DELETE CASCADE"| gone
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
client. `symphony-inference` supervises `llama-server`, or on Android runs
LiteRT-LM in process.
`symphony-daemon` serves a loopback HTTP API. The app embeds a runtime of its
own and talks to it through Tauri commands, or to the daemon over HTTP.

Every node keeps one SQLite file, `data/symphony.db` under the user's data
directory (`crates/symphony-core/src/config.rs:88-90`), opened in WAL mode with
foreign keys on (`crates/symphony-core/src/store/mod.rs:68-70`). The schema is
one squashed migration (`crates/symphony-core/src/store/migrations.rs:9-268`).
The two note tables are among its twenty-one.

### Deployment and ergonomics

The memory needs nothing beyond the process: no model call, no embedding, no
service. Storing a note needs no key. Running the agent that writes one needs a
local GGUF model under `llama-server`, or an external provider configured in
the app. Install is a Rust and Node build, or the platform scripts under
`scripts/`. The store is a plain SQLite table a person can read and edit with
`sqlite3`, or through the app's memory manager.

## 4. Essential Implementation Paths

- **Write.** The model emits `save_memory`; `dispatch_single_tool` refuses any
  tool not in the role's filtered set (`crates/symphony-orchestrator/src/agent_loop/tool_dispatch.rs:48-56`),
  trims key and content, refuses either empty, reads `scope`, defaulting to
  `conversation`, and calls `upsert_conversation_memory` with
  `config.goal_id` or `upsert_workspace_memory` with `config.workspace.id`,
  refusing any other scope (`:91-166`). The raw
  argument may be up to 128 KiB, the ceiling given to bulk write tools
  (`crates/symphony-inference/src/supervisor.rs:1919-1938`); the store adds
  no cap.
- **Read, automatic.** `run_agent_loop` lists both tables once, before the
  first turn, and appends up to six workspace notes under *"Workspace Memory
  Notes:"* and up to eight chat notes under *"Conversation Working Memory
  Notes:"*, each as ``- `key`: content`` in the system prompt
  (`crates/symphony-orchestrator/src/agent_loop/mod.rs:476-492`). Both SQL
  reads order by `updated_at DESC` (`crates/symphony-core/src/store/skills.rs:138-143`,
  `:240-245`). The eight newest chat notes also go into the compacted message
  when the loop compacts its context, so they outlast the history they were
  written in (`mod.rs:1497-1504`,
  `crates/symphony-orchestrator/src/agent_loop/context.rs:979-994`).
- **Read, on request.** `recall_memory(query, scope)` lists the chat's notes,
  the workspace's or both, `all` being the default, and keeps those whose key,
  content or a tag contains the lowercased query (`skills.rs:158-165`,
  `:260-267`, `tool_dispatch.rs:492-577`). It is dispatched
  concurrently with other read tools (`mod.rs:1023-1031`), and its output is
  capped like any tool result to a share of the context window
  (`crates/symphony-orchestrator/src/agent_loop/background_jobs.rs:1310`,
  `context.rs:773-780`).
- **Delete.** `delete_memory(key, scope)` runs `DELETE … WHERE goal_id = ?1 AND
  key = ?2`, or the workspace equivalent (`tool_dispatch.rs:170-235`,
  `skills.rs:178-185`, `:280-287`). The daemon's
  `handle_delete_workspace_memory` and `handle_delete_conversation_memory` take
  `(_workspace_id, memory_id)` and `(_goal_id, memory_id)` and delete by id
  alone (`crates/symphony-daemon/src/skills_api.rs:291-302`, `:352-363`); the
  Tauri commands parse the path's id and discard it
  (`apps/symphony-app/src-tauri/src/commands/skills.rs:238-253`, `:301-315`).
  Clearing a scope deletes every row under its id (`skills.rs:187-194`,
  `:289-296`).
- **Call sites.** Two: workspace chat (`crates/symphony-mesh/src/agent_chat.rs:1093-1106`)
  and autonomous goal tasks (`crates/symphony-orchestrator/src/engine/pipeline.rs:718-725`).
  Both pass the node's own store.
- **Trace.** Every finished tool call, memory tools included, is written to
  `tool_invocations` with its full `arguments_json` and an output preview
  capped at 4,000 characters (`background_jobs.rs:1271-1279`,
  `crates/symphony-core/src/store/skills.rs:11-62`).
- **Tests.** Five, listed in [section 10](#10-tests-evals-and-benchmarks).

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

```text
conversation_memories
  id            TEXT PRIMARY KEY       uuid v7, fixed at first insert
  goal_id       TEXT NOT NULL          REFERENCES goals(id) ON DELETE CASCADE
  key           TEXT NOT NULL          UNIQUE(goal_id, key)
  content       TEXT NOT NULL
  tags_json     TEXT NOT NULL DEFAULT '[]'
  updated_at    TEXT NOT NULL          index (goal_id, updated_at DESC)
```

(`crates/symphony-core/src/store/migrations.rs:159-180`.) The two tables differ
in their key column and nothing else. Neither has a `created_at`, an author, a
task id, a status or a validity time, and a workspace note does not say which
chat wrote it.
The upsert's `ON CONFLICT` sets content, tags and `updated_at` and keeps the
stored id (`skills.rs:113-119`, `:216-222`), while the returned struct
carries a freshly minted one (`:103-110`, `:205-212`). So on an overwrite,
`save_memory` tells the model it saved a note under an id that is not in the
table, in either scope.

**The scopes are the chat and the registered workspace.** A chat is a `goals`
row, and deleting it cascades to its notes; the store test asserts that
(`skills.rs:368-416`).

A workspace row is owned by a node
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
- `recall_context` archives, added on 16 December 2026, live in process memory for one
  loop run (`crates/symphony-orchestrator/src/agent_loop/context.rs:10-24`).
  Context-window management.
- `SKILL.md` playbooks are procedural memory a person writes: built-in, global
  under the data directory, or `<repo>/.symphony/skills/`
  (`crates/symphony-skills/src/loader.rs:80-106`). The agent's file tools
  refuse any path through `.symphony` (`crates/symphony-exec/src/tools.rs:89-95`).

## 6. Retrieval Mechanics

Retrieval is two lists over one predicate per scope. Injection takes the six
workspace notes and the eight chat notes with the newest `updated_at`, whatever
the task. Recall takes the whole query as one
substring, so `"test setup"` does not match a note that says *setup of tests*,
and returns every match with no limit beyond the tool-output cap. There is no
ranking, no tokenisation, no embedding and no model call on the read path.

The cost is predictable. A workspace with seven notes always hides the oldest
from the prompt, a chat with nine hides its oldest, and a note that is
rewritten to fix a typo jumps ahead of one that matters more. Each injected
note is unbounded: one 128 KiB `save_memory` argument lands whole in every
later system prompt in that chat or workspace, and a chat note in every
compacted context too.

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
under different keys both persist, including one in each scope; two different
notes under one key leave the later. Two loops running in the same workspace at
once overwrite each other's workspace notes with no conflict signal. Nothing
filters what is saved: text the agent read from a file or a web page can become
a note, and from then on it is part of every system prompt in the chat, or in
the workspace if the agent chose that scope.

Correction is overwrite or delete. The model is told to delete notes it judges
*"outdated or incorrect"*, and nothing stops it re-saving the same text later.

## 8. Agent Integration

The three memory tools sit in the built-in registry with `allowed_roles:
all_roles()` (`registry.rs:661-724`). `tools_for_filter` drops writers when
`read_only` is set, which workspace chat sets in Plan mode, mapping it to the
Researcher role (`agent_chat.rs:1056-1074`). Goal tasks pass the task's own
role and read-only flag (`pipeline.rs:695-709`). The built-in
`codebase-explorer` skill lists `recall_memory` among its tools
(`crates/symphony-skills/src/builtin_skills.rs:12`).

Injection is automatic; the agent is not told to recall before working, and is
not told when to save beyond the tool description. Adapting the mechanism to
another harness is a matter of copying two tables and three handlers.

The person reaches the same tables from the chat composer: a memory button and
a `/memory` command open a manager over both scopes, and `/memory set`,
`/memory set --workspace`, `/memory delete` and `/memory clear` act without
the agent (`apps/symphony-app/src/components/OrchestrateView.tsx:600-800`).
A note the person sets is stored exactly like one the agent saved.

## 9. Reliability, Safety, and Trust

**No provenance on a note.** The row does not say which task, role or model
wrote it, or whether a person did; a workspace note does not say which chat. The only link is the `tool_invocations` row for the
`save_memory` call, keyed on the goal, which is deleted when the chat is.

**Deleting a note does not delete its text.** The `save_memory` call's
`arguments_json` keeps the content in full (`skills.rs:28-34`), and a later
`recall_memory` output keeps up to 4,000 characters of every note it
returned. Both are in the goal bundle (`goals.rs:493-517`) and replicate to
every paired device with `INSERT OR IGNORE` (`goals.rs:704-722`). The note
table itself never leaves the node: nothing in `symphony-mesh` names it (see
Recorded searches). So a note deleted on one device is gone from recall there,
and its text sits in chat traces on every other.

**Memory is per device, and the split is reachable.** Neither note table is
named anywhere in `symphony-mesh`. A chat in a workspace
owned by another node is normally run on the owner
(`crates/symphony-mesh/src/chat_routing.rs:297-320`). When the owner answers
404 to `/mesh/v1/chat/agent`, the loop runs on the requesting node with remote
exec (`agent_chat.rs:1443-1467`), so its notes are read from and written to the
requester's store under the same workspace id. When the owner later drops the
workspace or is unpaired, `prune_peer_workspaces` deletes the local workspace
row and the cascade takes those notes (`crates/symphony-core/src/store/workspaces.rs:144-173`,
`peer_sync.rs:1625-1644`).

**The daemon API has no authentication and answers any origin.** It binds
`127.0.0.1` on port 51741 by default (`crates/symphony-daemon/src/http_api.rs:84-92`,
`crates/symphony-core/src/protocol.rs:22`), mounts `GET /v1/workspaces` and,
under both `/v1/workspaces/{workspace_id}/memories` and
`/v1/goals/{goal_id}/memories`, routes that list, set, clear and delete by id
(`http_api.rs:376`, `:504-523`), and a middleware sets
`Access-Control-Allow-Origin: *` and allows `PUT` and `DELETE` on every
response, preflight included (`:529-551`). A web page open in the user's
browser can therefore list workspaces, read every workspace note, write notes
that the next run injects into its system prompt, and delete or clear them, to
the extent the browser's private-network rules let a page reach loopback. The repository has no `SECURITY.md`, so the finding is stated
here. The same exposure covers the rest of the API, which this report did not
trace.

**Prompt injection becomes permanent.** An instruction the agent reads in a
file or a fetched page, saved as a note, is replayed into every later run in
the workspace, Plan mode included, with no marker that it came from the
model. A chat note lasts as long as the chat; a workspace note until the
agent or the person deletes it.

## 10. Tests, Evals, and Benchmarks

Five tests exercise the memory, all positive. A scripted model saves a note
during a four-call run, and the test asserts that
`list_workspace_memories(ws.id, Some("math"))` returns one row with key
`math-module` (`crates/symphony-orchestrator/src/agent_loop/tests.rs:203-276`).
`scoped_memory_defaults_to_conversation_and_injects_on_next_turn` saves one
note with no scope and one with `workspace`, asserts that each table holds one
and that a recall asked for both scopes, then that the next turn's system
prompt carries the chat note (`:6384-6565`).
`compact_conversation_messages_archives_uncompacted_tool_outputs` asserts the
compacted message carries the chat's notes (`:6314`, `:6354-6355`). Two store
tests cover upsert in place, the substring filter, delete by key, clearing one
scope while the other keeps its rows, and the cascade when the chat is deleted
(`crates/symphony-core/src/store/skills.rs:368-450`). A sixth asserts only
that `delete_memory` is registered (`crates/symphony-skills/src/lib.rs:79`).
Nothing tests the read-only refusal of `save_memory`, the six- and eight-note
caps, or that a note in one chat or workspace stays out of another's prompt
or recall.

The nearest negative assertion is on chats:
`deleted_goal_tombstone_blocks_bundle_resurrection` asserts a stale bundle
cannot restore a deleted goal (`crates/symphony-core/src/store/mod.rs:210-226`).
It guards a sync write, not a retrieval, and not the note table.

No paper, benchmark or eval harness is in the tree. I ran nothing.

## 11. For Your Own Build

### Steal

- **Take the scope from the harness, not the tool call.** The memory tools
  take no chat or workspace id; the loop configuration supplies both, so a
  model cannot ask for another chat's or project's notes.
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

- Should a note set by the person be marked as such, so the agent's
  `delete_memory` cannot remove it as freely as its own?
- Should notes follow the workspace across the mesh, as chats and workspace
  records do, or stay with the device that wrote them?
- Does the daemon's wildcard CORS header serve a browser build of the app, and
  could it be narrowed to that origin with a token?
- Should `save_memory` return the stored id on overwrite?

## Appendix: File Index

- **Storage and schema:** `crates/symphony-core/src/store/migrations.rs`,
  `crates/symphony-core/src/store/skills.rs` (`upsert_workspace_memory`,
  `list_workspace_memories`, `delete_workspace_memory`,
  `delete_workspace_memory_by_key`, `clear_workspace_memories`, their
  `conversation` counterparts, `record_tool_invocation`),
  `crates/symphony-core/src/domain.rs` (`WorkspaceMemory`, `ConversationMemory`,
  `GoalDetailBundle`).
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
  `apps/symphony-app/src/api/skills.ts`,
  `apps/symphony-app/src/components/OrchestrateView.tsx`,
  `apps/symphony-app/src/components/orchestrate/MemoryManagerModal.tsx`,
  `apps/symphony-app/src/components/orchestrate/SlashCommandMenu.tsx`.
- **Tests:** `crates/symphony-orchestrator/src/agent_loop/tests.rs`,
  `crates/symphony-core/src/store/skills.rs`, `crates/symphony-core/src/store/mod.rs`,
  `crates/symphony-skills/src/lib.rs`.

### Recorded searches

Run with `/usr/bin/git grep` in the checkout at the pin, from the tree root.
Each was paired with a control the same pattern ought to match.

- `git grep -n -E '"memory\.' -- crates` — no match; control `git grep -c '"goal.deleted"' -- crates` — 1 in `goals.rs`.
- `git grep -n -i -E 'workspace_memor|WorkspaceMemory|conversation_memor|ConversationMemory' -- crates/symphony-mesh` — no match; control `git grep -c 'GoalDetailBundle' -- crates/symphony-mesh` — six files.
- `git grep -n -i -E 'tombstone|suppress' -- crates` — `deleted_goals` in `goals.rs` and its test, and idle, inference and parser hits; nothing on the note table.
- `git grep -n -i -E 'status|state|verified|confidence' -- crates/symphony-core/src/store/skills.rs` — no match; control `git grep -c -i 'status' -- crates/symphony-core/src/store/goals.rs` — 27.
- `git grep -n -E 'save_memory|delete_memory|recall_memory|list_workspace_memories|delete_workspace_memory|list_conversation_memories' -- 'crates/*/src/tests.rs' 'crates/*/src/*/tests.rs' 'crates/symphony-skills/src/lib.rs' 'crates/symphony-core/src/store/mod.rs' 'crates/symphony-core/src/lib.rs' 'crates/symphony-daemon/src/tests.rs'` — `agent_loop/tests.rs:175`, `:272`, `:6432-6533` and `symphony-skills/src/lib.rs:79` only.
- `git grep -n -i -E 'embedding|cosine|fts5|bm25' -- crates apps` — provider model-list filters and model-architecture comments only; control `git grep -c -i sqlite -- crates/symphony-core/src/store/mod.rs` — 8.
- `git grep -n -i -E 'authorization|bearer' -- crates/symphony-daemon` — the CORS allow-headers string at `http_api.rs:546` only; control `git grep -c -i mtls -- crates/symphony-mesh/src/transport.rs` — 17.
- `git grep -n -i -E 'arxiv|bibtex|doi\.org|CITATION'` — no match; control `git grep -c -i license -- README.md` — 5.
- `git ls-files | grep -c -i security` — 0; control `git ls-files | grep -c -i readme` — 1.

## History

**2026-12-18** — [`112054cdbc6e0d9582c10ac58d1f63fdcf8a1e4e`](https://github.com/Knoir-0/symphony/commit/112054cdbc6e0d9582c10ac58d1f63fdcf8a1e4e) — read at the head of `main`, 5 commits on. *Add scoped conversation memory management* adds a second note table keyed on the chat, which `save_memory` writes by default. Its eight newest notes are injected beside the workspace's six and kept through compaction, and the table cascades when the chat is deleted ([section 4](#4-essential-implementation-paths)). `scope_enforced` holds on both tables: the scope argument picks a table, never an id. The app gains a memory manager and `/memory` commands, so the open question about the unused frontend calls is answered, and the loopback API gains set and clear routes under the same wildcard CORS header ([section 9](#9-reliability-safety-and-trust)). Five memory tests, all positive. Android inference moved to LiteRT-LM. Screened first, the same as at the previous pin. Nothing was installed, built or run.

**2026-12-16** — [`dd1d63820f975d6d555ae5edb8f8d9ebfaf4dc48`](https://github.com/Knoir-0/symphony/commit/dd1d63820f975d6d555ae5edb8f8d9ebfaf4dc48) — first report, at `dd1d638` (*Add recallable archives for compacted tool output*, the head of `main`, dated 16 December 2026), read at the maintainer's request. One mark, `scope_enforced`, on the note table ([section 5](#5-memory-data-model)). Screened before reading: no auto-run surface, six manifests inside the seven-day cooldown (`Cargo.lock` and five `Cargo.toml` files), one build-time execution point (`apps/symphony-app/src-tauri/build.rs`) and one unpinned surface (`apps/symphony-app/package.json`, 14 floating ranges with a lockfile). Read only, with `git grep` and `sed`; nothing installed, built or run.

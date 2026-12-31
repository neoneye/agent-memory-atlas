---
title: "Symphony"
eyebrow: "Workspace notes shared across a local compute mesh"
description: "Symphony shows agents a directory of workspace notes, retrieves text on demand and replicates edits and soft deletes between devices."
root: ../..
page_kind: system
source_name: "Knoir-0/symphony"
source_url: https://github.com/Knoir-0/symphony
archive_name: "Knoir-0--symphony"
revision: d3f543cc4f7a704fad52c87c881fce08fc146666
revision_url: https://github.com/Knoir-0/symphony/commit/d3f543cc4f7a704fad52c87c881fce08fc146666
analyzed_at: 2026-12-30
licence: "MIT OR Apache-2.0, at the user's option"
size: "106,459 lines in 107 Rust files and 49,843 lines in 82 TypeScript and TSX files under apps/symphony-app/src"
activity: "232 commits by Knoir-0 from 2026-12-08 through 2026-12-30 (UTC), version 0.1.0"
tests: "314 Rust test attributes in 47 files. I read the store, agent-loop, permission and mesh cases without running them."
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "Workspace note directory, search and exact reads | crates/symphony-mesh/src/chat_routing.rs:397-409, crates/symphony-mesh/src/agent_chat.rs:1344-1351, crates/symphony-orchestrator/src/agent_loop/mod.rs:672-714, crates/symphony-orchestrator/src/agent_loop/tool_dispatch.rs:223-224, crates/symphony-core/src/store/skills.rs:198-239 | The chat goal selects the registered workspace. The loop supplies config.workspace.id to both tools and the automatic index. SQL restricts both lookup and list to workspace_id and live rows before path or tag filtering. Peer replication has a separate sharing policy | none"
  negative_eval: "Workspace memory tool results and post-delete reads | crates/symphony-orchestrator/src/agent_loop/tests.rs:6830-6847, crates/symphony-orchestrator/src/agent_loop/tests.rs:6959-7007, crates/symphony-core/src/store/skills.rs:956-1011 | A plans/ listing must include plans/auth.md and exclude designs/auth.html and context/rules.md. Both stores must miss ports after the delete merges. A later write restores it. These cases test filtering and deletion within a workspace | crates/symphony-orchestrator/src/agent_loop/tests.rs:6960-6969, crates/symphony-core/src/store/skills.rs:962-978"
stack_storage: "sqlite"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A workspace note with a virtual path, text and tags. Plans and designs serve as handoffs between chats."
  storage: "SQLite in WAL mode on each node. workspace_memories is unique on workspace_id and key, with updated_at and deleted_at."
  retrieval: "A deduplicated path index in user turn context, folder counts above 40 paths except plans and designs, then list, glob, grep or exact reads with optional line ranges."
  write: "Synchronous upsert by normalized path. An edit stages exact replacements and rejects missing or ambiguous targets."
  update_delete: "Agent moves are transactional. Delete and clear hide rows while retaining bodies for replication. A later write clears deleted_at."
  scoping: "The loop supplies the workspace from the chat goal. SQL filters by workspace_id. Workspace sharing is negotiated per peer."
  integration: "The agent uses memories for discovery and memory for file operations. Plan and Agent presets allow mutation. The app uses Tauri or the daemon."
  background: "Workspace broadcasts and digest reconciliation exchange full bundles. Remote records win only on a strictly later updated_at."
  trust: "Permission rules govern calls. Live notes have no author or verification state."
  strengths: "The prompt can advertise paths without carrying note bodies. Tests pair required and forbidden hits, including after a replicated delete."
  risks: "The upgrade drops chat notes. Deleted text travels in sync records. Equal timestamps can conceal divergent bodies or tags."
---

## 1. Executive Summary

Symphony is a Rust coding harness that shares workspace notes across a user's
devices. An agent can discover a plan by path and read just the lines it needs.
Deleting the plan hides it from ordinary reads while its text continues to
travel between devices.

**Upgrading can discard chat notes.** Opening the store runs a migration that
drops `conversation_memories` and its index. The only references to that table
at this pin are the two drops. A database with notes under the old chat scope
loses those rows without a copy into workspace memory
(`crates/symphony-core/src/store/mod.rs:74-79`,
`crates/symphony-core/src/store/migrations.rs:503-527`).

**Licence.** `LICENSE-MIT` and `LICENSE-APACHE` give the choice stated in
`Cargo.toml:19` and `apps/symphony-app/package.json:5`. The app lists
third-party attributions separately in `apps/symphony-app/src/data/licenses.generated.ts`.

## 2. Mental Model

A note is a file in a virtual directory shared by chats in one workspace.
The agent can leave a plan under `plans/`, open it in a fresh session and
delete it after verifying the build. The built-in planner suggests that
sequence. Keeping reports and conventions longer is a convention the prompt
teaches the agent (`crates/symphony-skills/src/builtin_skills.rs:25-43`,
`crates/symphony-orchestrator/src/agent_loop/mod.rs:564-573`).

A person or an agent can make a note live. Both can replace or hide it.
A live note is eligible for discovery regardless of who wrote it. The row
records neither authorship nor a decision that its contents are true.

```mermaid
%% caption: A workspace path has separate read and replication paths. A deleted body remains in the sync bundle.
flowchart TD
  W["Agent or editor writes"] --> L["Live workspace path"]
  L --> R["Directory in turn context"]
  R --> Q["Read or search on demand"]
  L --> D["Delete or move source"]
  D --> H["Hidden from lookup"]
  H --> S["Sync includes body and deletion time"]
  L --> S
  S --> M{"Later than local row or new path?"}
  M -->|Yes| A["Apply live or deleted state"]
  M -->|No| K["Keep local state"]
```

## 3. Architecture

Each node opens `symphony.db` under its data directory with WAL and foreign
keys enabled (`crates/symphony-core/src/config.rs:95`,
`crates/symphony-core/src/store/mod.rs:74-79`). The orchestrator uses that
store directly. The mesh exchanges a digest per workspace and a full record
bundle when needed (`crates/symphony-core/src/domain.rs:1810-1852`).

### Deployment and ergonomics

Local reads and writes need the SQLite store alone. Search runs in the
process, including regular expressions over note text. The Tauri app can
use native commands or the daemon HTTP API. With peers offline, the local
copy remains usable and reconciliation waits for contact
(`apps/symphony-app/src/api/skills.ts:285-359`,
`crates/symphony-mesh/src/peer_sync.rs:740-868`).

## 4. Essential Implementation Paths

| Path | Execution and effect |
| --- | --- |
| Select workspace | Chat routing loads the goal's workspace, then `AgentLoopConfig` carries it into `run_agent_loop` (`crates/symphony-mesh/src/chat_routing.rs:397-409`, `crates/symphony-mesh/src/agent_chat.rs:1344-1351`, `:1678`). |
| Discover | The loop builds the path block from `list_workspace_memories(config.workspace.id, None)` if either memory tool is available (`crates/symphony-orchestrator/src/agent_loop/mod.rs:672-714`). |
| Dispatch | Both single and batched calls supply the workspace ID to `execute_memories_tool` and `execute_memory_tool` (`crates/symphony-orchestrator/src/agent_loop/tool_dispatch.rs:223-224`, `mod.rs:1519-1534`). |
| Mutate | `upsert_workspace_memory`, `move_workspace_memory`, `copy_workspace_memory` and the delete methods change `workspace_memories` (`crates/symphony-core/src/store/skills.rs:151-196`, `:266-483`). |
| Replicate | A successful `ToolEnd` named `memory` triggers a workspace broadcast, even for a read. Peer reconciliation also runs during sync (`crates/symphony-mesh/src/agent_chat.rs:1713-1719`, `:1797-1805`, `peer_sync.rs:2370-2376`). |
| Check | [The retrieval and replication tests](#10-tests-evals-and-benchmarks) exercise the tool output, the model's input and the receiving store separately. |

## 5. Memory Data Model

The logical identity is `(workspace_id, key)`. The row also has a primary
key `id`, `content`, `tags_json`, `updated_at` and nullable `deleted_at`.
The foreign key cascades on workspace deletion. The upsert keeps the existing
ID on conflict and queries it back before returning, with the newly generated
ID as a fallback if that query fails
(`crates/symphony-core/src/store/migrations.rs:183-193`,
`crates/symphony-core/src/store/skills.rs:151-196`).

Local writes normalize separators, trim segments, collapse empty segments and
reject control characters and dot segments. A flat key remains valid.
A prefix matches the exact key or a slash boundary, so `plans` includes
`plans/auth.md` and excludes `plans-old/auth.md`
(`skills.rs:16-64`). These directories organize retrieval inside a workspace.
The SQL predicate on `workspace_id` supplies the project boundary
(`skills.rs:198-239`).

## 6. Retrieval Mechanics

**The index changes shape at 41 notes.** Up to 40 live notes, the loop lists
every path. Above that threshold it keeps every `plans/` and `designs/` path
and groups the rest by top-level directory or root. A workspace of 100 plans
therefore advertises 100 paths. The threshold bounds neither tokens nor lines
(`crates/symphony-orchestrator/src/agent_loop/mod.rs:672-712`).

The system prompt describes the tools. The directory goes in `<turn_context>`
on the user side. An exact match with the latest directory in replayed
history suppresses another copy. Editing a body in place can leave that
directory unchanged, so an agent relying on a prior read needs to reopen
the path to see the edit (`mod.rs:564-573`, `:794-812`,
`crates/symphony-orchestrator/src/agent_loop/context.rs:938-992`).

The tools expose different amounts of text
(`crates/symphony-orchestrator/src/agent_loop/tool_dispatch.rs`).

- `memories list` returns paths, tags and character counts. `find` matches
  a glob or substring. Both sort by folder priority and path, with 50 results
  by default and a ceiling of 200 (`:1064-1229`).
- `memories grep` searches lines, with up to 5 context lines on each side.
  An invalid regex falls back to literal matching. A path or tag hit can
  return a snippet even when no body line matched (`:1233-1399`).
- `memory read` looks up a single live key and accepts a line range
  (`:1409-1476`).

The prompt omits bodies, but the store selects and materializes
every live body before the directory builder or search tool filters it.
The lookup by key avoids that scan (`crates/symphony-core/src/store/skills.rs:198-263`).

## 7. Write Mechanics

Writes block the tool call until the local upsert finishes. A subsequent
lookup can see the change before any peer has acknowledged it. Writing
replaces the body and defaults omitted tags to an empty list. Editing keeps
omitted tags and stages each replacement against the result of the preceding
one. Zero or multiple matches abort the batch before the upsert
(`crates/symphony-orchestrator/src/agent_loop/tool_dispatch.rs:1490-1518`,
`:1624-1682`).

**A concurrent writer can lose an edit.** The handler
reads the note and later upserts by key without comparing the version it
read. A second write between those calls is overwritten.

An agent move upserts the destination and marks the source deleted in one
transaction. Copy leaves the source live. Both can overwrite a destination.
The editor renames in two calls, saving the new path before deleting the old
ID. If the second call fails, both names can survive
(`crates/symphony-core/src/store/skills.rs:299-471`,
`apps/symphony-app/src/components/memory/MemoryWorkspace.tsx:537-568`).

## 8. Agent Integration

**Plan mode permits memory changes.** The registry offers `memory` with
`ToolPermission::Read` and `read_only: true`. Dispatch classifies write,
edit, move and copy as `Save` and deletion as `Delete`. The Plan and Agent
presets allow these operations by default. The Plan test explicitly expects
both decisions to be `Allow` (`crates/symphony-skills/src/registry.rs:174-207`,
`:711-748`, `crates/symphony-orchestrator/src/agent_loop/tool_dispatch.rs:828-845`,
`crates/symphony-core/src/permissions.rs:1120`, `:1215`, `:1910-1927`).

Tool toggles and permission rules can restrict access. An approval concerns
an invocation. Once saved, a note needs no separate reviewer to make it
readable (`crates/symphony-mesh/src/agent_chat.rs:1234-1235`,
`tool_dispatch.rs:65-105`, `:380-403`). The registry translates legacy
`save_memory`, `recall_memory` and `delete_memory` calls into the workspace
tools (`registry.rs:302-336`).

The app's memory editor and chat commands reach the same store through
`apps/symphony-app/src/components/OrchestrateView.tsx:960-1063`,
`apps/symphony-app/src-tauri/src/commands/skills.rs:338-412` and
`crates/symphony-daemon/src/skills_api.rs:410-483`.

## 9. Reliability, Safety, and Trust

**Deletion propagates the body.** Ordinary reads require `deleted_at IS NULL`.
Delete and clear set both timestamps while keeping the content and tags.
The sync query includes those fields on deleted rows. A local write clears
the marker, even for identical content. This is a replica deletion marker,
not a [rejected-value tombstone](../../patterns/rejected-value-tombstone/)
(`crates/symphony-core/src/store/skills.rs:165-171`, `:210-211`,
`:266-290`, `:473-483`, `:539-563`).

**Equal timestamps can hide disagreement.** Consider two peers with the
same path, update time and null deletion time but different text. The
digest covers the key and timestamps, omitting content and tags. If the
other rows agree, reconciliation sees equal digests and skips the workspace.
Even a direct push cannot break the tie because the merge requires
`rec.updated_at > local_ts` (`skills.rs:486-534`, `:617-661`,
`crates/symphony-mesh/src/peer_sync.rs:803-814`).

**Sharing is per peer.** Broadcast selects online peers where both sides
allow workspace sync. The mesh routes require workspace sharing. A differing
digest can trigger a pull, a merge and a return push of the workspace bundle
(`peer_sync.rs:219-233`, `:740-868`,
`crates/symphony-mesh/src/transport.rs:513-533`, `:593-617`).

**Tool history is another copy.** Finished calls record serialized arguments
and up to 4,000 output characters for memory tools. Goal bundles carry those
records. A trace can retain an agent's write after deletion, but it cannot
account for editor writes or remote merges. I found no separate append-only
note mutation log (`crates/symphony-orchestrator/src/agent_loop/background_jobs.rs:645-663`,
`skills.rs:69-110`, `crates/symphony-core/src/store/goals.rs:710-722`, `:1142-1154`).

## 10. Tests, Evals, and Benchmarks

**The retrieval tests require particular material to stay out.** The tool
test asks for `plans/`, requires `plans/auth.md` and excludes both
`designs/auth.html` and `context/rules.md`. It also checks tag and glob
filters, a scoped search, and that a metadata listing omits body text
(`crates/symphony-orchestrator/src/agent_loop/tests.rs:6830-6847`,
`:6959-7007`). These are within-workspace assertions. They do not establish
isolation between two projects with the same path.

The test named `scoped_memory_defaults_to_conversation_and_injects_on_next_turn`
actually checks two workspace rows. It requires the path `active-hypothesis`
without its body in the next user turn. Disabling both tools must keep
`secret-note` out of the turn (`tests.rs:4661-4673`, `:4806-4839`,
`:7505-7575`).

The store test hides `ports` on both replicas, then accepts a later live
value of `9090`. The paired-node test deletes `build-cmd` on one node
and requires the other to list exactly `deploy-notes`
(`crates/symphony-core/src/store/skills.rs:880-1011`,
`crates/symphony-mesh/src/tests.rs:1919-2027`).

I inspected the committed tests. I did not run Symphony or its test suite.
I found no associated paper in the repository.

## 11. For Your Own Build

### Steal

- Derive the workspace from the active goal. Let the model choose a path inside it.
- Test both sides of a filtered result, including one item that must survive a remote delete.
- Keep a stable prompt prefix and let the agent request individual lines.

### Avoid

- Dropping a populated scope during an upgrade without an export or migration.
- Treating a directory threshold as a token budget. Bound the rendered block separately.
- Using a timestamp alone to settle conflicts. Include payload changes in the digest and define how peers break ties.

### Fit

This fits one developer handing work between sessions and trusted devices.
A team that needs attributable decisions, guaranteed erasure or deterministic
offline conflict resolution would need a different record and merge policy.

## 12. Open Questions

- How often do agents reopen a path after another device edits its body without changing the directory?
- At what workspace size does reading all bodies to build the directory dominate turn latency on a phone?

## Appendix: File Index

| Concern | Files |
| --- | --- |
| Schema and merge | `crates/symphony-core/src/store/migrations.rs`, `crates/symphony-core/src/store/skills.rs`, `crates/symphony-core/src/domain.rs` |
| Runtime and permissions | `crates/symphony-mesh/src/chat_routing.rs`, `crates/symphony-mesh/src/agent_chat.rs`, `crates/symphony-core/src/permissions.rs`, `crates/symphony-skills/src/registry.rs` |
| Prompt, tools and traces | `crates/symphony-orchestrator/src/agent_loop/` in `mod.rs`, `context.rs`, `tool_dispatch.rs` and `background_jobs.rs` |
| Replication | `crates/symphony-mesh/src/peer_sync.rs`, `crates/symphony-mesh/src/transport.rs`, `crates/symphony-core/src/store/goals.rs` |
| Editor and API | `apps/symphony-app/src/components/memory/MemoryWorkspace.tsx`, `apps/symphony-app/src/api/skills.ts`, `apps/symphony-app/src-tauri/src/commands/skills.rs`, `crates/symphony-daemon/src/skills_api.rs` |
| Tests | `crates/symphony-core/src/store/skills.rs`, `crates/symphony-orchestrator/src/agent_loop/tests.rs`, `crates/symphony-mesh/src/tests.rs` |

### Recorded searches

- `git grep -ilE 'workspace_memor|WorkspaceMemory|conversation_memor|ConversationMemory'` locates the producers, readers and sync paths. `git grep -inE 'conversation_memor|ConversationMemory'` finds the two migration drops.
- `git grep -inE 'tombstone|suppress|rejected_value|memory_versions|memory_history|memory_events|memory_audit'` finds replica markers and update notifications. `git grep -n -E '"memory\.' -- crates` finds no domain event. The control `git grep -c '"goal.deleted"' -- crates` finds one.
- `git grep -inE 'status|state|verified|confidence|valid_from|valid_to|review_status|approval' -- crates/symphony-core/src/store/skills.rs` finds no note state or validity interval. `git grep -inE 'MemoryAction|ToolInvocation::Memory'` locates the separate call policy.
- `git grep -inE 'arxiv|bibtex|@article|@misc|citation|doi\.org'` finds no paper reference. `git grep -ci license -- README.md` finds 5 lines.

## History

**2026-12-30** — [`d3f543cc4f7a704fad52c87c881fce08fc146666`](https://github.com/Knoir-0/symphony/commit/d3f543cc4f7a704fad52c87c881fce08fc146666) — 157 commits on. The upgrade drops chat notes. A workspace directory in user context replaces recent note bodies in the system prompt. Plan mode can write and delete. Upserts read back the stored ID. The mesh replicates notes including deleted bodies ([section 9](#9-reliability-safety-and-trust)). `scope_enforced` holds on the workspace. `negative_eval` is added for filtered results and post-delete reads ([section 10](#10-tests-evals-and-benchmarks)). I screened a GitHub snapshot verified against the commit's complete Git tree before analysis. Zero auto-run findings, one build script, one floating manifest with a lockfile. I checked dependency dates separately through GitHub. I installed and ran nothing from Symphony.

**2026-12-18** — [`112054cdbc6e0d9582c10ac58d1f63fdcf8a1e4e`](https://github.com/Knoir-0/symphony/commit/112054cdbc6e0d9582c10ac58d1f63fdcf8a1e4e) — read at the head of `main`, 5 commits on. *Add scoped conversation memory management* adds a second note table keyed on the chat, which `save_memory` writes by default. Its eight newest notes are injected beside the workspace's six and kept through compaction, and the table cascades when the chat is deleted ([section 4](#4-essential-implementation-paths)). `scope_enforced` holds on both tables: the scope argument picks a table, never an id. The app gains a memory manager and `/memory` commands, so the open question about the unused frontend calls is answered, and the loopback API gains set and clear routes under the same wildcard CORS header ([section 9](#9-reliability-safety-and-trust)). Five memory tests, all positive. Android inference moved to LiteRT-LM. Screened first, the same as at the previous pin. Nothing was installed, built or run.

**2026-12-16** — [`dd1d63820f975d6d555ae5edb8f8d9ebfaf4dc48`](https://github.com/Knoir-0/symphony/commit/dd1d63820f975d6d555ae5edb8f8d9ebfaf4dc48) — first report, at `dd1d638` (*Add recallable archives for compacted tool output*, the head of `main`, dated 16 December 2026), read at the maintainer's request. One mark, `scope_enforced`, on the note table ([section 5](#5-memory-data-model)). Screened before reading: no auto-run surface, six manifests inside the seven-day cooldown (`Cargo.lock` and five `Cargo.toml` files), one build-time execution point (`apps/symphony-app/src-tauri/build.rs`) and one unpinned surface (`apps/symphony-app/package.json`, 14 floating ranges with a lockfile). Read only, with `git grep` and `sed`; nothing installed, built or run.

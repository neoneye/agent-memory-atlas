---
title: "Tapper"
eyebrow: "A CLI and MCP client for a hosted note graph, with flights that cap which notebooks an agent session reaches"
description: "A Go CLI and MCP server for hub-hosted markdown notebooks, where a pinned task context caps agent reach and a hook guards the uncapped CLI."
root: ../..
page_kind: system
source_name: "jlrickert/tapper"
source_url: https://github.com/jlrickert/tapper
archive_name: "jlrickert--tapper"
revision: db875d0cea3d82cb1ac9ad5798e6415d795a3444
revision_url: https://github.com/jlrickert/tapper/commit/db875d0cea3d82cb1ac9ad5798e6415d795a3444
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE and an identical cmd/tap/LICENSE; no rider. The hub that stores, ranks and authorizes is not in this repository"
size: "67,713 lines of Go in 280 non-test files: pkg/keg 22,956, pkg/tapper 22,027, pkg/cli 8,080, pkg/mcp 8,051, internal 3,965"
activity: "645 commits from 26 July 2025 to 29 October 2026, 596 by Jared Rickert and 49 release commits by github-actions[bot]; version v0.48.0"
tests: "1,622 Go test functions in 264 files (59,153 lines); CI runs go test ./... and go test -race on pkg/keg and pkg/tapper on every push to dev and main"
capabilities: ""
stack_storage: "delegated"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A node: a markdown body, a YAML metadata document and a stats record under a numeric id in one KEG, a named notebook on a hub; plus flight manifests whose markdown instructions are injected at orientation"
  storage: "On a Tapper Hub behind a REST contract; the hub runs this tree's LocalKeg over its own repository, named PgRepo in comments; the client keeps only config, credentials and a telemetry spool"
  retrieval: "Ranked search scored by the hub over the flight's cover; regex grep, tag and attribute query expressions over the dex index, links and backlinks; read by id. No embeddings in the memory path"
  write: "Agent writes through MCP node_create, node_edit, node_merge and text replace, each a batch of up to 100 guarded by per-part content and metadata hashes; schema validation blocks agent writes and warns on human ones"
  update_delete: "In-place edits with optimistic hashes; optional snapshot revisions per node, restorable; delete moves a node to the keg's trash with a reason and an expiry, restorable until the hub purges it; without a trash, delete is immediate and links point at node 0"
  scoping: "One KEG per team, project or domain, opened by reference; an MCP session pins a flight whose cover names kegs and a role cap per keg, checked before a keg is opened and sent to the hub as a header; the CLI bypasses the cover by design"
  integration: "MCP server with about 70 tools, Claude Code, Codex and opencode plugins installed by tap integrate, a SessionStart reminder to orient, and a separate tapper-guard PreToolUse hook denying direct tap and keg CLI use by agents"
  background: "None in the client; a snapshot policy pass and trash retention exist as library functions with no in-tree caller"
  trust: "None as state. Nodes are what someone wrote; a schema may define a status enum, used for queries and a maturity score; the actor label changes only schema strictness and is a header the client sets"
  strengths: "One Tap API under CLI and MCP with parity tests; per-part hash preconditions that refuse stale writes with the recovery read named; a session-pinned task context whose cover is re-resolved per call; a trash that keeps history and the reason"
  risks: "The cover binds MCP only, and the CLI bypass is tested as intended; the guard that keeps agents off the CLI parses shell strings, fails open on what it cannot parse and is optional; no mutation log, trust state or review; store, ranking and authorization live in a server this tree does not hold"
---

## 1. Executive Summary

Tapper is a Go CLI and MCP server that keeps team and agent memory as numbered
markdown notes in named notebooks (KEGs) on a Tapper Hub. Its distinctive
mechanism is the flight: a task context that an MCP session pins at connection,
which caps which notebooks the agent may reach and at what role, and carries
instructions injected at orientation. The weakness is that the cap binds MCP
only. The CLI bypasses it by design, and a separate hook keeps agents off the
CLI by parsing their shell commands.

Underneath is a careful single-writer note store with no epistemics. Every
edit carries a content hash and a metadata hash, and a stale one is refused
with the exact read that recovers. Deletion goes to a trash that keeps the
node's history and why it was removed. Nothing records who changed what over
time unless an agent chose to snapshot first, nothing marks a note doubted,
and no write waits for a person.

The store, the ranked search and the authorization that decides what any
credential may read live in the hub, whose source is not in this repository.
This tree holds the client and the domain library the hub imports
(`pkg/keg/keg_iface.go:15-18`, `docs/architecture/README.md:64-65`), so every
claim here about what the server enforces is a claim about that library, not
about a deployment.

**Licence.** Apache-2.0 grants the client and withholds nothing in its text;
what it cannot reach is the half of the system that holds the data. Storage,
ranked search and per-credential authorization run on a hub this repository
names (`PgRepo`, `tapper-hub`) and does not contain, and a fresh install
falls back to a hosted one, `https://atlas.foldwise.ai`
(`pkg/tapper/config.go:39`). A reader can audit how a request is built and
which notebooks a flight admits, and cannot audit what the server does with
it. `LICENSE` and `cmd/tap/LICENSE` are byte-identical.

## 2. Mental Model

**A memory is a node someone wrote.** A node is a markdown body, a YAML
metadata document and a stats record under a numeric id in one KEG; its title
is the body's first heading and its lead the first paragraph
(`pkg/mcp/tools_write.go:142-148`). Nothing is extracted, summarised or
scored for truth. A node is believed exactly as much as its author intended,
and the system has no field that says otherwise.

**The lifecycle is editorial, not epistemic.**

- *Live.* Created singly or in batches of up to 100, where nodes in one batch
  may link each other before ids exist (`pkg/mcp/tools_write.go:147`).
- *Edited.* Content and metadata are separate parts with separate hash
  preconditions; a stale token is refused and the refusal names the read that
  supplies the current one (`pkg/mcp/tools_write.go:217-230`).
- *Snapshotted.* An explicit save point appended to the node's own revision
  chain, `Parent` linked, stored as a patch or a checkpoint
  (`pkg/keg/repository.go:250-262`). Only callers that ask create one.
- *Trashed.* Removal moves the node, its history and its attachments to the
  keg's trash with a reason of `manual`, `merge` or `archive-restore` and an
  optional expiry; the id stays reserved (`pkg/keg/trash.go:11-21`,
  `pkg/keg/trash.go:71-86`).
- *Purged.* Gone for good, and links to it rewritten to node 0
  (`pkg/keg/trash.go:534-537`). Where a keg keeps no trash, removal does this
  at once (`pkg/keg/keg_local_move.go:177-181`).

**The agent moves every state but the last.** MCP exposes create, edit,
merge, replace, delete, trash restore and snapshot restore; purge has no
client surface (recorded search). A schema may give nodes a `status` enum,
but that is the adopter's vocabulary: the library turns weighted enum values
into `omega`, a maturity float (`docs/configuration/schemas.md:55-77`), and
no read path withholds a node by it.

**A flight is the second kind of memory.** Its manifest is a cover, a list
of kegs each with a role cap where `none` blocks a keg however its links reach
it, plus markdown instructions (`pkg/tapper/flight.go:26-34`,
`pkg/tapper/flight.go:92-113`). `orient` renders those instructions as
*Active instructions* above the effective cover
(`pkg/tapper/tap_orient.go:518-521`). It is task memory for the agent,
written by a person or through the MCP flight tools.

```mermaid
%% caption: An agent's MCP call carries the session's pinned flight, which is checked against the keg before it is opened and sent to the hub as a header; the same agent running tap in a shell reaches the hub with the flight bypassed, unless the optional guard parses and denies the command
flowchart TD
  agent["Agent in Claude Code,<br/>Codex or opencode"]
  agent --> mcp["MCP tool call<br/>node_read, node_edit,<br/>node_search ..."]
  mcp --> gate["Session gate:<br/>flight pinned at connect,<br/>re-resolved per call"]
  gate --> cover{"Keg in the flight's<br/>cover at this role?"}
  cover -->|"no"| deny["ORIENTATION_DENIED<br/>nothing performed"]
  cover -->|"yes"| remote["RemoteKeg request<br/>Tapper-Orientation header<br/>Schema-Actor: agent"]
  remote --> hub["Hub, not in this tree:<br/>authorizes, runs LocalKeg<br/>over its own store"]
  hub --> node["Node write:<br/>hash checked,<br/>schema blocks agent"]
  node --> trash["Delete: trash with reason,<br/>id reserved, expiry"]
  trash ~~~ shell
  shell["Same agent, shell tool:<br/>tap node read --keg any"]
  shell --> guard{"tapper-guard hook<br/>installed and parses it?"}
  guard -->|"yes"| blocked["PreToolUse deny"]
  guard -->|"no, or --no-safety,<br/>or nested two deep"| cli["CLI path:<br/>BypassFlightRestrictions,<br/>actor human, warn only"]
  cli --> hub
```

## 3. Architecture

Tapper is one Go binary, `tap`, in five layers: the entry point
(`cmd/tap`), a Cobra command tree (`pkg/cli`), the Tap service
(`pkg/tapper`), the KEG domain (`pkg/keg`) and the MCP server (`pkg/mcp`)
(`docs/architecture/README.md:16-38`). CLI commands and MCP tools converge on
the same `Tap` method and options struct, and `pkg/parity` tests hold the two
surfaces to the same behaviour.

`pkg/keg` defines `Keg`, the single-notebook business interface, with two
implementations (`pkg/keg/keg_iface.go:8-23`). `RemoteKeg` sends one HTTP
request per operation to `<hub>/api/v1/@<namespace>/kegs/<name>`.
`LocalKeg` orchestrates a `Repository` and maintains the derived dex indexes,
snapshots, trash and locks itself. In this tree `NewLocalKeg` is called only
from tests, over the in-memory repository in `internal/testkegrepo`
(recorded search). The hub imports the library and runs `LocalKeg` over its
own repository, which the comments call `PgRepo`, and `node_grep` takes a
PostgreSQL regular expression (`pkg/mcp/tools_read.go:174`), which points at
PostgreSQL behind the hub.

The hub also imports `pkg/tapper`. `resolveKegForRoles` defers to a
hub-injected `KegResolver` that *"owns resolution and authorization
end-to-end"* (`pkg/tapper/tap.go:211-226`), so the flight check described in
section 5 runs both in the client's MCP server and in the hub's in-process
provider.

Beside memory the binary carries an LLM relay for `tap launch`
(`internal/relay`), video and file attachment tools, a device-flow login and
best-effort usage telemetry to the hub (`pkg/tapper/invocation_telemetry.go:70-87`).
None of it touches nodes.

### Deployment and ergonomics

- **What must run:** a Tapper Hub. With no hub configured, login falls through
  to the hosted default unless `disableAtlasHub` or `TAP_DISABLE_ATLAS_HUB`
  turns that off (`pkg/tapper/config.go:31-39`).
- **Offline:** no. The client has no KEG storage layout
  (`docs/architecture/README.md:91-97`); every read and write is a hub call.
- **API key:** a hub account, via `tap auth login`; no model key is needed to
  store anything.
- **Install:** Homebrew, `go install`, or release binaries; `tap integrate
  claude|codex|opencode` installs the MCP server, a skill and the guard
  (`README.md:147-158`).
- **Repair by hand:** not on the client. `tap archive export` writes a
  gzip-tar of a keg's nodes for backup and migration.

## 4. Essential Implementation Paths

**Write.** `node_create` stamps the context with the agent actor and calls
`Tap.CreateBatch` (`pkg/mcp/tools_write.go:140-171`, `:156`). `node_edit`
does the same through `Tap.EditBatch`, taking full content or a unified-diff
patch, with `expected_content_hash` and `expected_meta_hash`
(`pkg/mcp/tools_write.go:215-261`, `:238`). Both resolve the keg through
`resolveKegTarget`, which applies the session's flight. On the server,
`LocalKeg.UpdateNode` checks the hashes and commits content, metadata, stats
and dex as one update (`pkg/keg/keg_iface.go:165-172`).

**Schema gate.** `ResolveValidationMode` picks `block` for the agent and API
actors and `warn` for the human actor unless the keg's policy says otherwise
(`pkg/keg/schema.go:1051-1081`). The CLI's Tap methods default the actor to
human (`pkg/tapper/tap_create.go:33`). The actor reaches the hub as the
`Tapper-Schema-Actor` header (`pkg/keg/schema.go:30`, `:109-118`).

**Retrieval.** `node_search` calls `Tap.Search`, which picks the KEG scope and
leaves scoring, paging and authorization to the hub
(`pkg/tapper/tap_search.go:95-97`). Without explicit kegs a flighted search
sends the flight's cover; with them, `checkSearchCover` refuses any keg
outside it (`pkg/tapper/tap_search.go:226-260`). `node_grep` and query
expressions run in `LocalKeg.Grep` and `LocalKeg.Query` over the dex
(`pkg/keg/keg_query.go:18-46`, `:51`).

**Context.** On Codex a SessionStart hook injects a fixed reminder to call
`orient` (`pkg/cli/cmd_hook.go:19`,
`integrations/rendered/codex/tapper/hooks/hooks.json`). The MCP `initialize` result carries the static
operating rules (`pkg/mcp/session_flight.go:113-118`). `orient` returns the
flight's instructions and effective cover (`pkg/tapper/tap_orient.go:518-521`).
No node content is injected automatically.

**Delete.** `node_delete` requires the combined hash
(`pkg/mcp/tools_write.go:275-304`); `LocalKeg.remove` checks it and
`removeUnchecked` trashes the node where the repository has a trash, else
deletes it and rewrites inbound links to node 0
(`pkg/keg/keg_local_move.go:127-151`, `:156-181`).

**Snapshots.** `snapshot_create` reaches `LocalKeg.AppendSnapshot`
(`pkg/keg/keg_snapshots.go:10`); `snapshot_restore` reaches `RestoreSnapshot`,
which validates the old state and rebuilds the dex (`:200-245`).
`RunSnapshotPolicy`, an idle-time auto-snapshot pass
(`pkg/keg/snapshot_policy.go:31-43`), has no caller in this tree.

**Flight gate.** The MCP middleware pins a root flight at `initialize`, reads
an optional `flight` argument on every authority-bearing tool, re-resolves the
call's orientation and refuses what the root's graph does not reach
(`pkg/mcp/session_flight.go:634-790`). `resolveKegForRoles` then checks the
opened keg against the cover (`pkg/tapper/tap.go:240-249`,
`pkg/tapper/tap_flight.go:304-319`). `RemoteKeg` strips any caller-supplied
orientation header and sets the session's (`pkg/keg/keg_remote.go:214-218`).

**Guard.** `tap hook pre-tool-use` reads the host's PreToolUse payload and
denies a recognised `tap` or `keg` invocation, a change to `TAP_FLIGHT`,
`TAP_HARNESS` or `TAP_MODEL`, or a write to a Tapper `config.yaml`
(`pkg/cli/cmd_hook.go:91-112`, `:243-324`). The Claude plugin matches shell
and file tools by name (`integrations/rendered/claude/tapper-guard/hooks/hooks.json`).

## 5. Memory Data Model

| Element | Where | What it carries |
| --- | --- | --- |
| Node | `pkg/keg/keg_iface.go:339-356` | `README.md` body, raw `meta.yaml`, stats, file and image names |
| Stats | `pkg/keg/node_stats.go:16-26` | uuid, creator, title, hash, created, updated, accessed, access count, lead, omega, links |
| Snapshot | `pkg/keg/repository.go:250-262` | revision id, parent, created time, message, content, meta and stats hashes, checkpoint flag |
| Trash entry | `pkg/keg/trash.go:71-86` | id, title, reason, merged-into, trashed time, expiry, size |
| Flight | `pkg/tapper/flight.go:92-113` | cover of keg and role, subflights, instructions, `manageKegs`, `manageFlights` |
| Node event | `pkg/keg/repo_events.go:5-43` | created, modified, deleted, accessed, streamed live and not stored |

**Scope is the notebook.** Each node belongs to one KEG, and a KEG is opened by
reference; no node carries a scope key a query filters on. The flight cover
decides which KEG references an MCP call may open and at what role:
`flight.RoleFor` against the target, refused unless the role reaches the one
the operation needs (`pkg/tapper/tap_flight.go:304-319`). Node reads through
`Tap.Cat` touch access stats, so `accessCount` and `accessed` move with use
(`pkg/tapper/tap_cat.go:246`).

**Provenance is thin.** `Creator` is *"the attributed username, never an
authorization credential"* (`pkg/keg/node_stats.go:460-461`), and only the
hub's stats parsing sets it. Snapshots carry a message and hashes, not an
author. The `TAP_HARNESS` and `TAP_MODEL` identity reaches usage telemetry and
orientation (`pkg/cli/cmd_launch.go:61-62`), not the node.

**Time is record time only.** `created`, `updated` and snapshot `CreatedAt`
describe when the system wrote, and no field says when a note's content was
true.

## 6. Retrieval Mechanics

Retrieval is tool-mediated; the agent asks. `node_search` is the one ranked
search over note content, matching *"titles, metadata, tags, and bodies"* and
returning hits with scores and snippets (`pkg/mcp/tools_search.go:28-33`).
The ranking, the default limit and the index are the hub's. A test pins that a
session reaching no KEG never sends a search
(`pkg/mcp/tools_search_test.go:184`).

`node_grep` matches a PostgreSQL regex line by line in node id order, and a
query expression filters the dex by tags, `key=value` attributes, comparisons
such as `omega>=0.5` and stats predicates such as `.updated>2026-01-01`
(`pkg/keg/keg_query.go:14-46`). Links and backlinks come from the dex's link
indexes.

Nothing is budgeted or injected. `orient` returns instructions and a cover
table, and the agent reads nodes by id with `node_read`, so context size is
whatever the agent fetches. Stale hits are the user's problem: a node that
was wrong when written ranks the same as one that was corrected, unless
someone edited it.

## 7. Write Mechanics

Writes are explicit tool calls, synchronous, and visible to the next read
once the hub commits; there is no extraction, deduplication or background
consolidation. A batch of up to 100 creates or edits is atomic
(`pkg/keg/keg_iface.go:94-96`, `:170-172`). `node_merge` folds one node into
another and trashes the source with reason `merge`
(`pkg/keg/keg_iface.go:113-116`).

**Concurrency is the strongest part of the write path.** Content and metadata
have independent precondition tokens, so a metadata edit never invalidates a
pending content edit, and a refusal names the current hashes
(`pkg/mcp/tools_write.go:225-231`). Advisory locks with renewable leases
cover longer edits (`pkg/keg/keg_iface.go:39-40`, `:318-329`).

**Agent-generated text is admitted as is.** The schema gate refuses an agent
write whose metadata fails the keg's schema, and only warns on a human one
(`pkg/keg/schema.go:1074-1081`). Content is not inspected. The
operator-facing guidance asks the agent to snapshot before large edits
(`pkg/mcp/tools_write.go:228`, `integrations/content/snapshot-policy.md:1-35`),
which is the only path to an undo, and a request to the model.

### Operational cost

- **Blocking:** each write is one hub round trip; no model call is involved.
- **Lag:** none beyond the round trip; ranked-search freshness is the hub's.
- **Whole-store passes:** none in the client. `RunSnapshotPolicy` scans every
  node of a keg when called, and nothing in this tree calls it.
- **Read path:** nothing is injected per turn beyond the SessionStart
  reminder and the `initialize` rules, both static, so a provider's prefix
  cache is undisturbed.

## 8. Agent Integration

`tap integrate claude`, `codex` or `opencode` installs three things: the MCP
server (`tap mcp` off `PATH`), a skill rendered from
`integrations/content/`, and `tapper-guard` as a separate plugin so it can be
disabled alone (`README.md:147-165`). Codex also gets the SessionStart
orientation hook. `tap launch` starts a harness with `TAP_FLIGHT`,
`TAP_HARNESS` and `TAP_MODEL` set and routes its model traffic through a
loopback forwarder that attaches the hub credential, which *"never reaches
the harness"* (`pkg/cli/cmd_launch.go:53-62`).

The agent holds about 70 tools, their descriptions prefixed `Memory:`,
`Manage:` and the like, including keg creation and deletion, flight creation
and editing, schema edits and lock force-release. A flight with no cover publishes the complete inventory
(`pkg/mcp/session_flight_test.go:235-239`), and with no flight at all the
session runs under *"full access to every KEG the account can already
reach"* (`pkg/cli/cmd_launch.go:70-73`).

The flight's session lifecycle is careful. The root is pinned
at connection and *"configuration changes cannot replace the root"*
(`README.md:282-287`); each call may select a reachable descendant, and a
failed activation locks KEG tools to six recovery tools rather than falling
back to full access (`pkg/mcp/session_flight.go:52-75`).

## 9. Reliability, Safety, and Trust

**The flight binds one door of two.** Direct CLI commands set
`BypassFlightRestrictions` unconditionally (`pkg/cli/keg_target_flags.go:24-27`),
and the README says so (`README.md:279-281`). Two tests pin it as intended:
`node read` on a keg outside the `+focused` cover returns its content, and a
create under a viewer cap succeeds (`pkg/cli/cmd_root_flags_test.go:75-96`).
An agent that runs `tap` in a shell therefore reaches every keg its user can.

**The guard closes that door by parsing, and its own help says what that
buys:** *"a guardrail against accidental direct CLI use, not a shell security
boundary: what the command parser cannot interpret, it allows"*
(`pkg/cli/cmd_hook.go:111-112`). Its tests record two of the gaps, a nested
shell two levels deep and an unbalanced quote, both allowed
(`pkg/cli/cmd_hook_test.go:66-67`). It protects `config.yaml` only
(`pkg/cli/cmd_hook.go:431-457`), and reads are never denied, so the
credential store at `auth.yaml` in the state directory is readable by the
agent's file tools (`pkg/tapper/path_service.go:39-41`). It is installed only
for the three hosts `tap integrate` knows, and `--no-safety` skips it.

**The actor label is the client's word.** Agent writes are schema-blocked and
human writes warned because MCP sets `agent` and the CLI defaults to
`human`; the hub reads the label from a request header
(`pkg/keg/schema.go:96-106`). The guard keeps an agent from relabelling
itself through the CLI only to the extent it parses the command.

**No record of change.** Snapshots are opt-in save points; an edit made
without one leaves only the new content and an `updated` time. The changes
index is a newest-first view of node update times, rebuilt from state
(`pkg/keg/dex_changes.go:20-28`). Node events stream to live watchers and are
not stored (`pkg/keg/repo_events.go:45-60`).

**Deletion is recoverable on the hub's terms.** The trash keeps history,
attachments and reason, and refuses a bundle over 256 MiB rather than losing
part of it (`pkg/keg/trash.go:23-27`). No client surface purges; the expiry
is the repository's to set and enforce.

**Uncertainty has no representation.** There is no field for doubted,
candidate or superseded content, and a correction is an overwrite.

## 10. Tests, Evals, and Benchmarks

The suite is large and close to the mechanisms: 1,622 test functions, with
`LocalKeg` tests over the in-memory repository, CLI tests against fixture kegs
served through a local `LocalKeg`, parity tests between CLI and MCP, and MCP
session tests against stubbed hubs. CI runs all of it and the race detector on
`pkg/keg` and `pkg/tapper` (`.github/workflows/ci.yml:15-18`). I ran none of
it.

**Deletion and trash** are well covered: `TestTrashKeepsRemovedNodesRestorable`
removes a node beside a linking node, asserts it no longer exists, appears in
the trash with its reason, restores with snapshots intact, and purges with the
link rewritten to node 0 (`pkg/keg/trash_test.go:147-210`).
`TestRemove_DeletesNodeAndUpdatesDex` asserts the removed id absent from the
link and backlink indexes (`pkg/keg/keg_test.go:504-538`).

**Query filtering** has populated exclusion cases over a ten-node fixture
(`pkg/cli/cmd_list_query_test.go:51-73`).

**Flight gating** is tested on listings and settings: an orientation omits
kegs outside the cover, and `keg_settings_read` on an uncovered keg errors
until the covering flight is named (`pkg/mcp/session_flight_test.go:226-279`).
The hubs in these tests are stubs that return the cover's kegs, so they test
what the client sends and renders, not what a server withholds.

No benchmark, retrieval-quality harness or paper is committed (recorded
search). Before trusting the cover I would want one test that writes a node in
a covered and an uncovered keg and asserts `node_search` and `node_read`
return the first and refuse the second through a real `LocalKeg`.

## 11. For Your Own Build

### Steal

- **Separate precondition tokens per part of a record.** A content hash and a
  metadata hash let two writers edit different halves without a false
  conflict, and a refusal that returns the current tokens turns retry into one
  call.
- **Pin the task context at connection and re-resolve it per call.** A root the
  session cannot replace, descendants the call may select, and a lock to
  recovery tools when activation fails, rather than a silent fall back to the
  account's full reach.
- **A trash that records why.** `manual`, `merge` with the target, and
  `archive-restore` make an undo legible, and keeping the id reserved stops a
  move from landing on a node someone may restore.

### Avoid

- **A cap that binds one client surface.** If the CLI and the MCP server share
  a credential and only one applies the cap, the cap is a convention, and a
  parser over shell strings is a weak way to enforce a convention. Enforce
  the cap where the credential is checked, or issue the agent a credential the
  cap is baked into.
- **An actor label the caller supplies.** Stricter rules for agent writes are
  worth having; they hold only if the label comes from the session rather than
  from a header the writer can choose.

### Fit

Tapper suits a team that wants a shared, hand-curated notebook that people and
agents both edit, with a hosted service doing the storage and access control.
It is a document store with good concurrency manners, not a memory that
learns, ranks beliefs or forgets on request. Adopt it only if you accept the
hub as a dependency you cannot read, and treat flights as task focus for a
cooperative agent, not as isolation from an adversarial one.

## 12. Open Questions

- Does the hub apply the flight cover when a request carries the orientation
  header and the user's credential, independently of the client's own check?
  The client's comments say the hub recomputes authority; the code is not here.
- Does the hub honour `Tapper-Schema-Actor` from any authenticated caller, or
  derive the actor from the token type?
- What does the hub's ranked search index, and does a trashed node leave it at
  removal or at purge?
- Who calls `RunSnapshotPolicy`, on what schedule, and what is the default
  trash retention?
- Is the hub's source published anywhere under any licence?

## Appendix: File Index

- **Domain library:** `pkg/keg/keg_iface.go` (`Keg`), `pkg/keg/repository.go`
  (`Repository`, `Snapshot`), `pkg/keg/keg_local_move.go` (`remove`,
  `removeUnchecked`), `pkg/keg/trash.go`, `pkg/keg/keg_snapshots.go`,
  `pkg/keg/snapshot_policy.go`, `pkg/keg/keg_query.go`,
  `pkg/keg/dex_changes.go`, `pkg/keg/node_stats.go`, `pkg/keg/schema.go`
  (`ValidationActor`, `ResolveValidationMode`).
- **Remote client:** `pkg/keg/keg_remote.go` (`doURL`),
  `pkg/keg/orientation.go`.
- **Service layer:** `pkg/tapper/tap.go` (`resolveKegForRoles`),
  `pkg/tapper/tap_flight.go` (`enforceFlightTarget`), `pkg/tapper/flight.go`,
  `pkg/tapper/tap_search.go`, `pkg/tapper/tap_orient.go`,
  `pkg/tapper/config.go`.
- **MCP:** `pkg/mcp/session_flight.go` (`middleware`),
  `pkg/mcp/tools_write.go`, `pkg/mcp/tools_read.go`,
  `pkg/mcp/tools_search.go`, `pkg/mcp/tools_trash.go`.
- **CLI and guard:** `pkg/cli/keg_target_flags.go`, `pkg/cli/cmd_hook.go`,
  `pkg/cli/cmd_launch.go`,
  `integrations/rendered/claude/tapper-guard/hooks/hooks.json`.
- **Tests:** `pkg/keg/trash_test.go`, `pkg/keg/keg_test.go`,
  `pkg/cli/cmd_root_flags_test.go`, `pkg/cli/cmd_hook_test.go`,
  `pkg/cli/cmd_list_query_test.go`, `pkg/mcp/session_flight_test.go`,
  `pkg/mcp/tools_search_test.go`.

### Recorded searches

Run with `git grep` at the tree root of the pinned checkout. Each pattern that
returned nothing useful was first seen to match something in the same tree.

- `git grep -l -E 'NewLocalKeg\(' -- '*.go' ':!*_test.go'` — `pkg/keg/keg.go`
  only, the definition; every caller is a test.
- `git grep -n 'PgRepo' -- '*.go'` — two comments, `pkg/keg/keg_iface.go:16`
  and `pkg/keg/keg_operation.go:100`; no implementation.
- `git grep -n 'PurgeTrashed' -- '*.go' ':!*_test.go'` — the interface,
  `LocalKeg` and `RemoteKeg`; no CLI, Tap or MCP caller.
- `git grep -n 'RunSnapshotPolicy(' -- '*.go' ':!*_test.go'` — the definition
  only.
- `git grep -n 'ValidationContextFromHeaders(' -- '*.go'` — the definition
  only; the hub is its caller.
- `git grep -n -i -E 'approv|pending_review|needs_review|quarantin' -- '*.go' ':!*_test.go'`
  — the device-flow login's browser approval and one comment; no review state
  on a node.
- `git grep -n -i -E 'audit' -- '*.go' ':!*_test.go'` — tool descriptions and
  comments; no audit table or event log.
- `git grep -n -i -E 'tombstone|rejected' -- 'pkg/keg/*.go' ':!*_test.go'` —
  input validation comments only.
- `git grep -n -i -E 'valid_from|validfrom|valid_to|validuntil|valid_until' -- '*.go'`
  — no match; control `git grep -c -E 'Updated' -- pkg/keg/node_stats.go`
  matches.
- `git grep -n -i -E 'embedding|cosine|pgvector' -- '*.go' ':!*_test.go'` —
  the model relay in `internal/relay` only; no vector in the memory path.
- `git grep -n -i -E 'arxiv|bibtex|citation' -- README.md docs CHANGELOG.md`
  — no match; no paper or benchmark is cited.
- `git ls-files | grep -i -E 'benchmark|eval'` — no benchmark or eval
  harness file.
- `git ls-files | grep -i security` — `pkg/mcp/transfer_security_test.go` and
  `pkg/tapper/browser_security_test.go`; no SECURITY.md at the root or under
  `.github`.

## History

**2026-12-15** — [`db875d0cea3d82cb1ac9ad5798e6415d795a3444`](https://github.com/jlrickert/tapper/commit/db875d0cea3d82cb1ac9ad5798e6415d795a3444) — first report, at the v0.48.0 release commit dated 29 October 2026. Screened before reading; the auto-run surfaces, `.claude-plugin`, `.githooks/pre-commit` and the tapper-guard `hooks.json`, were read and not run. Read only; nothing installed, built or run. No capability marks.

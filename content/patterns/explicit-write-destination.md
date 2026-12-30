---
title: Explicit Write Destination
eyebrow: Pattern · Federation
description: Require every mutation to name one resolved destination, and refuse a write whose destination is absent or ambiguous rather than defaulting it.
root: ../..
page_kind: pattern
stance: advocacy
---

## Intent

Make *where does this memory go* a decision the caller states on every write, so
that no default — and no inherited read context — chooses a destination for it.

## The problem

Once memory has more than one store — private and shared, personal and team,
user and repository — a write that omits its destination still lands somewhere.
Whatever supplies that somewhere is a default nobody chose at the moment of
writing: a config value, the store the last read came from, the top search
result. The write succeeds, in the wrong place, and a private observation is now
shared.

Keeping read scopes apart from the write scope is part of
[scope as a first-class key](../scope-as-a-first-class-key/). This page is about
the rule that separation leaves open: what a write that names no destination
does.

## The pattern

```text
write(memory, target)            # target is required
    target absent or empty  -> reject; there is no implicit default
    target not writable     -> reject; list the valid targets
    target resolved         -> exactly one store
```

A mutation names exactly one destination. The write API resolves it against the
stores the caller may write, and an absent, empty or unrecognized destination is
an error, never a fallback. A default belongs only on a path where a human has
already chosen — a file importer — and never on the interactive or model-driven
path. The resolved destination then becomes part of identity, provenance, access
control and the mutation audit.

Agent tools should carry the target in their arguments, and the refusal should
name the valid targets, so a model learns the vocabulary from its first mistake.
Shared writes often deserve confirmation on top.

```mermaid
%% caption: a write with no resolved destination is refused rather than defaulted, and only a resolved target reaches a store
flowchart TD
    W["write(memory, target)"] --> T{"target present<br/>and resolvable?"}
    T -- "absent or empty" --> R1["reject:<br/>no implicit default"]
    T -- "not a writable<br/>store" --> R2["reject:<br/>list the valid<br/>targets"]
    T -- "yes, private" --> P["private<br/>store"]
    T -- "yes, shared" --> S["confirm if policy<br/>asks, then<br/>shared store"]
```

## Why it works

A default is the one destination nobody chose. Refusing the write moves the
decision to the moment the caller knows what the memory is. It also makes a
misrouted write attributable: the destination is in the arguments, so the audit
shows who chose it rather than which configuration value did.

## Tradeoffs

Explicit targets add friction. Agents may choose poorly, and users may not
understand the scope names. A promotion flow is needed when a private insight
becomes shared knowledge. Moving a memory between stores must preserve
provenance without leaving stale copies or broken links.

The rule protects only the paths that pass through it. A library call, an
importer or a background consolidator that writes directly can still create a
record with no destination, and whatever the read path does with such a record
becomes the effective default.

Do not infer a write target from the top search result. Relevance and ownership
are different decisions.

## Cost to adopt

**Build:** a required destination argument on the write API and a default that is
absent rather than convenient.

**Forces elsewhere:** every caller must decide, and the tool description or
prompt must make the decision legible to a model, which is where this usually
fails — a model that cannot tell private from shared will pick one anyway.

**Ongoing:** destinations proliferate; without a policy about who may write
where, the model is making an access-control decision on every turn.

**Skip it if** there is no shared store. This pattern exists to stop private
material reaching a shared one.

## Seen in the atlas

The atlas argues for this rule rather than reporting it as common practice. The
systems below refuse an absent destination on their write path.

[llm-wiki-memory](../../systems/llm-wiki-memory/) — `parseTarget` in
`scripts/lib/context/target.mjs` throws when a write or mutate `target` is
empty, with the reason *"target is REQUIRED and must be explicit … (there is no
implicit default)"*, and throws again for any value that is not an active context
level rather than falling back to the private brain. Reads fan out across the
private brain and the repository wikis; each write names one. The server enforces
the explicit target; asking before a shared-repository write is policy, not code.

[Memory Engine](../../systems/memory-engine/) — `memory.create` and `batchCreate`
require a `tree`, and the protocol schema rejects an empty one
(`treePathSchema.min(1, "tree path is required")`), so callers choose `share`
versus `~` on every interactive write. A default exists only on the file
importers, which file a tree-less record under `share` — a path where a human
already chose the source.

[Membrane](../../systems/membrane/) — the gRPC write boundary,
`allowsWriteRecord`, refuses a record whose scope is empty and one outside the
principal's `write_scopes`, under a comment stating the rule: *"every network
mutation must name an explicitly permitted non-empty scope"*. Its limit is the one
the tradeoffs above predict. The in-process library and the consolidators do not
pass through that boundary and can create unscoped records, which the read path
treats as visible from every context.

[Crystalline](../../systems/crystalline/) — `WriteParams.domain` is a required
string documented as *"Required; there is no default domain for writes"*
(`crates/engine/src/params.rs:61-62`), and the `write_engram` tool description
gives the reason: *"so an engram never lands in the wrong place"*. Reads fan out
across every visible domain when none is named. In a domain in review mode the
destination gains a second key, the author, and the write lands in that author's
private draft and nowhere else.

[Alexandria](../../systems/alexandria/) refuses an untargeted write before it costs anything. `admit_write_target` checks a hosted `store_memory` or `import_document` for a `scope`, `project` or `context_project` before admission, and refuses with *"nothing has been embedded, written or queued"* when all three are absent (`crates/alexandria-mcp/src/server.rs:1809-1843`, `:1033-1034`). A trusted local stdio caller defaults to Personal, the one default on a path a person chose. Only `resolve_project` can create a project, so a write cannot guess a partition into existence, and the Unassigned partition is not a write target for the agent at all: it holds migrated legacy rows and reaches no recall (`crates/alexandria-mcp/src/scope_service.rs:305-340`, `crates/alexandria-storage/src/access.rs:729-757`).

[Geniuz](../../systems/geniuz/) refuses a missing destination on both doors and lets only reads default. MCP `call_tool` rejects `keep`, and its alias `remember`, when `folder` is absent or blank, before any file is opened, and the tool schema lists `folder` as required (`src/mcp.rs:747-752`, `:101-108`). The CLI's `get_db_to_keep` takes `-f` alone and never the `.geniuz-folder` dotfile, `GENIUZ_DB` or the default folder that a read would use (`src/main.rs:205-210`). A misspelt name is an error, never a near match, and a reply whose parent lives in another folder is refused rather than started as a new thread (`src/db.rs:288-331`). The tests check the default too: `keep_needs_a_named_folder_and_never_falls_back` asserts that "My memory" still holds no note after both refusals (`src/mcp.rs:1091-1102`). The destination is a separate SQLite file, so a misrouted write would be a misfiled one, not a leaked key.

The counterexamples show what the rule replaces.
[MateClaw](../../systems/mateclaw/) carries the destination on its provider
contract as an `ownerKey`, beside unscoped overloads that remain callable, so the
destination is opt-in per call site; its recall ledger does drop a
personal-scope write with no resolved owner rather than recording it, which is
the rule applied to one table. [CowAgent](../../systems/cowagent/)'s `chunks.scope` column defaults to
`'shared'`, and [agentmemory](../../systems/agentmemory/) reads across
agents unless isolation is switched on — in both, the value left unset is
the widest one, and the safe value is the one somebody has to remember to set.

[Goolux](../../systems/goolux/#8-agent-integration) shows why a successful tool call can be the wrong test. Omit `scope` on `remember` and the fact applies to every session. The answer check accepts that save even if the user asked for a project rule. Test the destination returned by the store as well as the tool status.

[Gas Town](../../systems/gastown/) fails in the other direction. `gt remember`
takes no target, so the row lands in whichever Dolt database the process's
working directory resolves to — the town's for the mayor, the rig's for crew and
polecats. The mayor's prompt promises memories *"shared across all agents in the
town"*, and a rule the mayor records never reaches a polecat. Against any `bd`
from v1.1.0, which `gt` installs as latest, the write is rejected and no row
lands at all.

[Backboard Desktop](../../systems/backboard-desktop/) fails the same way through an environment variable. Its memory store takes no destination; it is built on whatever directory the runtime was handed for session logs. The desktop sets that to one directory under the home directory, to keep logs out of the workspace, and the memory followed: every project's subscription chats read and write one file, under a prompt block that calls it *"workspace-local memory"*. Run from a repository, the CLI writes to that repository's root, so the same code has two scopes depending on which process launched it.

[DataMind](../../systems/datamind/) keeps the destination out of its dedupe key. Every memory write passes a receipt ledger that fingerprints the tool name and its arguments and returns `unchanged`, without running the handler, when that fingerprint once succeeded (`datamind/capabilities/ingest/ledger.py:191-237`). A session-scoped save takes its session from the request context, not from an argument, so the same sentence saved in a second session matches the first session's fingerprint and lands nowhere. The success index also survives `memory_forget`, so a forgotten fact restated in the same words stays forgotten. The ledger exempts KB, graph and DB replacement tools from the check and no memory tool (`:216-220`).

[Pikelet](../../systems/pikelet/) removes the choice instead of requiring it. Its MCP server has one writable store, the journal named by `--journal` when the server starts; `write_note` takes no path, every other mounted pack is read-only, and the tool description names the one journal it writes to (`packages/pikelet/src/mcp.mjs:72-73`). The model cannot misroute a note, which is this page's aim reached through its own exception: the default sits on a path a person already chose. What the person chose is a directory, not a project. A bare name resolves to `~/.pikelet/journals/<name>`, `pikelet mcp install` pins that path into the current project's `.mcp.json`, and no read filters notes by the agent-supplied `repo` anchor, so the same name installed in two repositories is one journal for both.

[ais](../../systems/ais/) removes the choice the same way and closes the default Pikelet leaves open. Its MCP `save` takes no destination; it writes the one index the server opened, which `-f`, the current named index or `~/.ais` chose when the client started it (`c/main.c:741-750`). The one implicit source, a `.ais/` found by walking up from the working directory, is refused with exit 2 and a line naming `-f`, so a cloned repository's index never becomes the agent's store, and a test pins the refusal (`c/main.c:1211-1220`; `tests/cli.sh:2087-2104`). The `initialize` reply states the served index's absolute path (`c/mcp.c:1332-1346`).

[coding-os](../../systems/coding-os/) moves the destination instead of naming it, in the direction [ais](../../systems/ais/) refuses. A SessionStart hook turns Claude Code's per-machine memory directory into a symlink onto the repository's committed `.agents/memory`, so the harness's own writer, which takes no destination, lands in a folder every clone shares (`src/adapters/claude/hooks/ensure-agent-memory-link.sh:10-46`). On a machine that already held notes, the hook first moves them into that folder and prints that they are now version-controlled (`:32-43`). The write still names nothing; what changed is where nothing resolves to, and a person's stored preferences follow it into the repository. **Redirecting an implicit destination changes the audience of every write already made, so migrate behind a review rather than a notice.**

[infernoflow](../../systems/infernoflow/) lets the checkout choose and reports the choice afterwards. Its MCP `amp_write` takes no destination: a `preference` goes to the personal file, and anything else to the file of whichever git branch is checked out when the call lands (`lib/amp/io.mjs:396-402`). The `target` override exists in `appendEntry` and is not on the tool. A `file` argument inside another open workspace folder moves the entry to that folder's store (`templates/cursor/inferno-mcp-server.mjs:630-648`). Each reply names the store and branch written, so a wrong destination is visible on the first call (`:718-720`). **Naming the destination in the reply makes a misroute visible; it does not stop one, because the agent cannot name the store before the write.**

[n2n-memory](../../systems/n2n-memory/) requires the destination on every call and accepts any directory as one. Each tool takes an absolute `projectPath`, a directory without a project marker is refused, and a directory with a marker but no store is refused until `confirmNewProjectRoot` repeats the root the server detected (`src/handlers/mcp-handlers.ts:46-85`, `src/utils/path-utils.ts:43-77`). The same agent supplies both values, so the handshake stops a write to a subdirectory by mistake and does not stop a write to another project. `.mcp` is itself a root marker, so a cloned repository's committed store is accepted with no handshake, which [ais](../../systems/ais/) refuses (`src/utils/path-utils.ts:9`). **A destination the caller must name is only as narrow as the set of values it may name.**

[Soup.net](../../systems/soupnet/) lets a key carry a default book and refuses rather than redirects when that default has gone. `submitAndSearch` resolves `recipe_book` only within the key's effective write set, and when the key's stored default is outside it, because the owner left that book or the workspace expired, the deposit is refused with the recovery path in the message: *"a recipe must not land in a book its author did not choose"* (`apps/backend/src/services/trace.service.ts:592-614`). The effective set is recomputed from live membership at every request (`apps/backend/src/authz/key-auth.ts:20-29`), so the refusal arrives on the first write after the membership changes.

## Implementation checklist

- Make the destination a required argument of every write and mutate call, and
  reject an empty one.
- Reject a destination that is not one of the caller's writable stores, and list
  the valid ones in the error.
- Resolve and authorize the target before mutation.
- Put a default, if any, only on paths where a human chose the source, never on
  the model-facing tool.
- Route every writer — library, importer, background consolidator — through the
  same check, or record which ones bypass it and what they default to.
- Include target scope in dedupe, conflict, and tombstone checks.
- Record promotions and moves as relations or audit events.
- Require stronger confirmation for shared or organization-wide writes.

## Tests to require

- Omitted, empty and unknown write targets fail with an error, and nothing is
  persisted.
- Private capture never appears in shared stores.
- Read federation does not affect write routing.
- Each writer outside the request path is either behind the same check or tested
  for what it writes when given no destination.
- Promotion preserves provenance and removes or links the predecessor.
- Concurrent moves cannot create two active owners.
- Shared targets enforce authorization independently of the agent tool.

## Related patterns

- [Scope as a first-class key](../scope-as-a-first-class-key/)
- [Governed write gateway](../governed-write-gateway/)
- [Append-only memory audit](../append-only-memory-audit/)

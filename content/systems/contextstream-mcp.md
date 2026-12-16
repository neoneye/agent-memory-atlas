---
title: "ContextStream MCP Server"
eyebrow: "A path is not an identity"
description: "The MIT-licensed Rust client for a closed memory service; its careful work decides which project a folder may write to, by a random Git-directory marker."
root: ../..
page_kind: system
source_name: "contextstream/mcp-server"
source_url: https://github.com/contextstream/mcp-server
revision: bf426ad3ff80de1f1c090d930e2e845aa529d23f
revision_url: https://github.com/contextstream/mcp-server/commit/bf426ad3ff80de1f1c090d930e2e845aa529d23f
analyzed_at: 2026-12-16
archive_name: "contextstream--mcp-server"
licence: "MIT in LICENSE, agreeing with Cargo.toml and package.json; the NOTICE says the backend the client needs is proprietary and not in this repository"
size: "598,458 lines of Rust across seven crates under crates/, in-module tests included; 106,605 of those lines are in `*_tests.rs` files"
activity: "1,691 commits from 12 December 2025 to 16 December 2026, 1,236 of them after 14 September 2026; the pinned commit prepares release 1.0.169"
tests: "6,419 `#[test]` and `#[tokio::test]` attributes in Rust; none run for this report"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "a checkout binding validated on five separate equalities before the git-capture hook may attribute anything to a project, plus a per-caller partition on the shared memory-search cache | crates/mcp-session/src/checkout_identity.rs:699-823, crates/mcp-server/src/hook_handlers/git_common.rs:473-527, crates/mcp-tools/src/domains/scope.rs:803-954, crates/mcp-tools/src/domains/memory.rs:56-78, :161-179, :3520-3542 | `validate_checkout_scope` refuses unless the canonical checkout root, the workspace id, the project id, a random versioned fingerprint stored in Git's common directory, and the configured remote identity all match, each with its own typed error. The git-capture hook calls it before a single field reaches the wire, treats any failure as a quiet no-op, and re-checks project ownership uncached immediately before sending. On the read side the warm-cache key is a length-framed SHA-256 over caller identity, workspace, project, query, node type, limit and the caller's write generation; a caller with no identity gets `None` for the key, which gates both the read and the write | crates/mcp-session/src/checkout_identity.rs:1988-2631 holds 22 identity tests including symlinked marker and config rejection, oversized metadata rejection, duplicate-key config rejection and concurrent establishment converging on one identity; crates/mcp-tools/src/domains/scope.rs:1763-1788 asserts a task-auth workspace does not win over the session's with `assert_ne!`; crates/mcp-tools/src/domains/memory_tests.rs:426-474 asserts two callers get different keys and that neither the raw caller nor the raw query appears in one"
  negative_eval: "the `[GROUNDING]` admission that decides which recalled memories `context()` injects | crates/mcp-tools/src/domains/grounding.rs:519-534, :908-920, crates/mcp-tools/src/domains/session.rs:8493-8612, :10483 | `parse_recall_results_with_policy` drops a recalled hit whose kind, event type or original type is operational telemetry (`operation`, `command_execution`, `file_operation`, `permission_request`) unless it is at most seven days old, counting an unknown age as stale; the admission runs on the default-on grounding path of `context()` | crates/mcp-tools/src/domains/grounding.rs:1470-1490 `stale_operational_telemetry_never_grounds` feeds three aged telemetry hits scored 0.87 to 0.95 above a 0.82 decision and asserts that only the decision survives, by title; :1492-1503 drops an undated telemetry hit; :1505-1521 keeps a fresh one"
stack_storage: "delegated, files"
stack_retrieval: "vector, lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "Typed nodes held by a hosted service — decisions with a rationale and rejected alternatives, events, docs, plans, tasks, transcripts, preferences, facts and lessons — reached through consolidated MCP tools; the client defines the wire contract and the rendering, not the storage"
  storage: "A closed backend reached over HTTPS. What this repository stores locally is identity, configuration and delivery state: a random versioned marker in Git's common directory, a checkout-local config, folder mappings, capture queues and receipts, and a thirty-second in-process result cache"
  retrieval: "Tool actions that post a query with a resolved workspace and project scope and render a typed envelope; `context()` admits recalled hits into a `[GROUNDING]` block after dropping aged operational telemetry and labelling superseded items; a per-caller warm cache answers an identical search inside thirty seconds and says so in the text"
  write: "Tool calls and managed editor and git hooks: commits, pushes, checkouts and merges, every prompt and reply as a transcript, approved plans, and repository runbooks mirrored as docs. A git capture validates the checkout binding, replaces the path with an opaque checkout id and re-checks project ownership before sending"
  update_delete: "A decision is superseded rather than edited, through a typed action that also carries dispute, verify, invalidate and choose-successor; a retiring action needs an id or an exact title. Irreversible actions sit in one `delete` tool whose go-ahead is the agent's own word. Local unbinding and server-side purge are separate documented operations"
  scoping: "Workspace and project resolved from the session, a folder mapping, a task-auth override or an explicit argument, with a stated precedence; a project the API answers 404 for refuses the write rather than moving it; beneath that, a checkout binding that five equalities must satisfy before the git hook may act, and nodes created personal from imported local memory"
  integration: "Consolidated MCP tools in light, lean, standard and complete toolsets, with read-only twins and a separate delete tool, over stdio or an HTTP gateway; managed hooks for Claude Code and other editors, including a PreToolUse hook that denies Claude auto-memory writes and redirects them to ContextStream"
  background: "Managed git hooks that background their own invocation, run git with optional locks disabled and an 800 ms timeout, and fail open; a per-session transcript queue drained in FIFO order under a drain lock"
  trust: "A decision status vocabulary of active, superseded, disputed and verified with a documented server default of active, validated against a constant here and applied by the API; the renderer prints `unknown` rather than inferring a status, and grounding labels a superseded hit instead of dropping it"
  strengths: "A named threat — another folder appearing at a path a project once occupied — answered with a marker whose creation is deliberately separate from its reading; a minimisation boundary enforced twice on purpose, the second time as a whitelist; a cache key that fails closed for an unidentified caller and changes after the caller's own write; a grounding admission with a populated negative case; and 6,419 committed test attributes, many named for the fault they prevent"
  risks: "Everything the memory actually holds is in a proprietary backend this repository does not contain, so status filtering, retention and cross-tenant separation cannot be verified here; project scope accepts a name matched after lowercasing and stripping spaces, underscores and hyphens, so two such projects collide; a write refused with a 400 or 500 project-scope error is retried at a recovered scope whether or not the caller named one; and four dependency manifests changed within the seven-day cooldown"
---

## 1. Executive Summary

The ContextStream MCP server is the open-source Rust client for a hosted memory
service, and what it decides locally is which project a machine may speak for.
Its notable work is a checkout identity that refuses to treat a path as a
project: a random marker in Git's common directory, minted only by explicit
setup and compared on every automatic attribution. Its weakness is structural:
the memories, their statuses and their retention live behind an API this
repository does not contain.

The NOTICE says so directly: *"This MCP server is a client library that connects
to the ContextStream API"*, and the platform *"includes proprietary backend
services not included in this repository."*

**Licence.** The MIT grant covers a client whose function depends on a service
the grant does not reach. The NOTICE states the client *"requires a ContextStream
account and API key to function"*, and the store, the status filter and the
retention policy sit in the proprietary backend it names. The freedom to modify and redistribute is real and applies to the
half of the system that holds no memory. Nothing else in the licence-bearing
files restricts use; the DCO sign-off in `CONTRIBUTING.md` and the trademark
clause in the NOTICE are ordinary.

The header of `checkout_identity.rs` states the threat in one sentence:

> A canonical path is not sufficient identity: a folder or repository can be
> deleted and another one can later appear at the same path.

The answer is a random, versioned marker written into Git's common directory, or
beside the local config for an explicitly linked non-Git folder, and copied into
the checkout-local config, with a rule that matters more than either: *"Creating
the marker is intentionally separate from reading it so ordinary init, context,
and hook paths cannot silently bless a replacement folder."*

Two marks. `scope_enforced` is earned on that binding and on the per-caller
partition of the memory-search cache. `negative_eval` is earned on the grounding
admission that decides which recalled hits `context()` injects, with a committed
case that puts aged telemetry above a real decision and asserts only the decision
survives. `trust_state` is withheld with the vocabulary present — `active`,
`superseded`, `disputed`, `verified` — because the filter is applied on the far
side of the API, and locally a superseded hit is labelled rather than dropped.

## 2. Mental Model

Three boundaries, stacked, and only two of them are visible here.

**The account boundary** is the API key or JWT. It decides what the service will
return, and none of that decision is in this repository.

**The scope boundary** is a workspace id and a project id resolved before every
call. They come from the initialised session, a folder mapping, a task-auth
override, the client config, or an explicit tool argument, in a stated
precedence, and they go on the wire as parameters.

**The checkout boundary** is local and is the one this client enforces itself. A
folder is bound to a project only if a marker it cannot have guessed is present
in two places and agrees with itself, and the configured remote still matches.
Nothing about that binding is asked of the server.

The third exists because the first two are not enough for a writer nobody typed a
command to start. A managed git hook fires on `post-commit` with no human in the
loop, and the path it is standing in is whatever is at that path today.

Once a memory reaches the service, how it becomes a belief and how it stops being
one is the service's business. The client sees two edges of that state machine.
On the way in, a decision can be created with alternatives and a `supersedes`
pointer, and later moved by `supersede`, `dispute`, `verify`, `invalidate` or
`choose_successor`. On the way out, recalled items pass a local admission before
they reach the agent's context: aged operational telemetry is dropped, a
superseded item is kept and labelled *"follow the successor instead"*, and a
decision conflict is flagged for the user to settle.

```mermaid
%% caption: Two local gates sit either side of a store this repository does not contain — the checkout binding before the git hook may attribute anything, and the grounding admission and per-caller cache before recalled material reaches the agent.
flowchart TD
  HOOK["Managed git hook<br/>commit, push,<br/>checkout, merge"]
  AGENT["Agent write tool<br/>memory, session"]
  SEARCH["memory search"]
  BIND["validate_checkout_scope<br/>root, workspace,<br/>project, marker,<br/>remote all equal"]
  DROP["Quiet no-op<br/>nothing attributed"]
  FRESH["get_project_fresh<br/>project still in<br/>workspace, else<br/>project dropped"]
  RESOLVE["resolve_write_scope<br/>a 404 project<br/>refuses, moves nothing"]
  CACHE["Warm cache, 30 s<br/>key: caller, scope,<br/>query, write generation"]
  ANON["No caller identity<br/>cache bypassed"]
  API[("ContextStream API<br/>store, statuses,<br/>retention: not here")]
  GROUND["Grounding admission<br/>aged telemetry dropped<br/>superseded labelled"]
  PROMPT["Agent context"]

  HOOK --> BIND
  BIND -.->|"any field differs"| DROP
  BIND -->|"all five hold"| FRESH --> API
  AGENT --> RESOLVE --> API
  SEARCH --> CACHE
  CACHE -.-> ANON
  CACHE -->|"miss"| API
  API --> GROUND --> PROMPT
```

## 3. Architecture

Seven crates build one binary, `contextstream-mcp`: `mcp-types`, `mcp-client`
(the HTTP client and wire sanitisers), `mcp-session` (checkout identity, folder
mappings, auto-init), `mcp-tools` (tool handlers, scope resolution, grounding,
caches), `mcp-server` (transports, setup wizard, hook handlers),
`mcp-model-registry` and `mcp-acceleration-products`. The last is compiled only
behind a `remote-acceleration` feature for the hosted HTTP gateway, and its
providers call ContextStream APIs rather than holding data
(`crates/mcp-acceleration-products/src/lib.rs:1-7`).

The binary runs as a stdio MCP server, as an HTTP gateway, and as the target of
managed hooks the setup wizard writes into editors and into `.git/hooks`. The
gateway reads any workspace under a service token, so before a warm-cache,
analytics or job provider acts for a caller it asks the API with the caller's
own credentials whether that caller can read the scope, and remembers the answer
for ten minutes (`crates/mcp-tools/src/domains/caller_access.rs:1-80`).

### Deployment and ergonomics

- **What has to be running:** the hosted ContextStream API. Nothing is stored
  without an account or a guest trial.
- **Local and offline:** not possible. The local state is identity,
  configuration, queues and caches.
- **Install:** a release binary fetched by a shell or PowerShell script, or an
  npm launcher that verifies the exact-version binary before running it.
- **Repairable by hand:** the local files are JSON and a one-line marker. The
  memory itself is reachable only through the API.

## 4. Essential Implementation Paths

- **Bind.** `validate_checkout_scope` reads the checkout-local config with a JSON
  parser that rejects duplicate keys, then compares the canonical root, the
  workspace id, the project id, the stored `repository_fingerprint` against the
  marker currently in the checkout, and the configured remote identity, returning
  a distinct typed error for each
  (`crates/mcp-session/src/checkout_identity.rs:715-823`). A binding records its
  identity kind, Git or folder, and the reader never falls back from one to the
  other, *"changing the marker source would silently bless a replacement
  directory"* (`:481-496`).
- **Mint.** `ensure_repository_fingerprint` creates the marker with
  `create_new` and mode `0o600`, and a concurrent loser waits up to two seconds
  for the winner's write to land (`:533-586`, `:682-696`). Its doc comment
  restricts callers to explicit setup, rebind or index after a server-side
  ownership check.
- **Capture.** `capture` resolves scope from the checkout-local config only,
  overwrites any hook or environment scope under the comment *"Incoming
  hook/environment scope may never override the checkout"*, validates the
  binding, substitutes `binding.checkout_id` for `repo_path`, canonicalises the
  remote, re-reads the config, and asks the API uncached whether the project
  still belongs to the workspace, dropping project attribution if not
  (`crates/mcp-server/src/hook_handlers/git_common.rs:473-527`).
- **Minimise.** `vcs_local_event_body` runs `sanitize_checkout_id`, which accepts
  only `checkout-v1:<uuid>`, and `sanitize_repository_url`, which requires http
  or https and rebuilds the URL without credentials, query or fragment
  (`crates/mcp-client/src/client.rs:24764-24861`).
- **Resolve.** `resolve_read_scope` prefers the initialised session over a
  task-auth override, adopts a folder mapping only when no workspace was passed,
  drops an inaccessible folder workspace, and ignores an explicit project from
  another workspace, attaching a note each time
  (`crates/mcp-tools/src/domains/scope.rs:803-954`).
- **Ground.** `context()` starts `proactive_grounding_recall`, whose results pass
  `parse_recall_results_with_policy` before `format_grounding_block` renders them
  (`crates/mcp-tools/src/domains/session.rs:8493-8612`, `:10483`;
  `crates/mcp-tools/src/domains/grounding.rs:873-977`).
- **Cache.** `memory_search_cache_key_for_caller` returns `None` without a caller
  identity or a workspace, and both the lookup and the insert are gated on the
  key (`crates/mcp-tools/src/domains/memory.rs:56-78`, `:161-179`, `:3520-3542`).

## 5. Memory Data Model

The unit is a typed node the service holds. This repository defines the wire
shape and the rendering, and the decision type carries the most structure:
`CreateDecisionInput` carries a title, content, a `rationale`, `alternatives` as
strings or `{option, rejected_reason}` objects, a `scope`, a `confidence`, a
`supersedes` pointer that accepts an id *or* lookup text, a category, tags and an
optional `is_personal` (`crates/mcp-tools/src/domains/memory.rs:4225-4243`).

A rejected alternative recorded with its reason is the material a tombstone is
made of. Its one reader here is `compose_decision_content`, which writes it into
the decision text as *"— rejected: {reason}"* (`:4290-4323`); nothing consults it
when a later decision is written, and whether the service does is not visible.
So `tombstone` is withheld with the material named.

Status is a constant:

```rust
pub const DECISION_STATUSES: &[&str] = &["active", "superseded", "disputed", "verified", "all"];
```

`normalize_decision_status` lowercases and rejects anything outside it with a
message naming the valid set (`:3967-3982`). The documented default is `active`,
applied by the server. So the vocabulary, the validation and the rendering are
here; the stored field and the filter that withholds a superseded decision from a
default read are not, and the local reader that does see a status, the grounding
admission, labels a superseded hit and keeps it (`grounding.rs:487-496`,
`:925-935`, `:1190-1192`). That is the whole of the `trust_state` judgement.

Personal scope is a second axis the client sets and the server enforces.
`local_memory_import.rs` copies Claude Code auto-memory files into ContextStream
once each, every node created with `is_personal: Some(true)` so *"only that person
can read the nodes until they share them"*, with a receipt per content hash
making a second run a no-op
(`crates/mcp-server/src/setup/local_memory_import.rs:1-11`, `:199`, `:267`).

## 6. Retrieval Mechanics

A read is a tool action that posts a query with the resolved workspace and
project and renders the returned envelope as text an agent can act on. Three
local decisions sit in that path.

**The renderer does not guess.** `render_decisions_envelope` carries the comment
*"Missing typed fields render as `unknown` / `none`; nothing is inferred"*, and
prints `status=unknown` when the payload has no status rather than defaulting to
active (`memory.rs:4058-4216`, `:4120`). The committed parity-eval case
`decisions-about-x` requires the markers `status=unknown` and `[PARTIAL]
decisions_envelope:` together (`crates/mcp-tools/src/domains/parity_eval_tests.rs:43-47`).

**Grounding admits, then labels.** Recalled items reach the `[GROUNDING]` block
of `context()` only after an admission: a score or lexical-evidence threshold,
then a freshness rule for operational telemetry, whose comment gives the reason —
*"A permission prompt or subagent lifecycle event from months ago is never
'prior work for this message'; unknown age counts as stale"* (`grounding.rs:530-534`,
`:908-920`). Admitted items that are superseded, historical status snapshots or
past their kind's freshness window are kept and marked, and the rendered block
tells the agent to refresh or follow the successor (`:1186-1196`).

**The cache fails closed and forgets after a write.** A thirty-second warm cache
sits in front of `memory(action="search")`, keyed by a length-framed SHA-256 over
the caller identity, workspace, project, query, node type, limit, the caller's
memory-write generation and the process's link generation (`memory.rs:127-159`).
The framing writes each field as its length and then its bytes, so no crafted
query can impersonate another field boundary. `AnonymousHttp`, review-credential
connections and missing task-local identity get no key, *"anonymous HTTP must
bypass caches entirely"* (`crates/mcp-types/src/config.rs:847-867`). An answer
that read a linked workspace is never stored (`memory.rs:63-66`), and a hit is
returned with a `[MEMORY_CACHED]` prefix naming the window.

## 7. Write Mechanics

The interesting writers are the ones nobody invoked. Managed hooks on
`post-commit`, `pre-push`, `post-checkout` and `post-merge` dispatch into
`git_common.rs`. Its header sets the posture: every helper is fail-open, git
runs with `GIT_OPTIONAL_LOCKS=0` and an 800-millisecond timeout, and *"Git must
never be blocked or slowed by capture."* Lifecycle hooks capture every prompt and
reply as a transcript, secret-scrubbed and capped at 16 KiB, queued under a
per-session lock and drained in FIFO order
(`crates/mcp-server/src/hook_handlers/transcript_capture.rs:1-18`). PostToolUse
hooks save an approved plan as a plan with linked tasks and mirror repository
runbooks, ADRs and postmortems as docs
(`crates/mcp-server/src/hook_handlers/durable_capture.rs:1-12`).

Fail-open is the right default for a git hook and the dangerous one for
attribution, which is why the git-capture scope handling is not fail-open at
all. The binding must validate or nothing is sent. The legacy `repo_path` wire
field carries an opaque `checkout-v1:<uuid>`. A session hint is applied
only within 120 seconds so *"stale tags from old sessions never attach."* The
`checkout_binding_matches` gate guards background ingest, reroot and
deletion-capable refresh in the same way (`crates/mcp-session/src/auto_init.rs:274-284`).

The minimisation rules are enforced twice, and `docs/data-handling.md:587-588`
says so: *"when the validated checkout binding is converted to an event and again
immediately before the HTTP request is built."* The second copy is a whitelist
rather than a repetition, it can only narrow, and
`vcs_local_event_body_drops_raw_paths_and_invalid_remotes` passes
`/Users/alice/private-project` and asserts the field is absent from the body
(`client.rs:35632-35648`).

The client also displaces a host's own memory. A PreToolUse hook denies writes to
Claude Code auto-memory files and tells the agent where to route each kind
instead, unless `CONTEXTSTREAM_ALLOW_LOCAL_MEMORY` or a stored preference keeps
local memory on (`crates/mcp-server/src/hook_handlers/pre_tool_use.rs:1966-2003`).

### Operational cost

Agent writes block on one HTTP call. Hook writes are backgrounded and do not
block git or the editor. A write is retrievable when the service has indexed it,
which the client cannot observe. No local pass rewrites the store. On the read
side the grounding block holds five hits by default and at most twelve
(`grounding.rs:439-445`, `:975`), and it arrives in `context()` output rather
than in a system prompt.

## 8. Agent Integration

Consolidated tools — `memory`, `session`, `search`, `project`, `workspace` and
others — are offered in light, lean, standard and complete toolsets, in router or
consolidated modes, over stdio or an HTTP gateway
(`crates/mcp-tools/src/registry.rs:2420-2423`, `:3007`, `:3051`).
`registry_tests.rs` asserts that particular tools are absent from the light and
standard sets, which is how a tier promise is kept.

Irreversible actions are listed in one `delete` tool annotated destructive, and a
call naming a moved action on its old tool is refused with the call to make
instead (`crates/mcp-tools/src/domains/destructive.rs:1-32`). Read-only twins of
the consolidated tools accept only read actions, for clients that ask a person to
confirm every possible write (`read_only.rs:1-15`). The go-ahead for `delete` is
not a person: *"the `delete` tool and an agent run never ask at all: the go-ahead
is then the agent's own word that the person agreed"* (`crates/mcp-tools/src/go_ahead.rs:1-8`).
`verify` and `dispute` sit beside `supersede` in the agent's
`decision_action`, so `human_review` is withheld.

Scope recovery is reported back. When a write fails, `recover_write_scope_after_project_error`
refuses outright on a 404 — *"Nothing was written, and no other project was
chosen for it"* — and retries at a recovered scope only for an access error when the caller
named no scope, or for a 400 or 500 project-scope error. The result carries
`scope_recovered`, `stale_project_id` and `requested_project_id`
(`scope.rs:653-774`). `rules_notice_never_names_a_phantom_tool` asserts no
notice template references a tool that does not exist
(`crates/mcp-tools/src/notices.rs:170-180`).

## 9. Reliability, Safety, and Trust

The identity layer is where this repository spends its care, and the test names
show the threat model. Twenty-two cases in `checkout_identity.rs` cover, among
others:

- a symlinked git config, marker directory or folder marker, rejected;
- oversized gitdir metadata, and an oversized git config rejected *without
  unbounded reading*;
- non-git directories failing closed **without creating metadata**;
- duplicate config keys, and an invalid checkout id, failing closed;
- a remote on local disk counted as no remote;
- concurrent explicit establishment converging on one identity.

The bounds beside them are 4 KB of gitdir metadata, 256 KB of git config and
eight levels of include depth (`:23-25`).

Two cases in `session_tests.rs` are about not keeping what should not be kept: a
remote is normalised to strip `alice:secret@` before it becomes project identity,
and an invalid remote produces an error asserted *not* to echo its input
(`crates/mcp-tools/src/domains/session_tests.rs:297-319`).

What cannot be checked from here is larger than what can. Whether a `superseded`
decision is withheld from a default read, whether a purge deletes, whether two
tenants are separated, whether a personal node stays personal — all of that is
behind the API, and this is a reading of a client.

Three local behaviours are risks. Project scope accepts a *name* as well as a
UUID, matched after lowercasing and stripping spaces, underscores and hyphens
against the first 200 projects listed (`scope.rs:52-115`), so `my-project` and
`My Project` are one scope. A write refused with a 400 or 500 project-scope error
is retried with the explicit project ignored, and that branch does not check
whether the caller named one (`:705-724`). And an explicit project belonging to
another workspace, under a workspace the caller or folder pinned, is replaced by
the folder's project with a note (`:432-439`).

## 10. Tests, Evals, and Benchmarks

6,419 test attributes, 106,605 lines in `*_tests.rs` files, run by `cargo test`.
I ran nothing: no cargo, no npm, no binary.

The parity eval corpus is the most unusual piece. Each case names the prompt an
agent would send, the tool and action that must answer it, and the text markers
the rendered result must contain, run against a routing mock of the hosted API
(`parity_eval_tests.rs`). It is an eval over *rendering*, the half a client can
legitimately test.

`negative_eval` is earned on the grounding admission. `stale_operational_telemetry_never_grounds`
feeds four recalled hits — a permission request at 0.95, a stop checkpoint at
0.92 and a subagent event at 0.87, all months old, and a decision at 0.82 — and
asserts the result has exactly one hit, titled with the decision
(`grounding.rs:1470-1490`). The populated control rules out a vacuous pass, and
`fresh_operational_event_still_grounds` shows the rule is age, not kind
(`:1505-1521`). The other must-not assertions here guard what is sent or keyed:
credentials absent from a remote, a raw path absent from a request body, a raw
query absent from a cache key, a linked-workspace answer absent from the cache
(`memory_tests.rs:389-423`).

The README reports LongMemEval-S at 96.8% (484/500) and LoCoMo at 95.7%
(1474/1540), run through the production API. Those measure the hosted service,
not this tree. The linked page names the judges, `gpt-4o-2024-08-06` and
gpt-4o-mini by majority vote, and offers no per-question file. No result file
for either benchmark is committed. No paper is cited.

## 11. For Your Own Build

### Steal

- **Do not let a path be an identity.** A folder can be deleted and replaced; a
  repository can be re-cloned by someone else. A random marker written once and
  compared thereafter costs almost nothing.
- **Separate minting from checking.** Make creating the marker a different code
  path from reading it, so no ordinary call can bless a replacement folder as a
  side effect. A "create if missing" on an identity check removes the protection.
- **Fail open on the work, fail closed on the attribution.** A commit hook must
  not break `git commit`, so the quiet no-op is correct, and it has to be the
  default when scope cannot be proved rather than the fallback after a guess.
- **Make the second copy of an invariant a whitelist.** A first copy that builds
  the value and a second that accepts one exact shape cannot drift in the
  dangerous direction.
- **Length-frame a cache key and fold in the caller's write generation.** The
  framing closes delimiter collisions; the generation stops a search made before
  a write from being replayed after it.
- **Give recalled telemetry a freshness rule, and test it against a real hit.**
  A must-not case with a surviving control in the same set is the version that
  cannot pass on an empty result.

### Avoid

- **Fuzzy matching on a scope key.** A name normalised by dropping separators is
  a convenience for the agent and a collision for the user.
- **Moving a refused write to a scope the caller did not choose.** The 404 path
  here refuses and names the folder's project instead; a recovery path that
  relocates a write is safe only when the same rule covers every error class.
- **A confirmation whose answer is the agent's own word.** If the destructive
  tool takes the go-ahead from the caller, the annotation is the only guard.

### Fit

Adopt this if you are using the ContextStream service and want to know what the
client does on your machine: it is careful, heavily tested, and specific about
what it sends. Read `checkout_identity.rs` if an automatic writer of yours
attributes content by path. Walk away if you need to inspect or own the memory
semantics: nothing that decides what is believed, kept or forgotten is in this
repository, and the client moved by 1,236 commits in one quarter, which is a
vendor's release cadence rather than a library's.

## 12. Open Questions

- The decision statuses are validated here and applied there. Does the service
  withhold a `superseded` decision from a default read, or rank it down?
- `alternatives` carries `rejected_reason` per option. Does the service ever
  consult a rejected option when a later decision is written?
- Project-name matching normalises away spaces, underscores and hyphens. Is there
  a uniqueness constraint on the normalised form server-side?
- The README's LongMemEval-S and LoCoMo figures are reported for the production
  API. Is a per-question result file published anywhere?

## Appendix: File Index

- **Checkout identity:** `crates/mcp-session/src/checkout_identity.rs` — the
  header threat statement (1-10), bounds (23-25), `RepositoryFingerprint`
  (41-68), `current_checkout_fingerprint` (481-496),
  `ensure_repository_fingerprint` (533-586), `validate_checkout_binding`
  (699-711), `validate_checkout_scope` (715-823), the 22 tests (1988-2631);
  `crates/mcp-session/src/auto_init.rs:194-214`, `:274-298`.
- **Hook capture:** `crates/mcp-server/src/hook_handlers/git_common.rs` — the
  fail-open header (1-10), `capture` (473-527);
  `transcript_capture.rs`, `durable_capture.rs`, `pre_tool_use.rs:1966-2003`;
  `crates/mcp-server/src/setup/local_memory_import.rs`.
- **Minimisation:** `crates/mcp-client/src/client.rs:24764-24861`
  (`vcs_local_event_body`, `sanitize_checkout_id`, `sanitize_repository_url`),
  `:35632-35648` (the dropped-path test).
- **Scope resolution:** `crates/mcp-tools/src/domains/scope.rs` —
  `parse_project_scope_id` (52-115), `resolve_write_scope_inner` (323-602),
  `recover_write_scope_after_project_error` (653-725),
  `attach_scope_recovery_metadata` (727-774), `resolve_read_scope` (803-954), the
  tests (1700-2298); `caller_access.rs`.
- **Decisions:** `crates/mcp-tools/src/domains/memory.rs` — `DECISION_STATUSES`
  (3948), `normalize_decision_status` (3967-3982), `render_decisions_envelope`
  (4058-4216), `CreateDecisionInput` (4225-4243), `DecisionActionInput`
  (4247-4259), `compose_decision_content` (4290-4323), the all-status lookup
  (4342-4366).
- **Grounding:** `crates/mcp-tools/src/domains/grounding.rs` — `is_superseded`
  (487-496), the telemetry rule (519-534), `parse_recall_results_with_policy`
  (873-977), the rendered labels (1186-1196), the tests (1297-1804);
  `crates/mcp-tools/src/domains/session.rs:8493-8612`, `:10483`.
- **Cache:** `crates/mcp-tools/src/domains/memory.rs:40-179`, `:3520-3542`,
  `crates/mcp-tools/src/domains/result_cache.rs`,
  `crates/mcp-tools/src/domains/atlas_warm_cache.rs`,
  `crates/mcp-types/src/config.rs:847-867`.
- **Tool surface:** `crates/mcp-tools/src/registry.rs`, `destructive.rs`,
  `read_only.rs`, `crates/mcp-tools/src/go_ahead.rs`.
- **Evals and tests:** `parity_eval_tests.rs`, `memory_tests.rs:389-474`,
  `session_tests.rs:297-319`, `crates/mcp-tools/src/notices.rs:170-180`.
- **Documentation:** `docs/data-handling.md`, `docs/architecture.md`, `NOTICE`,
  `SECURITY.md`.

### Recorded searches

Run with `git grep` from the tree root at the pinned revision. Each pattern was
checked against a term it ought to match.

- `git grep -n -E '\.append\(true\)' -- crates` — `crates/mcp-client/src/client.rs:3167` (a scan cursor's seen-path file) and `crates/mcp-session/src/git_exclude.rs:181` (a `.git/info/exclude` line); no local append-only record of memory mutations.
- `git grep -n 'DECISION_STATUSES' -- crates` — `memory.rs:3948`, the constant; `:3972`, `:3977`, the validator; `:4956`, `:8804`, two schema descriptions. No local read filters on it.
- `git grep -n 'rejected_reason' -- crates/mcp-tools/src/domains/memory.rs crates/mcp-tools/src/domains/session.rs` — the field comment at `memory.rs:4231`, `compose_decision_content` at `:4308`, and schema descriptions at `memory.rs:8832` and `session.rs:19872`; nothing consults it on a later write.
- `git ls-files | grep -i -E 'longmemeval|locomo'` — no match; control `git ls-files | grep -i -c bench` — 5.
- `git grep -n -i -w -E 'arxiv|bibtex|doi' -- '*.md'` — no match, and `git ls-files | grep -i -c 'citation.cff'` — 0; control `git grep -c -i -w 'benchmarks' -- README.md` — 7.

## History

**2026-12-16** — [`bf426ad3ff80de1f1c090d930e2e845aa529d23f`](https://github.com/contextstream/mcp-server/commit/bf426ad3ff80de1f1c090d930e2e845aa529d23f) — 1,236 commits on. The binding and the cache partition held; `scope_enforced` stands. `negative_eval` is added on the grounding admission, whose committed case was already present at `cdf0b38`, so the earlier withholding was wrong at that pin ([section 10](#10-tests-evals-and-benchmarks)). Two published claims were wrong at `cdf0b38`: the identity tests numbered 20, not 22, and the project-scope recovery branch was never gated on the caller naming no scope. Upstream since made a project 404 refuse a write rather than relocate it, and added the caller's write generation to the cache key ([section 8](#8-agent-integration)). Screened: one auto-run surface (`server.json`), two build-time paths (`build.rs`, `prepublishOnly`), four manifests inside the seven-day cooldown. Read with `git grep` and `sed`; nothing installed, built or run.

**2026-09-17** — [`cdf0b38658a54bad5335e00bf022d10f7901a465`](https://github.com/contextstream/mcp-server/commit/cdf0b38658a54bad5335e00bf022d10f7901a465)
— first reading, at the head of `main`, 455 commits and nine months in. Screened
with `scripts/screen_repo.py` first: one auto-run surface (`server.json`, an MCP
manifest declaring a start command), two build-time execution paths (a cargo
`build.rs` and an npm `prepublishOnly`), and ten dependency manifests changed
within the seven-day cooldown, `Cargo.lock` among them. Nothing was installed,
built or run — no cargo, no npm, no binary downloaded, and the install script in
the README was read as text. One mark. `trust_state` is withheld with its
vocabulary present: `DECISION_STATUSES` is a constant here and the validator
rejects anything outside it, but the stored status and the filter that withholds a
superseded decision are in a backend this repository does not contain.
`tombstone` is withheld with its material named — `alternatives` carries a
`rejected_reason` per option and nothing here reads one back. `audit_log`,
`human_review` and `bitemporal` are withheld for the same reason: no local store
holds an event, an approver or a validity axis. `negative_eval` is withheld
because the genuine must-not assertions in the tree are about what is *sent* and
*keyed*, not about what is retrieved.

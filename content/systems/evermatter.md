---
title: "Evermatter"
eyebrow: "Governed memory over a Markdown vault the user owns"
description: "An MCP memory server over an owned Markdown vault: typed agent-authored notes, supersession by pointer, dated claim validity and a per-principal release plane."
root: ../..
page_kind: system
source_name: "substrate-systems/evermatter"
source_url: https://github.com/substrate-systems/evermatter
archive_name: "substrate-systems--evermatter"
revision: dbab58fc5ac8856f80aef6047ecd7bed3286a4e5
revision_url: https://github.com/substrate-systems/evermatter/commit/dbab58fc5ac8856f80aef6047ecd7bed3286a4e5
analyzed_at: 2026-12-16
licence: "FSL-1.1-ALv2 from v0.202.0: no competing commercial use, each version Apache-2.0 two years after release; earlier releases AGPL-3.0-or-later; client plugins Apache-2.0"
size: "858,748 lines of hand-written Python in 1,070 files under src/, roughly 640,000 without blank lines, comments and docstrings; the count includes 12,240 lines of hook scripts duplicated byte for byte from plugins/claude-code/hooks and the two alias packages, and excludes the Studio JavaScript, the sample vault, and 104,136 lines of Python under infra/"
activity: "3,812 commits on main by 3 contributors, one of them a release bot, 27 June – 15 December 2026"
tests: "36,964 pytest functions in 1,912 test files, 1,122,708 lines of Python under tests/"
capabilities: "scope_enforced, audit_log, negative_eval"
capability_evidence:
  scope_enforced: "vault pages — per-principal release plane on search_memory and recall_context | src/evermatter/governance/policy.py:142, :2588-2599; src/evermatter/governance/membership.py:1-10; src/evermatter/commands.py:3398-3402, :8396-8402; src/evermatter/governance/principal.py:493-541, :574-595; src/evermatter/command_surface.py:1171-1175 | A `_Governance/` scope selects pages by the `projects`, `tags`, `types` and `classes` frontmatter the page carries, by explicit refs or sensitivity, or by path; a rule sets a disclosure ceiling per audience. `op_find` calls `egress.annotate_hits` on every hit after `find()` returns and before assembly, and `op_activate_context` does the same, abstaining if the release plane fails. The audience comes from the transport and an unbound principal resolves to the most restrictive one. Authoring and committing the policy is owner-only (`governance/tool.py:170-182`) | an ungoverned vault is open, and the stdio agent is the owner, so the predicate binds remote and Cloud callers, not the agent on the owner's machine. Path selectors are a partition in all but name; the key-based selectors are the ones the mark rests on"
  audit_log: "vault pages — Knowledge Base/log.md in file mode, and the append-only `store_audit` table in store mode | src/evermatter/vault.py:12901-12940, :13151-13171; src/evermatter/replace.py:806-817; src/evermatter/collection_store/schema.py:398-410, :1089-1101; src/evermatter/vault_store/write.py:1481-1513 | `plan_log_writes` prepends one dated heading naming the op and the path, with the caller's `why` and, where the semantic writer supplies it, an operation fence holding before and after content hashes; it goes into the same `batch_atomic_write` as the page change. In store mode every commit inserts one `store_audit` row per path — revision, operation from a closed set, origin, sha256, reason, time — in the same transaction, and triggers abort any UPDATE or DELETE on the table | store mode is opt-in at this pin. `log.md` is rewritten whole on every write, names no actor, and is an ordinary vault file that no tier-2 file tool names in a guard. `logs/mutations.jsonl` is best-effort and its rotation replaces the previous `.1` file (`src/evermatter/mutation_journal.py:1-11`, `:117-131`)"
  negative_eval: "vault pages — find and recall_context read paths | tests/test_access.py:97-108; tests/test_working_set_keyless_continuity.py:392-421 | `test_find_hides_excluded_tree` writes a page with a unique marker, asserts `find` returns it, excludes its folder in `_access.yaml`, and asserts the same query no longer returns it. `test_a_withheld_page_in_a_guests_thread_answers_as_an_absent_one` puts a Research scope at ceiling 0 for an external audience, records the guest's activation packets before and after a heat event on a withheld page, asserts the two are equal, and asserts the permitted page is the resolved anchor | both modules are outside `tests/harness_modules.txt`, so they run in the core CI tier, and neither skips. The `op_find` governance case (`tests/test_governance_egress.py:707-719`) asserts only absence and passes on an empty result; the `annotate_hits` case at `:584-592` has a positive control but runs on synthetic hits"
stack_storage: "files, sqlite"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A typed Markdown page in the vault's Knowledge Base folder: a Source, an Evidence artifact, a compiled note (insight, pattern, failure, research-note, experiment, production-log), an entity, a Record or a Planning item, with semantic units inside it that may carry a verdict, modality, credence, check_by, as_of and until"
  storage: "The user's Markdown/Obsidian vault in the default file mode, with per-machine SQLite sidecars for FTS5, embeddings, the wikilink graph and review state; an opt-in store mode on Linux makes one per-vault SQLite store canonical for page bytes, indexes and audit and projects Markdown out of it"
  retrieval: "search_memory fuses BM25 over FTS5, bge embeddings and one-hop wikilink neighbours by weighted RRF, with an optional cross-encoder rerank; recall_context compiles a bounded working-set packet or abstains; superseded pages are halved in score, not dropped; units past their until date are served as history"
  write: "Explicit and agent-authored through typed MCP, CLI or REST tools: create_note, capture_source, preserve_evidence, edit_note, observe_memory, supersede_note, record_memory, episode_memory. No model extracts anything; hooks only remind the agent to search or save"
  update_delete: "supersede_note marks the old page status superseded with a superseded_by pointer and writes the successor; edit refuses a superseded page; delete moves a file to _trash with a sidecar; Sources and Evidence refuse delete and replace, and an enrolled Source can be erased only under a host policy that is off by default. No tombstone"
  scoping: "Governance policy in _Governance: scopes select pages by frontmatter projects, tags, types, classes, refs or path, rules cap disclosure per audience, and a release plane drops withheld hits on search_memory and recall_context. Local stdio and the shared REST key are the owner and see everything; Cloud tenants get one vault per cell"
  integration: "FastMCP server over stdio or HTTP; 52 product commands and 38 public MCP tools from one registry, also exposed as CLI and REST; a Claude Code plugin with ten skills and Stop, UserPromptSubmit, PreCompact, SessionEnd and SessionStart hooks; Codex and Gemini clients; a browser Review Studio; Evermatter Cloud cells behind OAuth"
  background: "A file watcher keeps indexes fresh; a media worker child runs OCR, ASR and CLIP; an opt-in idle dreamer proposes upkeep and, with sensing on, runs an NLI model in a child process; none of them writes the vault"
  trust: "No candidate or verified state. Page status maps to five lifecycle classes (live, pending, superseded, retired, abandoned); unit verdicts are authored and never filter; a procedure page carries an owner approval that gates the methods lane, and the agent can grant it. Review decisions dismiss lint signals, not memories"
  strengths: "Writes, index updates and the log entry commit in one atomic batch, and store mode adds an append-only audit table; the release plane runs after the shared result cache and fails closed on an unbound principal; supersession keeps both pages and refuses edits to history; an expired claim is served labelled as history; negative controls in the activation benchmark are asserted to be load-bearing"
  risks: "Superseded conclusions stay retrievable at half score; the agent holds every review verb the Studio uses, approve_procedure included; log.md is an editable vault file with no actor; raw Sources are erasable only when enrolled and a host policy allows it; the server refuses to run on macOS; the surface is very large for one maintainer"
---

## 1. Executive Summary

Evermatter is an MCP memory server over a Markdown or Obsidian vault the user
already owns. The agent writes typed pages — sources, evidence, compiled notes,
entities, records, plans — and the server indexes them for hybrid search and a
bounded working-memory packet. Notable is its governance: a per-principal
release plane decides every hit before it leaves, every write commits with its
log entry in one atomic batch, and supersession keeps both pages. Weak is
epistemics: a superseded conclusion is only halved in score, nothing marks a
memory as unconfirmed, and the agent holds every review verb.

The project was published as `kb_mcp`, renamed exomem in release 0.2.0 on 1
July 2026, and renamed Evermatter on 24 November 2026 in release v0.202.0,
moving from `Artexis10/exomem` to `substrate-systems/evermatter` (`CLA.md`;
`docs/licensing/licence-change.md`). In code the rename is complete
for the product surface and deliberately partial underneath. The distribution
and the real package are `evermatter`, from 7 December 2026 for the import
package, and `CHANGELOG.md` uses the new name. `exomem` remains a CLI entry
point and, with `kb_mcp`, a permanent import alias (`pyproject.toml:279-317`).
`EXOMEM_*` environment names are accepted beside `EVERMATTER_*`
(`src/evermatter/__main__.py:325-329`), and the `log.md` provenance fence is
named `exomem-operation-v1` (`src/evermatter/vault.py:12928`). No Python source
file carries a licence header.

**Licence.** The Permitted Purpose clause of FSL-1.1-ALv2 excludes any
*"Competing Use"*, which includes a commercial product or service that
*"offers the same or substantially similar functionality as the Software"*, so a
hosted memory service built on this code is outside the grant for two years
per release (`LICENSE`). The licence replaced AGPL-3.0-or-later on 24 November
2026 in `49da4f42030b91916953a89545b480340b398bfe`, from release v0.202.0.
AGPL allowed that commercial service on condition of publishing its source, and
`docs/licensing/licence-change.md` keeps v0.201.0 and every earlier commit
under AGPL. The CLA's section 1 grants the maintainer a sublicensable licence
*"under any licence terms"*, bounded only by section 3's promise of an
OSI-approved licence within two years.

The server calls no language model to write memory. Its own phrase is
*"Measures, never judges"* (`README.md`): search, extraction, embeddings, file
writes and graph checks are deterministic, and every conclusion is authored by
the client model through a typed tool. The vault stays readable and editable by
hand. In the default file mode the SQLite sidecars are rebuildable projections
of it; in the opt-in store mode the relation inverts (section 3).

The engineering is heavy, and most of it defends the boundary between the vault
and whoever reads it, or keeps the derived stores consistent with the files.
The memory model beside it is simpler: a page, its frontmatter status, a
`supersedes`/`superseded_by` pair, and semantic units that may carry dates and
a verdict.

Three marks: `scope_enforced` on the release plane, `audit_log` on `log.md` and
the store-mode audit table, and `negative_eval` on two read-path cases with
positive controls. Section 9 names the four withheld and the near-miss behind
each, including the validity dates semantic units carry.

## 2. Mental Model

A memory is a Markdown page with YAML frontmatter under `Knowledge Base/`. Its
folder is derived from its type, and Sources are further placed by an open
`source_kind` and `domain` vocabulary. A page becomes memory when a governed
write commits it. There is no candidate stage: the agent drafts, the server
validates shape, links, semantic units and provenance, and the page is live and
searchable once the batch lands.

**Two layers are append-only.** Sources and Evidence are raw input and proof.
`delete` refuses them with *"Deletions are forbidden — supersede instead"*
(`src/evermatter/delete_file.py:293-303`), and `replace` refuses them too
(`src/evermatter/replace.py:9-10`). The one writer that revises a Source is the
episode recorder, which rewrites only the caller's own recap page and keeps its
previous bytes (`src/evermatter/episode_memory.py:1-12`). A Source captured
under erasure custody can be erased by `erase_captured_source`, which refuses
unless a host policy names its identity system; that policy is off by default,
and store-mode vaults refuse (`docs/source-capture.md:154-198`).

**A compiled conclusion stops being current by supersession.** `supersede_note`
sets the old page's `status: superseded` and `superseded_by`, and writes the
new page with `supersedes` (`src/evermatter/replace.py:1-17`). Inbound links
keep pointing at the old page. `edit` then refuses the superseded page —
*"Don't edit history"* (`src/evermatter/edit.py:715-726`). Page status maps
through a registry to five lifecycle classes, `live`, `pending`, `superseded`,
`retired` and `abandoned` (`src/evermatter/lifecycle_statuses.py:17-18`).

**A claim stops being current when its own date passes.** A rich semantic unit
may carry `as_of` and `until`, authored through `observe_memory`
(`src/evermatter/commands.py:10079-10123`). From the day after `until`, at the
precision the author gave, the unit is history
(`src/evermatter/date_precision.py:126-129`;
`src/evermatter/working_set_currency.py:243-253`). The page's `created` and
`updated` stay record time.

**Superseded is a ranking signal on search and a filter on activation.** `find`
multiplies a superseded page's score by 0.5 and documents that the page
*"stays findable (never excluded)"* (`src/evermatter/find.py:1855-1860`;
`src/evermatter/find_policy.py:178-184`). Activation's retrieval carry admits
only `live` and `pending` pages (`src/evermatter/lifecycle_statuses.py:183-186`),
and serves a superseded or expired unit labelled `history`
(`src/evermatter/working_set.py:901-903`).

**Claims carry authored verdicts, not trust states.** A unit's verdict,
modality and credence come from the vocabulary registry, and the authoring
contract says *"Refutation alone changes neither lifecycle nor rank"*
(`src/evermatter/semantic_authoring.py:332-337`). The NLI stance verifier labels
contradiction pairs for the audit queue only, behind `EVERMATTER_CLAIM_LEVEL=1`
(`src/evermatter/claims.py:23-30`).

**Review decisions act on signals.** Dismiss, snooze and reopen record a
decision about a lint signal in `.review-state.json`, keyed on the review id and
a fingerprint; a changed page changes the fingerprint and the signal reopens.

```mermaid
%% caption: how an Evermatter page or unit becomes memory, how it stops being current, and what each read path does with it
flowchart TD
    A["agent drafts via create_note,<br/>capture_source, observe_memory"] --> V{"validate type, links,<br/>units, provenance"}
    V -- "refused" --> R["error to agent,<br/>nothing written"]
    V -- "ok" --> B["one atomic batch:<br/>page + indexes + log.md;<br/>store mode: + store_audit row"]
    B --> L["live page,<br/>units may carry until"]
    L -- "supersede_note" --> S["old page: status superseded,<br/>superseded_by new page"]
    L -- "day after until" --> E["unit is history"]
    L -- "delete, compiled only" --> T["moved to _trash<br/>with meta sidecar"]
    SRC["Sources, Evidence"] -- "delete or replace" --> X["refused: append-only;<br/>erase only if enrolled<br/>and host policy allows"]
    L --> F{"search_memory"}
    S --> F
    F -- "superseded" --> H["score x 0.5,<br/>still returned"]
    F --> G{"release plane:<br/>caller audience vs<br/>scope ceiling"}
    G -- "owner or ungoverned" --> OUT["hits returned"]
    G -- "above ceiling" --> W["withheld,<br/>as if absent"]
    S --> AC{"recall_context"}
    E --> AC
    AC -- "page superseded or retired" --> DROP["excluded from carry"]
    AC -- "unit superseded or expired" --> HIS["served labelled history"]
```

## 3. Architecture

`src/evermatter/server.py` is a FastMCP composition root serving stdio or HTTP.
One command registry in `src/evermatter/commands.py` declares every operation
once and binds it to MCP, a CLI and a REST facade; `_PRODUCT_SPEC` holds the
public surface (`commands.py:18974`). The generated capability table lists 52
product commands and 38 public MCP tools (`docs/capabilities.md:9-17`). Tier-2
file tools and `govern_memory` are on unless `EVERMATTER_DISABLE_TIER2` is set
(`server.py:1395`).

**File mode is the default.** The vault is the durable store and per-machine
SQLite sidecars sit beside it: FTS5 and trigram indexes
(`src/evermatter/lexstore.py`), embedding blobs scanned by numpy unless
`EVERMATTER_VEC_BACKEND=sqlite-vec` (`src/evermatter/vecstore.py:1-27`), the
wikilink and typed-relation graph, and `.review-state.json`. Records and
Planning collections live in a per-vault SQLite collection store with row
history (`src/evermatter/collection_store/`).

**Store mode is opt-in.** `evermatter store-mode migrate` moves a vault's pages
into the collection store, which becomes canonical for page bytes, lexical and
graph rows and an audit table, all written in one transaction, with Markdown
projected out after commit (`src/evermatter/vault_store/__init__.py:1-5`;
`docs/deployment.md:1201-1229`). An outside edit to a projected file imports as
a governed write or is held for review. `RELEASED` includes `VAULT_STORE_V1` and
not the default or first-start capabilities, so new vaults start in file mode
(`src/evermatter/collection_store/capability.py:44-52`, `:156-167`). Migration
refuses on Windows (`:170-176`).

Background work runs in the service process or its children. A file watcher
keeps indexes current. A media worker child runs OCR, faster-whisper ASR and
CLIP. The default-off dreamer proposes upkeep and, with sensing on, supervises a
sensor child that runs an NLI model; it never writes the vault
(`src/evermatter/dreamer.py:1-20`).

Evermatter Cloud runs one vault per cell, with the standalone server behind
OAuth and a cell-mode seam that changes authentication, logging, the tool
surface and read-only enforcement (`src/evermatter/cloud_cell.py:1-8`). `infra/`
carries a cell controller, Helm charts, Terraform and an Ansible layer.

### Deployment and ergonomics

`uvx evermatter demo` runs against a bundled sample vault, and `evermatter
setup` registers the server and hooks with Claude Code and Codex. The lean
install is keyword-only; the standard profile downloads `BAAI/bge-m3`, a
reranker, OCR, ASR and CLIP models. No API key is needed to store anything. A
wrong memory is repairable by opening the Markdown file, and in store mode the
edit returns through the import path. **The server refuses to run on macOS**:
the held-filesystem layer every governed write goes through has Linux and
Windows backends only (`src/evermatter/held_fs.py:512-528`; `README.md:391-394`).

## 4. Essential Implementation Paths

**Write, compiled note.** `op_remember` (`commands.py:9874`) → `note.note()`
(`src/evermatter/note.py:2117`) validates per type, resolves the path, renders
frontmatter, appends the new link to each cited Source's `ingested_into`,
prepends the `log.md` entry and refreshes `index.md`, then writes everything in
one `batch_atomic_write` (`note.py:17-26`).

**Write, unit.** `op_observe_memory` (`commands.py:10079`) adds, updates, moves
or removes one semantic unit, with its verdict, `check_by`, `as_of` and `until`
rows. The semantic writer keeps one before image per change in a history tree
outside ordinary reads (`src/evermatter/compiled_history.py:1-17`).

**Write, raw source and episode.** `op_capture_source` (`commands.py:10466`)
writes an append-only Source. `op_episode_memory` (`commands.py:10907`) records
an agent-authored session recap as an `episode` Source.

**Supersede.** `op_replace_memory` (`commands.py:10265`) → `replace.replace()`
(`replace.py:572`) marks the old page and builds the successor through
`note()`, logging the supersession with the caller's reason and the
predecessor's content hash (`replace.py:806-817`).

**Retrieve.** `op_find` (`commands.py:2892`) → `find.find()` (`find.py:1700`).
Lexical lanes come from FTS5, the vector lane from the embedding sidecar, and a
graph lane from one-hop outbound wikilinks, fused by weighted RRF
(`src/evermatter/fusion.py`). Type, status, temporal and optional usage
multipliers follow, then an optional cross-encoder rerank.

**Release.** After `find()` returns, `egress.annotate_hits` decides each hit for
the bound principal and drops withheld ones (`commands.py:3398-3402`). The MCP
wrapper binds the principal for the whole invocation, and its comment records
that stdio resolves to `owner` (`src/evermatter/command_surface.py:1171-1175`).

**Context assembly.** `op_activate_context` (`commands.py:7843`) resolves the
turn's anchors, runs bounded role lanes, applies the same release gate and
abstains if it fails (`:8396-8402`), and returns a packet of 6,000 characters by
default and 8,000 at most, three items per role
(`src/evermatter/working_set.py:73-75`, `:82`).

**Review.** `review_memory` reads the inbox and queues; `triage_memory`
(`commands.py:13605`) records dismiss, snooze or reopen;
`connect_memory(operation="accept-relation")` (`commands.py:13939`) authors one
`## Relations` bullet after checking the candidate fingerprint.
`approve_procedure` (`commands.py:11110`) writes an owner approval of one
procedure page version.

**Delete.** `delete` moves a compiled page to `_trash/<date>/` with a
`.meta.json` sidecar and logs it (`src/evermatter/delete_file.py:1-18`).
`erase_captured_source` (`commands.py:17418`) retires an enrolled Source
incarnation step by step and reports each component's progress.

## 5. Memory Data Model

| Field | Where | Notes |
| --- | --- | --- |
| `type` | frontmatter | source, evidence, entity, research-note, insight, failure, pattern, experiment, production-log, record, plan types |
| `status` | frontmatter | a registry label mapped to `live`, `pending`, `superseded`, `retired` or `abandoned`; `superseded` from supersession |
| `supersedes`, `superseded_by` | frontmatter | wikilinks; the page-level correction chain |
| `sources`, `evidence`, `ingested_into` | frontmatter | provenance links, maintained on both sides by the writers |
| `projects`, `tags`, `classes` | frontmatter | keys the governance scopes select on |
| `created`, `updated` | frontmatter | record time, date or UTC second stamp; precision is kept, never back-filled (`src/evermatter/temporal.py:1-38`) |
| semantic units | body | `## Observations` compact rows, or rich `## <Kind>` blocks with `id`, `relations` and governed rows |
| `verdict`, `modality`, `credence`, `asserted_by` | rich unit rows | registry vocabulary; rendered into the packet, never used to filter |
| `as_of`, `until`, `check_by` | rich unit rows | validity start, last valid date, and a revisit date that marks the unit overdue without demoting it |
| `## Relations` | body | typed note-level edges such as `refines`, `evidenced_by`, `contradicts` |

There is no per-agent or per-session key on a page. Episodes carry a session
binding in the caller's episode ledger, not in the page. In store mode the
`store_audit` table holds one row per path per commit, and `page_admission`
holds each page's caller-independent selector facts for the release plane
(`src/evermatter/governance/page_admission.py:1-5`).

## 6. Retrieval Mechanics

`find` is hybrid by default. An intent classifier labels a query and weights
the lanes. The graph lane adds one-hop neighbours of strong candidates.
`prefer_compiled` boosts compiled notes over raw Sources, and `prefer_active`
applies the superseded penalty. Both are on by default and are multipliers, so
a strongly matching superseded conclusion can outrank its successor on a query
phrased in its words. `find` does not consult a unit's `until`.

The hit carries `status` and `superseded_by`, so a reader of the full result
can tell. The UserPromptSubmit hook's opt-in stub mode renders up to three hits
as path, type and date, with no status
(`plugins/claude-code/hooks/evermatter_retrieve_nudge.py:4034-4051`). In
`working_set` mode it renders each packet unit with a `history` label when the
unit is replaced or expired, followed by its verdict, modality and credence
(`:2724-2757`).

`recall_context` returns units first, then pages, under per-role caps and a
global character budget. Text that does not fit becomes a pointer rather than a
truncated claim, and when anchors tie or nothing resolves it abstains and says
why. Within a role, current material is ordered before history
(`src/evermatter/working_set.py:661-671`).

Procedure pages add one lane. A lead's methods are served only when the page
carries an owner approval, current or `stale` after an edit, or when a
collection declared the page as its capture method
(`src/evermatter/context_task.py:1153-1174`). A current approval introduces the
method as *"Approved procedure"*; an unapproved page is not served as a method.

## 7. Write Mechanics

Every memory write is an explicit tool call by the agent or a person. The Stop
hook reminds the agent to save at natural stopping points, and the PreCompact
and SessionEnd hooks store a structural continuation checkpoint. Nothing
extracts facts from a transcript.

Validation is extensive and deterministic: note types have required fields,
live compiled pages need a valid semantic unit, wikilinks must resolve, and
relation labels resolve through a registry. Deduplication is left to the
agent's judgement after near-duplicate warnings. Contradiction is surfaced as a
review signal, never resolved by the server.

**Supersession is the update path for conclusions, and unit edits are the
update path for claims.** Edits to an active page are allowed and logged with
the `why` and the changed fields, and the semantic writer keeps the before
image. Once a page is superseded it is frozen against `edit`.

### Operational cost

- Write: synchronous; the batch writes the page, the index files, the log entry
  and derived sidecar rows before returning. No model call. The design record
  for store mode cites one production service at p50 4.8 s and p95 43 s from
  receipt to return in file mode
  (`openspec/changes/make-vault-store-canonical/proposal.md`).
- Lag: lexical search sees the page at commit; vector search sees it after the
  embedding upsert, which the quiet resource mode can defer.
- Background: no pass rewrites the store. The dreamer reads a delta, and its
  NLI sensing is opt-in.
- Read: `find` returns 15 hits by default; the activation packet is bounded to
  6,000 characters by default and injected only when the hook's opt-in is set.

## 8. Agent Integration

`evermatter setup` registers the server, ten skills and the hooks with Claude
Code and Codex; Gemini CLI installs an extension. Clients without skills are
told to call `bootstrap`, which returns the operating contract over MCP. The
UserPromptSubmit hook injects a reminder to recall by default and can be
switched to inject retrieved stubs or an activation packet under a data header.
SessionStart re-injects the continuation checkpoint.

The agent holds nearly every verb: save, edit, observe units, supersede, delete
to trash, accept relations, triage review signals, record and plan items, and
approve procedures. Governance policy authoring and procedure approval are
owner-only, and local stdio is the owner. The `approve_procedure` docstring asks
the model to call it *"only when the owner asks in this conversation"*
(`commands.py:11118-11119`).

## 9. Reliability, Safety, and Trust

**The release plane is the strongest mechanism in the tree.** Scope membership
is evaluated per page from its frontmatter at read time, memoized on the policy
fingerprint and the page's mtime and size (`governance/membership.py:1-10`).
The standing default is open unless a scope sets `default_deny`
(`governance/decisions.py:10-16`). A blocked policy compile or an unresolved
principal withholds everything rather than opening (`governance/egress.py:1-24`),
and an unbound principal resolves to the most restrictive audience
(`governance/principal.py:574-595`). The package's own docstring reads
*"inspection-only, zero enforcement"* (`governance/__init__.py:1-4`); the egress
module beside it enforces.

**It protects remote readers, not the owner from the owner's agent.** Local
stdio, the CLI and the shared REST key all resolve to the owner, and a remote
OAuth subject becomes the owner when it matches `EVERMATTER_OWNER_OAUTH_SUBJECT`
(`governance/principal.py:97`, `:493-541`). Other remote subjects and
Cloudflare Access identities are audiences of their own. Cloud tenants are
separated physically, one vault per cell.

**Atomic writes, and an append-only audit in store mode.** A page, its indexes
and its log entry commit together or not at all. In store mode each commit also
writes `store_audit` rows in the same transaction, and triggers refuse any
UPDATE or DELETE on that table (`collection_store/schema.py:398-410`,
`:1089-1101`). A separate hash-chained record under `_Governance/events/`
covers disclosure, token, deletion and governance events
(`governance/receipts.py:1-5`, `:65-69`).

**Provenance is structural.** Compiled notes cite Sources, Sources record which
notes ingested them, and `review_memory(mode="provenance")` walks it. None of
this attests a claim.

**Prompt-injected memory is not filtered.** A Source is stored verbatim, and a
compiled note says what the agent wrote. The credential scrubber on the shared
dispatcher removes secret-shaped strings from responses; it does not judge
content.

**Deletion is partial by design.** Trash is recoverable and lives on disk until
someone removes it by hand. A Source captured without erasure custody has no
exit through the product, and an enrolled one is erasable only where the host
policy enables it, in file mode.

**Capability marks:**

- `scope_enforced` — awarded; the key is the page's `projects`, `tags`, `types`
  or `classes`, the predicate is the release gate after `find()` and on
  `recall_context`, and the audience comes from the transport.
- `audit_log` — awarded, on `log.md` and on `store_audit`; limits in the
  frontmatter record.
- `negative_eval` — awarded; evidence in section 10.
- `bitemporal` — withheld. A rich semantic unit carries `as_of` and `until`,
  written through `observe_memory` (`src/evermatter/commands.py:10079-10123`)
  and kept apart from the page's `created`, `updated` and audit time.
  Activation compares `until` with today's date and serves an expired unit as
  `history` (`src/evermatter/working_set_currency.py:243-253`;
  `src/evermatter/working_set.py:901-903`), tested at
  `tests/test_working_set_temporal_currency.py:715-787`. That is a validity
  window checked against the present only. Compact units carry no dates,
  `find` ignores them, and no read takes an as-of date.
- `tombstone` — withheld. A dismissed relation candidate is keyed on
  `from|to|relation_type|method` (`src/evermatter/relation_queue.py:96-98`), but
  its fingerprint folds in the source page's signal version and the evidence,
  so a change to either resurfaces it (`:499-520`). It records a rejected
  suggestion that was never memory. The governance deletion tombstones are keyed
  on a path or ref (`governance/lifecycle.py:48`, `:226-227`). Nothing keyed on
  a rejected value stops the agent writing it again.
- `trust_state` — withheld. `status` is a lifecycle class; `find` demotes only
  `superseded`, and activation carries `pending` beside `live`. Unit verdicts
  are authored and never filter. The procedure approval is a discrete state that
  does filter one lane, but it is an endorsement to act on a procedure, not a
  status saying whether a claim is believed — the authority axis the
  [rubric](../../methodology/atlas-rubric/) names and does not mark.
- `human_review` — withheld. The Review Studio's dismiss, accept and supersede
  actions call `triage_memory`, `connect_memory`, `edit_note`, `create_note`
  and `supersede_note`, tools the agent holds (`docs/review-studio.md:64-80`).
  `approve_procedure` is a registered MCP tool (`docs/capabilities.md:127`) whose
  owner check passes for the stdio agent
  (`src/evermatter/procedure_approval_operation.py:94-104`). Governance
  proposals wait as `pending` until `commit`, which is owner-only
  (`governance/tool.py:170-182`), and the stdio agent is the owner.
- The nearest `human_review` mechanism is the vocabulary authority, whose
  docstring says an agent-held credential cannot construct an approval
  (`src/evermatter/vocabulary_authority.py:1-6`). Its control refuses when no
  owner-decision callback is passed
  (`src/evermatter/vocabulary_control.py:189-196`), and nothing in `src` or
  `infra` constructs that control. Declared and unwired.

## 10. Tests, Evals, and Benchmarks

I read the tests at the pin; nothing was built or run.

**Negative retrieval cases.** `test_find_hides_excluded_tree`
(`tests/test_access.py:97-108`) asserts a page with the marker `zzqqxx` is
found, excludes its folder, and asserts it is gone; its sibling at `:111-127`
repeats it through the hot cache. `test_a_withheld_page_in_a_guests_thread_answers_as_an_absent_one`
(`tests/test_working_set_keyless_continuity.py:392-421`) asserts a guest's
packets are identical with and without heat on a withheld page, and that the
permitted anchor resolves. Neither module is in `tests/harness_modules.txt`, so
both run in the core CI tier, and neither skips.
`test_annotate_hits_withholds_below_excerpt_and_keeps_permitted`
(`tests/test_governance_egress.py:584-592`) pairs a withheld and a permitted
hit on synthetic objects.

**Weaker cases beside them.** `test_op_find_annotates_and_filters`
(`test_governance_egress.py:707-719`) asserts only that the restricted path is
absent, so an empty result passes, and its pack check is inside `if pack is not
None`. `find` keeps superseded pages in its results, so the committed case is
about order: `tests/test_find_structured_filters.py:478-531` asserts a
superseded parent is returned second behind an active one under
`prefer_active` and first without it.

**Validity dates.** `tests/test_working_set_temporal_currency.py:715-787`
parametrizes the `until` boundary at each precision against a fixed day, and
serves a real page whose expired unit is labelled `history` beside a current
unit that is not.

**Golden retrieval.** `scripts/eval_retrieval.py` scores 30 queries in
`tests/golden/queries.yaml` for NDCG, MRR and recall. `docs/benchmarks.md`
reports hybrid NDCG@10 0.9270, MRR 0.9154 and recall@10 0.9615, measured on 3
July 2026 against a 26-query set. The CI floors are 0.85, 0.80 and 0.88
(`tests/test_retrieval_golden.py:96-98`). The golden set holds positive
relevance judgements only.

**Activation benchmark with load-bearing negative controls.**
`test_the_negative_controls_are_load_bearing_on_corpus_v5`
(`tests/test_context_activation_real_compiler.py:892-906`) asserts that each
negative control fails once the naming gate is removed, passes under the kill
switch, and passes in the recorded run. The module is in the harness CI tier.

**Scale.** 36,964 test functions, with skips concentrated on missing models and
platform capabilities; an autouse fixture sets `EVERMATTER_DISABLE_EMBEDDINGS=1`
for every test (`tests/conftest.py:1301-1308`).

**No paper.** The tree has no `CITATION.cff`, BibTeX or DOI for Evermatter; the
arXiv references under `benchmarks/` and `tests/` cite other projects'
benchmarks.

**Wanted before trusting it:** a test that a superseded conclusion does not
outrank its successor on a query phrased in the old wording, and a test that
the stub inject mode marks a superseded page.

## 11. For Your Own Build

### Steal

- **Decide disclosure after the shared cache, per request, from the transport.**
  Cache principal-free candidates, then run one release gate before anything is
  packed or serialized, and treat an unbound principal as the most restrictive
  audience rather than the owner.
- **Commit the log entry in the same batch as the write**, and make the audit
  table refuse UPDATE and DELETE in the database itself.
- **Date a claim, not only its page.** A last-valid date on the unit, applied at
  serve time as a `history` label, retires a claim without an edit.
- **Freeze superseded pages against edit.** Correction goes forward through a
  new page; history stays as it was written.
- **Make append-only layers a path property.** Raw input and proof are refused
  by `delete` and `replace` by folder, not by a flag the caller sets.
- **Assert that negative controls are load-bearing.** Removing the mechanism
  must fail the control, and disabling everything must pass it.

### Avoid

- **Demoting a superseded conclusion instead of filtering it on the default
  search path.** A multiplier cannot guarantee the replaced claim loses.
- **Review and approval verbs on the agent's own tool surface.** A browser
  queue or an "owner only" docstring in front of agent-reachable tools is a
  convenience, not a gate.
- **A review gate whose production callback is never passed.** The vocabulary
  authority is complete and nothing constructs it.
- **An audit log stored as an editable file with no actor.** It records that a
  write happened and why, not who asked.

### Fit

This suits one person who keeps a long-lived Obsidian vault on Linux or
Windows, wants several agents to share it, and may expose it remotely to other
identities under a disclosure policy. It assumes an owner who will run a
service, read review queues, learn a very large tool surface and follow a
project moving at several hundred commits a month. A team that needs memories
vetted by a person before they are served should not adopt it, it will not
start on macOS, and the FSL rules out offering it as a commercial memory
service. Anyone after a small memory layer should borrow its release gate and
its batch-plus-log write, not the system.

## 12. Open Questions

- Does any deployment construct a vocabulary control with an owner-decision
  callback from outside this repository, for example from the Cloud control
  plane?
- How often does a superseded page outrank its successor on real vaults?
- Is `log.md` protected from the tier-2 file tools by a guard this reading
  missed?
- When store mode becomes the default, does `log.md` stay a written file or
  become a projection of `store_audit`?
- How large does `.review-state.json` grow, given that compaction bounds the
  ledger and not standing decisions (`src/evermatter/review_state.py:42-63`)?

## Appendix: File Index

- **Storage and schema:** `src/evermatter/vault.py`, `src/evermatter/note.py`,
  `src/evermatter/semantic_units.py`, `src/evermatter/temporal.py`,
  `src/evermatter/lifecycle_statuses.py`, `src/evermatter/lexstore.py`,
  `src/evermatter/vecstore.py`, `src/evermatter/collection_store/schema.py`,
  `src/evermatter/collection_store/capability.py`,
  `src/evermatter/vault_store/mode.py`, `src/evermatter/vault_store/write.py`.
- **Write path:** `src/evermatter/note.py`, `src/evermatter/replace.py`,
  `src/evermatter/edit.py`, `src/evermatter/delete_file.py`,
  `src/evermatter/episode_memory.py`, `src/evermatter/compiled_history.py`,
  `src/evermatter/relation_census.py`, `src/evermatter/mutation_journal.py`,
  `docs/source-capture.md`.
- **Retrieval:** `src/evermatter/find.py`, `src/evermatter/find_policy.py`,
  `src/evermatter/fusion.py`, `src/evermatter/ranking_config.py`.
- **Context assembly:** `src/evermatter/working_set.py`,
  `src/evermatter/working_set_runtime.py`,
  `src/evermatter/working_set_currency.py`, `src/evermatter/date_precision.py`,
  `src/evermatter/context_task.py`, `src/evermatter/memory_context.py`,
  `plugins/claude-code/hooks/evermatter_retrieve_nudge.py`.
- **Governance:** `src/evermatter/governance/egress.py`,
  `src/evermatter/governance/policy.py`,
  `src/evermatter/governance/membership.py`,
  `src/evermatter/governance/decisions.py`,
  `src/evermatter/governance/principal.py`,
  `src/evermatter/governance/tool.py`,
  `src/evermatter/governance/receipts.py`,
  `src/evermatter/governance/lifecycle.py`,
  `src/evermatter/command_surface.py`.
- **Review and approval:** `src/evermatter/review_state.py`,
  `src/evermatter/relation_queue.py`, `src/evermatter/claims.py`,
  `src/evermatter/procedure_approval.py`,
  `src/evermatter/procedure_approval_operation.py`,
  `src/evermatter/vocabulary_authority.py`,
  `src/evermatter/vocabulary_control.py`, `docs/review-studio.md`.
- **Background:** `src/evermatter/dreamer.py`, `src/evermatter/held_fs.py`.
- **MCP, CLI and REST:** `src/evermatter/commands.py`,
  `src/evermatter/server.py`, `src/evermatter/cloud_cell.py`,
  `docs/capabilities.md`.
- **Licence:** `LICENSE`, `CLA.md`, `TRADEMARK.md`,
  `docs/licensing/licence-change.md`, `pyproject.toml`.
- **Tests:** `tests/test_access.py`,
  `tests/test_working_set_keyless_continuity.py`,
  `tests/test_governance_egress.py`, `tests/test_find_structured_filters.py`,
  `tests/test_working_set_temporal_currency.py`,
  `tests/test_retrieval_golden.py`,
  `tests/test_context_activation_real_compiler.py`.

Not read at this pin: the Cloud control plane and `infra/`, the media, face,
import, export and transfer pipelines, the TUI and Studio front ends, the
Records query engine, the writer lease, and most of `epistemic_graph.py`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root, with
`git grep`.

- `git grep -nE 'import (anthropic|openai|litellm)|from (anthropic|openai|litellm) ' -- src infra` — no match; no LLM client on any write path. Positive control: `git grep -nE 'import (json|sqlite3)' -- src` matches `src/evermatter/__main__.py:58`.
- `git grep -nwE 'valid_from|valid_to|valid_until' -- src` — no match; the validity rows are named `as_of` and `until`. Positive control: `git grep -nwE 'valid_from|valid_to|valid_until|until' -- src/evermatter/date_precision.py` matches line 1.
- `git grep -nE 'include_superseded|exclude_superseded' -- src tests` — no match; `find` has no switch that drops superseded pages. Positive control: `git grep -n 'prefer_active' -- src/evermatter/find.py` matches `:1734`.
- `git grep -n '_trusted_owner_decision_for_adapter' -- '*.py'` — the definition at `src/evermatter/vocabulary_authority.py:167` and 14 lines under `tests/`; no caller in `src/` or `infra/`.
- `git grep -n 'VocabularyControl(' -- src infra` — no match; nothing constructs the control. Positive control: `git grep -n 'class VocabularyControl' -- src` matches `src/evermatter/vocabulary_control.py:174`.
- `git grep -n 'log\.md' -- src/evermatter/reserved_paths.py src/evermatter/append_to_file.py src/evermatter/delete_file.py src/evermatter/create_file.py src/evermatter/move_file.py` — no match; no guard names `log.md` in the tier-2 leaves or the reserved-path registry. Positive control: the same pattern over `src/evermatter/indexes.py` matches line 6.
- `git grep -nE '^[[:space:]]*(async )?def test_' -- 'tests/*.py' | wc -l` — 36,964; `git ls-files tests | grep -E '(^|/)test_[^/]*\.py$' | wc -l` — 1,912.
- `git ls-files -z 'src/*.py' | xargs -0 grep -l -iE 'do not edit|auto-?generated|@generated|generated by'` — four files, each matching on a comment, none a generated module; `cmp` of `src/evermatter/_hooks/*.py` against `plugins/claude-code/hooks/` — all five identical.
- `git grep -l -i -E 'arxiv|bibtex|@article\{|@misc\{|doi\.org|CITATION\.cff' -- src docs README.md` — `src/evermatter/document_identity.py` and a strategy note under `docs/strategy/`; nothing cites a paper about Evermatter.
- `git grep -l -i -E 'SPDX-License-Identifier|Licensed under|GNU Affero' -- 'src/*.py'` — no match; no Python source file carries a licence header. Positive control: the same pattern over `src` matches `src/evermatter/_licenses/Apache-2.0.txt`.
- `git grep -n -E 'test_access\.py|keyless_continuity' -- tests/harness_modules.txt` — no match; both negative cases run in the core tier. Positive control: `git grep -n 'test_context_activation_real_compiler' -- tests/harness_modules.txt` matches line 19.

## History

**2026-12-16** — [`dbab58fc5ac8856f80aef6047ecd7bed3286a4e5`](https://github.com/substrate-systems/evermatter/commit/dbab58fc5ac8856f80aef6047ecd7bed3286a4e5) — 2,342 commits on, a diff of about 9,800 files. The project renamed itself Evermatter, moved to `substrate-systems/evermatter` and relicensed from AGPL-3.0 to FSL-1.1-ALv2 on 24 November 2026, after the first reading ([section 1](#1-executive-summary)); the slug moves from `exomem` to `evermatter`. The three marks hold; `bitemporal` is withheld, since the semantic-unit `as_of`/`until` dates that arrived from 5 November 2026 are checked against today only ([section 9](#9-reliability-safety-and-trust)). Fixed upstream: since `7fd5429aa57a7ff4cd7f937f2e8825cf79ad7388` (1 October 2026) the inject hook labels a replaced unit `history`, and enrolled Sources became erasable on 17 November. New: opt-in store mode with an append-only audit table, and owner procedure approvals. Screened: 14 auto-run surfaces (plugin hooks, manifests, `.mcp.json`), 5 build-time execution points, 6 dependency files inside the cooldown, 1 floating range; nothing installed or run. Cloud, media and import pipelines were not read.

**2026-11-02** — [`c44eaa0bfce8432ecceeb0701c7c45e25cb939ed`](https://github.com/Artexis10/exomem/commit/c44eaa0bfce8432ecceeb0701c7c45e25cb939ed) — re-screened at the same pin with plugins below the checkout root followed. The screen had not counted 5 auto-run surfaces, 7 in all: hooks registered in `plugins/claude-code/hooks/hooks.json` on SessionStart, UserPromptSubmit, PreCompact, Stop and SessionEnd; MCP servers declared in `plugins/claude-code/.claude-plugin/plugin.json` and `plugins/hosted/generated/claude/.mcp.json`. The hook and MCP files were read at the pin as data; nothing was installed or run, and no mark changes.

**2026-09-30** — [`c44eaa0bfce8432ecceeb0701c7c45e25cb939ed`](https://github.com/Artexis10/exomem/commit/c44eaa0bfce8432ecceeb0701c7c45e25cb939ed) — first reading, at the head of `main`, a commit from 30 September 2026. Three marks: `scope_enforced`, `audit_log`, `negative_eval`. Screened before reading, and the screen found two auto-run surfaces: the `.claude-plugin` marketplace entry pointing at the plugin hooks, and the `server.json` MCP manifest. It also found four build-time execution points (a `setup.py` under `benchmarks/` and three `conftest.py`), twelve dependency files inside the cooldown — every file in a depth-1 clone dates to the tip — and one caret range with a lockfile. `AGENTS.md`, a symlink to `CLAUDE.md`, was recorded as data. Read with `grep` and `sed`; nothing installed, built or run.

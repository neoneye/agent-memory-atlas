---
title: "brainstem-mcp"
eyebrow: "An Obsidian vault served to Claude, with the one file that steers every connection kept out of the agent's reach"
description: "A single-user MCP server that gives Claude read and write access to an Obsidian vault, with hash-guarded writes and owner-only standing instructions."
root: ../..
page_kind: system
source_name: "vaneavasco/brainstem-mcp"
source_url: https://github.com/vaneavasco/brainstem-mcp
archive_name: "vaneavasco--brainstem-mcp"
revision: 8c537333ce9e6d3d04ac7eedc9ba05c9b653e541
revision_url: https://github.com/vaneavasco/brainstem-mcp/commit/8c537333ce9e6d3d04ac7eedc9ba05c9b653e541
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with package.json; no rider. The Desktop bundle vendors ripgrep 16.0.0 under MIT or Unlicense, hash-pinned in scripts/ripgrep-vendor.ts"
size: "25,395 lines of TypeScript in 116 files under src/; the memory path is src/storage/local-fs.ts (1,442 lines), src/storage/path-policy.ts, src/storage/transaction.ts (791), src/vault/frontmatter-index.ts (668), src/vault/instructions.ts and the tool modules under src/tools"
activity: "583 commits from 28 August to 11 December 2026, all by one author under two addresses, 474 of them carrying a Co-Authored-By Claude trailer; 13 tags, the pinned commit tagged v0.10.0"
tests: "About 1,860 vitest cases in 129 test files by a grep for it( calls, plus a scale suite; CI runs them on Linux, macOS and Windows and a Docker smoke test; none run for this reading"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "vault tools — a trashed note and reserved-folder files absent from populated results | tests/tools/acceptance-scenario.test.ts:321-336, tests/storage/local-fs-core.test.ts:479-490, tests/storage/local-fs-nav.test.ts:107-118 | the acceptance run drives every tool over the real MCP wire with an OAuth token, trashes acceptance/note-a.md with vault_delete, then requires vault_list of the folder to contain board.canvas, moved/ and moved/note-b.md and not note-a.md; the adapter's search is handed _brainstem/tx/leaked.md and .obsidian/app.json, both holding the query term, beside ok.md, and must return ok.md alone; after softDelete the original path reads NOT_FOUND, the .trash copy reads INVALID_PATH and a depth-9 listing of a populated vault holds no .trash entry. Limits: no case searches for a trashed note's text after the delete, and the reserved-folder case asserts about the server's own files rather than a note | none"
stack_storage: "files"
stack_retrieval: "lexical, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A Markdown note, canvas, base or attachment in the owner's Obsidian vault, read and written whole or by section; plus one owner-written file, _brainstem/instructions.md, sent to every connection as standing instructions"
  storage: "The vault folder is the store; an in-memory frontmatter, link and tag index rebuilt from it at boot, kept current by a folder watcher and a five-minute reconcile; a machine-local NDJSON index cache for the stdio server; OAuth state as JSON in _brainstem"
  retrieval: "No ranking: vault_search runs ripgrep or a builtin linear-time engine over text files, 50 matching lines grouped per file; vault_query filters and sorts the in-memory index; vault_recent sorts by mtime; vault_links and vault_tags read the link and tag graph; results capped at 48,000 characters"
  write: "The agent writes through 15 tools: write, edit with dry-run diff, append at a heading with a unique option, frontmatter updates, move with link rewriting, canvas and template tools, and vault_transaction of up to 20 ops with a rollback journal; every write is temp-file then rename"
  update_delete: "Edits replace bytes in place, guarded by an optional expectedHash that turns a stale write into CONFLICT; delete needs confirm=true and moves into .trash, which no tool can read; restoring is by hand; nothing records a deleted or replaced value"
  scoping: "One owner, one vault per server process, one OAuth scope named vault; every token reaches the whole vault; a read-only mode registers only read tools for the whole server; the reserved _brainstem folder and hidden folders are refused to every tool"
  integration: "MCP over streamable HTTP behind a Cloudflare tunnel with an OAuth 2.1 server gated by an owner secret, or over stdio for Claude Code and a Claude Desktop extension; 32 tools, five prompts, brainstem_guide repeating the instructions for clients that drop them"
  background: "A folder watcher, a reconcile pass every 300 seconds that re-reads notes whose size or mtime drifted, and an hourly index-cache save in stdio mode; no model call anywhere in the server"
  trust: "None on a note: no status, confidence or provenance field, and nothing records whether the agent or the owner wrote a note; the owner's instructions file is the one item the agent cannot write"
  strengths: "Standing instructions only the owner can edit, refused to every tool through any path spelling or link; hash-guarded writes that refuse to overwrite a concurrent Obsidian edit; an all-or-nothing transaction with a journal that states whether a batch committed; a large cross-platform suite"
  risks: "expectedHash is optional, so a write that omits it overwrites an Obsidian edit; no record of who changed a note or what it said before; a trashed note is restorable only by hand and a re-captured fact simply returns; one token reaches the whole vault"
---

## 1. Executive Summary

brainstem-mcp is a single-user, self-hosted MCP server that gives Claude
read and write access to one Obsidian vault. The vault is the memory: notes
Claude writes are ordinary Markdown the owner opens in Obsidian, and nothing
is extracted, embedded or ranked. Two things stand out. The owner's standing
instructions live in `_brainstem/instructions.md`, sent to every connection,
and no tool can reach that folder by any spelling or link. Writes carry a
content hash that turns a concurrent edit into `CONFLICT`. The weak side is
the record: nothing says who wrote a note or what it said before, and the hash
guard is optional.

The design is deliberately narrow, and the README says what it is not: no
retrieval layer, no schema of its own, no multi-user mode. ADR 0005 records
the 28 August 2026 re-scope from a multi-tenant Google Drive product to one
owner's vault, and lists an audit table among the deferred pieces
(`docs/adr/0005-single-user-state-in-vault-tunnel-modes.md:18`). No paper is
cited in the tree.

**Licence.** MIT in `LICENSE`, matching `package.json`, with no rider. The
Claude Desktop bundle carries a third-party executable, ripgrep 16.0.0, whose
archive hashes are pinned and checked before unpacking; its licence files
travel in the bundle and `SECURITY.md` states its provenance.

## 2. Mental Model

A memory is a file in the vault. Claude creates it with a write tool, the
owner creates it in Obsidian, and both edit the same bytes. There is no
candidate state, no verification and no confidence: a note exists or it does
not, and what it says is what the last writer left.

A note stops being read in one of three ways. It is overwritten in place. It
is moved into `.trash/` by `vault_delete`, after which no tool can list, read
or search it (`src/storage/local-fs.ts:1010-1065`,
`src/storage/path-policy.ts:81-84`). Or the owner deletes it outside the
server. Nothing remembers the old value, so a fact Claude trashes can be
captured again by the next conversation with no trace of the first removal.

One item is a different kind of memory. `_brainstem/instructions.md` holds the
owner's conventions for the vault. The server strips its frontmatter and HTML
comments, caps it at 12,000 characters and appends it to its built-in guidance
in the MCP `instructions` of every connection, and again in the
`brainstem_guide` tool (`src/vault/instructions.ts:102-104`, `:166-175`,
`src/mcp/factory.ts:120-142`, `:209-227`). The agent cannot write it. Until
the owner writes something, the defaults ask the model to draft conventions
and *"ask the owner to paste the text into `_brainstem/instructions.md`"*
(`src/vault/instructions.ts:32`). The agent proposes in conversation and the
person authors the file. Nothing is stored in between.

```mermaid
%% caption: brainstem-mcp's two kinds of memory: vault notes the agent and the owner both write, and an instructions file only the owner writes, sent to every connection
flowchart TD
  agent["Claude, any connection<br/>one token, whole vault"]
  agent --> policy{"Path policy<br/>normalizeVaultPath,<br/>assertInsideRoot"}
  policy -->|"_brainstem/, dot folders,<br/>links into them"| refused["INVALID_PATH<br/>nothing read or written"]
  policy -->|"ordinary path"| hash{"expectedHash<br/>given?"}
  hash -->|"stale"| conflict["CONFLICT,<br/>current hash returned"]
  hash -->|"matches or omitted"| write["temp file, rename<br/>index updated in place"]
  write --> notes["Vault notes<br/>Markdown, canvas, base"]
  owner["Owner in Obsidian<br/>or any editor"] --> notes
  notes --> read["vault_search, query,<br/>links, recent"]
  read --> agent
  notes ~~~ del
  del["vault_delete<br/>confirm=true"] --> trash[".trash/<br/>no tool can reach it"]
  owner --> instr["_brainstem/instructions.md<br/>owner only"]
  instr --> init["Every connection:<br/>MCP instructions and<br/>brainstem_guide"]
  init --> agent
```

## 3. Architecture

Two entry points share one runtime. `src/main.ts` runs an Express HTTP server
in Docker, with its own OAuth 2.1 authorization server whose consent page asks
for an owner secret, reached through a Cloudflare tunnel. `src/stdio-main.ts`
serves one vault over stdin and stdout for Claude Code and the Claude Desktop
extension, with no OAuth. Both build a fresh `McpServer` per request from a
shared `VaultRuntime` (`src/mcp/factory.ts:119-142`).

The runtime holds a `LocalFSAdapter` over the vault folder, a `WriteGate` of
per-path locks, and a `FrontmatterIndex` of every note's frontmatter, links,
tags, headings, block ids, size, mtime and hash
(`src/vault/frontmatter-index.ts:23-35`). The index is built at boot, kept
current by a folder watcher, and checked by a reconcile pass every 300
seconds (`src/storage/limits.ts:74`, `src/vault/runtime.ts:404-430`). Full-text
search reads the disk directly, through ripgrep when one is found at boot and
a builtin linear-time regex engine otherwise.

HTTP-mode state lives in `_brainstem/` inside the vault, so the vault's own
sync carries OAuth state to another machine
(`docs/adr/0005-single-user-state-in-vault-tunnel-modes.md`). The stdio server
keeps its transaction journal and index cache in a machine-local folder and
reads only `instructions.md` from the vault (`src/stdio-main.ts:245-252`).

### Deployment and ergonomics

The stdio path needs Node 24 and a folder; the Desktop extension needs
nothing else. The remote path needs Docker and a Cloudflare tunnel, and the
quick-tunnel URL changes on every restart, which forces the connector to be
re-added. No API key is needed to store anything, and the server makes no
model call. The store is the vault, so it is human-readable and repairable in
any editor, and the index and cache can be deleted at any time.

## 4. Essential Implementation Paths

**Write.** `vault_write`, `vault_edit`, `vault_append`,
`vault_frontmatter_update` and their batch forms run inside `locked` and
call the adapter, which normalises the path, checks the optional hash, and
writes a temp file then renames it (`src/tools/write.ts:73-97`,
`src/storage/local-fs.ts:758-803`, `:833-880`). The tool applies the
returned note to the index without a disk read (`src/tools/register.ts:37-40`).

**Transaction.** `vault_transaction` checks every op, copies pre-images into a
journal under `<stateDir>/tx/`, applies, and rolls back on failure. The
journal's state moves through `applying`, `applied` and `rolled-back` so a
leftover directory says whether its batch committed
(`src/storage/transaction.ts:29-31`, `:112-119`). There is no replay; boot
lists leftovers for the owner to restore by hand (`:200-233`).

**Retrieval.** `vault_search` (`src/tools/search.ts:220`) and
`LocalFSAdapter.search` (`src/storage/local-fs.ts:1085`) drop reserved and
hidden paths from an explicit path list before either engine sees it
(`:1136`), and pass ripgrep `--no-config` and `--no-ignore`. `vault_query`
and `vault_recent` read only the index (`src/tools/query.ts:126`, `:162-185`).

**Delete.** `vault_delete` requires `confirm: true`, locks the path and
everything under it, renames it into `.trash/` with a timestamp suffix on a
collision, and removes it from the index (`src/tools/manage.ts:300-334`,
`src/storage/local-fs.ts:1010-1065`). `hardDelete` exists for the
transaction rollback only (`src/storage/local-fs.ts:1071`,
`src/storage/transaction.ts:706`).

**Context injection.** `createInstructionsProvider` re-reads
`instructions.md` when its mtime or size changes, so an owner's edit applies
to the next connection without a restart
(`src/vault/instructions.ts:124-164`). Both entry points seed the template
once with `wx`, never overwriting (`:182-193`, `src/main.ts:216-226`).

**Read-only mode.** `withIndexGate` registers a tool only when its own
`readOnlyHint` annotation is true, so a read-only server never lists a writing
tool (`src/tools/register.ts:131-167`).

## 5. Memory Data Model

There is no schema beyond the vault. An index entry is derived:

```text
IndexEntry: path, frontmatter, hasFrontmatter, size, modifiedAt, hash,
            links[], tags[], headings[], blockIds[], wordCount
```

Scope is physical: one vault per process, one owner, one OAuth scope named
`vault` (`src/auth/as/metadata.ts:3`, `src/auth/as/authorize.ts:232-238`).
Every client the owner approves reaches every note, and read-only is a server
setting rather than a per-token grant. Temporal data is the file's mtime. No
field records provenance, status or the writer.

## 6. Retrieval Mechanics

Retrieval is tool-mediated and unranked. `vault_search` returns up to 50
matching lines grouped per file; `vault_query` filters on frontmatter,
virtual fields, tags and path prefixes with sort and group; `vault_links`
returns outgoing links, backlinks, embeds and unlinked mentions
(`src/storage/limits.ts:20`). Every list result is cut to 48,000 characters
with `truncated` and a `hint`, and a whole-note read to 120,000
(`src/storage/limits.ts:21`, `:34`).

Nothing is injected except the instructions. The model decides when to
search, guided by the defaults' *"Find, don't scan"* line
(`src/vault/instructions.ts:12`). The failure modes are a keyword search's:
synonyms miss, and a stale note is found as readily as a current one,
because nothing marks a note superseded.

## 7. Write Mechanics

Writes are hot-path and synchronous, with no extraction: the agent's text is
what lands. A note is searchable at once, because search reads the disk, and
queryable at once, because the tool updates the index. A change the owner
makes in Obsidian reaches the index through the watcher's events, or at the
next 300-second reconcile when events are lost.

Deduplication is the agent's job. The `capture` prompt tells it to search
first and append to an existing note, and `vault_append`'s `unique` option
skips a line that already links the same target (`src/mcp/prompts.ts:29`).
Updates replace bytes; nothing is append-only. No background pass rewrites
the store.

**Operational cost.** Per turn, the instructions add the built-in guidance
plus at most 12,000 characters of owner text, once per connection. A cold
index build on a 37,000-note vault takes about 30 seconds, by the README's
own measurement; the stdio cache brings a warm start to a few seconds.

## 8. Agent Integration

The tool surface is 32 tools and five prompts. The `tidy_up` prompt tells the
model to *"wait for my answer"* and apply only confirmed fixes
(`src/mcp/prompts.ts:105-112`). That is a request to the model, not a gate.
`vault_delete`'s `confirm` is a boolean the caller sets
(`src/storage/local-fs.ts:1010-1016`).

The server never pushes context beyond the instructions. Because the
claude.ai connector does not show the model MCP `instructions`, the same text
is a tool, `brainstem_guide`, which the entry tools' descriptions point to
(`src/mcp/factory.ts:206-227`). Adapting it to another agent means speaking
MCP; the tools assume an Obsidian vault.

## 9. Reliability, Safety, and Trust

**The reserved folder is the strongest boundary in the tree.**
`isReservedName` folds Unicode forms, letter case and trailing dots,
`assertInsideRoot` resolves where a path really leads, and a Windows short
name is refused (`src/storage/path-policy.ts:11-20`,
`src/storage/local-fs.ts:403-520`). Committed tests refuse writes and moves
through a link into `_brainstem`, including inside a transaction
(`tests/storage/local-fs-reserved-alias.test.ts:485-491`,
`tests/storage/transaction.test.ts:77-95`). A prompt injection read from a
note therefore cannot rewrite the instructions every later connection
receives. [obsidian-mcp (Kuminov)](../obsidian-mcp-kuminov/) serves the
vault's `CLAUDE.md` as its guide and leaves it writable to any readwrite
credential.

**Concurrency is guarded and the guard is optional.** `assertExpectedHash`
returns without checking when no hash is passed
(`src/storage/write-gate.ts:63-80`). The instructions ask the model to pass
it, and the owner's Obsidian edit is protected only when it does.
`SECURITY.md` lists the remaining window between check and write, and that
`vault_transaction` does not re-check at write time (`SECURITY.md:139`,
`:172`).

**No record of change.** No mutation is logged with its writer or its prior
value. The trash keeps a deleted file's bytes, but a replaced note keeps
nothing, and a person cannot tell from the vault which lines Claude wrote.
Two instances on one synced vault are unsupported; stdio sessions count their
peers and warn (`README.md:267`).

**Privacy and delete.** A trashed note leaves the index at once. It stays on
disk in `.trash/`, which Obsidian also uses, until a person empties it.

## 10. Tests, Evals, and Benchmarks

The suite is large and adversarial in places. It holds about 1,860 vitest
cases in 129 files, a scale suite, and a Docker smoke test, run in CI on
Linux, macOS and Windows (`.github/workflows/ci.yml`). The acceptance test
drives every tool through the real MCP client and an OAuth token against a
temporary vault (`tests/tools/acceptance-scenario.test.ts:1-40`,
`tests/tools/harness.ts:29-60`).

**`negative_eval` holds on three populated cases.** After `vault_delete`, a
listing must contain the folder's three other entries and not the trashed
note (`tests/tools/acceptance-scenario.test.ts:321-336`). A search handed a
reserved journal file and an `.obsidian` file, both holding the query term,
beside an ordinary note must return the ordinary note alone
(`tests/storage/local-fs-core.test.ts:479-490`). After `softDelete`, a deep
listing of a populated vault must hold no `.trash` entry
(`tests/storage/local-fs-nav.test.ts:107-118`). No case searches for a
trashed note's text after the delete, which is the assertion I would add.

There is no retrieval-quality evaluation, which suits a server with no
ranking. The README's latency table is a measurement on one owner's vault and
no result file is committed. Nothing was run for this reading.

## 11. For Your Own Build

### Steal

- **Keep the agent's standing instructions out of its own write path.** One
  owner-edited file, sent on every connection, behind a path policy that
  resolves links and alternate spellings, removes the cheapest persistent
  injection: a note that tells the agent to rewrite its own rules.
- **Return a content hash on every read and accept it back on every write.**
  It turns the agent-versus-person race on a shared editor into a refusal
  with the current hash attached.
- **Give a rollback journal a state machine.** `applying`, `applied` and
  `rolled-back`, written before the directory is removed, makes a leftover
  journal unambiguous.

### Avoid

- **An optional concurrency guard on a store a person edits.** A guard the
  model may omit protects only the writes of a model that remembers it.
- **Soft delete with no record of the value.** The trash keeps the bytes;
  nothing stops the same fact being captured again tomorrow.

### Fit

This suits one person who already keeps an Obsidian vault and wants Claude to
read and extend it, with no database and no model cost on the server. It
assumes the person reviews the vault themselves, because nothing marks what
Claude wrote. It is the wrong choice for anyone who needs per-client limits, a change
history, or memory the agent curates on its own.

## 12. Open Questions

- Does claude.ai pass `expectedHash` back in practice, or do most writes go
  unguarded?
- Is `.trash` emptied by Obsidian's own settings for a vault this server
  writes, and does the owner know trashed notes persist?
- Will the deferred audit table return with multi-user support, or on its
  own?

## Appendix: File Index

- **Storage and path policy:** `src/storage/local-fs.ts`,
  `src/storage/path-policy.ts`, `src/storage/write-gate.ts`,
  `src/storage/transaction.ts`, `src/storage/local-cache.ts`,
  `src/storage/limits.ts`.
- **Index and graph:** `src/vault/frontmatter-index.ts`,
  `src/vault/runtime.ts`, `src/vault/graph.ts`, `src/vault/query.ts`.
- **Instructions and prompts:** `src/vault/instructions.ts`,
  `src/mcp/factory.ts`, `src/mcp/prompts.ts`.
- **Tools:** `src/tools/register.ts`, `src/tools/write.ts`,
  `src/tools/manage.ts`, `src/tools/search.ts`, `src/tools/query.ts`,
  `src/tools/tx.ts`.
- **Entry points and auth:** `src/main.ts`, `src/stdio-main.ts`,
  `src/auth/as/authorize.ts`, `src/auth/as/metadata.ts`.
- **Tests:** `tests/tools/acceptance-scenario.test.ts`,
  `tests/storage/local-fs-core.test.ts`, `tests/storage/local-fs-nav.test.ts`,
  `tests/storage/local-fs-reserved-alias.test.ts`,
  `tests/storage/transaction.test.ts`.
- **Design:** `docs/adr/0005-single-user-state-in-vault-tunnel-modes.md`,
  `SECURITY.md`.

Not read in depth: the folder watcher's 14 modules, the safe-regex
engine, canvas and template tools, the CLI, the tunnel supervisor and the
bundle scripts.

### Recorded searches

Run from the tree root at the pinned revision. Each was checked against a
pattern that ought to match.

- `git grep -n -i -E 'audit|event ?log|appendFile' -- src | grep -v folder-watch` — no match; control `git grep -c -i -E 'journal' -- src/storage/transaction.ts` — 49.
- `git grep -n -i -E 'score|embedding|vector|bm25|rerank' -- src` — `safe-regex.ts` literal scoring, an `authorize.ts` comment and an `analytics.ts` comment; no retrieval score.
- `git grep -n -i -E 'supersed|valid_?from|valid_?to|tombstone|rejected' -- src | grep -v -i 'oauth|auth/'` — `app.ts` request logging, `factory.ts` and `local-cache.ts` cache rejection only; control `git grep -c -i 'rejected' -- src/auth` matches.
- `git grep -n -i -E 'elicit' -- src` — no match; control `git grep -c -E 'confirm' -- src/tools/manage.ts` — 4.
- `git grep -n -i -E 'restore|untrash|undelete' -- src/tools` — a `vault_move` description and the transaction's hand-restore message; no tool restores from `.trash`.
- `git grep -n -E 'hardDelete\(' -- src` — the definition, the interface and `transaction.ts:706`; no tool calls it.
- `git grep -n -E 'createInstructionsProvider|writeInstructionsTemplateIfMissing' -- src` — `main.ts` and `stdio-main.ts`; the only readers and seeders of `instructions.md`.

## History

**2026-12-15** — [`8c537333ce9e6d3d04ac7eedc9ba05c9b653e541`](https://github.com/vaneavasco/brainstem-mcp/commit/8c537333ce9e6d3d04ac7eedc9ba05c9b653e541) — first report, at the v0.10.0 merge of pull request 36, dated 11 December 2026. One mark, `negative_eval` ([section 10](#10-tests-evals-and-benchmarks)). Screened before reading: no auto-run surface, no build-time execution, `package.json`, `package-lock.json` and seven embedded licence manifests inside the cooldown, and `package.json` as one unpinned surface; `AGENTS.md` and `CLAUDE.md` read as data. Read only; nothing installed, built or run.

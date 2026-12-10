---
title: "Knowledge Compiler"
eyebrow: "A Markdown vault an agent compiles from sessions, with a correction sweep that leaves the history it overrules"
description: "A Python plugin and CLI that has coding agents compile sessions and documents into an Open Knowledge Format Markdown vault, with a correction sweep."
root: ../..
page_kind: system
source_name: "GoogleCloudPlatform/knowledge-compiler"
source_url: https://github.com/GoogleCloudPlatform/knowledge-compiler
archive_name: "GoogleCloudPlatform--knowledge-compiler"
revision: 613f3befeecd828c7a1ce7a98cbb9e4fbd2011b0
revision_url: https://github.com/GoogleCloudPlatform/knowledge-compiler/commit/613f3befeecd828c7a1ce7a98cbb9e4fbd2011b0
analyzed_at: 2026-12-10
licence: "Apache-2.0 in LICENSE, agreeing with pyproject.toml and plugin.json; contributions require the Google CLA; no rider"
size: "38,844 lines of Python outside tests in 29 files, two of them byte-identical copies under skills/; the memory is scripts/okf.py (4,010 lines), vault_correct.py (1,497), vault_query.py (1,257) and the opt-in server in deploy/cloudrun-mcp (4,106 with its worker and auth); vault_graph.py (9,863) is the viewer"
activity: "20 commits from 17 November to 9 December 2026, 18 by Adrian Todorov and two Dependabot bumps; version 1.4.2, and the pin is the Dependabot commit after it"
tests: "205 test functions in 15 tests/*.py files (14,989 lines), run by unittest in CI with no packages installed; none run for this report"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "the BM25 read path every surface shares, and the hosted tenant store | scripts/vault_query.py:611-704, deploy/cloudrun-mcp/storage_backend.py:578-588 | search_vault walks wiki/ and root notes and prunes raw/ unless include_raw is set; GcsTenantVaultStore.list_notes lists one tenant's prefix. The vault case writes a sentinel into raw/ and asserts a default query returns nothing, then asserts the same query with include_raw returns it fenced, so an empty index cannot pass. The store case asserts tenant beta lists nothing after alpha writes. Limits: the end-to-end case querying alpha for beta's marker over HTTP sits in a class skipped without PyJWT, which the CI workflow does not install; no case asserts that a deprecated or corrected value stays out | tests/test_vault_query_bm25.py:177-205 test_raw_exclusion_by_default_and_untrusted_snippet_fence_breakout, tests/test_cloudrun_mcp.py:351-387 test_gcs_prefix_isolation_and_optimistic_locking, :521-548 test_cross_tenant_isolation_and_shared_plane_over_mcp"
stack_storage: "files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A Markdown note with YAML frontmatter in the Open Knowledge Format: title, type, status, created and updated dates, sources, a generated stamp, verified events, optional stale_after and superseded_by, and x-kc typed links; raw/ holds extracted source documents, log.md an activity list"
  storage: "Plain files in a vault directory, by default ~/knowledge-vault or ~/ObsidianVault, optionally a Git repository; the opt-in server keeps one tenants/ID/ folder per tenant on local disk or in a Cloud Storage bucket"
  retrieval: "Stateless multi-field BM25 over titles, aliases, tags, headings and body, recomputed per query with no index file; concepts and patterns boosted 1.2x, deprecated, archived and superseded notes ranked at 0.4x, raw/ excluded unless asked for and then fenced as untrusted"
  write: "The agent writes notes with its own file tools following the distill-session and ingest skills; vault_correct rewrites in a sweep; on the server, kc_write_note writes model content under wiki/ and a Gemini worker compiles raw/ drops"
  update_delete: "vault_correct replaces a stale phrase in one authoritative note, turns it into a link in restatements and leaves historical notes alone; no delete verb on any surface; erasure is file removal by hand"
  scoping: "One vault per path for the local product; the server derives a tenant from a verified token and roots every read and write in that tenant's folder, with a read-only shared plane merged into queries; no scope key on a note"
  integration: "Ten SKILL.md workflows and a rules file for Antigravity, Gemini CLI, Claude Code and other harnesses, a vault-* CLI, three opt-in hooks for Git pull, commit and push and tool-error capture, and local stdio or Cloud Run MCP servers"
  background: "Optional: the Stop hook runs vault-lint --fix and commits; the session-start hook pulls; the server's compile job runs a model over raw/ and a lint fix over the whole tenant vault"
  trust: "A trust tier, unverified, machine-confirmed or human-reviewed, derived from verified events newer than generated.at and printed with each hit; status demotes in ranking; neither excludes a note anywhere"
  strengths: "A correction sweep that previews by default, writes under a SHA-256 compare-and-swap, links restatements to one authoritative note and refuses to edit raw sources, dated notes and retired ones; raw text fenced as untrusted on every read; tenant identity taken only from the verified token"
  risks: "The trust tier is computed from frontmatter the producer writes, so a model can label its own note human-reviewed through the write tool or the worker; the correction log keeps the new fact but not the old value; the hosted log is best effort and the worker's entry names one path for a batch"
---

## 1. Executive Summary

Knowledge Compiler is a plugin and Python CLI from the GoogleCloudPlatform
organisation, marked not an officially supported Google product
(`CONTRIBUTING.md:35`). It has a coding agent compile slide decks, PDFs and its own working sessions into a Markdown
vault in the [Open Knowledge Format](https://github.com/open-knowledge-format/open-knowledge-format),
OKF v0.3. Its notable part is `vault_correct`, a sweep that moves a corrected
fact into one authoritative note, links every living restatement to it, and
refuses to touch raw sources, dated notes and retired ones. Its weak part is
trust: the tier it prints on every hit is derived from frontmatter the
producing model writes, and nothing filters on it.

The vault is the memory and the code is a toolkit around it. Writing a note,
deciding what a session taught and choosing when to correct are steps in
`SKILL.md` files the agent follows (`skills/distill-session/SKILL.md:44-131`).
Code holds the invariants that matter at three points: the correction sweep,
the BM25 search, and an opt-in Cloud Run MCP server that isolates tenants by
verified token and adds a Gemini compile worker.

## 2. Mental Model

A memory is a note. It is born when the agent writes a file under `wiki/`, when
`kc_write_note` writes one on the server, or when the compile worker turns a
`raw/` drop into notes. The skill asks for `status`, `created`, `updated`,
`sources` and a `generated: { by, at }` stamp, and to *"Omit `verified:` on
agent-authored notes until explicit human review"*
(`skills/distill-session/SKILL.md:76-91`). Nothing extracts or embeds; the note
the model wrote is the belief.

**Trust tier is computed, not stored.** `derive_trust_tier` reads the
`verified` list and returns `human-reviewed` if any entry newer than
`generated.at` has a `by` starting `human:`, `machine-confirmed` for any other
current actor, and `unverified` otherwise (`scripts/okf.py:2774-2807`).
Rewriting a note with a newer `generated.at` drops it back to `unverified`
without editing `verified`. The tier is printed in query, read and lint output
and consulted by no filter.

**Status is a ranking weight and a write lock.** `deprecated`, `archived` and
`superseded` notes score at 0.4x in search (`scripts/vault_query.py:61`,
`:69-71`, `:601-603`). The same values, with `completed` and `done`, make a
note historical to the correction sweep, which then never edits it
(`scripts/vault_correct.py:103-105`, `:312-314`).

**A correction is a phrase swap with three outcomes.** The caller names the
new fact and the old phrase. Notes containing the phrase are classified:
historical first (symlinks, `log.md`, anything under `raw/`, `archive/`,
`meetings/`, `1-1/`, `journal/`, `incidents/` or `wiki/sources/`, dated
filenames, retired status), then the authoritative note by name, then
everything else as a restatement (`scripts/vault_correct.py:264-316`,
`:356-453`). The authoritative note has the phrase replaced by the fact; each
restatement has it replaced by a link to the authoritative note
(`:739-746`, `:802-854`).

A note stops being acted on when a person or the agent marks it retired, and
it still ranks. It dies only by file removal. Nothing records a rejected value,
so the next distillation can write the old phrase again.

```mermaid
%% caption: notes are written by the agent, the server tool or the worker; the trust label is derived from frontmatter they write; a correction rewrites living notes and leaves historical ones searchable
flowchart TD
  src["Session transcript,<br/>decks, PDFs, captures"]
  src --> who["Agent via SKILL.md,<br/>kc_write_note, or<br/>Gemini compile worker"]
  who --> note["wiki note:<br/>status, generated,<br/>verified as written"]
  approve["vault-lint --approve-human<br/>actor defaults to USER"] --> note
  note --> tier{"derive_trust_tier:<br/>human: prefix newer<br/>than generated.at"}
  tier --> label["Label on each hit,<br/>no filter reads it"]
  label --> query["vault-query BM25:<br/>retired status x0.4,<br/>raw/ off by default"]
  query ~~~ fix
  fix["vault_correct<br/>fact, --stale phrase"]
  fix --> plan["Plan and diff;<br/>--apply writes under<br/>SHA-256 CAS"]
  plan --> auth["Authoritative note:<br/>phrase becomes fact"]
  auth --> rest["Restatements:<br/>phrase becomes a link"]
  rest --> hist["Historical: raw/, sources/,<br/>dated or retired notes<br/>left as they were"]
  hist -->|"still searchable"| query
  rest --> log["log.md entry:<br/>new fact only,<br/>old phrase not kept"]
```

## 3. Architecture

The package is a set of console scripts over one parsing library,
`scripts/okf.py`, which reads frontmatter, validates OKF conformance, resolves
links and derives trust tier and staleness. `vault_query.py` is the search,
`vault_correct.py` the correction sweep, `vault_lint.py` the validator and
fixer with the `--approve-human` stamp, `extract_source.py` the document
extractor into `raw/`, and `sync_patterns.py` the sanitised sharing to a team
Git repository. `vault_graph.py` serves a WebGL viewer on `127.0.0.1:8765`.

Three hooks ship in `hooks.json`, each `"enabled": false`
(`hooks.json:3`, `:20`, `:30`). `session_sync.py` pulls the vault from its Git
remote before the first turn and injects a notice only when a merge collides
(`scripts/hooks/session_sync.py:15-30`, `:403-416`). `auto_sync_vault.py` runs
on Stop: lint fix, stage, commit with the harness and conversation id, push,
and an OKF-aware union rebase of `log.md` and `index.md` when another machine
pushed first (`scripts/hooks/auto_sync_vault.py:15-27`, `:752-762`).
`log_tool_failure.py` records failed tool calls for the `/wikiskill` loop,
which gates candidate `SKILL.md` edits behind an offline rollback evaluation
(`scripts/hooks/log_tool_failure.py:15-19`, `scripts/wikiskill_eval.py:15`).

The opt-in server in `deploy/cloudrun-mcp/` is a separate runtime. It speaks
Streamable HTTP MCP, authenticates by OIDC JWT, IAP assertion, Google OAuth
token or Cloud Run IAM, and stores each tenant under `tenants/ID/` in a Cloud
Storage bucket or on disk (`deploy/cloudrun-mcp/tenant_auth.py:354-430`,
`deploy/cloudrun-mcp/storage_backend.py:275-293`, `:565-567`). Writes are off
unless `KC_MCP_ALLOW_WRITES=true` (`deploy/cloudrun-mcp/mcp_server.py:1780`).
`compiler_worker.py` is a Cloud Run job that calls Gemini on Vertex AI.

### Deployment and ergonomics

The local product needs Python 3.10 and PyYAML; nothing runs between
commands. No API key is needed to store or search. The store is plain Markdown
an editor or Obsidian repairs, and Git is the backup when the user makes the
vault a repository. The server needs a Google Cloud project, a bucket, an
identity provider and the Terraform in `deploy/cloudrun-mcp/terraform/`; the
compile worker also needs Vertex AI.

## 4. Essential Implementation Paths

- **Capture, local.** The agent reads the transcript or the conversation and
  writes notes itself, then prepends a `log.md` entry and updates `index.md`
  by hand, per `skills/distill-session/SKILL.md:44-131`. `vault-extract`
  writes `raw/` with SHA-256 caching.
- **Capture, server.** `kc_write_note` validates the path is under `wiki/`,
  requires `title` and `type` in the frontmatter, warns on a probable
  duplicate unless `force_create`, and writes the content as given
  (`deploy/cloudrun-mcp/mcp_server.py:1185-1273`,
  `deploy/cloudrun-mcp/storage_backend.py:125-134`). `expected_generation` is
  optional, so an omitted one overwrites. `kc_capture_raw` creates a
  `raw/` file only if none exists, by generation `0`
  (`mcp_server.py:1275-1363`, `storage_backend.py:699-708`).
- **Compile, server.** `apply_synthesized_notes` writes each model note under
  `wiki/` with `write_text`, existing or not, then prepends one `compile`
  entry to `log.md`; the job then runs `vault_lint.py --fix --migrate-v03
  --portable-links` over the tenant and uploads every changed file
  (`deploy/cloudrun-mcp/compiler_worker.py:531-611`, `:781-806`).
- **Retrieval.** `search_vault` tokenises, walks `wiki/` and root notes, and
  scores five fields with BM25 at the field weights in
  `scripts/vault_query.py:54-62`; `_compute_document_multiplier` applies the
  type boost, the 0.4x demotion and the 0.7x raw weight (`:585-608`). Each
  hit carries `status`, `trust_tier`, `is_stale` and an `untrusted` flag
  (`:865-882`).
- **Correction.** `execute_vault_correction` finds candidates, classifies them,
  plans every write with its SHA-256, plans the `log.md` entry, returns when
  not applying, re-hashes every target before writing any, and writes each by
  temp file, fsync and `os.replace` (`scripts/vault_correct.py:969-1326`).
- **Human stamp.** `vault-lint --approve-human NOTE` calls
  `stamp_human_verification`, which adds or refreshes a `human:ID` entry
  (`scripts/vault_lint.py:734-822`, `scripts/okf.py:3919-4010`).
- **Server dispatch.** `_call_tool` refuses any argument named `tenant`,
  `tenant_id`, `org_id`, `client_id`, `bucket` or `vault_root`, then roots
  every call in `auth.tenant_id` (`deploy/cloudrun-mcp/mcp_server.py:87-89`,
  `:1012-1023`).

## 5. Memory Data Model

The note is the unit, and its frontmatter is the schema `okf.py` validates:
`title`, `type`, `status`, `created`, `updated`, `tags`, `sources`,
`generated`, `verified`, `stale_after`, `superseded_by`, and five typed edges
`x-kc-corroborates`, `-complements`, `-extends`, `-contradicts` and
`-supersedes` (`STABILITY.md:13`). The layers are directories: `raw/` for
extracted sources, `wiki/sources/` for source summaries, `wiki/entities`,
`concepts`, `patterns` and `synthesis` for compiled notes, and root `index.md`,
`log.md` and `purpose.md`.

Temporal fields are `created`, `updated`, `generated.at`, `verified[].at` and
`stale_after`. All are record-side: when the note was written, rewritten or
checked, and when it should be re-checked. None says when the fact held.
`is_stale` treats an unparseable `stale_after` as stale and is printed with
each hit (`scripts/okf.py:2876-2896`).

Scope is the vault path locally. On the server it is the folder `tenants/ID/`,
with a shared plane under `shared/` that every tenant reads and none writes
through the tools (`deploy/cloudrun-mcp/storage_backend.py:275-282`). No note
carries a scope key.

## 6. Retrieval Mechanics

Retrieval is lexical and stateless: every query re-reads the files and
recomputes BM25, with no index on disk (`STABILITY.md:20-21`). Five fields are
weighted, concept and pattern notes get 1.2x, retired notes 0.4x, and raw
notes 0.7x when included. Raw excerpts are escaped and wrapped in
`<untrusted-snippet>` (`scripts/vault_query.py:407-434`). Retrieval is
tool-mediated: a skill, the CLI or an MCP call. Nothing injects vault content
at session start.

The failure this produces is a stale hit with a demerit. A note marked
`superseded` still returns, at 0.4x, and a source summary in `wiki/sources/`
that holds a corrected value returns at full weight, because the correction
sweep may not edit it and search does not demote it. The trust tier rides
along as a label.

On the server, `kc_query_vault` searches the tenant's materialised folder,
then the shared plane when `include_shared` is true, which is its default, and
merges by score (`deploy/cloudrun-mcp/mcp_server.py:1041-1086`).

## 7. Write Mechanics

Locally, writes are the agent's file edits, made hot-path when the user runs
`/distill-session` or `/ingest`. The agent blocks on its own authoring, and a
note is searchable the moment the file exists. No background pass rewrites
notes unless the Stop hook is enabled, and then `vault-lint --fix` runs over
the vault at each session end.

Deduplication is advisory: `vault-query --check-duplicate` and the server's
duplicate warning report likely matches. `vault-lint` writes a dedup manifest
whose proposals start `"approved": false`, and `--apply-manifest` merges only
those set true (`scripts/vault_lint.py:1380-1390`, `:1630-1660`). The
manifest is a JSON file the agent can edit.

Correction is the strongest write path and the only one with code-held rules.
It refuses to run on a guessed phrase; `--stale` is required
(`scripts/vault_correct.py:1009-1011`, `tests/test_p0_correct_and_hooks.py:114-133`). It never edits reserved files
such as `AGENTS.md`, `index.md` or anything under `skills/` and `rules/`
(`scripts/vault_correct.py:69-92`, `:238-261`). Those rules live in `vault_correct` alone.
`kc_write_note` accepts any `wiki/` path, `wiki/sources/` included, and the
compile worker overwrites notes it is told to write
(`deploy/cloudrun-mcp/storage_backend.py:125-134`,
`deploy/cloudrun-mcp/compiler_worker.py:570-573`).

### Operational cost

Local writes cost the agent's own tokens and nothing else. Search reads every
note per query; the repository's test asserts 2,000 notes in under 1.5 seconds
(`tests/test_vault_query_bm25.py:400`). On the server, a compile job sends the
tenant's raw drops to Gemini and rewrites links across the whole tenant on
every run, so its cost grows with the vault.

## 8. Agent Integration

The plugin ships ten skills and `rules/AGENTS.md`, and registers no MCP
server by default. The agent has full agency: it decides what a session
taught, writes the notes, chooses when to call `vault_correct --apply`, and can
run `vault-lint --approve-human`. `/vault-correct` is documented as triggered
autonomously during ingest and distillation
(`skills/vault-correct/SKILL.md:25-29`).

The server exposes nine tools: five reads (`kc_list_notes`, `kc_query_vault`,
`kc_read_note`, `kc_lint_vault`, `kc_get_graph_summary`), and with writes on,
`kc_write_note`, `kc_capture_raw`, `kc_start_compile` and
`kc_get_compile_status` (`deploy/cloudrun-mcp/mcp_server.py:572-845`).
`scripts/mcp_stdio.py` serves the five reads over stdio for one local vault.
Adapting to another harness costs copying `skills/` and `rules/AGENTS.md`.

## 9. Reliability, Safety, and Trust

**The trust label is writable by its subject.** `kc_write_note` parses the
frontmatter for `title` and `type` and stores the content unchanged, and the
worker does the same with model output
(`deploy/cloudrun-mcp/mcp_server.py:1194-1244`,
`deploy/cloudrun-mcp/compiler_worker.py:563-573`). Neither removes a
`verified` entry. A note arriving with `verified: [{by: human:x, at: ...}]`
reads back as `human-reviewed` from `kc_read_note` and every search. Locally
the agent writes frontmatter directly. The skill's instruction to omit
`verified` is the only control.

**The human stamp has no human check.** `--approve-human` takes `--actor`
from the caller and defaults it to `human:` plus `$USER`
(`scripts/vault_lint.py:700-731`, `:3606-3615`). An agent running in the
user's shell produces the same stamp as the user. The repository reads no
terminal.

**Raw text is fenced everywhere it is served.** Search escapes and wraps raw
excerpts; `kc_read_note` and `kc_query_vault` wrap `raw/` content in
`<untrusted-source>` and say so in a field
(`deploy/cloudrun-mcp/mcp_server.py:130-135`, `:1088-1120`). The worker's
prompt tells the model to treat fenced text as data
(`compiler_worker.py:430-438`).

**Tenant identity comes only from the credential.** `_resolve_tenant_from_claims`
maps a verified subject or claim to a tenant and checks it against an
allow-list; the dispatcher rejects tenant-shaped arguments before any tool
runs (`deploy/cloudrun-mcp/tenant_auth.py:354-385`,
`deploy/cloudrun-mcp/mcp_server.py:1012-1023`). The local store resolves the
tenant folder and refuses symlinks and escapes, and the bucket store builds
every object name from the tenant prefix (`storage_backend.py:288-308`,
`:565-572`).

**Concurrency is handled at three levels.** The correction sweep is
all-or-nothing under SHA-256 compare-and-swap. The server writes under Cloud
Storage generation preconditions when the caller passes one, with a
per-tenant compile lock (`storage_backend.py:642-684`,
`compiler_worker.py:23-24`). The hooks take a non-blocking `flock` and abort a
rebase rather than leave conflict markers
(`scripts/hooks/auto_sync_vault.py:77-80`, `:15-27`).

**The audit trail is partial.** The correction entry records the fact and the
touched notes, not the phrase it replaced
(`scripts/vault_correct.py:1239-1252`). On the server, `log.md` is
read-modified-written with two compare-and-swap attempts, after the note write
has landed; a write whose log update loses both stands unlogged and reports
`log_updated: false` (`deploy/cloudrun-mcp/mcp_server.py:987-1008`). The
worker's single entry names the first written path for the whole batch, and
the lint fix it runs is not logged (`compiler_worker.py:596-610`). Git
history, when the Stop hook is on, is the fuller record.

## 10. Tests, Evals, and Benchmarks

There are 205 test functions under `tests/`, run by `python3 -m unittest
discover tests -v` in CI after a Ruff check and a licence gate
(`.github/workflows/ci.yml:46-56`). The workflow installs no packages. The
end-to-end HTTP isolation class is `skipUnless(HAS_CRYPTO_JWT)`, and
`PyJWT[crypto]` is in the server's `requirements.txt` only, so CI runs it only
if the runner's Python already carries that package
(`tests/test_cloudrun_mcp.py:390-391`).

The memory-relevant coverage is the correction sweep (historical detection,
dry runs, CAS conflicts, masking of code and links), BM25 weighting and raw
exclusion, OKF conformance, tenant path validation and the store's prefix
isolation. The negative cases are in the frontmatter record. What I would want
before trusting it: a test that a note written through `kc_write_note` with a
`human:` entry is not reported `human-reviewed`, and one that a corrected
phrase no longer appears in a default search.

No benchmark is claimed. The README's conformance claim, zero errors from the
upstream OKF validator, is a format claim.

## 11. For Your Own Build

### Steal

- **Classify before you rewrite.** A correction that sorts every matching note
  into authoritative, restatement and historical, and refuses the third by
  path, date in the filename and status, keeps the record of what was once
  believed while the living notes move.
- **Replace the restated claim with a link, not a second copy of the fix.** A
  restatement that points at the authoritative note cannot drift from it.
- **Plan by default, and hash every target before writing any.** The diff is
  the preview, and the compare-and-swap across the whole set makes the apply
  all-or-nothing.
- **Take the tenant from the credential and reject tenant-shaped arguments.**
  A model that types `tenant_id` gets an error, not a different folder.
- **Fence raw sources on every read path**, escaped so the source cannot close
  its own fence.

### Avoid

- **Deriving a trust label from fields the producer writes.** Strip
  verification entries on every write path the model reaches, and stamp them
  only from a path the model cannot.
- **A correction log without the old value.** Store the replaced phrase beside
  the new fact, or the record cannot answer what was believed before.
- **Logging after the write, best effort.** Write the entry first or in the
  same precondition, or report the write as failed.

### Fit

This suits one engineer or a small team who want an agent-maintained wiki of
project knowledge they can read, diff and fix in an editor, and who accept
that most rules are the model's instructions. It suits a team that needs a
hosted, per-tenant read surface over such vaults. It does not suit anyone who
needs the trust tier to mean a person looked, or a corrected value to stay
out of retrieval.

## 12. Open Questions

- Should `kc_write_note` and the compile worker drop or reject `verified`
  entries, so `human-reviewed` can only come from `--approve-human`?
- Is the 0.4x demotion meant to keep retired notes as context, or would a
  default filter with an opt-in be closer to the OKF intent?
- Should the server's `log.md` entry precede the note write, or fail the
  call when it cannot be written?
- Does the CI runner carry PyJWT, so the HTTP isolation tests run?

## Appendix: File Index

- **Storage and schema:** `scripts/okf.py` (`parse_frontmatter`,
  `validate_okf_concept`, `derive_trust_tier`, `is_stale`,
  `stamp_human_verification`), `STABILITY.md`,
  `deploy/cloudrun-mcp/storage_backend.py`.
- **Write path:** `skills/distill-session/SKILL.md`, `skills/ingest/`,
  `scripts/extract_source.py`, `deploy/cloudrun-mcp/mcp_server.py`
  (`kc_write_note`, `kc_capture_raw`, `_bookkeep_index_and_log`).
- **Correction:** `scripts/vault_correct.py`, `skills/vault-correct/SKILL.md`.
- **Retrieval:** `scripts/vault_query.py` (`search_vault`,
  `_compute_document_multiplier`, `format_untrusted_raw_snippet`).
- **Review and lint:** `scripts/vault_lint.py` (`approve_human_note`,
  `apply_dedup_manifest`).
- **Background:** `scripts/hooks/session_sync.py`,
  `scripts/hooks/auto_sync_vault.py`, `deploy/cloudrun-mcp/compiler_worker.py`.
- **MCP:** `deploy/cloudrun-mcp/mcp_server.py`, `tenant_auth.py`,
  `scripts/mcp_stdio.py`.
- **Tests:** `tests/test_vault_correct.py`,
  `tests/test_p0_correct_and_hooks.py`, `tests/test_vault_query_bm25.py`,
  `tests/test_cloudrun_mcp.py`.

### Recorded searches

Run with `git grep` from the tree root at the pinned revision. Each absence
was checked against a term it ought to match.

- `git grep -n -i -E "tombstone|rejected_value|rejected_claim" -- "*.py"` — no match; control `git grep -c -i -E "superseded" -- scripts/vault_correct.py` — 3. The `denylist` hits are in `sync_patterns.py` and `federation_provider.py`, customer names scrubbed before sharing.
- `git grep -n -i -E "valid_from|valid_until|valid_to|valid_at|as_of" -- "*.py"` — no match; control `git grep -c -E "stale_after" -- scripts/okf.py` — 18.
- `git grep -n -E "derive_trust_tier\(" -- "*.py" ":!tests"` — `mcp_server.py:1098`, `mcp_stdio.py:358`, `okf.py:3183`, `:3564`, `vault_lint.py:820`, `vault_query.py:875`; each puts the tier in a returned dict, none filters.
- `git grep -n -E "_DEMOTED_STATUSES|HISTORICAL_STATUSES|is_current_status\(" -- "*.py" ":!tests"` — `vault_query.py:602` multiplies the score, `vault_correct.py:313` blocks edits, `okf.py:3187` and `:3576` report; no read excludes.
- `git grep -n -E "isatty" -- "*.py"` — no match; control `git grep -c "sys.stdin" -- "*.py" ":!tests"` — four files.
- `git grep -n -E "\"verified\"|verified:" -- deploy/cloudrun-mcp/mcp_server.py deploy/cloudrun-mcp/compiler_worker.py` — no match; control `git grep -c "derive_trust_tier" -- deploy/cloudrun-mcp/mcp_server.py` — 2.
- `git grep -n -E "_prepend_log_entry\(" -- "*.py" ":!tests"` — the definition at `mcp_server.py:318`, callers at `:994` and `compiler_worker.py:602`.
- `grep -n -i -E "pip|PyJWT|requirements" .github/workflows/ci.yml` — no match; control `grep -c unittest .github/workflows/ci.yml` — 2.
- `git grep -n -E "def (kc_)?delete|\"kc_delete|unlink\(" -- deploy` — one temp-file cleanup at `storage_backend.py:421`; no delete tool.

## History

**2026-12-10** — [`613f3befeecd828c7a1ce7a98cbb9e4fbd2011b0`](https://github.com/GoogleCloudPlatform/knowledge-compiler/commit/613f3befeecd828c7a1ce7a98cbb9e4fbd2011b0) — first report, at a Dependabot bump of `astral-sh/setup-uv` dated 9 December 2026, the commit after the v1.4.2 release. One mark, `negative_eval`; `scope_enforced` withheld because the tenant boundary is a folder, and `trust_state`, `audit_log` and `human_review` withheld for the reasons in [section 9](#9-reliability-safety-and-trust). Screened before reading: no auto-run hooks, one build-time execution surface, three unpinned dependency surfaces and three dependency files inside the cooldown. Read with `git grep` and `sed`; nothing installed, built or run.

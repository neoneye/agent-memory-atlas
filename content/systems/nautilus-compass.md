---
title: "nautilus-compass"
eyebrow: "A Claude Code memory plugin that embeds the auto-memory folder and admits cards to recall by name and status"
description: "A Claude Code memory plugin and hosted service that embeds Markdown memory cards locally, gates recall by card status, and scores prompts for drift."
root: ../..
page_kind: system
source_name: "chunxiaoxx/nautilus-compass"
source_url: https://github.com/chunxiaoxx/nautilus-compass
archive_name: "chunxiaoxx--nautilus-compass"
revision: 7226a703b6daf699da8c18d80d9587812a235e06
revision_url: https://github.com/chunxiaoxx/nautilus-compass/commit/7226a703b6daf699da8c18d80d9587812a235e06
analyzed_at: 2026-12-15
licence: "Modified MIT in LICENSE: the MIT grant plus Terms A1 to A4, of which A2 bars running it as a hosted service past 100 paying end users a month without a commercial licence; anchor JSON files are CC0 under LICENSE-ANCHORS; no rider against analysis"
size: "19,305 tracked files, most of them operations packs, run logs and letters; the package is 63 top-level Python modules of 22,338 lines plus subpackages, and the memory is mcp_server.py (2,842), daemon.py (2,345), recall.py (1,767) and compass_http_v09.py (1,796)"
activity: "3,154 commits from 27 April to 15 December 2026, 3,139 of them by chunxiaoxx; version 3.3.3"
tests: "238 test modules under tests/; CI runs a fixed list of 35 entries and imports the rest through a collection gate without running them"
capabilities: "trust_state, scope_enforced, negative_eval"
capability_evidence:
  trust_state: "distill-* cards in a project's memory folder | daemon.py:1037-1050, :1197; recall.py:1566-1584; tools/distill_pilot/publish_to_memory.py:56-96, :125, :150-170 | semantic_status is written unreviewed_j1_only by the publisher with no review receipt and source_reviewed_scoped only with a receipt bound to the source, summary, anchors and the card it replaces; the local daemon and the prompt hook both keep any distill- card without source_reviewed_scoped out of the recall index while the file stays on disk. Limits: the cloud daemon, daemon_v33.py, has no such gate; the receipt comes from two models, not a person; the publisher and its scheduler sit under tools/ and ops/ with the author's paths, outside the wheel | tests/test_daemon_lifecycle_prod.py:73-77"
  scope_enforced: "hosted observation store of compass_http_v09 | compass_http_v09.py:432-455, :891-937 | GET /v1/recall takes user_id from the verified JWT and selects SELECT * FROM observations WHERE user_id = ?, adding agent_id when cross_agent is false; the write route refuses a body whose user_id differs from the token's. The file store that MCP recall and the hook read is a directory per project, a physical partition that carries no mark | none"
  negative_eval: "fleet recall client over the hosted observation store | compass_fleet_memory.py:80-123 | test_recall_suppresses_revoked_by_substring feeds three hits, asserts the unrevoked learning is returned and that no returned reason contains the revoked text; test_recall_suppresses_revoked_by_obs_id asserts the revoked hit is dropped. Both stub the HTTP call. Separately, tests/test_daemon_lifecycle_prod.py:100-110 asserts a card past forget_at leaves the daemon's lifecycle filter while two live ones stay | tests/test_compass_fleet_memory.py:121-141"
stack_storage: "files, sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A Markdown card with flat frontmatter in Claude Code's per-project auto-memory folder: Claude Code's own feedback and reference files, session cards written by ingest_obs or a Stop-hook distiller, distill cards from a review pipeline, daemon ingest files and fleet capsules. A separate hosted SQLite table holds JSON observations per user"
  storage: "~/.claude/projects/{project}/memory/*.md as the store; per-project pickled BGE-m3 vectors and chunk vectors keyed by path and mtime in the plugin cache; a SQLite file of users, agents, observations and audit_log for the hosted API"
  retrieval: "BGE-m3 cosine over every eligible card with a 0.35 floor, optional BM25 and chunk RRF (off by default), a cross-encoder rerank the production launch scripts switch on, top 5 plus every card under 24 hours old as fresh_extra; the hosted API reads the user's newest rows and scores them with the daemon or by substring"
  write: "Claude Code writes its own memory files; the agent calls ingest_obs, which writes one session card per call; a Stop hook can distil the last 30 turns through an LLM into a session card; a scheduled pipeline publishes distill cards only with a review receipt; recall itself rewrites each returned file to bump reinforce_count"
  update_delete: "No delete tool on the MCP surface. forget_at hides a card from the daemon once passed; supersedes is written on deletion declarations and read by nothing; the hosted account delete soft-deletes the user row and no path in the tree deletes observations; the cloud sync never deletes"
  scoping: "A directory per project; MCP recall takes an explicit, environment or most recently modified project, and scope=user unions every directory under the user's home; hosted token grants name projects; the hosted observation API filters rows on the user_id in the verified JWT"
  integration: "A Claude Code plugin with a UserPromptSubmit hook, an 18-tool stdio MCP server that also serves TCP with TLS and tokens, a hosted Streamable HTTP MCP with self-service tokens, a FastAPI REST service, an A2A adapter, a Cursor extension and an npm wrapper"
  background: "A resident daemon re-embeds changed files on each scan; on the author's machine launchd runs the daemon, a two-hourly distill job and a 15-minute two-model review worker; an ops script copies memory files to the cloud host one way"
  trust: "distill cards need semantic_status source_reviewed_scoped to be recalled, set only with a receipt from a two-model review; session cards are recalled only when the distiller or the agent labelled them drift red; fact_status measured, inferred or heard is shown beside a hit and filters nothing"
  strengths: "An admission gate that keeps unreviewed generated cards on disk and out of recall; a review receipt bound by SHA-256 to the source, the summary, the anchors and the card it replaces, so a stale review cannot overwrite; atomic publication with read-back; fail-closed project grants on the hosted routes"
  risks: "The cloud daemon lacks the admission gate the local one enforces; recall rewrites the files it returns and the daemon re-embeds them; the revoke tombstone counts only inside one top-k and is lost across the bridge to the file store; the headline benchmark routes on the dataset's question-type label and its rows are not committed"
---

## 1. Executive Summary

nautilus-compass is a Claude Code plugin, an MCP server and a hosted
service built around one folder: Claude Code's per-project auto-memory,
`~/.claude/projects/{project}/memory/*.md`. A resident BGE-m3 daemon embeds
every card there. A prompt hook and an MCP `recall` tool return the nearest
cards, and the same daemon scores each prompt against anchor texts of past
mistakes for "drift". The notable part is the admission gate: a generated
`distill-` card is recalled only after a review receipt bound to its source
marks it `source_reviewed_scoped`, and a `session_` card only when labelled
`drift: red`. The weak parts are that the cloud daemon does not apply that
gate, that recall rewrites the files it returns, and that the headline
LongMemEval figure comes from a harness that routes on the dataset's own
question-type label.

The repository is one developer's working tree as much as a product. Beside
the package sit dated handoffs, letters between the author's agent "dialogs",
6,866 files under `ops/`, 5,939 under `runtime/` and 4,201 under `vtf/`. This
report reads the memory core: the MCP server, the local daemon, the hook
recall, the session distiller, the distill publication pipeline, the hosted
REST and MCP services and the fleet client. The drift detector is described
only where it touches memory.

**Licence.** Term A2 withdraws the MIT grant for running the software, or any
derivative, *"as a hosted or managed service that provides the functionality
of the Software"* once that service passes 100 paying end users in a calendar
month. Term A3 exempts the copyright holders and anyone they authorise in
writing. Term A4, *"recorded 2026-09-15, per copyright holder decision"*,
narrows A2 to the memory and retrieval functionality and places the holder's
own verification services outside the file. The scope of the restriction is
thus amended in the licence text by the licensor. Releases made before the
file was introduced remain plain MIT, and the file does not name which those
are.

## 2. Mental Model

A memory is a Markdown file with flat `key: value` frontmatter. Nothing
extracts facts into rows, and nothing merges two cards. Several writers share
the folder, and the file name prefix says which wrote it:

- Claude Code's own auto-memory, such as `feedback_*.md` and `reference_*.md`.
- `ingest_obs`, the MCP tool, which writes `session_{ts}_{slug}.md` per call
  (`mcp_server.py:484-629`).
- The Stop-hook distiller, which asks an LLM to summarise the last 30 turns
  into the same `session_` shape (`session_writer.py:1-12`, `:350-370`).
- The distill pipeline, which publishes `distill-{session}.md`
  (`tools/distill_pilot/publish_to_memory.py:99-181`).
- The daemon's `ingest` action, which writes `ingest_*.md`
  (`daemon.py:2032-2110`), and fleet capsules bridged from the hosted store.

**A card becomes recallable by passing the admission rule, not by being
written.** `_memory_index_eligible` decides it by prefix
(`daemon.py:1037-1050`). A `distill-` card needs `semantic_status:
source_reviewed_scoped`. A `session_` card needs `drift: red`. Every other
name is admitted. The hook path applies the same rule and also drops
`session_` cards older than 30 days unless the query asks for history
(`recall.py:1566-1584`). Rejected cards stay on disk.

The two status fields mean different things. `semantic_status` is epistemic:
whether the claims in a generated summary were checked against the session it
summarises. `drift` is the distiller's verdict on whether the agent strayed
from the user's intent, so a session is remembered only as a mistake. The
distiller prompt asks for `fact_status: measured | inferred | heard`
(`session_writer.py:71`), and recall prints it beside a hit without
filtering on it (`recall.py:1453-1471`).

**A card stops being recalled four ways.** Its `forget_at` passes and the
daemon's lifecycle filter, on by default, drops it (`daemon.py:325`,
`:528-551`). A person or process deletes or moves the file. Its status is
rewritten. Or it never ranks. `supersedes` and `declaration_type: deletion`
are accepted by `ingest_obs` and requested from the distiller
(`mcp_server.py:529-541`, `session_writer.py:63-64`), and no read path
consults them.

```mermaid
%% caption: nautilus-compass admits a card to recall by its file-name prefix and one status field, then rewrites every card it returns
flowchart TD
  subgraph writers["Writers into one folder"]
    direction TB
    cc["Claude Code auto-memory<br/>feedback_, reference_"]
    obs["ingest_obs tool or<br/>Stop-hook distiller<br/>session_ts_slug.md"]
    dist["Distill publisher<br/>distill-session.md"]
    cc ~~~ obs ~~~ dist
  end
  rev["Two-model review<br/>receipt, SHA-256 bound"] --> dist
  writers --> dir["~/.claude/projects/<br/>project/memory/*.md"]
  dir --> gate{"_memory_index_eligible<br/>local daemon and hook"}
  gate -->|"distill- not reviewed,<br/>session_ not red"| disk["Stays on disk,<br/>never indexed"]
  gate -->|"every other name"| vec["BGE-m3 vectors,<br/>pickle keyed by mtime"]
  vec --> life{"forget_at passed?"}
  life -->|"yes"| gone["Dropped from recall"]
  life -->|"no"| rank["Cosine floor 0.35,<br/>rerank, top 5<br/>plus fresh_extra"]
  rank --> bump["MCP recall rewrites<br/>each hit: reinforce_count"]
  bump -->|"new mtime,<br/>re-embed next scan"| dir
  dir -.->|"one-way sync,<br/>no deletes"| cloud["Cloud copy read by<br/>daemon_v33: no gate"]
```

## 3. Architecture

The package installs as `nautilus_compass` with the repository root as its
top-level package (`pyproject.toml`). Four processes carry the memory.

- **The daemon**, `daemon.py`, a TCP server on 127.0.0.1:9876. It loads
  BGE-m3 or calls an embedding proxy, keeps per-project vectors in a pickle,
  and answers `recall`, `drift`, `both`, `ingest`, `score` and `dedup_check`.
  Every action but `ping` needs a token read from
  `~/.claude/.cache/compass_daemon_token` (`daemon.py:2158-2162`, `:2215`).
- **The hook**, `hook.sh` calling `recall.py`, on UserPromptSubmit. It finds
  the project folder from the working directory, asks the daemon, and prints
  hits and the drift verdict into the prompt (`recall.py:221-255`,
  `:1340-1420`).
- **The MCP server**, `mcp_server.py`, stdlib JSON-RPC over stdio, or over TCP
  with TLS, per-token scopes and rate limits. It registers 18 tools,
  half of them platform and governance tools unrelated to memory
  (`mcp_server.py:1527-1848`).
- **The hosted services.** `compass_http_v09.py` is a FastAPI app with JWT
  accounts, a SQLite observation table and the `/v1/v14` routes over the file
  store. `mcp_http_server.py` serves the same MCP tools over Streamable HTTP
  with self-service tokens.

**There are two daemons.** `daemon.py` is what `daemon_start.sh`, the launchd
plist and `docker-compose.yml` start (`daemon_start.sh:87`,
`ops/launchd/com.nautilus.compass-daemon.plist:7`, `docker-compose.yml:62`).
`daemon_v33.py` is what the cloud host runs, per the 5 December 2026 handoff
(`docs/RESTART_HANDOFF_20261205.md:285`). They have diverged. The cloud one
keys its vector cache on content hashes and has no admission gate
(`daemon_v33.py:992-1016`). The local one keys on mtime and has the gate.

### Deployment and ergonomics

Storing a card needs nothing: it is a file. Recalling needs the daemon, a
2.2 GB BGE-m3 download or an embedding endpoint, and `sentence-transformers`
with PyTorch. The Stop-hook distiller needs an API key for Volc Ark or an
Anthropic-compatible proxy (`session_writer.py:33-34`). The distill pipeline
needs a local llama-server with a 9B model and two hosted review models, at
paths under the author's home (`tools/distill_pilot/incremental_distill.py:38-41`,
`ops/launchd/com.nautilus.distill-review-worker.plist`).

`install.sh` writes the UserPromptSubmit hook into `~/.claude/settings.json`.
It prints a line for the Stop hook and does not write one
(`install.sh:28-57`). The store is plain Markdown, readable and repairable by
hand. Several scripts carry hard-coded paths such as
`/Users/chunxiao.wang/Projects/nautilus-compass` (`mcp_server.py:31-34`), and
`ingest_obs` falls back to the project name `C--Users-chunx`
(`mcp_server.py:510-511`).

## 4. Essential Implementation Paths

**Prompt-time recall.** `hook.sh` throttles card recall to once per ten
minutes per session, then runs `recall.py`. `main` resolves the folder,
applies the admission rule, and calls `try_daemon_recall`, which sends
`action: both` with the project and the daemon token
(`recall.py:1340-1365`). Output is printed into the prompt context.

**MCP recall.** `tool_recall` resolves the project from the argument,
`NAUTILUS_COMPASS_PROJECT`, or the project folder holding the most recently
modified card (`mcp_server.py:236-263`, `:267-333`). It calls the daemon,
then rewrites every returned file to add one to `reinforce_count`
(`mcp_server.py:293-309`, `recall.py:1003-1060`), and mints a "recall token"
for proof-of-recall on the next write (`mcp_server.py:132-152`, `:316`).

**Daemon recall.** `handle_request` picks one folder for `scope=project` or
every folder under `~/.claude/projects` not starting with `_` for
`scope=user` (`daemon.py:1601-1614`, `:1426-1446`). It loads eligible entries
(`daemon.py:1178-1290`), applies the forget filter (`:1651`), scores cosine
against a 0.35 floor (`:1655-1659`, `:733`), optionally fuses BM25 and chunk
lists, reranks, and returns the top `k` with `fresh_extra`: every entry under
24 hours old not already in the top (`:1747-1759`).

**Agent write.** `tool_ingest_obs` builds frontmatter from the arguments,
with `drift` defaulting to `green`, and writes
`session_{ts}_{slug}.md` into the resolved project folder
(`mcp_server.py:503`, `:574-577`, `:624`). Under the admission rule a green
session card never reaches recall.

**Session distillation.** `stop_hook.py` calls `session_writer.main`
(`stop_hook.py:218-224`). The writer parses the transcript, asks the LLM for
the frontmatter shape in `SYSTEM_PROMPT`, probes the daemon for duplicates,
tags a likely duplicate with `merge_target`, and writes
(`session_writer.py:350-370`). Nothing merges.

**Distill publication.** `incremental_distill.py` runs every two hours under
launchd (`ops/distill_pilot/com.nautilus.distill-incremental.plist`). For
each stable session over 10 KB it summarises with the local model and checks
anchor traceability. It publishes only when a review receipt exists; without
one it records `review_required` and writes nothing to memory
(`tools/distill_pilot/incremental_distill.py:203-212`, `:300-317`).
`semantic_review_worker.py` produces receipts from MiniMax-M3 and Kimi
reviews with quote checks (`tools/distill_pilot/semantic_review_worker.py:1-12`).
`publish_document` validates the receipt, refuses to overwrite an existing
card without one, refuses a receipt whose `previous_memory_sha256` does not
match the card on disk, archives the old bytes by digest, writes atomically
and reads back (`tools/distill_pilot/publish_to_memory.py:56-96`, `:150-173`).

**Hosted observation store.** `POST /v1/observations` inserts a row after
checking the body's `user_id` against the JWT's
(`compass_http_v09.py:839-865`). `GET /v1/recall` reads that user's newest
`4 × top_k` rows and scores them through the daemon's `score` action or by
substring (`compass_http_v09.py:891-937`).

**Hosted file-store routes.** `/v1/v14/recall` and `/v1/v14/ingest_obs`
accept a project only if `COMPASS_V14_PROJECT_MAP` maps it to the JWT's user,
and refuse path characters (`compass_http_v09.py:172-241`, `:1611-1685`,
`:1688-1796`).

**Fleet client.** `compass_fleet_memory.py` gives the author's other agents
`write_learning`, `compass_recall_pits` and `revoke_learning` over the hosted
observation API (`compass_fleet_memory.py:80-189`).

## 5. Memory Data Model

The daemon reads `name`, `description` (first 120 characters), `type`,
`forget_at`, `fact_status`, `verified_at`, `semantic_status` and `drift`, plus
the first 500 characters of body, and embeds description plus body up to a
cap (`daemon.py:996-1034`). `ingest_obs` also writes `concept`,
`drift_signals`, `agent_type`, `user_id` from the environment,
`proof_of_recall`, `depends_on`, `declaration_type`, `supersedes`, `tier`,
`decay_rate`, `promote_after` and `reinforce_count` (`mcp_server.py:604-616`).
The daemon reads none of the last group except `forget_at`.

Scope is the folder. `user_id` in the frontmatter is
`COMPASS_USER_ID` or `u_local` and nothing reads it (`mcp_server.py:508`).
Time is the file's mtime, which recall rewrites. There is no validity time and
no record of when a value was superseded.

Distill cards nest their provenance under `metadata:`: `session_id`,
`source_sha256`, `summary_sha256`, `anchors_sha256`, `semantic_status` and
`semantic_review_sha256` (`tools/distill_pilot/publish_to_memory.py:114-131`).
The flat parser still finds `semantic_status`, because it strips each line
before splitting on the colon.

The hosted schema is `users`, `agents`, `observations` with `user_id`,
`agent_id`, `ts`, `type`, `concept`, `drift`, `content_plain` and
`encrypted_body`, and `audit_log` (`compass_http_v09.py:372-416`,
`:1172-1189`).

## 6. Retrieval Mechanics

Dense retrieval is the default arm. BM25 with RRF, chunk-level fusion, tier
weighting and query rewriting are all off unless an environment flag turns
them on (`daemon.py:118`, `:358`, `:333`, `:339`). The launch script and the
launchd plist turn on the cross-encoder rerank and point it at a model on
another machine on the author's network (`daemon_start.sh:47-49`,
`ops/launchd/com.nautilus.compass-daemon.plist:13-16`).

Injection is bounded to `TOP_K = 5` hits with 140 characters of description
each in the MCP reply (`daemon.py:729`, `mcp_server.py:320-325`), plus up to
five `fresh_extra` lines. `fresh_extra` is not matched to the query: any card
written in the last day appears, and under `scope=user` that spans every
project.

`[[name]]` links in a hit are followed one hop into a separate `chain_extra`
field (`daemon.py:1523-1560`, `:1742-1746`). A result cache keyed on action,
query, project, top_k, scope and agent type sits in front
(`daemon.py:647-680`).

The failure mode the code itself documents is noise. A board entry dated
17 November 2026 measured 76.2% of top-30 candidates as noise across eight
queries, before the admission rule covered the daemon
(`COLLAB_BOARD.md:98`). The 5 December handoff records 1,017 distill cards
moved into a `_auto_distill/` subfolder, which the `*.md` glob does not
descend into (`docs/RESTART_HANDOFF_20261205.md:183`).

## 7. Write Mechanics

Writes are hot-path file writes with no model call, except the Stop-hook
distiller, which blocks the hook on an LLM request with a 60-second timeout
(`session_writer.py:35`). A new card is retrievable at the next daemon scan:
the entries cache is invalidated by the directory stamp or by the inotify
watcher (`daemon.py:1141-1165`). Re-embedding is budgeted at 24 files per
request, newest first, so a large backlog trails by several recalls
(`daemon.py:1061`, `:1216-1222`).

Deduplication is advisory. `dedup_check` returns merge, gray or new and
"daemon does not automatically rewrite files" (`daemon.py:1489-1517`), and
the distiller only tags `merge_target`.

**Recall is a write.** Each MCP recall rewrites up to 20 returned files to
bump `reinforce_count` (`recall.py:1003-1060`), unless
`COMPASS_NO_REINFORCE=1`. Those files include Claude Code's own memory files.
The rewrite changes mtime, and `daemon.py` treats a changed mtime as a cache
miss, so each returned card is re-embedded on the next scan
(`daemon.py:1212`). The cloud daemon added a content-hash check on
28 November 2026 for this reason
(`tests/test_daemon_v33_content_hash_cache.py:1-10`); the local daemon has
not. The counter has no reader on the daemon path: the daemon's parser does
not return `tier` or `reinforce_count`, and the tier weight is off by default
(`daemon.py:996-1034`, `:333`).

No pass rewrites the whole store. The distill job reads new sessions only.
`memory_sync_to_cloud.py` copies changed cards to the cloud host one way and
*"nothing is ever deleted there"* (`ops/memory_sync_to_cloud.py:11-12`).

## 8. Agent Integration

The agent gets `recall`, `thread_recall`, `verbatim_recall`,
`session_search`, `ingest_obs`, `drift_check`, `drift_history`, `profile`
and `feedback_log`, among the 18 tools (`mcp_server.py:1527-1848`). It has
no delete, edit or forget verb, but it can set `forget_at`, `drift` and
`supersedes` on its own writes. Because a green `session_` card is never
recalled, an agent that wants its observation recalled has to label its own
work `red`.

`verbatim_recall` searches raw transcript turns, mail, GitHub and platform
caches and the repository's own documents, with file and line references
(`mcp_server.py:1486-1520`). It is the transcript-search half of the design
and sits outside the admission rule.

The prompt hook is automatic. Adapting this to another agent means pointing
it at a folder of Markdown files with frontmatter; the folder layout is
Claude Code's.

## 9. Reliability, Safety, and Trust

**The admission rule is the strongest mechanism, and it holds on two of the
three read paths.** The local daemon and the hook enforce it. The cloud
daemon, `daemon_v33.py`, filters only by an optional operator regex,
`COMPASS_RETRIEVAL_SKIP_RE` (`daemon_v33.py:959-1016`). Cards reach the cloud
through the one-way sync. An unreviewed `distill-` card or a green `session_`
card copied there is recallable through the hosted routes.

**The review is a model's, not a person's.** `validate_review` checks
*"review custody, not natural-language truth or reviewer independence"*
(`tools/distill_pilot/publish_to_memory.py:58`). It requires a non-empty
`reviewer` string, three named checks with bound evidence, and hashes that
still match the files on disk (`:59-95`). The worker fills it from two hosted
models. Nothing in the tree has a person approve a card. `human_review` is
withheld.

**Correction does not reach every copy.** `revoke_learning` writes a
tombstone observation keyed on an `obs_id` or a substring of the learning's
text (`compass_fleet_memory.py:126-149`). `compass_recall_pits` collects
tombstones from the same response and drops matching learnings
(`compass_fleet_memory.py:98-117`). That is a value-keyed refusal on a read
path, with three limits. It counts only when the tombstone ranks inside the
same `top_k` hits as its target. `revoke_learning` has no caller in the tree
besides its test. And `memory_bridge.should_bridge` skips the tombstone row
itself but not the learning it revokes, so a bridged capsule outlives the
revoke in the file store (`memory_bridge.py:37-41`). `tombstone` is withheld.

**The audit table records accounts, not memory.** `write_audit` is called
for signup, login, OAuth, profile derivation, deletion requests and export
(`compass_http_v09.py:650-1393`). Observation inserts are not audited. Rows
pass through an in-memory deque of 1,000 flushed every five seconds, best
effort (`compass_http_v09.py:1196`, `:1253-1270`). `merkle_chain.py` builds a
hash chain over the current `session_*.md` files to detect tampering, which
is integrity over a snapshot, not a mutation log (`merkle_chain.py:1-16`).
The distill publisher keeps each replaced card's bytes by digest
(`tools/distill_pilot/publish_to_memory.py:34-45`). `audit_log` is withheld.

**Deletion is partial.** `DELETE /v1/users/me` sets `deleted_at` on the user
and promises a cron hard delete (`compass_http_v09.py:1338-1360`). No
statement in the tree deletes observations. `auth_user` does not read
`deleted_at` (`compass_http_v09.py:432-455`), so nothing on that path refuses
a token issued before the request.

**Authorisation history is public.** The `/v1/v14` routes once took identity
from headers and allowed a path escape in project names; the fix shipped in
3.3.1 and the advisory, GHSA-5f3j-px8j-54xj, is listed in `SECURITY.md`. At
the pin those routes take identity only from the JWT and require an explicit
mapping.

**Prompt injection into memory.** `ingest_obs` and `/v1/v14/ingest_obs`
interpolate `name` and `description` into frontmatter without escaping
newlines (`mcp_server.py:604-613`, `compass_http_v09.py:1767-1775`), so a
caller can append keys such as `drift: red` or `forget_at`. Within one
project this changes only what the caller could already set.

## 10. Tests, Evals, and Benchmarks

CI runs a fixed list of 35 test entries, a drift AUC check against a small
embedder, a wheel smoke test and an import-only gate over every other module
(`.github/workflows/ci.yml:36-58`, `:181`). The admission-rule tests, the
fleet-memory tests and the lifecycle tests are outside the list. They run
under a plain `pytest`.

Memory tests that assert exclusion:

- `test_unreviewed_distill_is_kept_out_of_recall_index` and
  `test_session_recall_requires_red_drift` check the admission predicate on
  both sides (`tests/test_daemon_lifecycle_prod.py:73-84`).
- `test_flag_on_drops_archived` drops a card past `forget_at` and keeps two
  others (`tests/test_daemon_lifecycle_prod.py:100-110`).
- `test_recall_suppresses_revoked_by_substring` asserts a revoked learning is
  absent and an unrevoked one present (`tests/test_compass_fleet_memory.py:121-132`).
- `tests/test_v14_auth_boundary.py` asserts unmapped users and path escapes
  get 403, and that `scope=user` queries only mapped projects.

No test writes to one user through `/v1/recall` and reads from another.

**The headline LongMemEval figure.** The README's P@1 0.890, P@5 0.978 and
MRR 0.929 against mem0's 0.774, 0.916 and 0.834 come from
`S500_FINAL_v3_4type_dateanchor` in
`docs/evidence/headhead_mem0_full500_20260826.json:236-250`. Three things
qualify it.

- The harness chooses chunk-level retrieval per question by the dataset's
  `question_type` field (`tests/eval_longmemeval_accuracy.py:93-94`, `:605`,
  `:620`). That label is the benchmark's, and the production daemon has no
  equivalent.
- The reproduction script sets `ZMM_UTTERANCE_TYPES=ssu,ssp,ku,tr`
  (`scripts/reproduce_lmes_retrieval.sh:52`). The harness compares those
  strings with `question_type` unchanged, and the same file uses full names
  such as `single-session-user` for that field (`:120-122`). No mapping
  between them is in the tree; as committed the routed branch may never fire.
- The per-question rows are recorded as `local /c/tmp/...` or `cloud ...`
  paths and are not in the tree, so the numbers do not recompute from
  committed artifacts.

The benchmarked configuration also differs from production. It uses hybrid
retrieval with no reranker. The evidence file's own verdict on 30 questions
is *"RERANKER IS THE CULPRIT on LongMemEval-S"*, and the production launch
scripts turn the reranker on.

The project's paper is *Nautilus Compass: Black-box Persona Drift Detection
for Production LLM Agents* ([arXiv:2605.09863](https://arxiv.org/abs/2605.09863),
Chunxiao Wang, 11 May 2026). It covers the drift detector, not recall. A
second paper is LaTeX in `paper/` with no arXiv identifier in the tree.

## 11. For Your Own Build

### Steal

- **Admit to recall by status, keep the file.** A generated summary can sit
  on disk for review and stay invisible to retrieval. Put the rule in one
  predicate and call it from every reader.
- **Bind a review to bytes.** Hash the source, the candidate and the record it
  replaces into the receipt, and refuse a receipt whose prior hash does not
  match. A stale approval then cannot overwrite.
- **Refuse to overwrite without review.** Return `review_required` with the
  existing card's digest instead of writing.
- **Map tenants to projects explicitly, and fail closed when the map is
  absent.** The `/v1/v14` helpers are short and tested.

### Avoid

- **Two copies of the reader.** The gate lives in the local daemon and the
  hook and not in the cloud daemon. A predicate implemented per process
  drifts per process.
- **Writing on read.** A recall that rewrites the files it returns changes
  their mtime, defeats an mtime-keyed cache, and edits files another tool
  owns. Keep access counts in a side table.
- **A tombstone that must rank to count.** Look refusals up by key before or
  after retrieval, not among the hits.
- **Benchmarking with the dataset's labels as router input.** Route on
  something the product sees at query time, and commit the rows.

### Fit

This suits one developer on Claude Code who wants semantic recall over the
auto-memory folder and is willing to run a resident embedding daemon. The
distill and review lanes, the hosted services and the fleet client are wired
to the author's machines, accounts and other repositories, and need porting
before use. A team needing multi-tenant memory should treat the hosted side
as a prototype. Anyone who needs memory that can be corrected, deleted across
every copy, or audited will have to build those parts.

## 12. Open Questions

- Is the cloud daemon meant to receive `_memory_index_eligible`, or is the
  cloud copy meant to hold only reviewed cards?
- Does the copy of LongMemEval used for the headline carry abbreviated
  `question_type` values, and will the per-question rows be committed?
- Is `reinforce_count` meant to feed ranking on the daemon path, and should
  recall stop rewriting files Claude Code owns?
- Does anything run `revoke_learning`, and should the bridge carry revocations
  into the file store?
- Which releases are the ones the licence's historical note leaves under
  plain MIT?

## Appendix: File Index

- **Storage and schema:** `daemon.py` (`parse_memory_file`,
  `_memory_index_eligible`, `get_memory_entries`, `_flush_memory_pkl`),
  `compass_http_v09.py` (`init_db`, `init_audit_table`).
- **Write path:** `mcp_server.py` (`tool_ingest_obs`), `session_writer.py`,
  `stop_hook.py`, `daemon.py` (`handle_ingest`),
  `tools/distill_pilot/publish_to_memory.py`,
  `tools/distill_pilot/incremental_distill.py`,
  `tools/distill_pilot/semantic_review_worker.py`, `memory_bridge.py`.
- **Retrieval path:** `daemon.py` (`handle_request`,
  `_apply_lifecycle_filter`), `daemon_v33.py` (`get_memory_entries`),
  `recall.py` (`main`, `try_daemon_recall`, `reinforce_on_recall_hit`),
  `compass_http_v09.py` (`recall`, `v14_recall`), `compass_fleet_memory.py`.
- **Integration:** `mcp_server.py`, `mcp_http_server.py`, `hook.sh`,
  `install.sh`, `.claude-plugin/plugin.json`.
- **Operations:** `daemon_start.sh`, `ops/launchd/*.plist`,
  `ops/distill_pilot/com.nautilus.distill-incremental.plist`,
  `ops/memory_sync_to_cloud.py`.
- **Tests and evals:** `tests/test_daemon_lifecycle_prod.py`,
  `tests/test_compass_fleet_memory.py`, `tests/test_v14_auth_boundary.py`,
  `tests/test_daemon_v33_content_hash_cache.py`,
  `tests/eval_longmemeval_accuracy.py`, `scripts/reproduce_lmes_retrieval.sh`,
  `docs/evidence/headhead_mem0_full500_20260826.json`.

**Not read:**

- `ops/` beyond the launchd and distill units and the sync script, including
  the 6,682 files under `ops/ali30q`.
- `runtime/`, including 2,520 files under `runtime/memory_corpus`; `vtf/`;
  `outputs/`.
- `kernelbench`, `ale_bench`, the `bench*` folders, `gep/`, `judges/`,
  `assay/`, `drift/`, `proof/` and `kairos/`.
- `metamemory/` and `storage/` beyond their module headers.
- The drift detector's anchors and scoring, the papers' bodies, and the
  root-level letters and handoffs except where cited.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root.

- `git grep -n -E 'semantic_status' -- '*.py'` — writers only in `tools/distill_pilot/publish_to_memory.py:125`, `:179` and `incremental_distill.py:312`, `:317`; readers `daemon.py:1047`, `recall.py:1571`; plus tests and `tools/org_continuity_snapshot.py`.
- `git grep -n -E '_memory_index_eligible|semantic_status' -- daemon_v33.py` — no match; control `git grep -c 'def get_memory_entries' -- daemon_v33.py` — 1.
- `git grep -n -E 'revoke_learning\(' -- '*.py'` (outside `ops/`, `runtime/`, `vtf/`) — the definition at `compass_fleet_memory.py:126` and `tests/test_compass_fleet_memory.py:115` only.
- `git grep -n -E "get\(.supersedes|\[.supersedes.\]" -- '*.py'` — `mcp_server.py:537` and `recall.py:307`, both parsing; no filter.
- `git grep -n -E 'DELETE FROM observations' -- '*.py'` — no match outside `ops/`, `runtime/`, `vtf/`; control `git grep -c 'INSERT INTO observations' -- compass_http_v09.py` — 1.
- `grep -n -E 'reinforce_count|"tier"' daemon.py` — only `daemon.py:2080`, the ingest frontmatter keys; the parser at `:996-1034` returns neither.
- `git ls-files | grep -i -E '(^|/)hooks\.json$'` — `.codex/hooks.json` only, outside `ops/ali30q`, `runtime/` and `vtf/`.
- `grep -n -E 'ssu|abbr|single-session' scripts/lmes_metrics.py` and `grep -n -E "ssp|'ku'|short" tests/eval_longmemeval_accuracy.py` — no mapping from abbreviations to `question_type` values; comments only.
- `git grep -n -E 'arxiv\.org/abs/' -- README.md paper` — README cites three third-party papers; `paper/OUTREACH.md:29` cites `2605.09863`, which resolves to the drift paper.
- `git grep -n -i -E 'valid_from|valid_until|valid_to' -- '*.py'` — token-table names in `mcp_http_server.py` only; no validity time on memory.
- `grep -n write_audit compass_http_v09.py` — account, OAuth, profile, deletion and export events; none on an observation write.

## History

**2026-12-15** — [`7226a703b6daf699da8c18d80d9587812a235e06`](https://github.com/chunxiaoxx/nautilus-compass/commit/7226a703b6daf699da8c18d80d9587812a235e06) — first report, at a handoff-notes commit dated 15 December 2026, version 3.3.3. Three marks: `trust_state` on distill cards, `scope_enforced` on the hosted observation API, `negative_eval` on the fleet recall client ([section 9](#9-reliability-safety-and-trust)). Screened before reading: auto-run surfaces in `.claude-plugin/`, `.claude/settings.json`, `server.json` and `smithery.yaml`, and build-time execution in `package.json` and nine `conftest.py` and `setup.py` files, all under `ops/ali30q`. Taken from the triage ranked pool. Read with `git grep` and `sed`; nothing installed, built or run. The arXiv abstract page was read for the paper's title and date.

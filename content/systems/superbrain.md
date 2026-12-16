---
title: "SuperBrain"
eyebrow: "A Claude Code plugin that distils sessions into an Obsidian vault and recalls it on every prompt, scoped by project"
description: "A Claude Code plugin that captures sessions with hooks, distils them into an Obsidian vault with claude -p, and injects project-scoped hybrid recall every prompt."
root: ../..
page_kind: system
source_name: "m3talux/superbrain"
source_url: https://github.com/m3talux/superbrain
archive_name: "m3talux--superbrain"
revision: 571a73886c61551e8a2b5953de6e6c6c0cf4e2e4
revision_url: https://github.com/m3talux/superbrain/commit/571a73886c61551e8a2b5953de6e6c6c0cf4e2e4
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with package.json; the vendored static-embedding code carries its own MIT notice in src/staticEmbed/LICENSE.attribution; no rider"
size: "6,268 lines of TypeScript in 65 modules under src and 955 in 12 hook and CLI entry points under bin, plus 2,312 in eight one-off migration scripts; the compiled dist/ that the hooks run is committed beside it"
activity: "72 commits on main from 19 May to 12 June 2026; version 0.11.0, pre-1.0"
tests: "148 vitest files, 14,586 lines with helpers, 913 it() cases by a line count; CI runs typecheck, build, the suite and a diff proving the committed dist/ rebuilds"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "index.db notes.project, read by the per-prompt UserPromptSubmit hook and slot A of the session-start brief | src/recall.ts:33-36, :97-121, :193-285 (isCrossProject in applyFusionAndFilter), bin/sb-recall.ts:31-41, src/sessionDigest.ts:37-52, src/sessionProject.ts:13-35 | the project comes from the basename of the working directory's git root, not from the model, and a NULL project fails closed; limits: the 25% background slice admits project 'global', every daily/ note and the preferences note, slot B of the session-start brief runs unscoped by design, the MCP search is scoped only when the model passes project, and new lessons and person notes carry no project and so never pass the filter | tests/sbRecallProjectScope.test.ts:57-66"
  negative_eval: "index.db recall, at the library and at the hook | tests/recall.test.ts:134-140, :149-157, tests/recallScoped.test.ts:84-102, tests/sbRecallProjectScope.test.ts:57-66, tests/recallGeneratedExclusion.test.ts | each case seeds a same-project note it asserts present beside a cross-project, NULL-project, wrong-type, stale or generated note it asserts absent; the hook case runs bin/sb-recall.ts as a subprocess and asserts its output names my-project and not other-project | tests/recall.test.ts:134-140"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A Markdown note in an Obsidian vault, routed by kind: an ADR-style decision, a dated section appended to a per-project note (fact or gotcha), a lesson, a person note, a triage capture, a daily note rebuilt from per-session state, and one whole preferences document"
  storage: "Notes under ~/.superbrain/vault with YAML frontmatter; per-session NDJSON event logs, byte cursors and daily JSON state under ~/.superbrain; a derived SQLite index.db with FTS5 chunks, an int8 sqlite-vec table over a 256-dimension static embedding, a notes metadata table and an edges table nothing reads"
  retrieval: "BM25 and vector KNN fused with RRF at c=60, a 1.0 distance cutoff, exp(-age/90 days) decay, a 0.1 multiplier on archive paths and a 2x boost for the current project; project-scoped calls give 75% of slots to a fail-closed project filter and reserve 25% for global, daily and preference notes"
  write: "Hooks append prompts, tool names, Bash commands and file paths with no model; at PreCompact, SessionEnd or a Stop after a salience marker, a detached claude -p on Sonnet 4.6 emits a JSON envelope that a router, a top-1 vector dedup and a template classifier turn into vault writes"
  update_delete: "Notes append dated sections or are created; preferences are rewritten whole by the model with newest-wins reconciliation; project notes over 32 KB move their oldest dated sections to a quarterly archive; only session notes are deleted, to .trash after 30 days; a person edits or deletes a note in Obsidian and the next reconcile follows"
  scoping: "One vault per user account; the project slug is the lowercased basename of the git root, stored in frontmatter and in notes.project and applied as a filter on hook recall, slot A of the session brief and inject recall; the MCP search and slot B of the brief are vault-wide"
  integration: "Claude Code plugin: six hook events, a stdio MCP server with superbrain_search and superbrain_children, a recall skill, and /superbrain:inject, discover, migrate and adopt commands"
  background: "A detached distill per checkpoint under a lock; a debounced reconcile daemon at session start that rehashes the vault, reindexes on every version change, sweeps orphaned sessions and prunes session files daily; a one-shot project discoverer per new repository"
  trust: "None as state: every note is written status active and nothing reads status; rejected and deduplicated proposals go to an append-only rejects file that no extractor reads; provenance is session_id, agent_role, parent_session_id and source inject in frontmatter"
  strengths: "Capture that cannot stall a turn; a fail-closed project filter with tests at the library and the hook; per-prompt injection bounded to five 160-character excerpts and a 150-token preference core; plain Markdown a person can repair; a CI gate that proves the shipped dist/ rebuilds from source"
  risks: "Notes without a project, lessons and people among them, are invisible to scoped recall once the one-time backfill has run; two repositories with the same basename share one scope; slot B of the session brief is unscoped while the README says the brief is filtered; the distiller never sees the agent's replies or tool output; the vault dedup is unscoped and can drop a note as a duplicate of another project's"
---

## 1. Executive Summary

SuperBrain is a Claude Code plugin that turns each session into notes in an
Obsidian vault and feeds them back on every prompt. Hooks log what the user
typed and which tools ran, with no model; at a checkpoint a detached `claude -p`
distils the log into decisions, gotchas, lessons, people and preferences. The
notable part is the read: a project slug taken from the working directory is a
fail-closed filter on per-prompt recall, tested at the hook. The weak part is
what falls outside the slug. Lessons and person notes carry no project, so the
filter that keeps other projects out keeps them out too.

The design is single-user and local: no daemon, no server, no API key beyond
Claude Code's own login. Correction is whatever a person does to a Markdown
file. Nothing in the tree models whether a note is still true.

## 2. Mental Model

**A memory is a Markdown note the distiller chose to keep.** The
raw material is a per-session event log of the user's prompts, tool names, Bash
commands, file paths and working directories (`bin/sb-observe.ts:30-39`). The
agent's replies and tool output are not in it: `appendEvent` has two callers,
both in that hook. A distillation prompt sets per-kind bars: a decision needs
explicit deliberation, a gotcha a reproduced and diagnosed bug, a lesson user
pushback that generalises (`src/distillRun.ts:144-154`). Empty output is
declared the normal case.

**What the model returns is written, not judged.** The router maps each item
to a path and frontmatter, always `status: active` (`src/router.ts:73-187`).
Two checks stand between the envelope and the vault. A top-1 vector lookup
drops an item whose nearest chunk has cosine at or above 0.85
(`src/distillRun.ts:325-365`, `src/distillDedup.ts:72-86`). A template
classifier coerces a malformed decision to a lesson or a capture rather than
refusing it (`src/distillRun.ts:366-403`). Either outcome is appended to
`meta/distill-rejects.md`.

**Nothing moves a note between states.** `status` accepts
`active|paused|done|archived` at validation (`src/frontmatter.ts:4`,
`:52-57`); the router writes only `active`, the index does not store it, and
recall does not read it. A note stops being recalled in three ways. It ages
under a 90-day decay (`src/recall.ts:293-299`). It is pushed into a quarterly
`projects/_archive/` file, ranked at 0.1, when its project note passes 32 KB
(`src/vaultWriter.ts:53-120`). Or a person deletes or edits it in Obsidian,
and the next reconcile drops or reindexes it (`src/indexer.ts:158-189`).

**Preferences are the one belief the system reconciles.** When a lesson
qualifies, the model is told to emit the whole preferences document, with the
new rule merged and contradictions resolved newest-wins
(`src/distillRun.ts:174-176`). The router replaces `meta/preferences.md`
wholesale (`src/router.ts:142-148`). A rule naming a known project is demoted
into that project's note (`src/distillRun.ts:287-308`). A hand edit survives
only if the next model call keeps it.

```mermaid
%% caption: SuperBrain's write-to-recall path; the project filter that keeps other repositories out also keeps out every note written without a project
flowchart TD
  hooks["PostToolUse and<br/>UserPromptSubmit hooks<br/>no model"]
  hooks --> log["sessions/sid.ndjson<br/>prompts, tools, commands,<br/>paths, salience markers"]
  log --> cp{"PreCompact, SessionEnd,<br/>or Stop after a marker"}
  cp --> distill["Detached claude -p<br/>Sonnet 4.6, one envelope"]
  distill --> dedup{"Top-1 vector match<br/>cosine 0.85 or more,<br/>any project"}
  dedup -->|"match"| rej["meta/distill-rejects.md<br/>appended, no extractor<br/>reads it"]
  dedup -->|"no match"| note["Vault note<br/>status active"]
  note --> idx["index.db notes.project<br/>from frontmatter only"]
  rej -.->|"reconcile walk"| idx
  idx --> hook{"Per-prompt hook<br/>slug = git-root<br/>basename"}
  hook -->|"75 percent"| fg["project = slug or global<br/>NULL excluded"]
  hook -->|"25 percent"| bg["project global, every<br/>daily note, preferences"]
  fg ~~~ lost
  lost["Lessons, people,<br/>unscoped decisions:<br/>NULL, never returned"]
```

## 3. Architecture

SuperBrain is a Claude Code plugin with no long-lived process. Six hook events
in `hooks/hooks.json` run Node scripts from `dist/bin/`; `.mcp.json` starts a
stdio MCP server on demand. The hooks run the compiled `dist/`, which is
committed, and CI's last step diffs a fresh build against it
(`.github/workflows/ci.yml`). Everything durable is under `~/.superbrain`
(`src/paths.ts:12-28`), unless `/superbrain:adopt` records another vault path.

- **Vault** (`~/.superbrain/vault`): `projects/`, `decisions/`, `lessons/`,
  `people/`, `capture/`, `daily/`, `sessions/`, `meta/`, all Markdown with
  YAML frontmatter.
- **Telemetry beside it**: per-session NDJSON, byte cursors, salience state,
  pending flags, daily JSON state, transcript snapshots, locks, a failure
  sentinel and append-only logs for skips, injects and inject token counts.
- **Index** (`index.db`): `notes`, `chunks`, an FTS5 table, a `vec0` table
  of int8 vectors and a `vault_edges` table (`src/searchIndex.ts:73-102`,
  `src/edges.ts:42-52`). It is derived and rebuildable from the vault.
- **Embedding**: `minishlab/potion-base-8M`, a 256-dimension static model,
  fetched once from HuggingFace and run in pure JavaScript
  (`src/embed.ts:4-5`, `src/staticEmbed/modelCache.ts:11`). The README still
  says MiniLM (`README.md:106`).

Concurrency is a directory lock per job with a token so only its owner
releases it (`src/lockfile.ts`), WAL with a 10-second busy timeout on the
index (`src/searchIndex.ts:109-114`), and a compare-and-swap writer for notes
(`src/atomicWrite.ts:25-46`).

### Deployment and ergonomics

Nothing runs between sessions. Installation is two `/plugin` commands; the
first session runs `npm ci` and rebuilds `better-sqlite3` in the background,
so capture starts from the second (`bin/sb-session-start.ts:23-26`). Storing
needs no key, but distilling spends Claude Code subscription or API quota on a
hardcoded `claude-sonnet-4-6` (`src/model.ts:6-8`). It runs fully local apart
from that call and the one-time model download. The vault is plain Markdown a
person can read, fix and put under git; the index rebuilds itself from it.

## 4. Essential Implementation Paths

- **Capture.** `sb-observe` appends one event per prompt or tool call and
  scores it (`bin/sb-observe.ts:21-45`). `scoreEvent` raises a marker for a
  pushback regex, a `git commit`, a working-directory switch or five writes,
  and sets a pending flag (`src/salience.ts:24`, `:30-64`). The prompt hook
  also appends a one-line turn log to a vault session note
  (`bin/sb-recall.ts:16`, `src/sessionNote.ts:76-80`).
- **Checkpoint.** `sb-checkpoint` acts on `PreCompact` and `SessionEnd`, and
  on `Stop` only with a pending flag (`bin/sb-checkpoint.ts:29`). It copies the
  transcript, takes the `distill` lock or leaves a `needs-distill` flag, and
  spawns a detached `sb-distill` (`:31-65`).
- **Distil.** `distillSession` reads the NDJSON delta from the byte cursor,
  skips a low-signal delta locally, and advances the cursor after writing
  (`src/distillRun.ts:456-466`, `:222-234`). `getEnvelope` sends the prompt,
  the delta and the current preferences on stdin (`:198-210`). The call is
  `claude --model claude-sonnet-4-6 -p` with a 180-second timeout
  (`src/claudeCli.ts:8-42`).
- **Route and write.** `distillFromEvents` fills `project` from the session's
  single working directory when absent, resolves links to existing notes,
  dedups, classifies, writes and indexes each item inline
  (`src/distillRun.ts:269-423`). `writeNote` refuses paths outside the vault
  or not ending `.md` (`src/vaultWriter.ts:18-34`).
- **Daily and project rebuild.** After the items, the day's per-session entry
  is upserted and `daily/<date>.md` rebuilt and replaced; touched project
  indexes are rebuilt (`src/distillRun.ts:424-449`, `src/dailyNote.ts:12-38`).
- **Retrieval.** `hybridRecall` embeds the query, runs BM25 and KNN, and
  routes to the scoped or unscoped path (`src/recall.ts:38-60`).
- **Injection.** The prompt hook injects five pointers, a preference core and
  every tenth turn a mini-brief (`bin/sb-recall.ts:40-93`). The session-start
  hook runs `appendDigest`'s four slots (`src/sessionDigest.ts:15-118`).
- **Manual write.** `/superbrain:inject` writes short input verbatim to
  `capture/` and sends longer input through an inject distiller, stamping
  `source: inject` (`src/injectRun.ts:48-54`, `:73-85`).
- **Reconcile.** At session start, debounced to ten minutes, a detached
  `sb-reconcile` reindexes everything once per version, reconciles the vault
  by hash, sweeps orphaned sessions and runs the daily session GC
  (`bin/sb-reconcile.ts:25-48`, `src/reconcileGate.ts:7-19`).
- **MCP.** `superbrain_search` takes `query`, `k` up to 20 and optional
  `project`, `type`, `since` and `role` (`bin/sb-mcp.ts:18-31`,
  `src/mcpSearch.ts:5-21`).

## 5. Memory Data Model

```text
vault/<kind>/<date>-<slug>.md      decisions, lessons, capture: created per item
vault/projects/<slug>.md           facts and gotchas as dated sections under "## Recent activity"
vault/projects/_archive/<slug>-<YYYY>-Q<n>.md   overflow, type summary
vault/meta/preferences.md          one document, replaced whole
vault/meta/preferences-core.md     imperative lines from it, 250 tokens
vault/meta/distill-rejects.md      "## <ts> — proposed <kind> rejected", last 200 kept
frontmatter: type, status, project?, created, updated, superbrain, session_id?, agent_role?, parent_session_id?, source?
index.db notes(rel_path, mtime, hash, project, created, note_type, agent_role, generated)
index.db chunks(id, rel_path, heading_path, anchor, text) + chunks_fts + vec_chunks(int8[256])
index.db vault_edges(from_path, to_path, kind)
```

**Scope lives in two places that are written separately.** The frontmatter
`project` is set by the router for decisions, project facts, gotchas and
captures when the item or the session supplies one (`src/router.ts:86`,
`:94`, `:115`, `:180`). Lessons and person notes get none (`:98-104`,
`:120-140`). The index copies it from frontmatter on every upsert, so a note
without one is `NULL` in `notes.project` (`src/indexer.ts:39-48`,
`src/searchIndex.ts:152`). The only code that writes `'global'` into the
index is a one-time backfill behind a sentinel (`src/indexer.ts:80-88`,
`:111-156`).

**The edges table has a writer and no reader.** `deriveEdges` records
project, daily, related and `supersedes` edges from frontmatter, and the
indexer refreshes them on every upsert (`src/edges.ts:9-40`,
`src/indexer.ts:36`, `:49`). The only query of the table outside its own module
is a `COUNT(*)` in a migration probe (`src/migrationDetect.ts:78`). No code
writes `superseded_by`.

Temporal fields are `created` and `updated`, both dates. A project note's
dated section heading is the item's date, which is what the archiver sorts
by. There is no validity interval.

## 6. Retrieval Mechanics

**Per-prompt recall is hybrid and scoped by the working directory.**
`resolveProjectSlug` classifies the cwd, asks `git rev-parse --show-toplevel`,
and returns the lowercased basename of the root
(`src/sessionProject.ts:13-35`, `src/projectDetect.ts:132-134`). With a slug,
`hybridRecallWithProject` gives 75% of `k` to a foreground that runs both arms
and drops any hit whose `notes.project` is neither the slug nor `global`.
`NULL` counts as foreign (`src/recall.ts:33-36`, `:106-121`, `:214`, `:239`,
`:273`). The other 25% is reserved for a background query whose candidates are
filtered to `project = 'global'`, any path under `daily/`, or
`meta/preferences.md` (`src/searchIndex.ts:180-243`), topped up by recency
(`src/recall.ts:127-160`).

**Ranking is RRF with three multipliers.** Reciprocal rank at c=60, then
2x for the current project or `global`, `exp(-ageDays/90)` and 0.1 for any
`_archive` path (`src/searchIndex.ts:66-71`, `src/recall.ts:268-291`). A
vector hit past distance 1.0 is cut when BM25 also returned something
(`src/recall.ts:81-83`). Notes flagged `generated` never pass (`:179`).

**Injection is small and bounded.** Five pointers with 160-character
excerpts (`src/recall.ts:20-25`), a preference core of at most 150 tokens,
and every tenth turn a 200-token mini-brief (`src/injectBudget.ts:1-15`,
`src/injectWindow.ts:8-11`). Pointers already injected in the session are
excluded (`bin/sb-recall.ts:31`, `:62`). The text arrives as the hook's
`additionalContext`, after the conversation prefix. The README calls this
path *"BM25 pointers … (no model load)"* (`README.md:102`); `hybridRecall`
embeds the query on every call (`src/recall.ts:47-50`).

**The session-start brief runs one scoped and one unscoped query.** Slot A
recalls five notes with the project slug as both query and filter; slot B
recalls three with the slug as query and no filter
(`src/sessionDigest.ts:37-78`). A test fixes slot B as unscoped
(`tests/sessionStartDigest.test.ts:66-78`). The README says the session brief
is filtered to the repo and that one project's notes never surface in another
(`README.md:103`).

**The MCP search is vault-wide unless the model names a project.**
`handleSearch` sets `projectSlug` only from the tool's `project` argument
(`src/mcpSearch.ts:9-14`), as the README states (`README.md:103`).

Failure modes that follow from the code:

- A lesson, a person note or a decision with no project is excluded from the
  foreground as `NULL` and from the background as not `global`. Neither the
  per-prompt hook nor slot A returns it once the one-time backfill has run.
  The reindex on every version change resets backfilled rows to `NULL` too,
  because it rereads frontmatter (`src/indexer.ts:90-98`). The test at
  `tests/recall.test.ts:149-157` asserts the exclusion as intended.
- Two repositories whose roots share a basename share a slug and so a scope.
  The resolver's comment says the git root eliminates collisions between two
  repositories named `web` under different parents
  (`src/sessionProject.ts:7-9`); the slug is still the basename.
- Daily notes, which list every session's digest, threads and routed links
  for the day, are in every project's background slice.
- `meta/distill-rejects.md` has no frontmatter, so the reconcile walk indexes
  it with a `NULL` project; the walk excludes only `.trash`, `.obsidian`,
  `.git`, `node_modules` and `sessions` (`src/indexer.ts:13`). Rejected
  excerpts are then candidates for any unscoped search.

## 7. Write Mechanics

**Capture is synchronous and cheap; distillation is deferred and detached.**
The observe hook is `async` in `hooks/hooks.json` and does one or two appends
and a small state write. The checkpoint hook returns after spawning the
distiller (`bin/sb-checkpoint.ts:62-72`). A note becomes retrievable as soon as
its item is written, because `distillFromEvents` indexes inline
(`src/distillRun.ts:404-406`). The lag is from the moment to the next
checkpoint: a marker-carrying `Stop`, a compaction, or the session's end. A
checkpoint that finds the lock held leaves a flag for the next sweep.

**Each item is the model's judgement, and nothing checks it beyond shape.**
The dedup asks the index for one nearest chunk, re-embeds that chunk's text,
and compares cosine (`src/distillRun.ts:328-346`). The `project` and `type`
options the dedup passes arrive as `_opts` and are ignored (`:331`), so a
decision can be dropped as a duplicate of another project's. The classifier
reroutes a decision titled with `shipped`, `learned`, `always` or `never` and
validates the template (`src/classification.ts:15-45`).

**Writes append or create; preferences and daily notes replace.**
`writeNote` treats `create` and `append` alike once a file exists: it appends
a timestamped section unless the normalised body is already a substring
(`src/vaultWriter.ts:136-154`). Project notes append under `## Recent
activity` with archive-on-overflow (`:53-120`). `replace` overwrites unless
the body is unchanged, keeping `created` (`:36-48`).

**A write that loses its compare-and-swap is reported as written.**
`casWrite` returns `{ ok: false }` after five contended attempts
(`src/atomicWrite.ts:41-46`). Both `writeNote` call sites discard that result
and return `ok: true` (`src/vaultWriter.ts:59-93`, `:141-154`), so the caller
indexes the path and counts the note.

**Forgetting is a person's edit.** Session files and vault session notes are
pruned after 30 days, the notes to `.trash` (`src/sessionGc.ts:39-132`,
`bin/sb-reconcile.ts:47-48`). Nothing else deletes. Distilled notes stay until
a person removes them, and the next reconcile drops them from the index.

### Operational cost

- **Write path:** no model on the turn. One Sonnet call per checkpoint with a
  non-trivial delta, carrying the full distill prompt, the delta and the whole
  preferences document. A skip rule declines empty or low-signal deltas
  locally (`src/distillRun.ts:222-234`).
- **Per item:** two embeddings and a KNN for dedup, then chunk embeddings for
  indexing, all local.
- **Background:** each session start, debounced to ten minutes, rehashes every
  vault file; each version change re-embeds the vault.
- **Read path:** one query embedding and four index queries per prompt; at
  most five short excerpts and the preference core injected.

## 8. Agent Integration

The model has little agency over memory. It never writes a note directly:
there is no write tool, and the vault is written by the distiller child. It
reads through two MCP tools and a skill that tells it to search before
answering from scratch (`skills/superbrain-recall/SKILL.md`). Recall arrives
unasked on every prompt and at session start, compaction included, because
`PreCompact` also runs the session-start hook (`hooks/hooks.json`).

The person has four commands: `inject` to record something unseen, `discover`
to map a repository into a project note once, and `migrate` or `adopt` for an
existing vault (`commands/`). Child processes set `SUPERBRAIN_CHILD=1`, and
every hook exits on it, so the distiller's own `claude -p` session does not
capture itself (`src/distillerEngine.ts:3-5`). The design is specific to
Claude Code's hook payloads and plugin layout; porting it means rewriting the
entry points, not the core.

## 9. Reliability, Safety, and Trust

**Provenance is per note, not per claim.** Frontmatter carries `session_id`,
`agent_role` and `parent_session_id` when the environment sets them, and
`source: inject` for manual input (`src/attribution.ts`,
`src/sessionAttribution.ts`). A distilled decision does not say which prompts
it came from.

**The distiller infers decisions from half a conversation.** It sees what the
user typed and which commands ran, not what the agent answered or what a
command printed. A decision's *Alternatives* and *Why* sections are written
from that. The transcript is snapshotted at each checkpoint *"so async distill
can never lose it"* (`bin/sb-checkpoint.ts:31`), and `gcTranscript` deletes it
after the distill. No code reads the snapshot (`src/transcriptStore.ts:4-18`).

**Prompt-injected memory has one route and no gate.** User prompts, including
text pasted into them, reach the distiller verbatim, and whatever it emits is
written as `active`. A prompt starting `lesson:` raises a pushback marker
(`src/salience.ts:24`). The preference core built from the model's
preferences document is injected on every prompt (`bin/sb-recall.ts:72-84`).
Tool output does not enter the log, which closes the larger injection surface
by omission.

**The README's isolation claim is wider than the code's.** The per-prompt
hook, slot A and inject recall are scoped and tested. Slot B is unscoped, the
background slice carries every daily note, and the scope key collides on
basename; section 6 has the anchors. The 0.8.0 changelog entry calls the
background *"focus without isolation"* and says projects are keyed by git root
to fix slug collisions (`CHANGELOG.md:19`).

**`trust_state` is withheld.** `status` is a discrete field with four values
and a validator, and nothing reads it after validation: it is not in the index
and recall does not filter on it. Every writer sets `active`.

**`tombstone` is withheld, on a near miss.** `meta/distill-rejects.md` is a
durable, append-only record of rejected proposals with title and excerpt
(`src/rejectQueue.ts:41-49`). It is keyed on time, not on the value, and no
code reads it back: the distiller is not shown it, so the same proposal can be
rejected again next session. The reconcile walk indexes it instead.

**`audit_log` is withheld.** The append-only files are a skip log, an inject
log, inject token telemetry, the rejects file and the session turn log
(`src/distillRun.ts:239-246`, `src/injectRun.ts:87-94`,
`src/injectTelemetry.ts:28`). None records a mutation of a stored note. The
daily state that lists which notes each session routed is upserted per
session, not appended (`src/dailyState.ts:26-32`).

**`human_review` and `bitemporal` are absent.** Captures are tagged `triage`
and nothing reads the tag (`src/router.ts:180`). There is one date pair per
note.

The vault is guarded on paths: `resolveSafe` keeps writes inside the vault and
refuses non-Markdown files and excluded directories
(`src/vaultWriter.ts:18-26`), and slugs are reduced to `[a-z0-9-]`
(`src/router.ts:57-59`). Sync and backup are left to the user, and the README
warns that two machines on one vault will conflict on regenerated files.

## 10. Tests, Evals, and Benchmarks

The suite is large for the code: 148 vitest files and 14,586 lines against
about 7,200 lines of `src` and `bin`. Hooks are exercised as subprocesses with
stub embeddings and a stub distiller, and one test installs from a fresh
clone. I ran none of it.

**Negative retrieval assertions are committed at two layers.** At the
library, `tests/recall.test.ts:134-140` seeds a note per project and asserts
`proj-a` present and `proj-b` absent, and `:149-157` asserts a `NULL`-project
note absent. `tests/recallScoped.test.ts:84-102` composes project, type and
date filters with one positive and three negatives.
`tests/recallGeneratedExclusion.test.ts` keeps a generated map note out while
asserting the real note present. At the hook,
`tests/sbRecallProjectScope.test.ts:57-66` runs `bin/sb-recall.ts` and asserts
its output names `my-project` and not `other-project`. Each has a populated
positive control, so none passes on an empty result. These earn
`negative_eval` and evidence `scope_enforced`.

No test pins four things. A lesson written after the backfill is never shown
to be recallable inside a project, and two same-named repositories are never
shown to be separate scopes. Nothing keeps slot B or the daily background
within a project, and nothing checks that a contended `casWrite` is reported.
The tests that touch slot B and `NULL` notes assert
the current behaviour as intended.

No benchmark or retrieval-quality eval is committed. No paper describes the
system; the only arXiv reference in the tree is in the vendored embedder's
attribution file.

## 11. For Your Own Build

### Steal

- **Keep the model off the capture hook** and distil at the host's own
  boundaries: compaction, session end, and a stop only after a deterministic
  salience marker. A failed or skipped distill leaves the byte cursor where it
  was.
- **Derive the scope from the environment, not the model,** and fail closed
  on a missing key. Test it at the hook as a subprocess, not only at the
  library.
- **Reserve a fixed slice of recall for cross-cutting notes** instead of
  hoping they outrank project notes; then decide explicitly which notes belong
  in it.
- **Bound injection by count and characters,** dedupe against what was
  already injected this session, and pin the few hard rules separately.
- **Gate the shipped build in CI** when the host runs compiled code from the
  repository: rebuild and diff.

### Avoid

- **A fail-closed filter with writers that leave the key unset.** Every kind
  the router writes without a project becomes unreachable through the scoped
  path. Write `global` explicitly at creation, or let the filter admit it.
- **A scope key from a basename.** Use the canonical path or a stable id.
- **A rejection record nothing reads.** If the extractor is not shown what it
  rejected, it will propose it again; if the record is indexed, rejected text
  becomes recallable.
- **A dedup that ignores the scope it is handed.** Cross-scope dedup drops
  real memories as duplicates.
- **Discarding a compare-and-swap failure.** Return it.

### Fit

This suits one developer on Claude Code who wants a browsable journal of
their sessions and is happy to curate it in Obsidian. The recall is tuned for
staying out of the way: short, scoped, bounded. It does not suit anyone who
needs to know why the system believes something, or to correct a
model-written note other than by hand. Nor does it suit work that must keep
clients' repositories apart: the boundary is a basename, and three read paths
cross it. A consultant with two repositories called `api` should not rely on
it as written.

## 12. Open Questions

- Should new lessons and person notes be written with `project: global`, as
  `scripts/backfill-frontmatter.ts:74-98` assigns to existing ones, or should
  the background slice admit `NULL`?
- Is slot B's unscoped query meant to outlive the README's claim, or the
  other way round?
- Was `vault_edges` built for a graph read that has not landed?
- Should the distiller see `meta/distill-rejects.md`, and should the index
  skip it?
- What share of distills does the low-signal skip decline in practice, and
  what does a typical checkpoint cost in tokens? The telemetry records
  injection, not distillation.

## Appendix: File Index

- **Storage and schema:** `src/searchIndex.ts`, `src/edges.ts`,
  `src/frontmatter.ts`, `src/templates.ts`, `src/paths.ts`,
  `src/dailyState.ts`.
- **Write path:** `bin/sb-observe.ts`, `src/salience.ts`,
  `bin/sb-checkpoint.ts`, `bin/sb-distill.ts`, `src/distillRun.ts`,
  `src/router.ts`, `src/vaultWriter.ts`, `src/projectWriter.ts`,
  `src/atomicWrite.ts`, `src/distillDedup.ts`, `src/classification.ts`,
  `src/rejectQueue.ts`, `src/preferences.ts`, `src/preferenceClassify.ts`,
  `src/injectRun.ts`.
- **Retrieval and injection:** `src/recall.ts`, `bin/sb-recall.ts`,
  `src/sessionDigest.ts`, `src/injectWindow.ts`, `src/injectBudget.ts`,
  `src/sessionProject.ts`, `src/projectDetect.ts`.
- **Background:** `bin/sb-session-start.ts`, `bin/sb-reconcile.ts`,
  `src/indexer.ts`, `src/sessionGc.ts`, `src/distillSweep.ts`,
  `src/autoUpgrade.ts`.
- **MCP:** `bin/sb-mcp.ts`, `src/mcpSearch.ts`, `src/mcpChildren.ts`.
- **Tests read:** `tests/recall.test.ts`, `tests/recallScoped.test.ts`,
  `tests/sbRecallProjectScope.test.ts`,
  `tests/recallGeneratedExclusion.test.ts`,
  `tests/injectRunRecallScope.test.ts`,
  `tests/sessionStartDigest.test.ts`.
- **Not read:** `dist/`, the compiled copy the hooks run, which CI diffs
  against a rebuild; the scripts under `scripts/` beyond
  `backfill-frontmatter.ts`'s project inference; `src/discoverer.ts`,
  `src/workspaces.ts`, `src/reattributeFromHistory.ts` and the
  `src/staticEmbed/` internals; the other 142 test files.

### Recorded searches

Run with `git grep` at the tree root of the pinned checkout. Each empty or
narrow result was preceded by a control the pattern ought to match.

- `git grep -n -E 'distill-rejects|recordRejection' -- src bin scripts` — the
  writer in `src/rejectQueue.ts` and five calls in `src/distillRun.ts`; no
  reader.
- `git grep -n -E 'vault_edges' -- src bin scripts` — DDL, insert and delete
  in `src/edges.ts`, and `SELECT name` and `SELECT COUNT(*)` at
  `src/migrationDetect.ts:75`, `:78`; no row is read.
- `git grep -n -E 'superseded_by' -- src bin scripts` — `src/edges.ts:35-36`
  and an error message at `src/templates.ts:261`; no writer.
- `git grep -n -E 'data\.status|fm\.status|note_status' -- src bin` — only
  `src/frontmatter.ts:56`; control `git grep -c 'status: "active"' --
  src/router.ts` returns 6.
- `git grep -n -E '"global"' -- src bin` — assignments only in the backfill at
  `src/indexer.ts:119-147`; the rest are comparisons in `src/recall.ts`,
  `src/searchIndex.ts`, `src/edges.ts` and `src/reattributeFromHistory.ts`.
- `git grep -n -E 'appendEvent\(' -- src bin` — `bin/sb-observe.ts:35`,
  `:39`, and the definition at `src/ndjson.ts:5`.
- `git grep -n -E 'snapshotPath' -- src bin scripts` — only inside
  `src/transcriptStore.ts`; the snapshot is written and deleted, never read.
- `git grep -n -E 'hybridRecall\(' -- src bin scripts` — `bin/sb-recall.ts:41`,
  `src/injectRun.ts:154`, `src/mcpSearch.ts:16` and `src/sessionDigest.ts:39`
  with a `projectSlug` or a caller-supplied one, and `src/sessionDigest.ts:61`
  with none.
- `git grep -n -E 'triage' -- src bin` — only `src/router.ts:180`.
- `git grep -n -i -E 'audit' -- src bin` — no match; control
  `git grep -n -E 'appendFileSync' -- src bin` lists ten append sites, none a
  record of a note mutation.
- `git grep -n -i -E 'approve|approval' -- src bin commands skills` — no
  match.
- `git grep -n -E 'valid_(from|to|until)|validFrom|valid_at|event_time' --
  src bin` — no match; control `git grep -c created -- src/router.ts`
  returns 1.
- `git grep -n -i -E 'arxiv' -- . ':!dist' ':!package-lock.json'` — only
  `src/staticEmbed/LICENSE.attribution:33`.

## History

**2026-12-15** — [`571a73886c61551e8a2b5953de6e6c6c0cf4e2e4`](https://github.com/m3talux/superbrain/commit/571a73886c61551e8a2b5953de6e6c6c0cf4e2e4) — first report, at `571a738` (the stabilisation fix merged as #80 after the 0.10.1 release, package version 0.11.0, dated 12 June 2026). Two marks, `scope_enforced` and `negative_eval`, on the per-prompt recall path; `trust_state`, `tombstone` and `audit_log` withheld with the near misses in [section 9](#9-reliability-safety-and-trust). Screened before reading: five auto-run entries (`.claude-plugin/`, `.claude/settings.json`, `.mcp.json`, `hooks/` and `hooks/hooks.json`), an agent-instruction file in `CLAUDE.md`, no build-time execution, nothing inside the cooldown, and `package.json` the one unpinned surface. Read with `git grep` and `sed`; nothing installed, built or run.

---
title: "PLUR1BUS"
eyebrow: "OpenClaw memory plugin"
description: "Per-agent LanceDB memory for OpenClaw where every correction is versioned, evidenced and logged, in an append-only store whose scorers must choose which copy to read."
root: ../..
page_kind: system
source_name: "Cyb3rb1ade/openclaw-plur1bus-memory"
source_url: https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory
archive_name: "Cyb3rb1ade--openclaw-plur1bus-memory"
revision: c73ad1723e824d093aa8a3762b0a274243b8289b
revision_url: https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/c73ad1723e824d093aa8a3762b0a274243b8289b
analyzed_at: 2026-12-13
licence: "MIT"
size: "177,109 lines of JavaScript: 138,067 in 429 files under lib/, 29,788 in engine/ and 9,199 in adapter/ behind a 55-line index.js; 15,570 more in scripts/ and 6,487 in bench/, and 215,176 in 959 files under tests/ and test/"
activity: "2,436 commits to the v7.27.4 tag by 9 author names, 28 May – 13 December 2026"
tests: "905 test files under tests/ and test/, run by `node --test` with no framework; none run for this reading"
capabilities: "trust_state, scope_enforced, audit_log, negative_eval, bitemporal, tombstone"
capability_evidence:
  trust_state: "the neo store and the claim layer over it | lib/neo-arch.js:1921-1924, :1979-1984, lib/epistemic-status.js, lib/recall-pipeline.js:221-225, lib/db-adapter.js:665 | `scoreNeoRecallItem` returns `-Infinity` for `pruned`, `tombstoned` and `demoted`, and for any record whose `epistemicStatus` normalizes to `invalidated`; `conflict` is deliberately left finite as a 0.3 penalty | tests/neo-demoted-withhold.test.js — 'excludes demoted at -Infinity and keeps conflict finite'"
  tombstone: "every card writer that adds new text | lib/tombstone.js, lib/tombstone-write-guard.js | a `/forget` writes a SHA-256 fingerprint of the normalized text to an append-only registry that survives restore, migration and re-embedding; `assertCardWriteAllowed` checks it inside `MemoryDB.store`, `storeBatch` and `update` (engine/store/memory-db.js:1136, :1643), the adapter's `updateCard`, the compaction merge, the light-dream rewrite and the auto-capture script, and the tool and import paths check it as step zero | tests/tombstone-e2e.test.js, tests/tombstone-bulk-writers.test.js, tests/correct-tombstone-guard.test.js"
  bitemporal: "the LanceDB card, validity separate from record time | lib/valid-time.js | `validFrom`/`validUntil` are caller-supplied rather than inferred — the model's `memory_store` tool takes them from what the user stated — stored as their own columns, and evaluated left-inclusive/right-exclusive against a `validAt` recall parameter so a card can be read as of a past instant | tests/valid-time.test.js"
  scope_enforced: "the card store's read paths and the neo record reads | lib/acl-middleware.js:105, lib/db-adapter.js:629, :729, :749, lib/recall-pipeline.js:329-331 | `checkAccess(ctx, memory)` denies by default and returns a stable reason code for a missing context, an unknown scope, a requester with no agent id, a conflicting ownership tuple, a private row with no owner and a user principal that is not `user:v1:<sha256>`; the recall pipeline substitutes a deny-all context when none is passed, and no model read tool takes a scope argument; derived neo records carry a stamped `visibility` that their readers filter on only when the caller passes a requester, and most callers pass none, so those reads are a stated limit of the mark rather than a carrier of it | tests/user-scope-acl.test.js, tests/derived-record-scope.test.js, tests/semantic-discovery-scope.test.js, tests/tombstone-scope-e2e.test.js"
  audit_log: "the destructive-operation log beside the card store | lib/sql-safety.js:196-207, engine/store/memory-db.js:1915, :1957, engine/commands/plur1bus-command.js:1332, :1403, :1441, engine/create-engine.js:2740 | `appendDestructiveOpLog` appends one JSON line per deletion, trust transition, validity close, curation resolution, injected-conflict drop, conflict apply, overlay change, link, import rollback and proposal resolution to `.adaptive-learning/destructive-ops.jsonl` with `appendFileSync`, and nothing in the tree rewrites or prunes it; the reconsolidation log that carries correction evidence is trimmed by retention into a gzip archive, so it is not the carrier | tests/epistemic-status.test.js — 'applyEpistemicStatusToLanceDb persists the transition and writes the destructive-op audit log'"
  negative_eval: "recall, as committed cases | tests/ | committed cases assert that particular material must not come back — a demoted record must not appear above `minScore` while a conflicted one stays finite, an invalidated memory must not surface through the semantic lens while a trusted one does, a tombstoned fingerprint must produce zero adds across bulk writers, and a light-dream rewrite must not resurrect forgotten text | tests/neo-status-transition-dedupe.test.js, tests/semantic-lens-status-filter.test.js, tests/tombstone-bulk-writers.test.js, tests/light-dream-injection-guard.test.js"
stack_storage: "lancedb, sqlite, files"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A LanceDB card with a version number and a link to the version it replaced, plus JSONL neo records carrying a status and a trust level"
  storage: "Per-agent LanceDB tables, per-agent JSONL neo store with a monthly gzip archive of trimmed lines, `node:sqlite` caches, and an optional Obsidian vault mirror"
  retrieval: "Vector plus lexical over LanceDB with an opt-in BM25 full-text arm, graph hydration of neighbours, reranking before the final cap, at most two rows of one split message, a decision trace per recall, and additive lens and reactivation passes, under one aggregate character budget on the main return"
  write: "Deferred to the `agent_end` hook through a per-agent scheduler; a long message with several independent statements is stored as several rows linked by a group id; nothing blocks the reply"
  update_delete: "`safeUpdate` writes a new version, then supersedes the old row; the `/forget` chat command archives behind a confirmation token, while the model-facing `memory_forget` tool tombstones with no token at all and is on by default; either path writes a durable content-fingerprint tombstone that every card writer consults before adding new text; a claim carries a real-world validity window separate from its record time"
  scoping: "`checkAccess` fails closed on agent-private, workspace and user scopes, applied as a read filter in the adapter and the recall pipeline; derived records stamp a `visibility`, filtered only when a caller passes a requester, which the REM-dream reader does and most others do not"
  integration: "OpenClaw plugin over a host-neutral engine with a frozen typed contract — chat commands, an `agent_end` capture hook, background crons registered through the host's public plugin capabilities, Telegram accept and reject buttons on critical pushes, an operator dashboard with opt-in write actions, and an Obsidian review vault behind per-agent confirmation receipts"
  background: "Daily consolidation, which also trims the neo JSONL files by age and value into an archive; garbage collection; skill mining; critical-push classification with a daily lapse of unconfirmed cards to plain notes; and two dream passes"
  trust: "Seven-state record status and a six-level trust ladder scored off the newest revision, with `demoted` and `invalidated` both withholding a record from recall outright and `conflict` deliberately left as a penalty, plus an append-only destructive-operation log"
  strengths: "A correction path that demands evidence, records the event, and orders its writes so a crash cannot lose the memory"
  risks: "Sixty-three config groups over one careful core, most features on by default; `conflict` is a ranking penalty rather than a filter, because the detector is an unvalidated LLM; the drift gate is skipped on the one human caller and fires only on the automated one; and the model's `memory_forget` tool tombstones with no person in the loop"
---

## 1. Executive Summary

PLUR1BUS is a memory plugin for OpenClaw, at release 7.27.4. Its code is a host-neutral engine (`engine/`) behind a frozen typed contract (`types/engine.d.ts`) and an OpenClaw adapter (`adapter/openclaw/`), and its test suite is larger than the implementation it covers.

The first unusual thing is the ratio of care to surface. `openclaw.plugin.json` declares sixty-three top-level configuration groups, covering dreaming, emotional state, persona voice, an Obsidian vault bridge, skill mining, reminders, a semantic lens, conversation reactivation, a media space and a local inference instance. Underneath that is a correction path — `lib/safe-update.js`, 536 lines — that is more disciplined than most of the dedicated memory systems in this atlas.

A content change is refused unless the caller supplies both an update source and a quoted piece of evidence. The replacement row is written and made durable *before* the old row is marked superseded. The whole transition is appended to a reconsolidation event log keyed by an idempotency hash.

The most interesting single line in the repository is `safe-update.js:467`. Before a content change is accepted, the new embedding is compared against the old one and the update is rejected if the cosine distance exceeds 0.45 — a machine refusing to let a "correction" quietly replace a memory with something that means something else. It is a genuinely novel gate.

The user-facing `/correct` command reaches it through `Engine.memory.correct`, which passes `skipDriftGate: true` (`engine/memory-ops/write.js:109`) with the reasoning written at the call site. The gate throws rather than degrades, a large correction is exactly what a user typing `/correct` intends, and the confirmation dialog shows the old and new text before anything is written. The measured drift is recorded on the reconsolidation event either way.

Where it is strongest: scope. `checkAccess` (`lib/acl-middleware.js:105`) denies by default, denies on a missing owner, denies on a conflicting ownership tuple, and is applied as a filter on the read path in four places. The tests assert the denials rather than the permissions.

Doubt acts in two places and is held back in a third. `scoreNeoRecallItem` returns `-Infinity` for `demoted` alongside the deletion states, so a record a person has demoted cannot reach the prompt at all. The claim-level epistemic status does the same for `invalidated` at all three read layers (`recall-pipeline.js:225`, `neo-arch.js:1924`, and the SQL clause at `db-adapter.js:665`). `conflict` is a ranking penalty.

The reason for leaving it one was a measurement. The detector is an unvalidated LLM, and a live probe on 16 August 2026 found 4,017 newest-revision records carrying `conflict` (2,505 on a single agent) with no resolve path that clears it. The comment carrying those numbers stood at the call site until a performance rewrite on 8 December 2026 (`c730d9a6`) dropped it; the behaviour and the test that pins it are unchanged. The distinction — withhold on a state a person set, rank on a state a model guessed — is the right one.

Two mechanisms this atlas looks for are present and unusually well-tested. A claim carries a **real-world validity window** — `validFrom`/`validUntil` on the row, tracked separately from `createdAt`/`updatedAt` and queryable as-of through a `validAt` recall parameter. And a **value-keyed tombstone** survives a `/forget`: a content fingerprint is written to a durable append-only registry and checked before every card write that adds new text, so the forgotten sentence cannot be silently re-stored.

The log that explains corrections is bounded in the live file and kept in an archive. Each reconsolidation event carries the source, the quoted evidence and the measured drift. The daily consolidation trims the neo JSONL files by age and value, and every line it removes is appended to a monthly gzip archive first (`lib/neo-arch.js:2499-2509`). The append-only record of mutations is a different file, `destructive-ops.jsonl`, which nothing rewrites.

**Licence.** MIT, in a `LICENSE` file that is the only licence-bearing file in the tree, with no rider and `package.json` agreeing. The issue is what the code fetches rather than what it carries. Two pinned local embedding profiles, Jina v3 and Jina v5 Text Nano, are CC BY-NC 4.0, and the loader refuses them without an explicit operator acceptance. The optional local inference instance downloads chat models under their own terms — the LFM Open License for one, Gemma terms for another — on an explicit admin action only. None of those weights is MIT, and a commercial deployment has to read each licence it selects.

## 2. Mental Model

There are two stores and they hold different kinds of thing.

**LanceDB cards** are the memories proper — one table per agent, a row per card. A card's life is short to describe: it is `active`, or it has been superseded by a newer version that names it in `previousVersion`. Retrieval is unforgiving about this. `lib/recall-pipeline.js:221` drops any entry whose status is set and is not `active`, so a superseded card is not ranked down, it is gone from the read path.

**Neo records** are the JSONL layer — turn journal, memory candidates, behaviour cards, graph edges, dream diary, episodes — and they carry the epistemics. Each record has a `status` from `NEO_STATUSES` (`lib/neo-arch.js:89`):

```js
["candidate", "active", "promoted", "demoted", "conflict", "pruned", "tombstoned"]
```

and an `origin.trustLevel` from `NEO_TRUST_LEVELS` (`lib/neo-arch.js:79`), running `untrusted → user_asserted → assistant_asserted → tool_observed → validated → curated`.

What moves a record between states is a person. `/plur1bus memory promote|demote|prune|tombstone <id>` (`engine/commands/plur1bus-command.js:1503-1516`) requires destructive authorization, calls `transitionRecordStatus`, and appends the transitioned record back to the JSONL. There is no automatic promoter; a candidate becomes promoted because someone typed the command.

The consequence of each state is where the design divides. The scorer marks `pruned`, `tombstoned` and `demoted` ineligible (`lib/neo-arch.js:1921-1924`), and `scoreNeoRecallItem` returns `-Infinity` for them (`:1983`) — three states genuinely withheld, and the third is there because a person set it. `conflict` stays in the arithmetic below on the reasoning given in section 1. Everything between is arithmetic (`:1939-1948`):

```js
const trustBoost = ({ curated: 0.3, validated: 0.25, user_asserted: 0.18,
  tool_observed: 0.18, assistant_asserted: -0.2, untrusted: -0.3 })[trustLevel] ?? 0;
…
const penalties =
  (role === "assistant" ? 0.2 : 0) +
  (status === "conflict" ? 0.3 : 0) +
  (stale ? 0.15 : 0);
```

**The exits from `conflict` are authorized and narrow, which is the right shape for a status a model assigns.** Both subcommands are on the destructive list (`isDestructiveAction`, `lib/command-origin.js:47`) beside `forget` and `correct`. `/plur1bus curation resolve <id> keep|drop` (`lib/curation-resolve.js`, dispatched at `plur1bus-command.js:1330`) moves one record and appends a `curation.resolve` event. `/plur1bus curation drop-injected` (`lib/drop-injected-conflicts.js`) is the bulk form, bounded twice rather than trusted. `previewDropInjected` shows the set before `applyDropInjected` touches it. The apply path refuses any record whose `status !== "conflict"` or whose text does not satisfy `isInjectedContextText` (`:104`). Neither auto-resolves: a `conflict` a person never looks at stays a penalty, which is the honest cost of leaving an unvalidated detector's output in the ranking.

So the neo statuses split three ways: the deletion states and `demoted` withhold, `conflict` and the trust ladder rank, and the split tracks who or what set the flag. A record a person demoted is gone from the read path. A record an LLM detector flagged is ranked down and can reach the prompt, carrying its status in the rendered line, which is the difference between a model that can weigh the flag and one that cannot see it.

The exception lives on a different axis. Alongside the neo status is a claim-level **epistemic status** (`lib/epistemic-status.js`) — `untrusted → observed → corroborated → trusted → disputed → invalidated`, explicitly orthogonal to *who* asserted a memory (`origin.trustLevel`) and to its numeric `confidence`. Most of its values are a ranking boost (`trusted +0.25 … disputed −0.4`), but `invalidated` is a hard filter at all three read layers. It withholds rather than ranks, as `demoted` does on the neo axis, and the transitions into `trusted` and `invalidated` require an authorized actor. A conservative merge rule (`combineEpistemicStatusForMerge`) takes the lower of two inputs, so a weakly-trusted memory cannot launder its way up by being merged with a trusted one.

**Which copy of a record the scorer sees is itself a design decision here, and it is the one that makes the rest of the vocabulary mean anything.** The JSONL stores are append-only event logs: `transitionRecordStatus` (`lib/neo-arch.js:1755`) appends a fresh line under the same id rather than replacing the old one, so a record that has moved to `demoted` exists on disk twice. `routeNeoRecall` (`:2037`) deduplicates by id and keeps the **newest revision**, ordered by `updatedAt` — the field a transition sets — while preserving first-appearance order so the `itemIndex` tiebreak stays stable.

The helper that dates a revision, `neoRevisionTimeMs` (`:2005`), carries a note on why the existing `recordTimeMs` will not serve: it reads `startTime`/`createdAt`, which are identical across every revision of one record, so it cannot tell two revisions apart. An undated record sorts to `-Infinity` so any dated revision beats it and the comparison never lands on `NaN`.

Read against an append-only store, that is not a detail. Keeping the first line seen means scoring the record as it was *before* the transition, which would apply the `active` arithmetic to a record a person had just demoted. `tests/neo-status-transition-dedupe.test.js` fixes the arithmetic to a number: `active=0.371` against `demoted=-0.116` at a live `minScore` of `0.08`, so the two copies fall on opposite sides of the admission threshold.

The rendered line carries the status the penalty was computed from. `formatNeoRecallContext` emits `lane`, `category`, `trust`, `status`, `epistemic`, `id` and `score` on each `<memory-record>` (`lib/neo-arch.js:2334`), which matters because the memory prompt supplement tells the model to prefer `active` and `promoted` over conflicting cards.

One state transition is not epistemic at all and is worth naming because it protects the whole loop. Text that PLUR1BUS itself injected into a prompt — recall blocks, temporal context, status reminders, cron output — is matched against a marker list and refused as a capture candidate (`isInjectedContextText`, `lib/neo-arch.js:238`, applied at `:1598` and `:1656`). Without it, recall output becomes next turn's memory, which the comment above the marker list dates to a performance analysis on 29 May 2026.

```mermaid
%% caption: supersession is dropped at one line of the recall pipeline, demotion, pruning and tombstoning score -Infinity in the neo scorer, and only conflict is ranked down and injected, so the state a model sets is the one state that ranks rather than withholds
stateDiagram-v2
  [*] --> candidate: agent_end capture
  candidate --> active: written to LanceDB
  active --> promoted: person runs promote
  active --> demoted: person runs demote
  active --> conflict: contradiction detected
  active --> superseded: safeUpdate writes v+1
  superseded --> [*]: dropped at recall-pipeline.js 221
  promoted --> pruned: person runs prune
  demoted --> tombstoned: person runs tombstone
  pruned --> [*]: score -Infinity
  tombstoned --> [*]: score -Infinity
  conflict --> conflict: ranked down 0.3, injected
  demoted --> [*]: score -Infinity
```

## 3. Architecture

An OpenClaw plugin requiring Node 24.16 or later (`package.json` `engines`) and a running OpenClaw gateway. Nothing else has to be stood up: LanceDB is embedded, the neo store is JSONL on disk, and the caches use the `node:sqlite` module built into Node rather than a dependency.

- **`index.js`** (55 lines) — the entry point `openclaw.plugin.json` and `package.json` name; it hands registration to `adapter/openclaw/plugin.js` and re-exports a few engine symbols for the tests.
- **`engine/`** (75 JavaScript files, 29,788 lines, plus a 5,258-line config schema) — construction (`create-engine.js`, 4,664 lines), capture, recall assembly, the model tools, chat-command routing, typed memory operations and the job bodies. `types/engine.d.ts` is the contract; `docs/engine-api.md` records it frozen at 1.0.0 on 22 September 2026 and amended to 1.18.0.
- **`adapter/openclaw/`** (31 files, 9,199 lines) — one `register-*.js` per host surface: hooks, tools, commands, crons, the gateway and the local inference supervisor.
- **`lib/`** (429 JavaScript files, 138,067 lines) — `neo-arch.js`, `recall-pipeline.js`, `obsidian-control-room.js` and `db-adapter.js` dominate; `safe-update.js`, `acl-middleware.js`, `memory-history.js` and `contradiction-detector.js` carry the correction path.
- **`lib/jobs/`** — fifteen job modules: daily consolidation, garbage collection, conflict resolution, skill mining, critical-push classification, memory compaction, reflection. `engine/jobs/` adds the media describe and embed jobs.
- **`lib/dreaming/`** — `light-dream.js`, `rem-dream.js`, `dream-narrative.js`.
- **`lib/setup/feature-cron-plan.js`**, **`scripts/setup-feature-crons.mjs`** — cron registration through the host's public plugin API; see below.
- **`bench/`** and **`docs/benchmarks.md`** — a LOCOMO, LongMemEval and GroupMemBench harness over the recall pipeline with committed aggregates; see section 10.

**Storage.** LanceDB tables per agent under `{baseDbPath}/{agentId}/` (`lib/db-adapter.js`), so agent isolation is a directory boundary before it is a query filter. Alongside: eleven JSONL files and four JSON files per workspace in the neo store with a float32 vector sidecar, an optional SQLite embedding cache and LLM result cache, and an optional Obsidian vault the bridge keeps in sync as Markdown.

Every neo JSONL file goes through one append, `appendJsonl` (`lib/neo-arch.js:3506`), whose only cap is an emergency ceiling of 40,000 lines (`NEO_MAX_RECORDS`, `:3234`). Regular retention runs in the daily consolidation (`lib/jobs/daily-consolidation.js:451-453`). Up to 5,000 lines a file keeps everything; above that, entries older than 90 days and not protected go first, weakest first, with all revisions of one id kept or dropped together (`selectNeoRetention`, `:3434`). Both the ceiling and the retention pass append the removed lines to `<workspace>/archive/<file>.<YYYY-MM>.jsonl.gz` before rewriting (`archiveNeoLines`, `:3366`), and a failed archive write leaves the file as it was.

**Retrieval stack.** Vector search over LanceDB with a lexical fallback when the embedder is not ready, an opt-in BM25 full-text arm over a LanceDB index on `text` (`lib/recall-lexical-arm.js`, mode `off` by default), graph hydration of neighbouring cards (`hydrateGraphResults`, `recall-pipeline.js:1649`), and two additive passes — a semantic lens and conversation reactivation. Both additive passes are on by default and carry a 50 ms hard timeout.

**Embeddings** come from OpenAI, an optional local `@huggingface/transformers`, or the local inference instance. A key is not required to store a memory: the adapter falls back to text search when embedding fails. Every text handed to a local Jina model is cut at `embedding.local.maxTokens`, default 512 and bounded to 32–8,192 (`lib/providers/embedding-local-transformers.js:22`, `:570-579`, pinned by `tests/jina-v5-nano-embedding.test.js:205`).

The reason is in the comment above the check and in the changelog for 7.11.1. Both pinned Jina models accept 8,192 tokens, and the ONNX runtime holds the attention working set of a batch's longest text times the batch size and never returns it. In the 7.11.0 lab run one 15,000-character card drove the v3 process to 41 GB and the kernel's OOM killer. At 512 tokens the same batch of the eight longest cards costs +0.6 GB and 5 s on nano, +1.1 GB and 22 s on v3.

### Deployment and ergonomics

Install is `npm install` into an OpenClaw installation, and this is where an operator should look before anything else. `package.json` declares:

```json
"postinstall": "node scripts/setup-feature-crons.mjs || true"
```

That script registers the plugin's feature crons and nothing else in the host. It probes OpenClaw's public plugin capabilities and builds native `cron add` invocations against the host's own dispatcher (`lib/setup/feature-cron-plan.js`); a capability that is missing leaves the job unregistered rather than patched in. The header states the install contract — it *"must NEVER fail an install"* — and the script skips itself under `CI=true` and in a development checkout unless `PLUR1BUS_SETUP_CRONS=1` is set (`scripts/setup-feature-crons.mjs:787-789`).

Three committed tests pin the absence of a host patch: `tests/cron-plugin-direct-dispatch-wiring.test.js` asserts that neither `patches/apply-memory-patches.sh` nor `PLUR1BUS_SKIP_HOST_PATCH` exists (`:14`, `:28`), `tests/host-patch-skip.test.js` asserts the flag is gone, and `tests/release-750-compat.test.js` asserts `package.json`'s `files` excludes `patches/`.

The cron plan registers a job unless its feature is set to `false` (`explicitlyEnabled`, `feature-cron-plan.js:186`), and release 7.25.1 on 8 December 2026 made all twenty-nine regular features default on. The safety gates stayed: `merging.autoApply` is `false`, `obsidianBridge.dryRun` is `true`, vault paths need confirmation, and `dreaming.enabled` stays `false`.

Local inference is pinned rather than resolved. `lib/providers/local-model-artifacts.js` freezes each Transformers.js model at an immutable Hugging Face revision with every artifact's path, size and SHA-256, and `assertPinnedModelLicenseAccepted` refuses the two CC BY-NC profiles without an explicit operator acceptance. A non-interactive install that cannot confirm that licence falls back to E5 (`scripts/install-memory-system.sh:1057-1061`).

The optional shared inference instance (`lib/local-inference/`, `adapter/openclaw/register-local-inference.js`) runs managed `llama-server` slots. `docs/security-local-inference.md` states its rules: only `operator.admin` installs, starts or changes it, downloads take a fixed version over https with size and SHA-256 checked, and any endpoint other than the managed loopback server needs a confirmation bound to the host's hash before memory text is sent to it.

The store is human-readable and repairable by hand: JSONL and Markdown for everything except the LanceDB tables, which is a real operational advantage when a background job has done something unexpected. `scripts/repair-installed-plugin.mjs` and `lib/memory-doctor.js` exist for when it has.

## 4. Essential Implementation Paths

### Capture — `adapter/openclaw/register-capture-hook.js:48`

`api.on("agent_end", …)` hands the turn to the engine, which queues it with `runtimeScheduler.enqueueCapture(agentId, …)` (`engine/capture/capture-turn.js:531`) under an abort signal. Capture is per-agent queued and runs after the turn ends, so the model's reply is never waiting on it. Background turns are flagged and treated differently, which is what stops a cron-triggered agent run from writing memories about itself.

A capture with four or more sentences can be split before it is stored (`lib/memory-chunking.js`). Structured text is split by rule, and eight or more unstructured sentences sentence by sentence (`planChunks`, `lib/memory-chunking.js:225-234`). Four to seven unstructured sentences stay whole, on the reasoning in the file header that cutting five sentences about one topic is worse than keeping them.

Splitting is on unless `captureChunking` is `false`, and the whole original row is kept beside its parts unless `captureChunkingMode` is `geteilt` (`engine/capture/capture-turn.js:899-906`). The parts are separate rows linked by `chunkGroupId`, and recall admits at most two rows of one group into a result (`DEFAULT_MAX_PER_GROUP`, `lib/recall-pipeline.js:459`), so a single long message cannot occupy the result list.

### Correction — `lib/safe-update.js:342`

The most carefully built path in the repository, in order:

1. **Refuse non-active rows.** A superseded memory cannot be updated; the chain only grows at the leaf.
2. **Validate the ownership tuple** before any read or write, requiring the binding that the row's own scope demands.
3. **Demand evidence.** `validateUpdatePatch` (`:26`) throws unless a text or summary change carries both `evidence.updateSource` and `evidence.updateEvidence`.
4. **Check idempotency** — a SHA-256 over id, source, evidence and the patched fields, looked up in the reconsolidation event log, so a retried correction is a no-op rather than a second version.
5. **Demand a new vector.** A text change without `patch.vector` throws: *"The embedding must reflect the new content."* This closes the failure where a corrected memory keeps ranking under the old text's query.
6. **Gate on semantic drift** (`safe-update.js:465-472`) — cosine distance over 0.45 is rejected outright.
7. **Store the new version first, supersede second** (`:483`, then `db.update` with the supersede patch). The comment at `:477-482` is worth reading in full: storing first means a crash leaves both versions active — "a recoverable fork, never a loss" — whereas superseding first would point the old row at an id that was never written.
8. **Rewrite graph edges** onto the new id, then **append the event** with the action, the source, the evidence, the confidence and the measured drift.

The idempotency lookup reads the newest 1,000 events of that file (`isIdempotent`, `lib/safe-update.js:303-308`), so a retry of a correction older than that window is written as a second version. The file's retention keeps every line for 90 days and sits above that window.

### The drift gate's two callers — `engine/memory-ops/write.js:109` and `lib/jobs/apply-conflict-resolution.js`

`/correct <old> to <new>` (registered at `adapter/openclaw/register-commands.js:2156`) runs a confirmation exchange, then calls `Engine.memory.correct`. Its `applyCorrection` calls `safeUpdate` with `updateSource: "user_correction"`, an evidence line naming the stored before-text, and `skipDriftGate: true` — the one place in the tree outside a test where the flag is set.

The reasoning sits at the call site: `/correct` is a confirmed user action, the confirmation dialog shows old and new text in the clear, so high semantic drift there is intended and consented to. The gate would block a legitimate large correction with an exception rather than a warning. The drift is computed and written onto the reconsolidation event as `semanticDrift` either way, so switching the gate off costs the measurement nothing.

The gate does fire on the other caller, which is the automated path it was written for. `applyConflictViaSafeUpdate` (`lib/jobs/apply-conflict-resolution.js:17`) refuses outright unless `opts.confirm === true` (`:18`), then calls `safeUpdate` **without** the skip flag. When the gate throws *"Semantic drift too high"* the apply returns `{ok: false, reason: "review_only"}` rather than writing (`:35`).

So a conflict resolution the detector rated high-confidence cannot rewrite a card that has drifted too far from what it replaces — it is downgraded to something a person must look at. Consolidation and dreaming do not call `safeUpdate` at all, so the gate guards the conflict path and not those.

The confirmation dialog is the part worth copying. Target resolution is fuzzy — "unambiguous" means only that the top match beats the second by more than 0.15 — while `safeUpdate` replaces the entire text. A prompt naming an 80-character title cannot tell a user which memory they are about to overwrite, so it renders the stored text and the replacement at 300 characters each.

### Scope — `lib/acl-middleware.js:105`

`checkAccess(ctx, memory)` returns `{allowed, reason}` and denies with a stable reason code on: no context, no memory, an unknown scope value, a requester with no agent id, an invalid or conflicting ownership tuple, a private row with no owner, a workspace row with no workspace, and a user row whose principal does not match `USER_PRINCIPAL_PATTERN`. Every path that is not an explicit match is a denial.

It is applied on the read path in `lib/db-adapter.js` at `:629`, `:729` and `:749` (time-range query, topic search, get), at `lib/recall-pipeline.js:331` — where a call with no context gets `DENY_ALL_RECALL_ACL_CONTEXT` (`:92`, `:329`) rather than everything — and in the shared-memory pool, the wiki command, both dream passes, the `memory_expand` tool and the Telegram query and edit commands. `filterMemoriesByAcl` (`acl-middleware.js:228`) is the batch form, with optional violation logging to `acl-audit.jsonl`.

The model's `memory_recall` and `memory_search` tools take a query, a limit, a full-text flag and a `validAt` instant (`engine/tools/memory-tools.js:188-197`), and `memory_expand` takes a record id; no read argument names a scope, an agent or a workspace. Where the engine hands a background job a table, `createPartitionScopedDb` (`engine/create-engine.js:1359`) wraps every query and add in the same check.

Note that two scope vocabularies coexist: the ACL's `agent-private | workspace | user` and the neo store's `agent_private | workspace_shared | global_user`, reconciled by `normalizeNeoScope`. Neo records are filtered by `isNeoRecordAccessible` (`lib/neo-arch.js:1781`) rather than by `checkAccess`.

Derived records — dreams, episodes, graph edges and patterns — carry a scope on the row and are mostly read without one. Each append stamps a `visibility` from the writer's binding or the record's own agent and workspace fields (`stampDerivedVisibility`, `lib/neo-arch.js:1803`, wired at `:1825`). Each of the four readers takes an optional requester filtered through `isDerivedRecordAccessible` (`:1835`), which shows an unstamped legacy row only to its owning agent and denies a foreign one (`tests/derived-record-scope.test.js`).

The filter runs only when a requester is passed. The REM-dream pattern read passes one (`lib/dreaming/rem-dream.js:1221`). The graph-edge and episode reads in capture, the job bodies and the recall pipeline, the edge rewrite in `lib/safe-update.js:269`, reactivation (`lib/conversation-reactivation-recall.js:1000`) and the pattern match on the recall path (`engine/recall/assemble-prompt-context.js:802`) pass none and read the workspace's whole file.

The dream reader shows the failure direction of a fail-closed ACL, and it is worth recording because it is the opposite of a leak. The REM-dream candidate loader once built its scope partition as `user` or `workspace` only, so every agent-private candidate was rejected by the partition match. On stores where the week's candidates were all agent-private (measured at 70/70 and 49/49 on two live agents), the job reported `too_few_memories` and did nothing. `buildRemPartitions` (`lib/dreaming/rem-dream.js`) runs every sensible partition, `agent-private` first, and `tests/rem-dream-acl-partition.test.js` asserts the workspace-only partition returns null candidates.

### Status transitions, and a dedupe key that had to be designed

The neo store is append-only JSONL with an id index, and appends are deduplicated. That creates an obvious hazard: `transitionRecordStatus` (`lib/neo-arch.js:1755`) returns the same record with a new status, the *same id* and a fresh `updatedAt`, so an id-keyed dedupe would silently swallow every promotion. It does not, and the reason is three small key functions at `lib/neo-arch.js:3550-3574`:

```js
function appendDedupeId(record) {
  if (!record || typeof record !== "object" || !record.id) return "";
  if (record.updatedAt || record.embeddingUpdatedAt) return "";
  return String(record.id);
}

function recordStatusTransitionDedupeKey(record) {
  if (!record || typeof record !== "object" || !record.id || !record.updatedAt) return "";
  const status = normalizeNeoStatus(record.status, "");
  if (!status || status === "candidate") return "";
  return `status:${record.id}:${status}:${record.updatedAt}`;
}

function appendCandidateContentDedupeKey(record) {
  if (!record || typeof record !== "object") return "";
  const statusKey = recordStatusTransitionDedupeKey(record);
  if (statusKey) return statusKey;
  const key = recordDedupKey(record);
  if (!key) return appendDedupeId(record);
  return `content:${stableHash("candidate-content", key)}`;
}
```

Which key applies depends on the file. Turns, reactions and behaviour cards use `appendDedupeId`, the default in `appendJsonlDedupe` (`:3576`): a fresh record is keyed by bare id, and a record carrying `updatedAt` gets no key and always appends. The candidates file passes `appendCandidateContentDedupeKey` (`:2798`), and that is where the promote, demote, prune and tombstone commands write.

A transition there is keyed on id, new status and `updatedAt`; a record in `candidate` is keyed on a hash of its normalized statement (`recordDedupKey`, `:2369`), so a second capture of the same sentence is dropped while a transition is never mistaken for one. The residual gap is millisecond-wide: two transitions to the same status within the same `updatedAt` collapse into one. The retention pass uses the same transition key when it deduplicates a file (`recordPruneDedupeKey`, `:3563`).

### Recall

`lib/recall-pipeline.js` runs lifecycle filtering, ACL filtering, namespace merge with canonical-content dedupe, Jaccard dedupe at 0.78 with the per-message group cap, graph hydration and reranking, emitting a decision trace throughout (`lib/recall-decision-trace.js`). The final cap to `topN` runs after the reranker rather than before it, so the reranker can promote a row from below the cut. Importance is not a ranking term: `applyImportance` is fixed to `false` (`:3352`) and importance reaches the score only through the half-life it sets on `memoryStrength`.

### Tests covering the behaviour

`tests/crr-status-filter.test.js` is the sharpest one: it constructs a superseded and an active memory with identical text, runs the reactivation selector, and asserts the superseded one is absent from the block that gets injected into the prompt. The header names the regression it locks — reactivation reached the semantic lens without a status filter, so a corrected memory could resurface as current evidence.

## 5. Memory Data Model

A LanceDB card, from `buildUpdateEntry` (`lib/safe-update.js:93`), carries roughly fifty-five fields. The ones that matter:

- **Identity and lineage** — `id`, `versionNumber`, `previousVersion`, `supersededBy`, `status`, `versionCreatedAt`, `chunkGroupId`.
- **Provenance** — `sourceTurnId`, `sourceMessageRole`, `sourceTimestamp`, `sourceUrl`, `evidenceQuote`, `updateSource`, `updateEvidence`, `reconsolidationConfidence`. This is typed provenance in columns, not a metadata blob, and it is the part most systems in this atlas skip.
- **Ownership** — `agentId`, `storedBy`, `workspaceId`, `workspaceKey`, `scope`, `ownerUserId`.
- **Dynamics** — `importance`, `importanceStatus`, `memoryStrength`, `halfLifeDays`, `lastStrengthenedAt`, `retrievalCount`, `lastRetrievedAt`, `replayCount`, `memoryClass`, `neverForget`, `coreMemoryScore`.
- **Affect** — `emotionalValence`, `emotionalIntensity`, `emotionalDominant`, `moodContextAtCapture`.

`neverForget` and `memoryClass: "core"` are honoured by the garbage collector (`lib/garbage-collector.js:86-88`), which is a small thing that many decay implementations forget: a decay curve with no pin will eventually reach the memories the user cared most about.

Two fields are value-keyed in the way the atlas asks for.

**A validity window.** `validFrom` and `validUntil` record when a claim was true in the world, `0` meaning "no known bound" rather than the epoch, as columns of their own (`ensureValidTimeColumns`, `lib/db-adapter.js:533`). They are separate from `createdAt`/`updatedAt`, and the header of `lib/valid-time.js` states the separation outright: they are *"the REAL-WORLD validity window of a claim … independent of and orthogonal to … System Time."*

Recall threads an optional `validAt` instant through every chokepoint — `isEntryValidAt` (`lib/valid-time.js:59`) does a left-inclusive/right-exclusive `validFrom <= validAt < validUntil`, pushed down to the vector store as SQL — and the `memory_recall` tool exposes it directly. The writer is the model's `memory_store` tool, whose `validFrom` and `validUntil` arguments are described as dates the user stated or clearly implied (`engine/tools/memory-tools.js:401-402`). Historical facts are sibling rows with disjoint windows, not edits to a version chain, and a vague phrase resolves to `0`/unknown rather than a fabricated date.

**A rejected-value tombstone.** `/forget` soft-deletes the row (`tombstoneCard`, `lib/db-adapter.js:805` — `status="deleted"`, `epistemicStatus="invalidated"`) and writes a durable tombstone keyed on a **content fingerprint**, a SHA-256 of the NFKC-normalized text (`contentFingerprint`, `lib/tombstone.js:70`), to an append-only registry that survives restore, migration and re-embedding. For a group card the fingerprint is taken over the statement without its speaker header (`buildTombstone`, `:105`).

`assertCardWriteAllowed` (`lib/tombstone-write-guard.js`) runs the registry check inside the store itself, in `MemoryDB`'s entry preparation for `store` and `storeBatch` (`engine/store/memory-db.js:1136`) and in `update` (`:1643`). It also runs in the adapter's `updateCard` (`lib/db-adapter.js:867`), the compaction merge (`lib/jobs/memory-compaction.js:946`), the light-dream rewrite (`lib/dreaming/light-dream.js:159`) and the auto-capture script (`scripts/auto-capture-lancedb.mjs:741`).

The tool and command store path checks `findBlockingTombstoneForCapture` as step zero (`engine/create-engine.js:3150`, `engine/tools/memory-tools.js:472`), and so does `memory.import` (`engine/memory-ops/import.js:316`); corrupt or unreadable registry lines fail closed. This is the value-keyed mechanism the [rejected-value tombstone](../../patterns/rejected-value-tombstone/) pattern describes, and it supersedes the record-keyed `tombstoned` neo status as the thing that keeps a forgotten value gone. `memory.unimport` soft-deletes an import run's cards without writing a registry tombstone, deliberately, so a re-import is not refused.

What is absent:

- **A requester on the derived-record reads.** Dreams, episodes, graph edges and patterns carry a stamped `visibility`, but only the REM-dream pattern read passes a requester to the filter; the others read the workspace's whole file (section 4).

## 6. Retrieval Mechanics

Automatic injection on the turn, plus the explicit `/memory` command and the `memory_recall`, `memory_search` and `memory_expand` tools.

Ranking blends vector similarity, lexical overlap, memory strength, emotional and epistemic terms, category lane matching, and the trust and status arithmetic quoted in section 2, followed by a reranker. Results are deduplicated twice — by canonical content key across namespaces, then by Jaccard similarity at 0.78 with at most two rows from one split message — which matters in a system that keeps every version of a memory, because a v3 and a v4 of the same fact are near-identical text.

Two additive passes sit after primary recall and are architecturally constrained rather than merely documented. The semantic lens appends community, bridge and faded memories from a precomputed index; conversation reactivation appends a `<memory-reactivation>` block on an idle gap or after compaction. Both cap their output (three memories, one faded, three open threads), both time out at 50 ms, both fall back to the unmodified base recall, and neither writes anything.

The lens index has one writer, at the end of the semantic-link discovery pass (`engine/runtime/semantic-discovery.js:96`). That pass writes only into an Obsidian workspace carrying a bound vault confirmation (`:57-60`). On an install without one the lens finds no index and returns base recall (`lib/semantic-lens-index.js:284-285`), so the lens is on by default and inert by default.

The failure mode to watch is over-recall by construction. Base recall, plus graph hydration of neighbours, plus lens, plus reactivation, plus temporal context, plus emotional state, plus persona voice all target the same prompt, and they share one aggregate cap on the main return.

The engine returns blocks and a cap, and the adapter joins them through `applyGlobalInjectBudget` (`lib/inject-budget.js:245`, called at `adapter/openclaw/join-recall.js:19`). The cap is `recall.globalInjectMaxChars`, default 17,000 characters (`engine/recall/assemble-prompt-context.js:1206`). Droppable blocks are trimmed first and at a `</memory-record>` boundary so no record is cut mid-element; the time, temporal-continuity and reminder blocks are not droppable and pass whatever their size. The memories text carries its own cap, `recall.memoriesMaxChars`, default 12,000 (`:1184`).

Every other return carries no cap, because `recallResult` defaults `capChars` to `Infinity` (`engine/recall/recall-result.js:10`, `:30`). A prompt under five characters or a dream-pass prompt returns the neo lanes alone (`assemble-prompt-context.js:406`, `:422`). The error path returns the neo lanes and the start notice (`:1645`), and a timed-out recall returns its partial blocks (`:1718`); the hook used when auto-recall is off goes through the same join uncapped.

`lib/temporal-provenance.js` is the interesting counterweight and is unusual enough to name. It classifies a recalled memory by age and by whether its content is *operational* — cron, systemctl, deploy, gateway, migration — and by destructive keywords, then decides whether the agent must verify live before acting on it. A memory that a cron job is disabled is treated as a fact about the past rather than the present after fifteen minutes (`DEFAULT_FRESH_MS`, `:11`).

The guard is only as good as the timestamp reaching it, and the timestamp is produced by the mapping layer rather than by the store. Canonical hits from `KNOWLEDGE.md` take the file's mtime as their age and are exempted from the operational guard, on the reasoning that a canonical document is the reference something else is verified *against*. Semantic-lens hits copy `createdAt`, `updatedAt` and `lastRetrievedAt` off the underlying entry. `parseMemoryTimestamp` discards a value outside the representable `Date` range the way it discards a missing one, which keeps the age label to `unknown` or `<n>[mhd] ago`.

## 7. Write Mechanics

Writes are created by the `agent_end` capture, by explicit tool and command use, by the Obsidian bridge importing vault edits, by the engine's `memory.import`, and by background jobs.

**Conflict handling** is split. `lib/contradiction-detector.js` asks an injected LLM whether two interpretation overlays of the same memory are mutually incompatible and persists findings to `contradictions.jsonl`; `lib/memory-text-contradiction.js` and `lib/jobs/conflict-resolver.js` cover the card text. The output is a `conflict` status and a listing under `/plur1bus curation conflicts` — a queue for a person, not a resolution.

**Malicious input** is filtered at capture. `PROMPT_INJECTION_RE` (`lib/neo-arch.js:141`) matches the familiar overrides plus chat-template delimiters, and a turn marked `quality.promptInjectionSuspected` is excluded from the recallable set at `neo-arch.js:1656`. The injected-context marker list discussed in section 2 closes the self-capture loop. `lib/relevant-memory-context.js` prepends a recall safety preamble telling the model that memory content is data.

**What gets logged where.** A correction through `safeUpdate` appends to `reconsolidation-events.jsonl` in the neo store, which is trimmed into the archive by retention (section 3). Deletions, trust transitions (`engine/store/memory-db.js:1915`), validity closes (`:1957`), curation resolutions (`engine/commands/plur1bus-command.js:1332`), injected-conflict drops (`:1403`), conflict applies (`:1441`) and overlay changes (`:1487`) append to `.adaptive-learning/destructive-ops.jsonl`.

The writer is `appendDestructiveOpLog` (`lib/sql-safety.js:196`), an `appendFileSync` that nothing in the tree rewrites; links, import rollbacks, proposal resolutions, media deletions and the backfill scripts append to the same file. `scripts/repair-tombstones.mjs` reads it to reconstruct tombstones. A `/forget` counts as committed only when its line in that file is written (`engine/create-engine.js:2740-2756`).

### Operational cost

- **The write path is deferred.** Capture runs after `agent_end` through a per-agent scheduler; the agent never blocks on extraction.
- **The lag before a memory is retrievable** is capture-queue depth plus an embedding round-trip, and it is not measured anywhere in the repository. Neo embeddings are queued through `embedding-queue.jsonl` and drained by a cron, so a memory can be lexically retrievable before it is vector-retrievable — an interval nothing bounds.
- **Background passes rewrite broad slices of the store.** Daily consolidation, memory compaction, memory-dynamics maintenance, GC, skill mining, REM dreaming and light dreaming each read and write in bulk, and their token bill scales with the corpus rather than with the day's traffic. Since 7.25.1 the cron plan registers each unless its feature is set to `false`.
- **Read-path injection is bounded in aggregate on the main return.** The 17,000-character budget covers every droppable block; three blocks and the early, error, timeout and auto-recall-off returns sit outside it (section 6). All of it is injected as a per-turn prefix, which will invalidate a provider's prompt-prefix cache on every turn in which any of it changes.

## 8. Agent Integration

The plugin registers commands (`/memory`, `/forget`, `/correct`, `/state`, `/enable`, `/disable`, and a `/plur1bus` namespace covering curation, memory, behaviour, dreaming, skills, reminders, media and critical review), an `agent_end` hook, gateway start/stop lifecycle hooks, and tools for explicit recall.

The model has more agency than the command list suggests, and this is why the report carries no `human_review` mark. Promotion, demotion and pruning *are* authorized human commands: they go through `checkAuth(..., { destructive: true })`, which under `isAuthorized` (`lib/security.js:89`) demands a `userId` on the allowlist, or — with no allowlist configured — a private 1:1 chat. The command router also refuses behaviour-changing actions from any turn that is not a person's (`isHumanTurn`, `lib/command-origin.js:95`). None of those verbs appears on the model's tool surface.

Tombstoning does. The model's tools are `memory_recall`, `memory_search`, `memory_expand`, `memory_store`, `memory_forget` and `knowledge_update` (`adapter/openclaw/register-tools.js`, `engine/tools/memory-tools.js`). `memory_forget` (`:661`) resolves a card by id or query and calls `tombstoneMemoryWithAudit` — no confirmation token, no nonce, no chat.

It is scope-checked and confidentiality-checked: every hit must pass `checkAccess`, and a card from another chat needs a verified owner direct chat, while a group or channel caller can never delete a direct-chat card (`:701-746`). It is not actor-checked. The only gate is `security.allowModelDestructiveMemoryOps`, read as `!== false` (`:179`) and so **on unless explicitly disabled**; `tests/config-audit.test.js:446-447` pins that default. The refusal text the flag unlocks states the problem exactly: *"model-facing tool calls do not carry a user-bound authorization context."*

The second tool, `knowledge_update`, drains the knowledge-promotion queue the capture path fills. `trackKnowledgePending` (`engine/knowledge/knowledge-pending.js:152`) queues a memory for curation into `KNOWLEDGE.md`, and a `<knowledge-update-reminder>` injected into the model's own prompt (`engine/commands/command-helpers.js:46`) tells it to call the tool. A queue whose only drain is the producer, prompted by the producer's own context, is not a review.

The engine's change proposals are not one either. A reader of a shared copy files a proposal that only the sharing agent can accept (`engine/memory-ops/proposals.js`), so the filer cannot clear it. The resolver is another agent, not a person, and nothing in `adapter/` calls `proposals.accept`.

The critical-review surface is a notification with an acknowledgement ledger, and it has three doors for a person. `/plur1bus critical accept all`, `reject all` and several references in one command work every pending review in the authorised scope. A quoted reply to a push is answered on the host's dispatch hooks before the agent sees it (`answerQuotedCriticalReply`, `adapter/openclaw/register-commands.js:1780`, registered at `:1883`), with the same destructive authorisation as the command.

Each card can also arrive as its own Telegram message with Accept and Reject buttons (`lib/critical-buttons.js`). The handler (`register-commands.js:1823`) refuses a group, a sender the host has not authorised, a click outside the direct chat with that sender, and a click through a bot other than the one bound to the card's agent. A reject never deletes: `markCriticalRejected` (`lib/db-adapter.js:1522`) sets `confirmed = 1, type = "note"`. Dream narratives are never classified or pushed: the classifier query excludes them in SQL (`db-adapter.js:1307-1309`) and again in code (`lib/jobs/critical-classifier.js:229-233`).

**What the review does not do is hold anything back.** `confirmed` is written by `markConfirmed`, `markCriticalAccepted` and `markCriticalRejected` (`lib/db-adapter.js:1480`, `:1499`, `:1522`) and read by two functions, `findUnconfirmedCritical` and `findPendingCriticalReviews` (`:1381`, `:1548`), both of which build a pending list. No recall, injection, scoring or dream path consults it; `lib/recall-pipeline.js:180` carries the column through and nothing downstream branches on it.

And the queue drains itself. The daily job the cron plan registers as `auto-accept-stale` under the same `criticalPush` switch that creates the cards (`lib/setup/feature-cron-plan.js:206-210`) calls `expireStaleCriticals` (`lib/jobs/auto-accept-stale-criticals.js:75`, dispatched at `engine/jobs/internal-job-bodies.js:416`). It passes every card unconfirmed for 24 hours to `markCriticalRejected`. A label nobody confirmed lapses to a plain note rather than being accepted, which is the safer default; it is a decision made by a clock, and the card was recallable throughout.

The operator dashboard is read-only unless `controlUi.writeActions` is set — `off` by default — with a single-use form token per page load and a nonce-bound CSP (`lib/setup/control-ui-write.js`). Light and REM dream narratives are written into the workspace `DREAMS.md` inside the host's managed block (`lib/dreaming/dream-diary.js`).

The Obsidian bridge is the second integration and the more unusual one. Memory is mirrored into a vault as Markdown, a person edits or annotates it there, and the bridge syncs changes back. The stance is stated at the top of `lib/obsidian-control-room.js`: PLUR1BUS stays authoritative, vault text is untrusted input, and apply never mutates memory without explicit approval plus immediate revalidation. Deleting a vault file raises an `approval_required_tombstone` action (`lib/obsidian-bridge.js:1552`) rather than deleting a memory.

A write into a vault needs more than the bridge's approval flow: `lib/obsidian-vault-authority.js` binds a confirmation receipt to the agent, the workspace pool and a SHA-256 of the vault's real path. `obsidianServiceMutationPolicy` (`engine/create-engine.js:3329`) requires that receipt plus an action confirmation. The vault carries human edits *into* memory, which is the opposite direction from a gate on what the machine writes.

Adapting this to another agent host is the work the engine split exists for. The contract in `types/engine.d.ts` is written for two adapters — the OpenClaw plugin and a harness the contract document names — and only the OpenClaw adapter is in this tree.

## 9. Reliability, Safety, and Trust

Strengths:

- **Correction demands evidence** — a source and a quote — and refuses a text change without a matching new embedding.
- **Write ordering is reasoned about explicitly**, with the crash window named in a comment and resolved in favour of a recoverable fork.
- **Idempotent corrections** via a hash checked against the newest 1,000 events of the log.
- **An append-only destructive-operation log** for deletions, trust transitions, validity closes and curation decisions, without which a `/forget` does not count as committed.
- **A fail-closed ACL** on the read path, whose tests assert denials, and a recall pipeline that denies everything when it is handed no context.
- **Recall output cannot become capture input**, closing a feedback loop the project traces to a dated performance analysis.
- **Prompt-injection suspicion excludes a turn from recall**, rather than only logging it.
- **Age-conditioned action guards** for operational memories.
- **Pins survive decay** — `neverForget` and `memoryClass: core` are honoured by the GC.
- **A repairable store** — JSONL and Markdown, plus a doctor and a repair script.
- **Trimmed neo lines are archived before the rewrite**, so retention bounds the live file without discarding the correction evidence.
- **The scorer reads the newest revision of an append-only record**, so a status a person set is the status the ranking arithmetic uses.
- **A correction dialog that shows what it will overwrite**, at 300 characters of old and new text, against a target resolved by fuzzy match.
- **A validity window** separate from record time, queryable as-of, so a corrected fact preserves the period the old value was in force rather than erasing it.
- **A value-keyed tombstone** that blocks re-storing a forgotten sentence inside the store's own write methods, keyed on a content fingerprint and never the plaintext, and gated on a binding audit.
- **One doubt state that withholds.** The epistemic `invalidated` status is a hard filter at all three read layers, and transitions into `trusted`/`invalidated` require an authorized actor, so a memory cannot condemn or promote itself.
- **One aggregate injection budget**, trimmed at record boundaries so a cut never leaves half an element in the prompt.
- **A direct chat resolves to an identity-bound context.** `resolveSessionOwnerMemoryContext` (`lib/memory-request-context.js:812`) turns a direct-chat session key into the user, channel, account and conversation principal the chat commands see.
- **Pinned model artifacts** — revision, size and SHA-256 per file, a licence acceptance gate on the CC BY-NC models, and host-hash-bound egress confirmation for any non-loopback inference endpoint.
- **Media deletion is verified below the delete.** `lib/media/delete.js` rewrites the table without the row, runs `optimize({cleanupOlderThan})`, then scans the data files for the row id, the derived text and the vector bytes, and reports `delete_incomplete` on any hit. The header records why: a measured `table.delete` plus `optimize` left text and vector bytes in the data file.

Gaps:

- **Contradiction does not withhold.** `conflict` and the trust ladder are ranking arithmetic — `conflict` a 0.3 penalty at `lib/neo-arch.js:1946` — so a memory the system records as contradicted can reach the prompt labelled with its status, moving the decision to the model.
- **The rationale for that choice is not in the source.** The comment with the 16 August 2026 probe numbers was removed by a performance rewrite (`c730d9a6`, 8 December 2026); `tests/neo-demoted-withhold.test.js` pins the behaviour, and no file in the tree states the reason.
- **The drift gate is skipped on the confirmed human correction and enforced on the automated conflict apply**, where exceeding it downgrades the write to a review rather than blocking with an exception.
- **Derived records are read unscoped by most callers.** Only the REM-dream pattern read passes a requester; the pattern match on the recall path (`engine/recall/assemble-prompt-context.js:802`) reads the workspace's whole file.
- **A text `/forget` is a soft delete.** The card row stays in LanceDB with `status="deleted"`, so its text and vector are on disk until the row is removed, and the byte-level verification the media path performs is not applied to text cards.
- **A tombstoned card reached a push.** Until release 7.9.2 on 5 September 2026 the classify-recent cron treated rows removed by `memory_forget` as fresh candidates. `findRecentUnclassified` (`lib/db-adapter.js:1285`) pushes an active-status clause into the LanceDB query and `runClassifier` reports what it skipped as `skippedInactive`, with `tests/critical-classifier-double-push.test.js` covering it.
- **Merging is proposal-only, and nothing acts on the proposals.** With `merging.autoApply` at its default `false`, the compaction job appends one pending line per run to `.adaptive-learning/merge-proposals.jsonl` (`lib/jobs/memory-compaction.js:1050`). Searching the tree finds the writer, the snapshot code and scripts that copy it, three tests, and documentation — no reader that applies or reviews a proposal.
- **The model can tombstone without a person.** `memory_forget` is a declared tool with no confirmation exchange, enabled unless `security.allowModelDestructiveMemoryOps` is set to exactly `false`. The detail is in section 8.
- **`postinstall` cannot fail by contract**, and what it does is bounded to registering crons through the host's public API.
- **A prompt-facing value can be produced by four different mapping paths**, and correctness has to be established at each one rather than at the store.
- **The feature surface is the risk, and it ships on.** Sixty-three config groups, fifteen job modules and two dream passes over one memory store means the number of paths that can write to a card is large, only one of them goes through `safeUpdate`, and since 7.25.1 most are enabled by default.

## 10. Tests, Evals, and Benchmarks

The memory tests need no framework: `npm test` runs `node --test` over `tests/` and `test/`, and the regression files import only node builtins and in-tree modules. For this reading nothing was installed or run; the behaviour was read from the source and its committed tests. The last executed run, three such files with a negative control on a scratch copy, is recorded in the History entry of 11 August 2026.

905 test files under `tests/` and `test/` — larger than the implementation, and the largest are the subsystems the marks rest on: `valid-time.test.js`, `epistemic-status.test.js`, `tombstone.test.js`, and a family of `tombstone-*` files covering torn writes, the registry cache, scope, query recovery, bulk writers and the forget scripts.

What is covered, by name: ACL call-site adapters and ownership binding, shared-memory recall and the share store, sensitive-read authorization, `memory_forget` cross-chat confidentiality (`tests/memory-forget-confidentiality.test.js`), `safe-update` data loss, the DB adapter's `updateCard` data loss, dedupe and status-filter regressions, and contradiction detection. Beside those: the embedding cache, cron bootstrap and direct dispatch, GC's `neverForget` guard, the injection budget, neo retention and its archive (`tests/neo-retention.test.js`), Obsidian command gating, vault confirmation and review authority.

The negative assertions are real and specific. `tests/crr-status-filter.test.js` asserts a superseded memory must not reach the reactivation block; `semantic-lens-status-filter.test.js` asserts an `invalidated` memory is not surfaced by the lens while a trusted one is, so it proves discrimination rather than blanket suppression. `tombstone-e2e.test.js` asserts a re-store after `/forget` returns `tombstone_blocked` and that `/forget` *fails* if its binding audit cannot be written.

`correct-tombstone-guard.test.js` asserts a tombstoned card is not revived by a correction (`updateCard` call count 0). `tombstone-bulk-writers.test.js` runs its cases against the compaction merge, the auto-capture script, `MemoryDB.store` and the light-dream rewrite, each asserting that forgotten text produces no `table.add` while a same-text light-dream replay does.

`tombstone.test.js` asserts no plaintext lands in the tombstone and that only a *committed* tombstone blocks. `tests/b13-acl-callsite-adapters.test.js` asserts an unbound private row, a conflicting ownership tuple, and a raw user id in place of a canonical principal all fail closed; `tests/gc-neverforget-guard.test.js` asserts pinned memories are not archived. On the bitemporal side, `valid-time.test.js` pins the right-exclusive boundary, the BigInt-zero open-window sentinel, and that `createdAt`/`updatedAt` are never read as validity bounds.

Retrieval quality has a harness and committed aggregates. `bench/` drives the recall pipeline against throwaway LanceDB stores built from LOCOMO, LongMemEval and GroupMemBench, never against a production store. Datasets and stores are not committed (`bench/.gitignore`), the answer and judge models need API keys, and the harness sits outside `npm test`. `docs/benchmarks.md` lists every run with its protocol and says which numbers may be set beside which.

Its headline is a LOCOMO run on 7.27.3 on 13 December 2026: 89.35% on the Mem0 J-score and 79.42% on strict LongMemEval instructions, over the same 1,540 category 1–4 answers. The page states its own limits — single-author measurements with its own answer models and judges, not reproduced independently — and that published figures of other systems give no basis for a ranking. Only aggregates are committed (`bench/results/2026-12-13-locomo-full-727/summary.json`), so the per-question verdicts cannot be recounted from the tree.

The harness never touches the neo lane: `scoreNeoRecallItem`, `routeNeoRecall` and `neo-arch` appear nowhere under `bench/`. The seven weights in the neo scorer are validated by nothing in the repository; the LanceDB pipeline's ranking is measured end to end. No paper about the system and no citation file exists in the tree. The documentation is a 20 KB README, a 578 KB changelog, `docs/`, and a 97 KB `how-to-memory-perfect.md`.

Three tests pin the absence of the host patch and one pins the classifier's tombstone respect, and they are the right shape — each asserts an absence against the source or the package manifest with a positive control beside it: `tests/cron-plugin-direct-dispatch-wiring.test.js`, `tests/host-patch-skip.test.js`, `tests/release-750-compat.test.js` and `tests/critical-classifier-double-push.test.js`.

`tests/neo-status-transition-dedupe.test.js` is worth reading for its shape as much as its subject: it pins the arithmetic to numbers — `active=0.371` against `demoted=-0.116` at a live `minScore` of `0.08` — so the assertion is about which side of the admission threshold each copy falls on, not about an ordering that a weight change would silently invert.

What is not asserted: that the reconsolidation log's evidence survives retention. `tests/neo-retention.test.js` asserts that removed lines reach the monthly archive and that a failed archive write leaves the file untouched, on generic files; no test names `reconsolidation-events.jsonl`.

## 11. For Your Own Build

### Steal

- **Require evidence for a content change.** A source and a quote, validated at the function boundary, turns "the model decided to update this" into a record you can audit later. It costs two required arguments.
- **Require a new embedding with new text.** A corrected memory that keeps its old vector ranks under the old query forever, and nothing about it looks wrong.
- **Store the replacement before superseding the original**, and write down why. The crash window is real, the comment at `safe-update.js:477-482` is the artifact, and the resulting failure — both versions active — is one a person can fix.
- **Key an idempotency hash on the correction, not the record**, so a retried correction cannot fork a version chain.
- **Make recall output unrecapturable.** Marker-match your own injected blocks and refuse them as candidates. The failure this prevents is a store that inflates on its own output.
- **Condition action on the age of the specific memory.** For operational facts — a service state, a deploy, a cron — "recalled and recent" is a different authorization than "recalled".
- **Design the append-key before making a log append-only.** A status change carries the same id as the record it changes; an id-keyed dedupe would eat it silently.
- **Put the tombstone check in the writer, not the caller.** A guard inside `store` and `update` covers a background pass nobody has written yet; a guard at two capture call sites covers two call sites.
- **Archive before you trim.** A retention rule written so the turn journal cannot fill a disk also reaches the file that holds every correction's evidence; appending the removed lines to an archive first keeps the bound without the loss.
- **Pin memories out of decay.** A `neverForget` flag the GC honours costs one condition and saves the memories a decay curve is worst at keeping.

### Avoid

- **Discrete trust states wired to a score.** If `conflict` is a 0.3 penalty, the system cannot refuse to act on a contradiction — it can only be slightly less enthusiastic. Decide which states filter and which rank, and make the filtering ones filter.
- **A rationale that lives only in a comment.** The reason `conflict` ranks rather than filters was a measured one, and a refactor removed it; a test pins the behaviour, and nothing pins the reason.
- **A safety gate with no live caller.** A threshold every caller disables is one nobody is maintaining. The resolution worth copying is the one here: keep the skip where a human confirmed the exact replacement text, enforce it where a job proposes one, and convert the exceeded gate into a review outcome.
- **Deduplicating an append-only log by first appearance.** If a state change appends rather than replaces, the first copy is the pre-change one. Pick the newest revision by a field the transition actually sets, and check that the field differs between revisions before relying on it.
- **A review queue nothing reads.** A `confirmed` flag that no recall path consults, drained by a daily job, records acknowledgement and withholds nothing. If unconfirmed should mean unused, the read path has to say so.
- **A feature on by default whose input is opt-in.** The semantic lens is enabled out of the box and its index is written only behind a bound vault confirmation, so the default install runs a recall pass that always finds nothing.

### Fit

This suits one specific reader: someone running OpenClaw for themselves or a small team, who wants a memory that grows and is willing to operate it. The feature surface assumes a maintainer who enjoys the surface — dreaming, emotional state, persona voice and an Obsidian vault are not incidental extras, they are most of the product. Since 7.25.1 they ship on, so someone who wants only "the agent remembers what I told it" will be configuring their way out of features.

Walk away if you need multi-tenant guarantees. The read-path ACL is good, but most readers of derived records pass no requester, background jobs write across the store, and the failure mode of a scope gap is unrecoverable. Walk away if you cannot accept a `postinstall` that registers crons in your host and cannot fail by contract, or a model that can tombstone a memory unless you set one flag to `false`.

The part worth taking whatever you are building is `lib/safe-update.js`. It is 536 lines, has few dependencies on the rest of the system, and is the most complete answer in this atlas to "what does it take to change a memory without losing the old one".

## 12. Open Questions

- What is the lag between capture and vector-retrievability under a real embedding cron? Nothing in the tree measures it.
- Do the seven weights in `scoreNeoRecallItem` come from measurement or from judgement? The benchmark harness does not reach them.
- How large do the non-droppable time, temporal-continuity and reminder blocks grow, and does anything bound them outside the aggregate budget?
- Do the row copiers — the re-embedding backend (`lib/reembedding/lance-backend.js:541`) and `scripts/dedupe-memory-ids.mjs` — ever copy a row whose text a later `/forget` fingerprinted? Both add rows without consulting the tombstone guard.
- Which other read paths besides classify-recent touch cards without the active-status clause? The 7.9.2 fix listed one; nothing in the tree enumerates the rest.
- Does the lens index land where the lens reads it? The writer saves under the vault path it is given (`lib/semantic-lens-writer.js:288`) and the reader looks under the agent workspace (`lib/semantic-lens-index.js:78`). The REM-dream caller passes the workspace as the vault; the discovery cron passes the configured Obsidian vault.
- How many other prompt-facing fields are produced by more than one mapping path, and is there a check that all of them agree?

## Appendix: File Index

- Entry, engine and adapter: `index.js`, `engine/create-engine.js`, `adapter/openclaw/plugin.js`, `types/engine.d.ts`, `docs/engine-api.md`.
- Correction and versioning: `lib/safe-update.js`, `engine/memory-ops/write.js`, `lib/memory-history.js`, `lib/memory-merge-safety.js`.
- Scope and access: `lib/acl-middleware.js`, `lib/memory-request-context.js`, `lib/security.js`, `lib/command-origin.js`, `lib/sql-safety.js`.
- Epistemic states, neo store, injection guards, retention and archive: `lib/neo-arch.js`, `lib/epistemic-status.js`.
- Validity time (bitemporal): `lib/valid-time.js`, `validFrom`/`validUntil` columns in `lib/db-adapter.js`, `validAt` on the `memory_recall` tool in `engine/tools/memory-tools.js`.
- Rejected-value tombstone: `lib/tombstone.js`, `lib/tombstone-write-guard.js`, `lib/registry-lock.js`, `engine/store/memory-db.js`, `scripts/reapply-tombstones.mjs`, `scripts/repair-tombstones.mjs`.
- Audit logs: `lib/sql-safety.js` (`destructive-ops.jsonl`), `lib/safe-update.js` and `lib/neo-arch.js` (`reconsolidation-events.jsonl`), `lib/jobs/daily-consolidation.js` (the retention pass).
- Retrieval: `lib/recall-pipeline.js`, `engine/recall/assemble-prompt-context.js`, `engine/recall/recall-result.js`, `adapter/openclaw/join-recall.js`, `lib/recall-lexical-arm.js`, `lib/recall-decision-trace.js`, `lib/semantic-lens-index.js`, `lib/semantic-lens-writer.js`, `engine/runtime/semantic-discovery.js`, `lib/conversation-reactivation-recall.js`, `lib/relevant-memory-context.js`, `lib/inject-budget.js`, `lib/memory-chunking.js`.
- Model tools: `engine/tools/memory-tools.js`, `engine/tools/memory-expand.js`, `adapter/openclaw/register-tools.js`.
- Storage adapter: `lib/db-adapter.js`, `lib/multi-namespace-pool.js`, `lib/shared-memory.js`.
- Contradiction and overlays: `lib/contradiction-detector.js`, `lib/memory-text-contradiction.js`, `lib/interpretation-overlay.js`, `lib/overlay-generator.js`.
- Decay, GC and dynamics: `lib/memory-dynamics.js`, `lib/garbage-collector.js`, `lib/temporal-provenance.js`.
- Human surfaces: `lib/obsidian-control-room.js`, `lib/obsidian-bridge.js`, `lib/obsidian-mutation-policy.js`, `lib/obsidian-review-authority.js`, `lib/critical-review.js`, `lib/critical-buttons.js`, `lib/telegram-commands/`, `engine/commands/plur1bus-command.js`, `adapter/openclaw/register-commands.js`.
- Engine memory operations: `engine/memory-ops/proposals.js`, `engine/memory-ops/proposal-store.js`, `engine/memory-ops/import.js`, `engine/memory-ops/unimport.js`, `engine/memory-ops/link.js`.
- Background work: `lib/jobs/`, `engine/jobs/`, `lib/dreaming/`, `lib/runtime-scheduler.js`.
- Cron registration through the host's public API: `scripts/setup-feature-crons.mjs`, `lib/setup/feature-cron-plan.js`; no `patches/` directory exists, and `tests/cron-plugin-direct-dispatch-wiring.test.js` asserts it.
- Critical review: `lib/critical-review.js`, `lib/critical-reply-intent.js`, `lib/critical-buttons.js`, `lib/jobs/critical-classifier.js`, `lib/jobs/auto-accept-stale-criticals.js`.
- Benchmark: `bench/run.mjs`, `bench/lib/common.mjs`, `bench/README.md`, `bench/results/`, `docs/benchmarks.md`.
- Local models and inference: `lib/providers/local-model-artifacts.js`, `lib/local-inference/`, `adapter/openclaw/register-local-inference.js`, `docs/security-local-inference.md`. Media deletion: `lib/media/delete.js`. Dashboard writes: `lib/setup/control-ui-write.js`. Vault authority: `lib/obsidian-vault-authority.js`. Dream diary: `lib/dreaming/dream-diary.js`.
- Tests cited: `tests/crr-status-filter.test.js`, `tests/b13-acl-callsite-adapters.test.js`, `tests/gc-neverforget-guard.test.js`, `tests/safe-update-dataloss.test.js`, `tests/valid-time.test.js`, `tests/tombstone-e2e.test.js`, `tests/tombstone-bulk-writers.test.js`, `tests/correct-tombstone-guard.test.js`, `tests/semantic-lens-status-filter.test.js`, `tests/derived-record-scope.test.js`, `tests/rem-dream-acl-partition.test.js`, `tests/epistemic-status.test.js`, `tests/neo-retention.test.js`, `tests/memory-forget-confidentiality.test.js`, `tests/neo-demoted-withhold.test.js`, `tests/cron-plugin-direct-dispatch-wiring.test.js`, `tests/host-patch-skip.test.js`, `tests/release-750-compat.test.js`, `tests/critical-classifier-double-push.test.js`, `tests/config-audit.test.js`.

### Recorded searches

Run at the tree root of the pinned checkout with `git grep`.

- `git grep -nE 'globalInjectMaxChars' -- engine lib` — the reader at `engine/recall/assemble-prompt-context.js:1206`, the schema entry at `engine/config/engine-config.schema.json:2896`, and the dashboard label.
- `git grep -nE 'recallResult[(]' -- engine/recall` — only the main return at `assemble-prompt-context.js:1638` passes `capChars`; the others take the `Infinity` default.
- `git grep -nE 'reconsolidation-events|reconsolidationEvents' -- index.js lib engine adapter scripts` — the path, the `appendJsonl` writer at `lib/neo-arch.js:2892`, a tail reader at `:2925`, and the `pruneAll` target list at `:2646`; no other writer.
- `git grep -nE 'archiveNeoLines' -- lib engine adapter scripts` — the definition at `lib/neo-arch.js:3366` and its two callers, the append ceiling and the retention rewrite; nothing deletes from `<workspace>/archive/`.
- `git grep -nE 'pruneAll[(]' -- index.js lib engine scripts` — `lib/jobs/daily-consolidation.js:453` and a files-only call inside `lib/neo-arch.js` at `:2398`.
- `git grep -n 'destructive-ops' -- lib engine adapter scripts` — the `appendFileSync` writer at `lib/sql-safety.js:201`, a writability probe in `lib/wiki-command.js`, the reader `scripts/repair-tombstones.mjs`, and backfill scripts that append or resolve the path; nothing rewrites, truncates or renames it.
- `git grep -nE '[.?]confirmed([^A-Za-z_]|$)' -- lib engine adapter` — the two pending-list builders at `lib/db-adapter.js:1412` and `:1555`; every other hit copies or normalises the value, or belongs to vault or speaker confirmation.
- `git grep -nE 'autoAcceptStale|expireStaleCriticals' -- engine adapter lib scripts` — `autoAcceptStale` has its definition and no caller; `expireStaleCriticals` is imported at `engine/jobs/internal-job-bodies.js:21`.
- `git grep -nE 'read(Dreams|Episodes|GraphEdges|Patterns)[(]' -- index.js lib engine adapter scripts` — fourteen calls; only `lib/dreaming/rem-dream.js:1221` passes a requester.
- `git grep -nE 'assertCardWriteAllowed' -- lib engine adapter scripts` — `engine/store/memory-db.js:1136`, `:1139`, `:1643`, `:1649`, `lib/db-adapter.js:867`, `lib/jobs/memory-compaction.js:946`, `lib/dreaming/light-dream.js:159`, `scripts/auto-capture-lancedb.mjs:741`.
- `git grep -nE '(table|tbl|Table|target|dest)[?]?[.]add[(]' -- lib engine adapter scripts` — every add of new text sits behind the guard; `lib/reembedding/lance-backend.js:541` and `scripts/dedupe-memory-ids.mjs:326` copy existing rows without it.
- `git grep -nE 'transitionRecordStatus[(]' -- lib engine adapter scripts` — the promote, demote, prune and tombstone command, curation resolve and the injected-conflict drop; no job transitions a neo record.
- `git grep -nE 'scoreNeoRecallItem|routeNeoRecall|neo-arch' -- bench` — no match; the harness drives the LanceDB pipeline only.
- `git grep -nE 'skipDriftGate' -- index.js lib engine adapter` — the setter at `engine/memory-ops/write.js:109` and the definition in `lib/safe-update.js`.
- `git grep -nE 'allowModelDestructiveMemoryOps' -- engine` — read as `!== false` at `engine/tools/memory-tools.js:179`, schema default `true` at `engine/config/engine-config.schema.json:4726-4728`.
- `git grep -nE 'proposals[.](accept|reject)' -- engine adapter lib` — no caller of the memory proposal verbs in `adapter/`; the one hit is the skill workshop's own verb.
- `git grep -n 'semantic-lens-writer' -- lib engine` — `engine/runtime/semantic-discovery.js:13`, the lens index's one writer.
- `git grep -n 'merge-proposals' -- .` — the writer, the snapshot code and two snapshot scripts, three tests, the migration and release notes and an audit artifact; no reader that applies a proposal.
- `git grep -niE 'arxiv|bibtex|@article|@misc|doi[.]org' -- . ':!docs/**/node_modules/**' ':!package-lock.json'` — `docs/release-history.md:736`, the jina-reranker-v3 paper; no paper about the system and no `CITATION` file.
- `git grep -niE 'anthropic|machine learning|not (be )?used (for|to)' -- LICENSE` — no match; the MIT text carries no rider.

## History

**2026-12-13** — [`c73ad1723e824d093aa8a3762b0a274243b8289b`](https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/c73ad1723e824d093aa8a3762b0a274243b8289b) — re-pinned at tag v7.27.4, 1,082 commits on. Screened first; the screen is unchanged in kind (an `AGENTS.md`, the `postinstall`, two dependency files inside the cooldown). Nothing installed or run. `index.js` is a 55-line entry over `engine/` and `adapter/openclaw/`, so anchors are re-mapped ([section 3](#3-architecture)). Six marks stand; `human_review` stays withheld. Stale: since 7.19.3 trimmed neo lines, correction evidence included, are archived before the rewrite; the `conflict` rationale left the source on 8 December 2026; most features ship on since 7.25.1. Wrong at the old pin: the quoted penalty block carried a `demoted` term absent from that scorer, and the semantic lens read an index nothing in the tree wrote ([section 6](#6-retrieval-mechanics)).

**2026-10-15** — [`cf4bc88e2ff7b01d5ff61112230dfbc123a7cda6`](https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/cf4bc88e2ff7b01d5ff61112230dfbc123a7cda6) — re-pinned at tag v7.16.10, 139 commits on. `main` is 492 commits past the tag, and releases after 7.18.4 are cut on a side branch, so the released tag is the pin. Screened first: no auto-run surface, one build-time execution point, one unpinned surface, nothing inside the cooldown; nothing installed or run. Changed upstream: a LOCOMO and LongMemEval harness with committed results ([section 10](#10-tests-evals-and-benchmarks)); unconfirmed critical cards lapse to notes instead of being accepted, with Telegram buttons and dreams excluded ([section 8](#8-agent-integration)); importance left the ranking; long messages are split. Six marks stand; `audit_log` rests on `destructive-ops.jsonl`, because the reconsolidation log it cited is capped. Six claims wrong at the old pin are corrected and listed under known limitations, and stale anchors in `index.js` and `lib/safe-update.js` are re-mapped.

**2026-10-01** — [`c381fd57fd80df193bc615f405704132dd89884e`](https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/c381fd57fd80df193bc615f405704132dd89884e) — audited at the same commit; six marks stand. The dedupe section said a candidate is never deduplicated: `appendCandidateContentDedupeKey` (`lib/neo-arch.js:2322`) keys a candidate by a hash of its statement and a transition by id, status and `updatedAt`, and the section now quotes it with the bare-id `appendDedupeId` default. The derived-record passages cited a comment, absent at this pin, saying dreams, episodes, edges and patterns carry no scope; they are stamped with a `visibility` and filtered only when a caller passes a requester, which most do not. The diagram still showed `demoted` as ranked and injected, against the `-Infinity` the scorer returns. Anchors in `neo-arch.js` and `recall-pipeline.js` re-mapped; the Fit paragraph no longer describes the removed host patch. Read, not run.

**2026-09-25** — [`c381fd57fd80df193bc615f405704132dd89884e`](https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/c381fd57fd80df193bc615f405704132dd89884e) — census re-measured at the same commit from a depth-1 fetch, read and never run. `package.json` and `openclaw.plugin.json` both declare 7.12.61. `index.js` counts 13,306 lines; `lib/` holds 263 files and 78,217 lines; `lib/safe-update.js` counts 480. The tree at this pin holds 472 `*.test.js` files, 459 under `tests/` and 13 under `test/`; the trees API gives 436 at `6317fd9`, where section 10's figure and the file index's 254 `lib/` files came from. The summary, section 10, the file index and section 11 carried figures from earlier pins and now state these. No mark moved.

**2026-09-19** — re-pinned to [`c381fd57fd80df193bc615f405704132dd89884e`](https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/c381fd57fd80df193bc615f405704132dd89884e), release 7.12.61, eight commits on. **`human_review` is withdrawn; six marks stand.** The previous record read *"`/correct` and `/forget` require a confirmation token bound to the resolved target, the `/critical` review surface carries a per-card ACL, and an Obsidian vault mirrors cards for review outside the chat."* Each clause is true of the chat surface and none of them survives the producer test, which asks whether a memory waits in a state until an actor the producing agent cannot be resolves it. The confirmation token guards the chat commands; the model's own `memory_forget` tool (`index.js:11574`) tombstones a card with no token, gated only by `security.allowModelDestructiveMemoryOps`, which is read as `!== false` and pinned to `true` by `tests/config-audit.test.js:424` — and the block message the flag unlocks says why that matters. The `/critical` ACL is real, but `confirmed` is read by one function that builds the pending list and by no read path, so nothing is withheld while it is pending, and `autoAcceptStale` confirms every card older than 24 hours on a daily cron the shipped plan registers under the same switch. The Obsidian vault carries human edits *into* memory, which is the opposite direction from a review gate. Found in the same pass and now in section 9: `merge-proposals.jsonl` is written by the compaction job and read by nothing in the repository, so proposal-only merging means the detected duplicates are never merged. The destructive-command actor check in `lib/security.js:89` is unusually good and is described rather than marked. Line anchors re-mapped across `index.js` (12,418 to 13,306 lines) and `lib/db-adapter.js`. Screened again before reading: six files, no auto-run surface, one build-time execution point, three dependency files inside the cooldown, an agent-addressed instruction file recorded as data. Nothing installed, built or run.

**2026-09-16** — [`75e1c4c6c47710a8767e588de0161f1c62cca799`](https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/75e1c4c6c47710a8767e588de0161f1c62cca799) — re-read at a commit dated 12 September 2026, 82 commits past the previous pin, at release 7.12.57. All seven marks re-tested and unchanged, and the files they rest on are unchanged with them: `lib/epistemic-status.js`, `lib/tombstone.js`, `lib/valid-time.js` and `lib/acl-middleware.js` are byte-identical to the previous pin, so the six-value status with its actor-tiered transition matrix, the content-fingerprint tombstone consulted at capture, the validity axis and the ACL gate all stand as described. The growth is storage plumbing rather than mechanism: `lib/neo-arch.js` gained about a thousand lines of vector sidecar — a versioned index, float32 buffers, batched and lazily-attached reads — alongside stale temp-file cleanup and persisted cap-recheck state. Screened before reading: six files scanned, no auto-run surface, one build-time execution point, one unpinned dependency surface and three dependency files inside the seven-day cooldown. An agent-addressed instruction file was recorded as data. Nothing was installed, built or run.

**2026-09-07** — [`6317fd99e253889fc25976fc20624dd5597381a4`](https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/6317fd99e253889fc25976fc20624dd5597381a4) — re-pinned six commits on, release 7.12.1. The range is the scoped-embedding IPC owner election on macOS (`lib/providers/scoped-embedding-ipc.js`), two macOS CI workflows, two audit notes and their tests; no file under the recall, correction, tombstone, ACL or reconsolidation paths changed. Seven marks stand on the same evidence. Screened before reading: no auto-run surface, two manifests inside the seven-day cooldown, nothing installed or run.

**2026-09-06** — [`6025dbb2143770ddaf20eed891f1c7705cfe3a0e`](https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/6025dbb2143770ddaf20eed891f1c7705cfe3a0e) — re-pinned at the head of `main`, three commits past 7.11.0, prompted by the maintainer's [comment on the same issue](https://github.com/neoneye/agent-memory-atlas/issues/20#issuecomment-5554841303). Screened again: the same `postinstall`, both manifests inside the seven-day cooldown, one unpinned surface behind the lockfile, an `AGENTS.md` treated as data; nothing installed or run. **The rewritten history, accounted for.** The maintainer states that on 5 September 2026 every branch and tag was rewritten with `git filter-branch --msg-filter` to strip commit trailers carrying session links, that every hash changed, and that the trees are identical commit for commit. Checked from here: the previous pin `3479373f87dc8f70d460d09ddeb20ffb83355231` can be fetched from GitHub by its full hash, its tree is `dd8c73c8f0211977e1643c5aae8c26b879d42311`, and so is the tree of `533fa93a77c7e71b69b772916de3f3811fdf2a12`, the commit `v7.4.0` points at — the code this report read on 17 and 18 August is byte-for-byte the code under the new hash, and that commit's own message is unchanged, its hash differing only because its ancestors' messages do. No commit message on `main` carries a session trailer. Three commits since the pin, all dated 5 September: 7.11.1 caps every text sent to a local Jina model at 512 tokens after a lab run in which an uncapped 15,000-character card drove the v3 process to 41 GB and the OOM killer — a defect present at 7.11.0 and at every pin before it, described in section 3 with the numbers from the changelog; 7.12.0 makes Jina v5 Text Nano the installer's first proposal for new installs with an E5 fallback when a non-interactive run cannot accept the licence, and adds a migration notice to the dashboard; and `6025dbb2` deletes `patches/apply-memory-patches.sh` and its directory, turning the wiring test's *does not run a host patch* into *no patch script exists*. Marks unchanged at seven; `index.js` and `lib/` outside the provider and setup files are untouched, so every line citation in the body holds.

**2026-09-05** — [`399bfba7fc81d0becf35794f4895992bf54bc33f`](https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/399bfba7fc81d0becf35794f4895992bf54bc33f) — re-pinned at release 7.11.0, prompted by the maintainer's request in [neoneye/agent-memory-atlas#20](https://github.com/neoneye/agent-memory-atlas/issues/20) for 7.10.0 (`b4138df52781b6d51bc2baa0659e67325dbd5fa9`); the head of `main` is one release on, adding the pinned Jina v5 Text Nano artifacts. **The previous pin no longer resolves from the default branch:** `git cat-file -t 3479373f87dc8f70d460d09ddeb20ffb83355231` fails in a fresh clone, GitHub still serves the commit, and the `v7.4.0` tag now points at `533fa93a77c7e71b69b772916de3f3811fdf2a12`, dated two hours after it — the history was rewritten below the tag, so the commit count between pins cannot be stated. Screened again: the same `postinstall`, both manifests inside the seven-day cooldown, four floating ranges behind the lockfile, an `AGENTS.md` treated as data; nothing installed or run, and every claim below was read from the source and its committed tests rather than from the issue. Marks unchanged at seven. Every line citation in the body was re-verified and re-mapped, because `index.js` grew from 10,867 to 12,418 lines. Corrected as stale rather than wrong: the host patch and its skip flag were removed in 7.5.0, and the three tests that pin the removal are named in section 3; the configuration count is fifty; the matrix's *"drift gate still has no live caller"* contradicted the 17 August entry below and is rewritten. New and described: the classify-recent cron's leak of tombstoned cards into critical pushes, fixed in 7.9.2; the bulk and quoted-reply forms of critical review claimed on the host's dispatch hooks; identity-bound context for direct chats; pinned local model artifacts with a licence gate; the dashboard's opt-in write actions; vault confirmation receipts; dream narratives on the host page. Each row of the issue's table was checked against the file it names and held; the two *"still true"* lines — `conflict` at 0.3 (`lib/neo-arch.js:1483`) and `/correct` skipping the gate (`index.js:8995`) — hold too.

**2026-08-18** — [`3479373f87dc8f70d460d09ddeb20ffb83355231`](https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/3479373f87dc8f70d460d09ddeb20ffb83355231) — same pin, three mechanisms added after a re-read prompted by the upstream author. The authorized exits from `conflict` were missing from this report: `/plur1bus curation resolve` and `/plur1bus curation drop-injected` sit behind the same authorization gate as the status transitions (`index.js:6853`), and the bulk form is doubly bounded — a preview before the apply, and a refusal of any record that is not `status === "conflict"` and does not satisfy `isInjectedContextText` (`lib/drop-injected-conflicts.js:104`). Derived dream records stamp a `visibility` and `rem-dream.js` hands its reader a requester triple, which the scoping row now says. Each was read at this pin against `index.js` and `lib/`, not taken from the report of it.

**2026-08-17** — [`3479373f87dc8f70d460d09ddeb20ffb83355231`](https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/3479373f87dc8f70d460d09ddeb20ffb83355231) — re-pinned at release 7.4.0, 49 commits past the previous pin. Screened again: the same `postinstall` host patch, both manifests inside the seven-day cooldown, four floating ranges behind the lockfile; nothing installed or run, and the new behaviour was read from the source and its committed tests. Marks unchanged at all seven and now carrying evidence records. **Two published criticisms are corrected, both in the direction that understated the system.**

- **The drift gate has a live caller.** This report said a threshold whose only caller disabled it had no live consumer. `lib/jobs/apply-conflict-resolution.js` now calls `safeUpdate` without `skipDriftGate` behind a `confirm === true` check, catches the *"Semantic drift too high"* throw, and returns `review_only` instead of writing — so the automated conflict apply is gated where the confirmed human correction is not. `/correct` keeps the skip, and `index.js:8995` is the only non-test `skipDriftGate` left.
- **`demoted` withholds.** The report recorded the neo doubt states as ranking penalties rather than filters. `scoreNeoRecallItem` now returns `-Infinity` for `demoted` alongside `pruned` and `tombstoned`, pinned by `tests/neo-demoted-withhold.test.js` — *"excludes demoted at -Infinity and keeps conflict finite"*. `conflict` is deliberately left finite, and the reason is written at the call site with its numbers: the detector is *"an unvalidated LLM"*, a 16 August 2026 live probe found 4,017 newest-revision records carrying `conflict` (2,505 on one agent) *"with no resolve path that clears the status"*, and a twenty-row sample was not pairwise contradiction. The split the code now draws — withhold on a state a person set, rank on a state a model guessed — is a better answer than closing both.

Also new: `PLUR1BUS_SKIP_HOST_PATCH=1` is honoured by `scripts/setup-feature-crons.mjs` and `scripts/install-memory-system.sh`, with its own test, so the install can complete *"without writing into the OpenClaw dist tree"* — the patch is still the default, and the objection now has a switch rather than a fork. A global injection budget lands at `index.js:12249` (`recall.globalInjectMaxChars`, default 17,000 characters across the joined prompt block). Tombstone coverage extends across the bulk writers, with `tests/tombstone-bulk-writers.test.js` and `tests/light-dream-injection-guard.test.js` asserting that a dream rewrite cannot resurrect forgotten text. `index.js` is 10,867 lines, `lib/` 61,178, across 361 test files.

**One fact about the repository is worth recording plainly.** `docs/superpowers/specs/2026-08-17-atlas-remaining-gaps-design.md` is a design document titled *"Remaining Atlas Gaps"* that cites this report by URL and by pin (`b550a2d8`, v7.3.0) as its input, lists what a prior pull request closed — including *"Neo `demoted` ranked instead of withholding"* — and plans eight further workstreams against it, one of which is to *"document the Atlas objection at the patch callsite"*. Every claim above was verified against the code and its tests rather than against that document.

**2026-08-15** — [`b550a2d84f607da28438b39d86f1edd04e0951ff`](https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/b550a2d84f607da28438b39d86f1edd04e0951ff) — re-pinned at release 7.3.0 ("audit fixes, epistemic status, bi-temporal memory"). Screened again before reading: the same `postinstall` host patch, both manifests inside the seven-day cooldown, four floating ranges with the lockfile present; nothing was installed or run, and the new behaviour was read from the source and its committed tests. Three new load-bearing modules close two gaps and add a hard-filtering trust state:

- **Bi-temporal memory** (`lib/valid-time.js`, columns at `db-adapter.js:404`) adds a real-world validity window (`validFrom`/`validUntil`) separate from record time, queryable as-of through a `validAt` recall parameter, with validity caller-supplied rather than guessed. That earns `bitemporal`.
- **A value-keyed tombstone** (`lib/tombstone.js`) writes a content-fingerprint denial record on `/forget` — SHA-256 of the normalized text, never the plaintext — to an append-only registry that survives restore, migration and re-embedding, checked as step zero of every capture (`index.js:6411`, `:10667`) and gated on a binding audit. That earns `tombstone` and supersedes the record-keyed `tombstoned` neo status. [`d25e101ff8bfee80b6cefe043912ceab6f88b847`](https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/d25e101ff8bfee80b6cefe043912ceab6f88b847) stops a correction from reviving a tombstoned card.
- **A claim-level epistemic status** (`lib/epistemic-status.js`) whose `invalidated` value hard-filters on the read path (`recall-pipeline.js:157`, `neo-arch.js:1464`, `db-adapter.js:562`) — the first doubt-adjacent state in the system that withholds rather than ranks. Transitions into `trusted`/`invalidated` require an authorized actor, and a conservative merge rule refuses to launder a weak memory up to a higher tier.

Two scope fixes land in the same release. [`09a5254ca5d0e398525fc4f5bdabd0e130fcf56a`](https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/09a5254ca5d0e398525fc4f5bdabd0e130fcf56a) repairs the REM-dream candidate loader, whose scope partition was built as `user`/`workspace` only and so rejected every agent-private candidate — measured disabling the dream job entirely on two live agents (70/70 and 49/49 candidates agent-private); `buildRemPartitions` now runs `agent-private` first. [`90ced8cbfb8fc68484018455b12062448efa9c99`](https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/90ced8cbfb8fc68484018455b12062448efa9c99) adds a per-card ACL to the `/critical` review surface (`lib/critical-review.js`), which had gated only on a destructive-channel check. `index.js` is 10,289 lines, `lib/` 57,345, across 339 test files. No paper or citation file exists in the tree.

**2026-08-11** — [`3efedcd4179f6e5594229b7a52f2ca8a6e234d9a`](https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/3efedcd4179f6e5594229b7a52f2ca8a6e234d9a) — second reading the same day, at release 7.2.6, twelve commits past the first pin. Screened again before reading: 0 auto-run surfaces, the same `postinstall`, both manifests inside the cooldown; nothing was installed. Three regression files were executed with `node --test` and pass (27 tests); restoring `lib/neo-arch.js` from the previous pin on a scratch copy fails 5 of 7 in the dedup file.

**A published claim was wrong, and wrong in the system's favour.** This report stated that a record marked `conflict` or `demoted` was ranked down by 0.3 and injected anyway. The penalty was not being applied at all. The JSONL stores are append-only, so `transitionRecordStatus` appends a second line under the same id; `routeNeoRecall` deduplicated by first appearance and therefore scored the pre-transition copy, with its `active` status. [`20cf0fe79c03d13a9d4ce18e9e9a807a76232b9e`](https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/20cf0fe79c03d13a9d4ce18e9e9a807a76232b9e) changes the deduplication to keep the newest revision by `updatedAt`, preserving first-appearance order so the tiebreak stays stable. The error in this report was one of mechanism rather than of outcome — the observable behaviour was as described — and it came from reading the scorer without reading what the scorer is handed.

The same commit renders `status` on each `<memory-record>` line, closing a gap this report did not find: the memory prompt supplement instructs the model to prefer `active` and `promoted` over conflicting cards, and the template emitted lane, category, trust, id and score but not status, so the instruction asked for a distinction the payload did not carry. The reading that would have caught it is one this report did not perform — checking every distinction a prompt instruction demands against the fields the renderer actually emits.

It also corrects `/correct`. The confirmation dialog named an 80-character title while `safeUpdate` replaced the full text against a fuzzily-resolved target, and `payload.oldText` carried the user's search term rather than the stored content, so `updateEvidence` recorded the query instead of the value it replaced. Both are fixed, and `skipDriftGate` is retained with its rationale written at the call site. That answers the open question this report carried about why the gate is disabled.

[`35852e8e5db32e588456d50643c2b10d55e15509`](https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/35852e8e5db32e588456d50643c2b10d55e15509) repairs the timestamps the operational guard depends on: canonical `KNOWLEDGE.md` hits carried no age and, containing operational keywords, permanently demanded live verification; they now take the file mtime and are marked `authoritative` and exempt. A probe over the live namespaces is recorded in that commit as 25,550 rows with none missing `createdAt`, placing the defect in the read path's mapping layer rather than in the store.

The unreferenced `plur1bus/` directory described in the previous entry is deleted. Its `index.js` imported `./lib/categorize.js`, which never existed inside that directory, so the copy could not have run.

**2026-08-11** — [`241aac282e20c40819bdfffef0f9ce7115abd936`](https://github.com/Cyb3rb1ade/openclaw-plur1bus-memory/commit/241aac282e20c40819bdfffef0f9ce7115abd936) — first reading, at release 7.2.3. Screened before reading: 0 auto-run surfaces, 1 build-time exec (`postinstall` runs `scripts/setup-feature-crons.mjs`, which patches the host OpenClaw dist directory), 1 unpinned manifest, and both `package.json` and `package-lock.json` changed inside the seven-day cooldown; nothing was installed and nothing was executed.

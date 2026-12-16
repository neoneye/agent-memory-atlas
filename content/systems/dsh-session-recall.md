---
title: "dsh-session-recall"
eyebrow: "A recall tool over DeepSeek Harness transcripts whose default hides every earlier conversation"
description: "A DeepSeek Harness plugin that turns on a persistent FTS5 index over past session transcripts and gives the model one scoped, read-only recall tool."
root: ../..
page_kind: system
source_name: "kittimzhe/dsh-session-recall"
source_url: https://github.com/kittimzhe/dsh-session-recall
archive_name: "kittimzhe--dsh-session-recall"
revision: c1297997c24d0a46af3278cb372b1e1438fbb9a0
revision_url: https://github.com/kittimzhe/dsh-session-recall/commit/c1297997c24d0a46af3278cb372b1e1438fbb9a0
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with package.json; no rider"
size: "2,146 lines of TypeScript in 11 files under src, of which src/tool.ts is 709 and the degraded scan in src/resilient.ts 461; 2,367 lines of tests in 10 files"
activity: "40 commits from 25 August to 3 December 2026, 34 by kittimzhe, five by mengzhe gan and one by varshith84; version 0.10.0"
tests: "186 vitest cases in 10 files, run in CI on Node 20 and 22; the tool's cases run against a fake sessionQuery engine, the degraded scan's against real log files in a temporary DSH_HOME"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "cross-session recall over DeepSeek Harness session logs | src/tool.ts:605-614, :276-280, src/resilient.ts:385-386 | the session header's stored cwd is the key: the indexed search sends sessionFilters cwd equal to the calling agent's cwd unless all_projects was granted, the CJK substring scan and the degraded raw scan compare each session header's normalised cwd with the caller's themselves, and every path drops hits whose cwd the allow or deny list refuses. Limits: on the indexed path the cwd equality is applied by DeepSeek Harness's backend from the request, not re-checked here; a caller with no cwd gets no filter on any path | test/tool.test.ts:323-336, test/resilient.test.ts:121-126"
  negative_eval: "cross-session recall, scope boundary | test/resilient.test.ts:121-126, :194-197, test/tool.test.ts:562-567, :820-838 | real session logs on disk in two projects, all matching the query: the scoped scan must not return the other project's session and the same scan with allProjects must; the tool in degraded mode must not return it either; a denylisted project's hit is dropped beside a kept one; and under the default config a sibling session in the same project is dropped beside the caller's own | same"
stack_storage: "sqlite, files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A DeepSeek Harness session event in the harness's own append-only log, returned as the best-matching event per session with id, title, date, cwd, snippet and the path of any exported report"
  storage: "Nothing of its own. The bundle patch turns on the harness's SQLite FTS5 index at DSH_HOME/session-recall/index.db, opened at first search; the degraded mode reads DSH_HOME/sessions logs directly, zstd or plain JSONL"
  retrieval: "One tool, recall: FTS5 over the harness index scoped by cwd and caller lineage, a substring scan of the newest 50 sessions when a CJK query has no hit, and a budgeted raw scan of the logs when the index fails; optional recency decay and pinned projects re-rank one page"
  write: "None. The plugin writes nothing; the harness indexes its own logs incrementally at each search"
  update_delete: "None in this tree. A transcript event is never corrected or removed here, and the surface marker that tells a compacted-away event from a current one is dropped from the result"
  scoping: "cwd of the session header, applied by default and widened by all_projects under an allow, deny or confirm policy; on by default, results are also cut to the caller's fork and delegation tree; optional cwd allow and deny lists"
  integration: "A Cordis plugin for DeepSeek Harness registering the recall tool and an embedded session-retrospective skill that chains recall into dsh-session-export and dsh-session-eval"
  background: "None"
  trust: "No state. A hit is a quoted transcript event; diagnostics say which engine produced it, and an optional regex redaction masks or hashes secret-shaped text"
  strengths: "A scope boundary checked on three independent retrieval paths, with tests on real log files that pair the excluded project with a positive control; a degraded mode that survives a corrupt index and says how much of the store it covered"
  risks: "Caller-lineage filtering is on by default and undocumented in the README, so independent earlier conversations in the same project are dropped; filters run after the backend has cut a page; the tools and errors_only filters on the indexed path match snippet text, not tool metadata"
---

## 1. Executive Summary

dsh-session-recall is a [DeepSeek Harness](../deepseek-harness/) plugin that
makes the harness's own session logs searchable by the model. Its bundle patch
turns on the harness's FTS5 index, which every shipped profile leaves off and in
memory, and moves it to disk. It registers one read-only tool, `recall`. The
notable part is that the project-directory boundary is enforced on all three
retrieval paths and tested on real log files. The weak part is that a second
filter, on by default since 14 September 2026, keeps only the caller's own
fork and delegation tree. That drops every independent earlier conversation,
which is the use case the README leads with.

The plugin stores nothing and extracts nothing. It owns no schema: the session
format, the index and the cwd filter on the indexed path are the harness's, and
the plugin's job is to compose them, constrain the caller and render the
result. No paper is cited, and the README's benchmark table has no committed
script or corpus behind it.

## 2. Mental Model

A memory here is a transcript event the harness already wrote: a user message,
an assistant message, a tool call or a tool result in one session's
append-only log. Nothing becomes a belief, so nothing has a state. A hit is a
pointer: session id, its best-matching event and a snippet, plus the newest
report `dsh-session-export` wrote for that session if one exists
(`src/tool.ts:200-212`, `src/artifacts.ts:88-113`). The tool description tells
the model that the tool *"only points at history, it does not resume
sessions"* (`src/tool.ts:113`).

An event stops being returned in three ways, none of which this tree causes. It
falls outside the caller's scope. A newer, better-ranked hit pushes it off the
page. Or the harness's compaction shadows it, which per the
[DeepSeek Harness report](../deepseek-harness/) keeps it searchable as
`shadowed`. The plugin copies `seq`, `type`, `time` and `snippet` from each
hit and drops the harness's `surface` field (`src/tool.ts:210`), so the model
cannot tell a compacted-away event from one still in its context.

The one field that sounds epistemic is `reportFreshness.stale`. It describes an
exported report, not the event: `true` when the report predates the matched
event, and the code explains why `false` proves nothing
(`src/artifacts.ts:132-147`).

```mermaid
%% caption: Every recall call passes a lineage cut and a cwd cut before the index, and the same cuts are re-applied on each fallback path
flowchart TD
  call["recall query<br/>from the model"]
  call --> lin{"callerTreeOnly<br/>true by default"}
  lin -->|"trace succeeds"| tree["allowed ids =<br/>caller's fork and<br/>delegation tree"]
  lin -->|"trace throws"| pol{"lineageFailurePolicy"}
  pol -->|"open, default"| any["no lineage cut"]
  pol -->|"closed"| refuse["empty result<br/>with a hint"]
  tree --> wide
  any --> wide
  wide{"all_projects<br/>granted?"}
  wide -->|"no, deny,<br/>or not approved"| cwd["request carries<br/>sessionFilters cwd"]
  wide -->|"allow, or user<br/>approved once"| nocwd["no cwd filter"]
  cwd --> fts["harness FTS5 index<br/>one page of limit hits"]
  nocwd --> fts
  fts --> post["page post-filters:<br/>allow and deny lists,<br/>lineage set, since_days,<br/>tools, errors_only"]
  post --> cjk{"zero hits and<br/>CJK query?"}
  cjk -->|"yes"| scan["substring scan,<br/>newest 50 sessions,<br/>cwd checked here"]
  cjk -->|"no"| out
  scan --> out["optional redaction,<br/>export path attached,<br/>text to the model"]
  fts -.->|"PERSISTENCE_FAILED"| raw["raw scan of<br/>DSH_HOME/sessions logs,<br/>cwd checked per header"]
  raw --> out
```

## 3. Architecture

The package is a Cordis plugin named `session-recall` that injects the
harness's `tools` and `sessionQuery` services (`src/index.ts:22-23`). `apply`
registers the tool and, when the host exposes a skill registry, an embedded
skill, inside one effect so teardown runs in reverse (`src/index.ts:73-82`).
An optional `approval` service is read with `ctx.get` for the confirm policy,
and its absence fails closed (`src/index.ts:52-64`).

`cordis.patch.yml` is the other half. Applied after the shipped bundle layers,
it overrides the `session-query-sqlite` row to `openAt: first-search` and a
path of `DSH_HOME/session-recall/index.db`, and inserts the plugin row
(`cordis.patch.yml:16-23`). Without the override, search calls fail with
`SESSION_QUERY_SEARCH_DISABLED`, and the tool's hint explains the two keys
(`src/tool.ts:129-134`).

The degraded mode, `src/resilient.ts`, reads `DSH_HOME/sessions/<workspace>/<id>/`
directly. It decompresses `session.jsonl.zstd` with the bundled pure-JS
`fzstd`, or reads `session.jsonl` plain (`src/resilient.ts:46-49`, `:218-238`).

### Deployment and ergonomics

Nothing runs besides the harness. No model call and no API key is involved in
recall. Install is `dsh plugin --profile web add dsh-session-recall`, and the
first search builds the index from every durable log. The README measures that
at about 4.7 s for 49.7 MB of compressed logs, inside the tool's timeout; the
timeout in code is 30 s (`src/tool.ts:446`). The index is single-writer SQLite,
so one process owns it (README.md:227). The store is the harness's: repairable
by deleting the index file, since the logs are the source.

## 4. Essential Implementation Paths

- **Capture.** None in this tree. The harness writes the logs and maintains
  the index; `git grep` finds no file-writing call under `src`.
- **Scope resolution.** `execute` normalises the calling agent's
  `session.header.cwd` and reads its session id (`src/tool.ts:468-474`).
  With `callerTreeOnly` on, it calls `traceSession` on that id and collects
  ancestors, self and descendants into `allowedIds` (`:477-489`, `:80-92`).
  `all_projects` is honoured under `allProjectsPolicy` `allow`, ignored under
  `deny`, and put to the approval seam under `confirm`, where only
  `allowed-once` widens (`:492-503`, `:434-441`). A calling cwd the allow or
  deny list refuses returns an empty result before any search (`:506-518`).
- **Indexed retrieval.** The request is `{query, limit}` plus a `cwd`
  session filter unless widened (`src/tool.ts:605-608`). Titles are fetched as
  a best-effort batch (`:182-198`). The page is then re-ranked, cut by the
  allow and deny lists, cut to `allowedIds`, and cut by the dimension filters
  (`:610-614`).
- **CJK fallback.** On zero hits for a query containing CJK, `cjkScanSessions`
  lists every session, keeps those whose normalised cwd equals the caller's,
  applies the allow and deny lists, sorts newest first, takes
  `cjkFallbackScanMax` (default 50) and probes each with `filterEvents` text
  clauses, eight at a time (`src/tool.ts:266-311`).
- **Degraded mode.** An error coded `SESSION_QUERY_PERSISTENCE_FAILED`
  triggers `rawScanSessions` (`src/tool.ts:645-687`). It lists session
  directories newest by mtime, reads only the header line through the
  streaming decompressor, applies session id, cwd and age filters, skips logs
  over `rawScanMaxSessionBytes`, and parses only logs whose bytes contain every
  term (`src/resilient.ts:371-398`). It stops on `maxSessions` or a 20 s
  wall clock and reports the coverage (`:373-376`, `src/tool.ts:676-678`).
- **Context assembly.** `renderRecallText` writes one header line, three lines
  per hit and any cursor and hint (`src/render.ts`). Redaction runs last, over
  titles and snippets only (`src/tool.ts:411-426`).
- **Skill.** `RETROSPECTIVE_SKILL` is a Markdown body teaching the model to
  chain `recall`, `/transcript` and `/eval` (`src/skill.ts:57-93`).
- **Tests.** `test/tool.test.ts` (65 cases) against a fake engine;
  `test/resilient.test.ts` (11) against fixture logs in a temporary
  `DSH_HOME`; `test/patch.test.ts` parses the shipped patch.

## 5. Memory Data Model

```text
RecallItem   sessionId, id8, title?, createdAt, cwd?, live, persisted,
             artifactPath?, reportFreshness? {exportedAt?, stale?},
             bestMatch {seq, type, time, snippet}
RecallResult query, scope {cwd, allProjects, sessionId}, count, hasMore,
             items, nextCursor, hint, redacted, diagnostics?
             diagnostics.source: fts | cjk-fallback | session-scan | raw-scan
```

The types are in `src/types.ts:4-45` and the declared output schema in
`src/tool.ts:315-377`. There is no record of the plugin's own: no id, no
version, no provenance beyond the session id and event sequence number, which
are the harness's. Scope comes from the session header's `cwd` and from the
harness's `parent_session` lineage, both written by the harness at session
start. Nothing in the tree separates episodic from semantic content, because
there is only one kind.

## 6. Retrieval Mechanics

Retrieval is lexical and deterministic. FTS5 with the `unicode61` tokenizer
matches whole tokens, so a CJK run is one token and a short Chinese phrase
inside a sentence never matches. The substring scan exists for that case, and
it ANDs whitespace-separated terms so `简历 模板` recovers `简历模板`
(`src/tool.ts:238-241`). The raw scan uses the same rule: ASCII terms on
word boundaries, CJK as substrings (`src/resilient.ts:168-181`).

Ranking is the backend's order unless configured. `recencyHalfLifeDays`
multiplies `1/rank` by `0.5^(age/halfLife)`, and `pinnedCwds` floats a
project's hits first (`src/rank.ts:46-82`). Both apply to one page, which the
README states (README.md:221).

**Every cut runs after the backend has cut the page.** The request carries
`limit` (default 5), and the lineage set, the allow and deny lists, `since_days`,
`tools` and `errors_only` all filter the hits that came back
(`src/tool.ts:605-614`). A page can therefore empty while `hasMore` is true
and matches sit on later pages. Under the default lineage cut this is the
common case: five same-project hits from other conversations, all dropped,
with a cursor.

**The two paths filter on different evidence.** On the indexed path `tools`
matches the snippet text of a `tool/*` event, and `errors_only` matches
`[error]`, `error` or `failed` in the snippet (`src/tool.ts:59-75`). On the
raw scan both use the tool name from the call and the result's `isError` flag
(`src/resilient.ts:427-432`). The tool description promises the tool name
(`src/tool.ts:115`).

The output is bounded: at most `maxLimit` (default 10, ceiling 25) hits of
three lines each, snippets clipped to 120 characters
(`src/config.ts:94-95`, `src/render.ts`). Retrieval is tool-mediated only;
nothing is injected unasked.

## 7. Write Mechanics

The plugin writes nothing. Session events are written by the harness as they
happen, and the index is reconciled incrementally at the next search, so a
new event is retrievable by the next `recall` call. The README states that
the first search walks every durable log. The degraded scan excludes live,
unpersisted sessions (`src/resilient.ts:379`). No background pass exists, and
no model is called anywhere in the tree. Recall blocks the agent's turn for
the search, up to the 30 s tool timeout.

## 8. Agent Integration

The model holds one tool with eight arguments: `query`, `session_id`,
`all_projects`, `limit`, `cursor`, `since_days`, `tools` and `errors_only`
(`src/tool.ts:448-457`). It is marked concurrency-safe. The result renders as
a search card in the web UI (`:690-707`).

The embedded skill is the agency. It tells the model to call `recall` whenever
the user points at past work, then `/transcript` or `transcript_export`, then
`/eval`, and to cite the report path and session id with every claim
(`src/skill.ts:62-92`). It says the default scope is the current project
directory (`:69`). Neither the skill, the tool description nor either README
mentions the lineage cut.

Adapting this to another harness means replacing `RecallQueryEngine`, a
six-method structural interface (`src/tool.ts:97-105`). The scope logic does
not depend on the harness beyond a cwd on each session header and a lineage
trace.

## 9. Reliability, Safety, and Trust

**The cwd boundary is enforced on every retrieval path, and the
re-implementation is the point.** The indexed path asks the backend for it.
The CJK scan and the raw scan implement it themselves, on normalised paths, so
`/proj/` and `/proj/../proj` are one directory (`src/tool.ts:277-280`,
`src/resilient.ts:385-386`, `src/config.ts:129-133`). The fallbacks therefore
do not widen the scope when the index fails. One gap is shared: a calling
agent with no cwd gets no filter on any path, which a test asserts
(`test/tool.test.ts:350-354`). The harness's own history tools refuse in that
case, per the [DeepSeek Harness report](../deepseek-harness/).

**The lineage cut is on by default and not documented where an operator
looks.** `callerTreeOnly` defaults to `true` (`src/config.ts:154`), and the
config comment states the effect: *"other agents in the same project are
invisible unless this is set to `false`"* (`:45-48`). The test of that default
drops a same-project sibling session and keeps the caller's own
(`test/tool.test.ts:820-838`). Lineage in the harness is a fork or delegation
parent, per the [DeepSeek Harness report](../deepseek-harness/), so a
conversation started fresh shares no tree with an earlier one. The
README's examples of what to ask need `callerTreeOnly: false`, and the key
appears in neither README; nearly every tool test sets it to `false`. When the
trace fails, `lineageFailurePolicy` defaults to `open` and the cut is skipped
(`src/tool.ts:483-488`), which README.md:187 documents.

**The confirm policy asks a person through the harness's approval seam.**
`allowed-once` is the only grant, and an absent service, an absent agent or a
throwing answerer each count as `unavailable` (`src/tool.ts:434-441`,
`src/index.ts:52-64`). It gates a read widening, not a memory.

**Redaction is off by default and regex-shaped.** Four rules cover private-key
blocks, bearer tokens, prefixed API keys and email addresses
(`src/redact.ts:24-37`). With the default `off`, a secret pasted into an
earlier session is returned verbatim, which the README says (README.md:228).

**The degraded mode is honest about coverage.** A corrupt line or log is
skipped and counted, and the hint names unreadable and oversized logs and the
share of the store the budget reached (`src/tool.ts:676-678`).

## 10. Tests, Evals, and Benchmarks

There are 186 cases in 10 files, matching the CHANGELOG's count
(CHANGELOG.md:9), run on Node 20 and 22 by `.github/workflows/test.yml`. I ran
none of them.

The strongest are in `test/resilient.test.ts`. The fixture writes seven
session logs into a temporary `DSH_HOME`: two projects, a poisoned v2
subagent descriptor, a garbage line, an old session, a failed bash call and
corrupt zstd bytes (`:50-92`). The scope case asserts the other project's
session absent from the scoped scan and present with `allProjects` on the same
store (`:121-126`), and the tool in degraded mode is asserted to keep it out
(`:194-197`). That pairing rules out an empty result passing the test.

The tool cases run against a fake engine that applies no cwd filter of its
own. They assert the plugin's own cuts: a denylisted hit dropped beside a kept
one (`test/tool.test.ts:562-567`), the denylist honoured in the CJK scan
(`:591-598`), the lineage cut (`:820-838`), and fail-closed refusal before any
search (`:884-894`). Whether the backend applies the `cwd` session filter is
asserted only as the request's shape (`:323-336`). The README's benchmark, 31
sessions and 187,706 events with warm latencies, has no committed script or
corpus.

Missing tests: a populated case under the default config where an independent
earlier session in the same project is expected; and agreement between the
indexed and raw paths on `tools` and `errors_only`.

## 11. For Your Own Build

### Steal

- **Re-implement the scope check on every fallback path.** A fallback that
  bypasses the index must not also bypass the boundary the index enforced.
- **Pair each exclusion test with the same query widened.** The other project
  absent when scoped and present when widened, on one fixture.
- **Read the header before the body.** A streaming read of one line per log
  makes a scope filter cheap enough to run over a whole store.
- **Return the engine that produced a hit and the coverage of a partial
  scan,** so the model can say what it did not search.

### Avoid

- **Post-filtering a page the backend already cut.** Push every predicate into
  the request, or keep fetching until the page fills.
- **A default that empties the headline use case.** An authorisation cut that
  is on by default belongs in the README, the tool description and the skill.
- **Dropping the field that says whether an event is still current.** A
  compacted-away event is evidence of something; the reader should know which.

### Fit

This suits a DeepSeek Harness user who wants verbatim recall of earlier
sessions in the same project and is willing to set `callerTreeOnly: false`.
It needs no model, no key and no service, and it is small enough to read in
an afternoon. It is a search layer, not a memory: nothing is learned,
corrected or forgotten. Anyone who needs a fact to stop being returned once it
is wrong, or a store shared between people, should look elsewhere.

## 12. Open Questions

- Is the default `callerTreeOnly: true` intended for multi-agent deployments
  only, and would a fresh conversation resumed from an earlier one share its
  lineage in the harness?
- Should `bestMatch` carry the harness's `surface`, so a shadowed event is
  labelled?
- Will `tools` and `errors_only` on the indexed path move to event metadata,
  as the raw scan already does?
- Is the README's benchmark corpus or script available anywhere?

## Appendix: File Index

- **Plugin entry and patch:** `src/index.ts`, `cordis.patch.yml`.
- **Tool, scope and fallbacks:** `src/tool.ts` (`createRecallTool`,
  `applyDimensionFilters`, `collectLineageIds`, `cjkScanSessions`),
  `src/config.ts` (`normalizeRecallConfig`, `cwdAllowed`, `normalizeCwdPath`).
- **Degraded mode:** `src/resilient.ts` (`rawScanSessions`,
  `readSessionHeaderStreaming`, `isIndexOutage`).
- **Ranking, redaction, rendering:** `src/rank.ts`, `src/redact.ts`,
  `src/render.ts`, `src/util.ts`.
- **Evidence handoff and skill:** `src/artifacts.ts`, `src/skill.ts`.
- **Tests:** `test/tool.test.ts`, `test/resilient.test.ts`,
  `test/config.test.ts`, `test/patch.test.ts`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root.

- `git grep -n -E 'writeFile|writeSync|appendFile|mkdir|unlink|rmSync|renameSync' -- src` — no match; control `git grep -c -E 'readFileSync|readdirSync' -- src` — 4 in `resilient.ts`, 2 in `tool.ts`.
- `git grep -n -E 'callerTreeOnly' -- README.md README.zh.md CONTRIBUTING.md src/skill.ts` — no match; control `git grep -c 'callerTreeOnly' -- src/config.ts` — 5.
- `git grep -n 'surface' -- src/tool.ts src/types.ts src/resilient.ts` — two comments, no field; control `git grep -c 'bestMatch' -- src/tool.ts` — 13.
- `git grep -n -E 'sessionFilters' -- src` — one site, `src/tool.ts:606`.
- `git ls-files | grep -c -i -E 'bench|eval'` — 0; control `git ls-files | grep -c -i -E 'test'` — 11.
- `git grep -n -i -E 'arxiv|bibtex|doi|citation'` — README and skill text about citing reports; no paper.

## History

**2026-12-15** — [`c1297997c24d0a46af3278cb372b1e1438fbb9a0`](https://github.com/kittimzhe/dsh-session-recall/commit/c1297997c24d0a46af3278cb372b1e1438fbb9a0) — first report, at the 0.10.0 release commit adding the embedded session-retrospective skill, dated 3 December 2026. Two marks, `scope_enforced` and `negative_eval`, both on the cross-session recall paths ([section 9](#9-reliability-safety-and-trust)). Screened before reading: no auto-run surface, no build-time execution, nothing inside the cooldown, and one floating surface, `package.json` ranges under a committed `package-lock.json`. Read only; nothing installed, built or run.

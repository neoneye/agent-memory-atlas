---
title: "mwe-mcp"
eyebrow: "A self-hosted Markdown wiki whose every fact carries its own subject, audience, author and validity window"
description: "A self-hosted Rust MCP server that keeps a household's or team's shared memory as Markdown pages, governed and redacted fact by fact."
root: ../..
page_kind: system
source_name: "Fr4nZ82/mwe-mcp"
source_url: https://github.com/Fr4nZ82/mwe-mcp
archive_name: "Fr4nZ82--mwe-mcp"
revision: a06b98aed02e687b3848a6fed6a97d3bb339212c
revision_url: https://github.com/Fr4nZ82/mwe-mcp/commit/a06b98aed02e687b3848a6fed6a97d3bb339212c
analyzed_at: 2026-12-15
licence: "AGPL-3.0-or-later in LICENSE (unmodified text), agreeing with Cargo.toml; dual-licensed with a commercial licence per LICENSING.md, and CONTRIBUTING.md asks contributors for a relicensing grant; no rider"
size: "283,844 lines of Rust in four crates, inline tests included: mwe-core 199,427 (ingest.rs 38,727, rem.rs 19,370), mwe-dashboard 43,431, mwe-mcp-server 14,500; 86 SQL migrations and 29 prompt files"
activity: "739 commits from 6 July to 19 September 2026, all by the one maintainer; version 2.2.0, released 12 September 2026"
tests: "3,000 Rust test attributes, most of them inline beside the code; integration suites in crates/mwe-dashboard/tests and crates/mwe-mcp-server/tests; TypeScript tests for the NanoClaw bridge; CI runs cargo test on Linux, macOS and Windows"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "fact recall, the fresh-capture slot, the due-soon slot and page reads | crates/mwe-core/src/recall.rs:958-961, :856-882, crates/mwe-core/src/fact_index.rs:3413-3424, crates/mwe-core/src/acl.rs:87-117, crates/mwe-mcp-server/src/mcp/tools.rs:480 | the reader's principals from the verified token become a SQL predicate (excluded first, then subject, sender or allow) on find_by_filters, and can_read re-checks every row; pages are redacted per reader by render_for_sender | crates/mwe-core/src/recall.rs:5970 wiki_search_drops_rows_invisible_to_sender"
  negative_eval: "fact recall, scope boundary | crates/mwe-core/src/recall.rs:5970-6006, :6335-6396 | a private and a public fact with identical vectors, searched as a third user: exactly one hit, the public one; a page read returns all three of the reader's facts and not the other user's on the same page. The link-key negative at :4259-4308 has no readable control and would pass on an empty retriever | crates/mwe-core/src/recall.rs:5970 wiki_search_drops_rows_invisible_to_sender"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A fact: one marked span of Markdown prose, {{f=uuid}}...{{/}}, indexed in fact_index with its subject, audience, author, exclusions, type, topics, slot and validity window; pages, identity cards and rules pages are compiled from facts"
  storage: "A workdir: wikis/ holds the Markdown pages and a per-wiki _captures.md journal, engine.db is SQLite holding fact_index, the capture buffer, proposals, receipts and audit tables, with embeddings as BLOBs; one binary serves MCP and the dashboard on one port"
  retrieval: "Per turn: cosine over a local bge-m3 embedding with the reader's ACL in the SQL, a second key from link clauses, validity as a down-rank, then a model navigator that opens pages from seeds and follows wikilinks; FTS5 plus vector over sections for project wikis; a fresh-capture slot and a due-soon slot"
  write: "The consumer sends each raw user message to wiki_ingest_message; a classifier model files facts with subject, audience and validity, a reconciler model closes or supersedes what the turn read, captures wait in a buffer the hourly light dream promotes, and a nightly REM pass dedups, merges and recompiles prose"
  update_delete: "Supersede and closure close the validity window and keep the row; forget tombstones by deleted_at, and forgetting a fact you did not author opens a vote of its readers; a person's erasure hard-deletes their own facts, re-owns what others said about them and keeps only their id"
  scoping: "Per fact: subject, allow list and sender each grant read, and an exclusion list subtracts first; users and groups, a global group, and project wikis governed at wiki level; enforced in SQL and per row on every recall slot, and by per-reader redaction of pages"
  integration: "MCP over HTTP with OAuth or per-device tokens: wiki_ingest_message every turn plus search, read, navigate, forget and events tools; bridges for Claude Code hooks, NanoClaw and Hermes; a dashboard with an agentic chat panel"
  background: "Light dream hourly or at 20 waiting captures; REM daily: proposal sweeps, dedup, merge, completion, contradiction, page judge, refile, dates, then the planner and prose compile; housekeeping prunes audit rows past 90 days"
  trust: "Captures are believed and filed with author kept apart from subject; a claim that contradicts somebody else's identity-card slot is held out of every read until that person answers; closed windows are down-ranked, never hidden, except on the rules channel"
  strengths: "Fact-level read control with exclusion as a fourth term, applied in SQL and re-checked per row; a supersede dated by the successor's stated start; a contested value held out of memory until the person it is about answers; dense committed tests including scope negatives"
  risks: "Proposals are applied only through the dashboard chat's model, gated by its system prompt; no receipt for a plain capture and a tool-call log pruned after 90 days; six model slots required and two to three model calls per turn; one maintainer and a large surface"
---

## 1. Executive Summary

mwe-mcp, the Memory Wiki Engine, is a self-hosted Rust MCP server for a
household or a small team. Every agent the group uses sends each user message
to one tool, and the engine files what was said as facts on Markdown pages.
What is notable is that each fact is governed on its own: who it is about,
who said it, who else may read it and who it is kept from. A page is redacted
per reader before an agent sees it. The weak point is the review surface. A
contested value is held out of memory until the person it concerns answers,
and that answer reaches the engine only through a dashboard chat model whose
gate is its system prompt.

The design treats a memory several people share as a governance problem
rather than an isolation problem. The README says so plainly, and places
itself against per-user partitions: *"the boundaries drawn inside the page
rather than around it"*. Each fact has a validity window beside its record
stamps, and a supersede closes the old window at the date its replacement
began when the replacement states one. No read reconstructs the record axis
as of a date. It is also expensive to run: six model slots are
required, a turn costs two classifier calls and a navigator call, and a
nightly pass rewrites prose.

**Licence.** The contribution terms are the finding: item 3 of
`CONTRIBUTING.md`'s *Licensing of contributions* grants the maintainer *"a
perpetual, worldwide, non-exclusive, royalty-free right to also license your
contribution"* under commercial terms, so a contributor's code may ship in a
proprietary product while the contributor receives the AGPL only. The
repository itself is AGPL-3.0-or-later with the standard 661-line text and
no added terms. `LICENSING.md` states that revisions before the relicensing
were `MIT OR Apache-2.0`.

## 2. Mental Model

A memory is a **fact**: one sentence-sized span of prose, marked
`{{f=<uuid>}}…{{/}}` on a page, whose governance lives in `fact_index`
rather than in the marker. The classifier decides, per fact, its subject, the
audience it was told to, its type, an identity-card slot if it fills one,
and a validity interval. The speaker is recorded as the sender and is never
the same field as the subject (`crates/mwe-core/src/acl.rs:15-21`).

Most facts are believed on arrival. A claim passes through the capture buffer
as `buffered`, is readable at once through the fresh slot, and becomes a
`fact_index` row when the light dream places it on a page. It then stops
being current in one of four ways, stamped in `decay_reason`: `completed`,
`retracted`, `contradicted`, or expiry with no reason
(`crates/mwe-core/src/fact_index.rs:620-637`). A closed fact stays on the
page and in recall, down-ranked, because *"the deviant/stale fact is often
the gold"* (`migrations/0033_fact_index_validity.sql`). A forgotten fact gets
`deleted_at` and leaves the page.

**One kind of claim is not believed.** When a turn states a different value
for a slot on somebody else's identity card, and the speaker has no standing
to rewrite that card, the engine parks the claim with status `held` and asks
the card's owner (`crates/mwe-core/src/capture_buffer.rs:455-485`). Nothing
reads a held row. *Keep*, or silence until the question times out, deletes
it; *retire* or *both* releases it into the queue
(`crates/mwe-core/src/proposals.rs:1554-1656`). A speaker who may read the
stored value is asked first, on the turn, to keep it or replace it, and
*replace* opens the same question to the owner when the speaker may not
rewrite that card (`crates/mwe-core/src/ingest.rs:68-78`,
`migrations/0078_fact_slot.sql`).

**`trust_state` is withheld.** `held` is a status on a capture-buffer row
before any fact exists, and it covers this one conflict shape; nothing on
`fact_index` carries a state that reads honour. It is resolved by the card's
owner, or an admin with reveal on, through the dashboard chat model's
`structure_proposal_apply` tool, or by the question timing out
(`crates/mwe-core/src/proposals.rs:957-996`,
`crates/mwe-dashboard/src/agentic.rs:1117-1150`).

```mermaid
%% caption: A fact is filed with subject, audience and window; a value contradicting somebody else's card is held out of every read until that person answers, through a chat model
flowchart TD
  turn["wiki_ingest_message<br/>sender from the token"]
  turn --> cls["Classifier model:<br/>subject, audience,<br/>slot, valid_from"]
  cls --> vet{"Another value on<br/>someone's card slot?"}
  vet -->|"no"| buf["capture_buffer<br/>status buffered"]
  vet -->|"speaker may<br/>rewrite it"| sup["Supersede: old valid_to<br/>= new valid_from"]
  vet -->|"speaker may not"| held["capture_buffer<br/>status held<br/>read by nothing"]
  sup --> buf
  held --> prop["slot_conflict proposal<br/>to the card's owner"]
  prop --> chat["Dashboard chat model<br/>holds the apply tool;<br/>gate is its prompt"]
  chat -->|"keep or timeout"| gone["held row deleted"]
  chat -->|"retire or both"| buf
  buf --> light["Light dream: hourly<br/>or 20 waiting"]
  light --> fi["fact_index row:<br/>subject, allow, sender,<br/>excluded, window"]
  fi --> rd["Recall: ACL in SQL,<br/>then can_read per row"]
  rd --> ctx["Context block:<br/>closed windows<br/>down-ranked"]
```

## 3. Architecture

One Rust workspace builds one binary, `mwe-mcp`, serving the MCP endpoint and
an HTML dashboard on one port, 8742 by default. `mwe-core` holds the engine,
`mwe-mcp-server` the MCP transport, OAuth and schedulers, `mwe-dashboard` the
web console with its agentic chat, and `mwe-mcp-tray` a tray icon.

State is one workdir. `wikis/` holds the Markdown pages, and a per-wiki
`_captures.md` journal is the durable copy of the buffer
(`migrations/0031_capture_buffer.sql`). `engine.db` is SQLite, vendored, with
86 migrations: `fact_index` with embeddings as BLOBs, the buffer, proposals and
their votes, receipts, recall traces, tokens and users. Embeddings run locally
through a bundled Candle build of bge-m3. Generation goes to any of five
backends per slot, Anthropic and Ollama among them.

Three schedulers run in-process: the light dream every 3,600 seconds or at 20
waiting captures, REM every 86,400 seconds, and housekeeping
(`crates/mwe-core/src/config.rs:1698-1712`). Project wikis, written by a
"smart" consumer through `wiki_admin_push`, are a second kind of store, indexed
as sections with FTS5 and governed per wiki rather than per fact.

### Deployment and ergonomics

Nothing besides the binary and a model provider has to run. An all-local
profile on Ollama keeps everything on the machine. All six slots must be
filled before memory works, so storing anything needs a model, local or
hosted. Install is a shell script or a release zip, then a browser setup
wizard. The pages are readable Markdown, but they are compiled output: a
correction is a margin comment the night applies, not an edit. Export writes
self-describing pages with the governance inline, and
`crates/mwe-core/src/export.rs:11-13` states that no importer exists.

## 4. Essential Implementation Paths

- **Per-turn entry.** `call_wiki_ingest_message` refuses a `sender_id` that
  differs from the token's (`crates/mwe-mcp-server/src/mcp/tools.rs:474-482`)
  and calls `wiki_ingest_message` (`crates/mwe-core/src/ingest.rs:12735`). The
  module header lists eight steps, with two `ingest`-slot model calls, the
  classifier and the reconciler (`crates/mwe-core/src/ingest.rs:9-45`).
- **Capture.** The classifier's extractions become `CaptureRequest`s with
  validity normalised by `normalize_capture_bound`
  (`crates/mwe-core/src/ingest.rs:3509-3510`, `:7817-7829`), then
  `capture_buffer::buffer_capture*` (`crates/mwe-core/src/capture_buffer.rs:389-450`).
- **Slot conflict.** `vet_slot_conflict` (`crates/mwe-core/src/ingest.rs:11491`)
  detects it; `emit_slot_conflict` and `park_capture` open the question and
  hold the claim (`:6092-6125`).
- **Promotion.** `dream_light::screen_queue` dedups by jaccard 6-gram,
  `materialise` inserts into `fact_index` and applies supersede hints
  (`crates/mwe-core/src/dream_light.rs:174`, `:268`).
- **Recall.** `search_inner` (`crates/mwe-core/src/recall.rs:932-1021`), the
  fresh slot (`:2446`), the due-soon slot (`:2555`), and the navigator
  (`crates/mwe-core/src/recall_nav.rs:229`, `:1053`).
- **Supersede and closure.** `fact_index::mark_superseded`
  (`crates/mwe-core/src/fact_index.rs:674-730`) and `close_validity` (`:1029`).
- **Proposals.** `apply_proposal` checks the addressee and dispatches by kind
  (`crates/mwe-core/src/proposals.rs:957-996`); the only non-test caller in
  the dashboard is the chat tool `dispatch_proposal_apply`
  (`crates/mwe-dashboard/src/agentic.rs:1117-1150`).
- **Nightly.** `rem::run_cycle` orders the sub-jobs; `compiler::compile_dirty_pages`
  rewrites prose (`crates/mwe-core/src/compiler.rs:272`).
- **Erasure.** `gdpr::forget_user` and `fact_index::erase`
  (`crates/mwe-core/src/fact_index.rs:1655-1680`).

## 5. Memory Data Model

`fact_index` began as one row per marked region with `owner_id`, `allow_ids`,
`sender_id`, `created_at`, `updated_at`, `superseded_at`, `superseded_by`,
`deleted_at` and `deleted_reason` (`migrations/0001_fact_index.sql`).
Migrations add `valid_from`, `valid_to` and `decay_reason` (0033),
`successor_fact_id` for a closed fact still on the page (0056), `slot` and
`slot_value` (0078, 0079), the rename of owner to subject (0070), and
`excluded_ids` (0086).

**`bitemporal` is withheld.** Valid time is stored apart from record time,
and the ingest classifier supplies `valid_from` from the message against its
`occurred_at`, leaving an unparseable bound open
(`crates/mwe-core/src/ingest.rs:3509-3510`, `:7811-7829`).
`mark_superseded` closes the old window at the successor's `valid_from`, and
when the successor has none, which its own comment says is common, at the
instant the caller passes (`crates/mwe-core/src/fact_index.rs:674-730`). The
dashboard chat's `wiki_supersede` copies the old fact's `valid_from` onto the
successor and passes `Utc::now()`, so its closures land on the wall clock
or on the fact's own start (`crates/mwe-dashboard/src/agentic.rs:1534`,
`:1634`).

The reads fall short on both axes. `wiki_search` accepts `scope.valid_at`
for *"what was true on June 4th?"*
(`crates/mwe-mcp-server/src/mcp/tools.rs:1112-1157`), but
`find_by_filters` keeps `superseded_at IS NULL AND deleted_at IS NULL` unless
`include_inactive` is set, which that tool never sets. A fact superseded
after the date is dropped from the answer about the date
(`crates/mwe-core/src/fact_index.rs:2850-2852`, `:2887-2895`). On record
time, the only date filter is `created_before`, with no comparison against
`superseded_at` (`:2873-2876`).

**Read access has four terms.** Subject, audience and sender each grant;
`excluded` subtracts first, so *"a fact ABOUT the parents is readable by
every parent"* no longer defeats a wish that one of them not know it
(`crates/mwe-core/src/acl.rs:87-117`,
`migrations/0086_an_exclusion_is_the_fourth_term_of_a_permission.sql`).
`is_admin` does not bypass the check; the admin's widening lens is a separate,
explicit reveal mode.

The capture buffer mirrors the fact columns and adds `status`
(`buffered`, `promoted`, `skipped_dup`, `held`). `structure_proposals` carries
both open questions (`slot_conflict`, `fact_forget`, `card_retype`,
`dedup_merge`) and born-applied receipts of what the engine did on its own
(`page_create`, `rail_add`, `page_judged`, comment refusals)
(`crates/mwe-core/src/proposals.rs:57-140`). `disclosure_audit` logs every ACL
change made from a conversation, with the before and after read sets and a
`widening` flag (`migrations/0043_disclosure_audit.sql`).

## 6. Retrieval Mechanics

Fact recall embeds the query, puts the reader's principals into the SQL as a
predicate, scores by cosine, takes the better of the fact's own score and a
link-clause key, and multiplies by validity and subject coverage
(`crates/mwe-core/src/recall.rs:932-1060`). The row check `row_visible_to`
runs again on every candidate; the comment calls the SQL a narrowing
optimisation and the row check the authority (`:944-957`).

The navigator then opens pages. Seeds come from the flat hits, page
descriptions, topic cards and host-supplied situational strings, with no model
call; a navigator model reads pages rendered for the reader and follows
wikilinks (`crates/mwe-core/src/recall_nav.rs:1-60`). Card metadata is built
only from default-visibility facts, so a restricted fact's topic cannot open
a door. Project wikis are searched by FTS5 and vector over sections, fused by
lexical rank (`crates/mwe-core/src/recall.rs:1380-1395`).

Every section of the context block is bounded by a character budget: rules
1,500, sender identity 2,500, recent window 1,200, project docs 3,000
(`crates/mwe-core/src/ingest.rs:782-832`). Behaviour
rules are the one channel that filters on validity, so a retracted rule stops
steering (`crates/mwe-core/src/fact_index.rs:2997-3001`).

## 7. Write Mechanics

Writes are hot-path and model-driven. The agent sends the raw message; the
classifier returns intent and a plan in one JSON object; capture and dedup are
deterministic. A fact the speaker may rewrite is superseded in the same turn;
a forget of one's own fact tombstones it; a forget of a fact someone else
said opens a vote of its readers in which silence consents
(`crates/mwe-core/src/proposals.rs:65-71`). ACL changes said in conversation
apply at once and leave a `disclosure_audit` row
(`crates/mwe-core/src/capture.rs:597`, `:730`).

The classifier may not overwrite a stated slot. `normalize_capture_bound`
refuses to substitute the turn's instant for an unparsed date: *"not the
turn's own instant, which would fabricate a start/expiry the user never
stated"* (`crates/mwe-core/src/ingest.rs:7811-7816`).

### Operational cost

The turn blocks on two `ingest`-slot calls and, when configured, a navigator
call. A capture is recallable on the next turn through the fresh slot, before
promotion; promotion follows within the hour. REM runs daily: its sweeps
read the fact set, the compile rewrites pages marked dirty, and its
confirmers memoise negative verdicts by a hash of model, prompt and content
so settled questions are not re-bought (`migrations/0064_rem_verdicts.sql`).
Injection per turn is bounded per section; where the block sits in the
prompt, and so what a provider's prefix cache keeps, is the consumer's
choice.

## 8. Agent Integration

The MCP surface is fixed in `dispatch`
(`crates/mwe-mcp-server/src/mcp/mod.rs:265-365`): `wiki_ingest_message`,
`wiki_search`, `wiki_read`, `wiki_navigate`, `wiki_forget`,
`wiki_forget_bulk`, `events_poll` and `events_ack`, the `wiki_admin_*` family
for project wikis, skill fetches, and two smart-consumer primitives. Every
call passes a rate limiter and a read-only guard and is logged to
`tool_executions` with a hash of its arguments. No proposal verb is on it, and
a test asserts the name is refused
(`crates/mwe-mcp-server/tests/dispatcher.rs:587-598`).

Bridges ship for Claude Code (OAuth plus a SessionStart hook), NanoClaw and
Hermes, and skills are compiled into the binary. The agent's job is narrow:
send the message, render the returned context and draft. Moving to another
agent means implementing the per-turn contract in `INTEGRATING.md`.

## 9. Reliability, Safety, and Trust

**Scope is the strongest part.** The same predicate is written once in SQL
and once in Rust, `READABLE_BY_BINDS` names the bind count so the two cannot
drift silently, and a test checks that the predicate admits every axis the row
check admits (`crates/mwe-core/src/fact_index.rs:3393-3424`,
`crates/mwe-core/src/recall.rs:6017`). The sender comes from the verified
token. Proposals are scoped to their addressee, and the dashboard module
states that this scope is the only thing between two people's rows
(`crates/mwe-dashboard/src/routes/proposals.rs:44-50`).

**The review surface ends in a model.** `apply_proposal` admits only the
addressee or an admin with reveal on. But the dashboard has no form that
calls it: acting on one *"is the chat"*
(`crates/mwe-dashboard/src/routes/proposals.rs:19-24`). The chat's model
holds `structure_proposal_apply` and `structure_proposal_vote`, and the
module says the gate is *"the operator's authorship of the prompt, not a
whitelist veto"* (`crates/mwe-dashboard/src/agentic.rs:19-23`).
`open_in_chat` runs that model on a primer, with write tools available, before
the person types; the primer's *"Apply nothing … in this turn"* is prose
(`crates/mwe-dashboard/src/routes/proposals.rs:365-375`).

**Mutation history is partial.** Structural changes, page judgements, ACL
changes and validity edits leave receipts. A plain capture leaves only its
`tool_executions` row, which holds an argument hash and is deleted after
`retention.audit_days`, 90 by default
(`crates/mwe-core/src/audit.rs:13-16`,
`crates/mwe-core/src/housekeeping.rs:164`). Erasure removes rows outright by
design (`crates/mwe-core/src/gdpr.rs:10-14`), and keeps only the spent id in
`forgotten_user_ids`.

Prompt injection reaches the store the way it reaches any extractor: a
message is classified and believed. What contains it is the governance. A
fact lands with the speaker as sender, cannot change a slot on another
person's card, and an audience change said in conversation leaves a
`disclosure_audit` row flagged when it widens.

## 10. Tests, Evals, and Benchmarks

The repository commits 3,000 Rust test attributes, most inline. CI runs
`cargo test --workspace --all-targets` on three platforms
(`.github/workflows/ci.yml:64`). I ran none of them.

The scope negatives are populated. `wiki_search_drops_rows_invisible_to_sender`
seeds a private and a public fact with the same vector and asserts one hit,
the public one (`crates/mwe-core/src/recall.rs:5970-6006`).
`facts_on_pages_returns_the_whole_page_and_only_what_the_reader_may_see`
asserts three hits and none of the other user's
(`:6335-6396`). One link-key test asserts an empty result with no readable
control in the fixture, so it would also pass on a retriever returning
nothing (`:4259-4308`).

The supersede-dating rule has a direct test
(`crates/mwe-core/src/fact_index.rs:6510-6551`), as does the held path end
to end (`crates/mwe-core/src/ingest.rs:30694-30740`). Retrieval quality is
measured by example binaries over a replay corpus (`crates/mwe-core/examples/`)
and a dogfood script in `tests/dogfood-standard/`; no result file is
committed. No paper is cited.

## 11. For Your Own Build

### Steal

- **Keep subject, author and audience as three columns, plus a deny list
  checked first.** A fact about a group is readable by its members by
  default; an exclusion is the only way to honour "don't tell her".
- **Write the ACL as one SQL predicate and one row function, and test that
  they agree.** The predicate saves vector reads; the row check stays the
  authority.
- **Close a superseded window at the successor's start, and fall back to the
  correction's instant, never the wall clock.** Replays then date history
  correctly. Pair it with an as-of read that also includes rows retired after
  the date.
- **Hold a contested value out of every read until the person it is about
  answers**, and make the default answer *keep*.
- **Memoise negative verdicts of background judges by a content hash**, so
  the budget goes to unasked questions.

### Avoid

- **An approval that exists only as a chat model's tool.** Put a deterministic
  route beside it that a person reaches without a model in the loop.
- **An as-of query that keeps the active-only predicate.** A dated read must
  include rows superseded after the date, or it answers about the date with
  today's set.
- **Leaving creation out of the receipts.** A log of what the engine changed
  on its own is not a record of why memory holds a fact.

### Fit

This suits a household or a small team that wants one memory several people
legitimately share, is willing to run a server, and will pay for six model
slots or run them on local hardware. It is not built for many mutually
invisible end users, and the README says to use something else for that. It
is a large codebase with one maintainer and dense design comments. Adopting it
means adopting its governance model whole, because the pages are compiled
output rather than an editable store. Anyone needing an auditable change log
of every fact, or a review queue with no model in it, should plan to add one.

## 12. Open Questions

- Will the proposal surface gain a form route that applies an answer without
  the chat model, for deployments that do not want a model holding the verb?
- Is a capture receipt planned, so that the creation of a fact is as visible
  as its retirement?
- What do the replay-corpus examples report for recall, and on which commit?
- How does the fresh slot behave when other users' captures fill its
  newest-first scan window?

## Appendix: File Index

- **Storage and schema:** `migrations/0001_fact_index.sql`,
  `0031_capture_buffer.sql`, `0033_fact_index_validity.sql`,
  `0043_disclosure_audit.sql`, `0064_rem_verdicts.sql`,
  `0086_an_exclusion_is_the_fourth_term_of_a_permission.sql`;
  `crates/mwe-core/src/fact_index.rs`, `capture_buffer.rs`.
- **Write path:** `crates/mwe-core/src/ingest.rs`, `capture.rs`,
  `dream_light.rs`.
- **Retrieval:** `crates/mwe-core/src/recall.rs`, `recall_nav.rs`, `acl.rs`,
  `render.rs`, `sections.rs`.
- **Background:** `crates/mwe-core/src/rem.rs`, `compiler.rs`, `planner.rs`,
  `housekeeping.rs`.
- **Review and governance:** `crates/mwe-core/src/proposals.rs`, `votes.rs`,
  `gdpr.rs`; `crates/mwe-dashboard/src/agentic.rs`,
  `routes/proposals.rs`, `prompts/agentic-chat-panel.md`.
- **MCP:** `crates/mwe-mcp-server/src/mcp/mod.rs`, `tools.rs`.
- **Tests:** inline modules in the files above;
  `crates/mwe-mcp-server/tests/dispatcher.rs`,
  `crates/mwe-dashboard/tests/`.

### Recorded searches

Run from the tree root at the pinned revision with `git grep`.

- `git grep -n 'apply_proposal(' -- crates/mwe-dashboard crates/mwe-mcp-server` — `crates/mwe-dashboard/src/agentic.rs:1128` only; the dashboard's apply route is the chat tool.
- `git grep -n 'cast_vote' -- crates/mwe-dashboard crates/mwe-mcp-server` — the chat tool at `agentic.rs:2371` and comments; control `git grep -c 'cast_vote' -- crates/mwe-core/src/votes.rs` matches.
- `git grep -n -E 'proposals::|disclosure_audit::|INSERT INTO structure_proposals' -- crates/mwe-core/src/capture.rs crates/mwe-core/src/capture_buffer.rs crates/mwe-core/src/dream_light.rs` — `capture.rs:597` and `:730`, both `disclosure_audit::record` for ACL changes; no receipt on the capture or promotion path.
- `git grep -n -i -E 'tombstone|rejected' -- 'migrations/*.sql'` — an archive-proposal status, comments on `superseded_at`, and `forgotten_user_ids`, which keys a spent user id; no table keyed on a rejected value.
- `git grep -n 'FROM capture_buffer' -- 'crates/*/src/*.rs' 'crates/*/src/**/*.rs'` — every read that returns rows to recall or promotion filters `status = 'buffered'`; the unfiltered reads are by id, the erasure sweep and a hash map in `rem.rs:7838`.
- `git grep -n -E 'superseded_at (<|>)|deleted_at (<|>)' -- crates` — a doc comment on the contradiction sweep's `superseded_at >= since` (`fact_index.rs:2516`) and the trash sweep (`housekeeping.rs:242`); no as-of read on record time.
- `git grep -n -E 'valid_at: (Some|valid_at)' -- 'crates/*/src/*.rs' 'crates/*/src/**/*.rs'` — two test fixtures in `recall.rs`; the live caller is `wiki_search`, which passes it by shorthand at `tools.rs:1155`.
- `git grep -n -i -E 'arxiv|bibtex|@article|@misc|doi\.org'` — no match; control `git grep -c -i 'citation' -- CHANGELOG.md` matches.

## History

**2026-12-15** — [`a06b98aed02e687b3848a6fed6a97d3bb339212c`](https://github.com/Fr4nZ82/mwe-mcp/commit/a06b98aed02e687b3848a6fed6a97d3bb339212c) — first report, at a06b98a (an ingest fix to the permissions verb, dated 19 September 2026, after the 2.2.0 release). Two marks: `scope_enforced`, `negative_eval`. `human_review` is withheld because the apply verb sits on the dashboard chat model ([section 9](#9-reliability-safety-and-trust)); `trust_state` because `held` is a staging status on the capture buffer, not on stored facts ([section 2](#2-mental-model)); `bitemporal` because the dated read drops superseded rows and no read is as-of on record time ([section 5](#5-memory-data-model)). Screened before reading: `server.json` and `CLAUDE.md` are data, no auto-run surface. Read only; nothing installed, built or run.

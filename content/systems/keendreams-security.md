---
title: "KeenDreams Security Memory"
eyebrow: "Security triage decisions as evidence-cited facts, proposed over MCP and trusted only in a browser, where a rejection is a row the next assertion walks past"
description: "A self-hosted Cloudflare Worker storing security findings as evidence-cited facts that only a signed-in browser reviewer can trust, one Durable Object per client."
root: ../..
page_kind: system
source_name: "Agent9AI/keendreams-security"
source_url: https://github.com/Agent9AI/keendreams-security
archive_name: "Agent9AI--keendreams-security"
revision: 213ff156027851b60cc01769309221dfcdfec130
revision_url: https://github.com/Agent9AI/keendreams-security/commit/213ff156027851b60cc01769309221dfcdfec130
analyzed_at: 2026-12-19
licence: "MIT in LICENSE and worker/LICENSE, agreeing with worker/package.json; the two web fonts under docs/brand/fonts carry their OFL texts; no rider"
size: "5,533 lines of TypeScript in 46 files under worker/src, beside a 15,556-line generated worker-configuration.d.ts; 4,002 lines of tests under worker/tests, 3,481 of them in 26 test files"
activity: "89 commits from 15 September to 24 October 2026, 66 by Terry Richards, 16 as Agent9.dev and 7 by dependabot; version 0.1.0, tagged v0.1.0 on 10 October 2026, 12 commits before the pin"
tests: "244 vitest cases and one it.each over nine rows in 26 files, run in the Cloudflare Workers pool with local bindings and fake search backends by ci.yml on every push and pull request; one opt-in live file needs a real account; the README says 238 tests and verification.md says 249"
capabilities: "trust_state, bitemporal, scope_enforced, audit_log, human_review, negative_eval"
capability_evidence:
  trust_state: "fact status on recall, find_facts, get_entity and explore_graph | worker/src/memory/factView.ts:16-17 | facts.status is proposed, trusted, rejected or superseded; CURRENT_AT admits a trusted row, or one superseded after the as-of time, and recall, find_facts and get_entity apply it by default while explore_graph reads trusted rows only | worker/tests/recall.test.ts:28-43"
  bitemporal: "fact validity against decision time | worker/src/memory/factView.ts:16-17 | valid_from and valid_to are world time set through assert_fact, recorded_at, confirmed_at and superseded_at are system time; supersession closes a fact by status and superseded_at and never edits valid_to; as_of filters on both axes | worker/tests/queries.test.ts:67-97; worker/tests/facts.test.ts:202-214"
  scope_enforced: "Vectorize leg of recall | worker/src/search/backend.ts:124-131 | every vector is upserted under the client slug stored in the Durable Object's memory_meta, and recall queries the one shared keendreams-memory index with that namespace; the SQL store is a physical partition, one Durable Object per client | worker/tests/recall.test.ts:79-107; worker/tests/vector-queue.test.ts:111-127"
  audit_log: "audit_log in each client and registry database | worker/src/memory/audit.ts:4-17 | triggers abort UPDATE and DELETE and each row hashes the previous; episode.record, fact.assert, fact.corroborate, fact.confirm, fact.reject and audit.rollback append in the transaction that makes the change | worker/tests/audit.test.ts:68-86; worker/tests/facts.test.ts:216-222"
  human_review: "browser review queue | worker/src/web/review.ts:177-199 | confirm and reject run only on a CSRF-checked POST from an Access-signed session whose Registry role is reviewer or admin; the nine MCP tools carry no review verb, and the only other route to trusted is an origin the Worker derives from an allowlist only the admin page writes | worker/tests/mcp-tools.test.ts:21-33; worker/tests/trust.test.ts:18-31"
  negative_eval: "proposed, superseded, expired and other-client facts on recall and find_facts | worker/tests/recall.test.ts:28-43 | a proposed fact that matches the query must be absent from default recall and present once confirmed; a superseded HAS_VULN must be absent at a later as_of and present at an earlier one; an expired accepted risk must be absent; another client's proposal must be absent beside the owner's | same; worker/tests/queries.test.ts:67-97; worker/tests/mcp-tools.test.ts:157-183"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A subject, predicate, object fact over typed entity keys from a closed list of seven security predicates, which must cite a stored episode of redacted raw evidence such as scan output, a ticket or an analyst note"
  storage: "One SQLite Durable Object per client holding episodes, entities, facts, fact_evidence, an FTS5 table, a hash-chained audit_log, a vector queue and write counters; a Registry Durable Object for mode, members, allowlist and limits; one shared Vectorize index with a namespace per client"
  retrieval: "FTS5 BM25 over the OR of quoted query terms and Vectorize cosine over bge-base-en-v1.5 vectors, fused by RRF with k 60; hits on episodes and entities map to the facts they support, then a SQL trust and validity filter, a limit of 10 and one hop of trusted neighbours; exact lookups and a three-hop graph walk beside it"
  write: "No model on the default path. An agent calls record_episode, which redacts tokens and flags instruction-like text, then assert_fact citing the episode; the optional suggest_facts runs the deployment's Workers AI model over one episode and stores each result as a proposal"
  update_delete: "No delete verb. A reviewer confirms or rejects a proposal in the browser; a newly trusted fact closes trusted facts on its closing predicates for the same pair; an admin rollback returns every later decision to proposed and reopens what they closed"
  scoping: "Single mode puts every signed-in user in one default client; multi mode requires a client slug the Registry checks against membership; each client is its own Durable Object and Vectorize namespace, with no client key on a row"
  integration: "Streamable HTTP MCP server with nine tools behind an OAuth provider whose sign-in hops to Cloudflare Access; a browser review queue and admin page; a Claude Code skill for Tenable Hexa triage"
  background: "A Durable Object alarm drains the vector queue one second after a write, 20 items per run, with backoff and five attempts; no consolidation or summarisation"
  trust: "Proposed until a reviewer confirms in a browser, or trusted at once when the asserting identity, its OAuth client and the episode's declared source match an admin allowlist entry; rejected and proposed facts are withheld from default reads; results carry an UNCONFIRMED or TRUSTED label"
  strengths: "A trust gate the agent cannot reach, enforced by the Worker rather than by prose; every fact tied to an evidence episode; validity time kept apart from decision time with as_of reads; a hash-chained audit log the database refuses to rewrite"
  risks: "A rejection is keyed on the fact row, so the same triple asserted again is a fresh proposal and an allowlisted sync trusts it over the rejection; nothing deletes an episode, a fact or a vector; a rollback rewrites decision times so as_of answers forget the reverted trust"
---

## 1. Executive Summary

KeenDreams Security Memory is a memory server for security agents and analysts
that a team deploys as one Cloudflare Worker in its own account. Agents record
raw evidence as redacted episodes and assert triage decisions, such as
`asset:web-prod-03 ACCEPTED_RISK cve:CVE-2026-1234`, as facts that must cite an
episode. The notable part is that the agent cannot raise trust. MCP writes and
model suggestions start `proposed`, and only a reviewer in a signed-in browser
session confirms one. The only other way to `trusted` is an origin the Worker
derives from an admin-set allowlist
(`worker/src/policy/trust.ts:11-18`, `worker/src/mcp/context.ts:59-78`). The
weak part is that a rejection is a row and not a value. The same triple asserted
again becomes a new proposal, and an allowlisted sync writes it straight to
`trusted` over the reviewer's decision (`worker/src/memory/facts.ts:126-138`).
Nothing in the tree deletes an episode, a fact or a vector.

Six marks: `trust_state`, `bitemporal`, `scope_enforced`, `audit_log`,
`human_review` and `negative_eval`. `tombstone` is withheld, for the reason
above ([section 9](#9-reliability-safety-and-trust)). The scope mark rests on
the Vectorize namespace. The SQL store is a physical partition, one Durable
Object per client, which is the stronger boundary and earns no mark on its own.

Retrieval fuses FTS5 BM25 with Vectorize cosine over Workers AI embeddings by
reciprocal rank, then applies trust and validity in SQL, so the vector leg
never decides what is believed. No paper is cited. The repository carries
dated, sanitised records of live checks against Tenable Hexa and Cloudflare,
which were not re-run for this report.

**Licence.** MIT, in `LICENSE` and again in `worker/LICENSE`, both *"Copyright
(c) 2026 Agent9.dev"*, agreeing with `"license": "MIT"` at
`worker/package.json:6`. No rider and no clause about analysis or training. The
two web fonts under `docs/brand/fonts` ship with their SIL Open Font Licence
texts. Nothing in the tree narrows the grant.

## 2. Mental Model

There are three kinds of record. An **episode** is raw evidence as it arrived,
redacted and stored once per distinct text
(`worker/src/memory/episodes.ts:53-75`). An **entity** is a canonical key such
as `asset:web-prod-03` or `cve:CVE-2026-1234`, from ten fixed kinds with a
normaliser each (`worker/src/memory/keys.ts:3-14`, `:67-86`). A **fact** joins
two entities with one of seven predicates and cites one episode as its evidence
(`worker/src/policy/predicates.ts:4-12`, `worker/src/memory/schema.ts:30-53`).
Only facts carry belief. An episode is a quotation and never becomes true or
false.

A fact holds one of four states (`worker/src/memory/schema.ts:37`):

- **`proposed`**: asserted over MCP, suggested by a model, or asserted by a
  non-allowlisted identity. Withheld from every default read.
- **`trusted`**: confirmed by a reviewer, or asserted by an allowlisted identity
  citing its own episode from the allowlisted source
  (`worker/src/memory/facts.ts:56-71`, `:123`).
- **`rejected`**: refused by a reviewer, with an optional reason in the audit
  row (`worker/src/memory/review.ts:44-67`).
- **`superseded`**: a trusted fact closed by a later trusted fact on the same
  subject and object whose predicate lists it as closed, for example
  `REMEDIATED` closing `HAS_VULN` (`worker/src/policy/predicates.ts:44-52`,
  `worker/src/memory/facts.ts:25-54`).

Validity is separate from state. `valid_from` and `valid_to` are when the fact
holds in the world, and `ACCEPTED_RISK` must carry a `valid_to` and a reason
(`worker/src/policy/predicates.ts:48`). A trusted accepted risk whose expiry
passes drops out of current reads with its status unchanged
(`worker/tests/queries.test.ts:82-97`). Supersession sets `status` and
`superseded_at` and never edits `valid_to`, so the old window stays readable
(`worker/src/memory/facts.ts:24`, `:44-52`).

Nothing dies. There is no delete. An admin rollback to an audit sequence number
returns every later decision to `proposed` and reopens the facts those
decisions superseded (`worker/src/memory/review.ts:73-116`).

```mermaid
%% caption: A fact's trust is set by the Worker, raised only in a browser, and rejected on its row, so the same triple asserted again starts over
flowchart TD
  ep["record_episode:<br/>redacted evidence,<br/>one row per text"]
  ep --> af["assert_fact or<br/>suggest_facts cites<br/>the episode id"]
  af --> org{"origin chosen<br/>by the Worker"}
  org -->|"mcp or<br/>ai_suggestion"| prop["proposed"]
  org -->|"identity and source<br/>on admin allowlist"| trust["trusted"]
  prop -->|"reviewer in browser:<br/>Confirm"| trust
  prop -->|"reviewer in browser:<br/>Reject"| rej["rejected row"]
  trust -->|"later trusted fact<br/>on a closing predicate"| sup["superseded,<br/>valid_to untouched"]
  trust --> read["recall, find_facts,<br/>get_entity: CURRENT_AT"]
  sup -->|"only as_of before<br/>superseded_at"| read
  rej -.->|"same triple asserted<br/>again: lookup skips it"| again["new proposed row,<br/>or trusted if allowlisted"]
  rb["admin rollback<br/>to an audit seq"] -.->|"later decisions<br/>back to proposed"| prop
```

## 3. Architecture

**Processes.** One Worker. `worker.ts` builds an `OAuthProvider` per origin,
routes `/mcp` to the MCP handler and everything else to an auth handler that
serves consent, the Cloudflare Access hop, the callback, `/review` and `/admin`
(`worker/src/worker.ts:21-36`, `worker/src/auth/handler.ts:92-266`). Access
tokens live an hour and refresh tokens 30 days
(`worker/src/worker.ts:33-34`).

**Stores.** `ClientMemory` is a SQLite Durable Object addressed as
`client:<slug>`, one per client (`worker/src/memory/ClientMemory.ts:55-67`,
`worker/src/mcp/context.ts:49`). `Registry` is a single Durable Object named
`registry` holding mode, clients, members, the source allowlist and write
limits (`worker/src/registry/registry.ts:29-43`,
`worker/src/registry/schema.ts:4-32`). Workers KV holds OAuth grants and
one-time sign-in state with a ten-minute expiry
(`worker/src/auth/onceStore.ts:3-14`). One Vectorize index,
`keendreams-memory`, serves every client (`worker/wrangler.jsonc:8-16`).

**Models.** Workers AI runs `@cf/baai/bge-base-en-v1.5` for 768-dimension
embeddings and, for `suggest_facts`, `@cf/meta/llama-3.3-70b-instruct-fp8-fast`
unless `SUGGEST_MODEL` names another or `off`
(`worker/src/search/backend.ts:3-7`, `:74-80`).

**Background.** A write schedules a Durable Object alarm one second out. The
alarm embeds up to 20 queued items, upserts them under the client's namespace
and reschedules while work remains (`worker/src/memory/ClientMemory.ts:51-53`,
`:243-291`). Failures back off from ten seconds to ten minutes and stop after
five attempts (`worker/src/search/queue.ts:1`, `:43-46`, `:89-100`).

### Deployment and ergonomics

A deployer needs a Cloudflare account with Workers, Durable Objects, KV,
Vectorize and Workers AI, and a Cloudflare One Access for SaaS application for
sign-in; `worker/package.json` declares the bindings and secrets. No third-party
API key is needed to store anything, and the Worker runs only on Cloudflare's
runtime. `npm run demo` starts `wrangler dev` with `DEMO_MODE` on
(`worker/package.json:13`), which signs a stand-in reviewer in only when the
request host is `localhost` or `127.0.0.1` (`worker/src/web/demo.ts:38-41`).
Without the AI and Vectorize bindings the backend is null, recall answers
keyword-only, and the vector queue is never drained
(`worker/src/memory/ClientMemory.ts:255-260`,
`worker/tests/vector-queue.test.ts:142-149`). The store is a Durable Object
database, not a file a person opens by hand. Nothing was deployed for this
report.

## 4. Essential Implementation Paths

**Capture.** `record_episode` resolves the client, then calls
`ClientMemory.recordEpisode` inside one storage transaction
(`worker/src/mcp/tools.ts:32-63`, `worker/src/memory/ClientMemory.ts:69-81`).
`recordEpisode` checks size against 4 MiB, counts one write against the
principal's per-minute limit, redacts, flags, hashes the redacted text and
returns an existing parent episode with the same hash without writing. A new one
is split into 87,000-character parts, each indexed in FTS5 and queued for
embedding, with one `episode.record` audit row
(`worker/src/memory/episodes.ts:14-16`, `:33-126`).

**Assertion.** `assert_fact` asks `originForEvidence` for the origin. The
episode's recorder must be the caller, by email and OAuth client id, and the
Registry must hold an allowlist row for that client, identity, OAuth client and
the episode's declared source (`worker/src/mcp/context.ts:59-78`,
`worker/src/registry/store.ts:280-294`). `assertFact` parses both keys and the
predicate, checks the shape rules and requires the evidence to be a parent
episode. It then either corroborates an open fact with the same triple and
`valid_to`, or inserts a new `proposed` row and promotes it when the origin is
`allowlisted_source` (`worker/src/memory/facts.ts:87-219`).

**Extraction.** `suggest_facts` reads one episode's text, sends it inside an
`<episode>` block to the suggestion model with a JSON schema, keeps at most ten
well-shaped results and asserts each as `ai_suggestion`, which is always
`proposed` (`worker/src/memory/ClientMemory.ts:147-186`,
`worker/src/search/suggest.ts:48-88`). A malformed result is counted and
dropped; a rate limit aborts the call.

**Retrieval.** `recall` runs FTS5 and, when a backend exists, embeds the query
and queries Vectorize in the client's namespace. It fuses both by RRF, maps item
ids to facts and filters by status and validity in one SQL statement
(`worker/src/search/recall.ts:157-220`). `find_facts`, `get_entity`,
`explore_graph`, `fact_history` and `list_proposals` are exact SQL reads
(`worker/src/memory/queries.ts:25-277`).

**Review and correction.** `/review` lists up to 50 proposals with a
320-character evidence quote and posts Confirm or Reject
(`worker/src/web/review.ts:14-15`, `:145-234`). `confirmFact` appends
`fact.confirm`, then `markTrusted` sets the status and supersedes what the
predicate closes (`worker/src/memory/review.ts:31-42`). `/admin` holds
rollback, reindex, client, member, allowlist and limit actions
(`worker/src/web/admin.ts:250-316`).

**Schema.** Two migration versions in `worker/src/memory/schema.ts:4-79`, the
audit schema in `worker/src/memory/audit.ts:4-17` and the queue in
`worker/src/search/queue.ts:8-19`.

**MCP.** `registerMemoryTools` registers nine tools on a per-request server that
closes over the OAuth identity (`worker/src/mcp/tools.ts:31`,
`worker/src/mcp/server.ts:16-28`). `mcpApiHandler` refuses a cross-origin
browser request and a request without identity props
(`worker/src/mcp/server.ts:35-47`).

## 5. Memory Data Model

`episodes` keeps content, declared `source`, the recorder's email, OAuth client
id and name, `content_hash`, a redaction count, `flags`, `part_of` and
`part_index`, `observed_at` and `recorded_at`. A unique partial index on
`content_hash` for parents makes the text the identity
(`worker/src/memory/schema.ts:5-21`).

`facts` keeps the triple, `attributes` (the reason), `evidence_episode_id`,
`status`, `origin` (`mcp`, `allowlisted_source` or `ai_suggestion`),
`proposed_by`, `suggested_by_model`, `valid_from`, `valid_to`, `recorded_at` and
`last_seen_at`. It also keeps who and when for confirmation, rejection and
supersession, and two audit sequence numbers, `decision_audit_seq` and
`superseded_audit_seq` (`worker/src/memory/schema.ts:30-53`). `fact_evidence`
holds every episode that supported a fact, the first and each corroboration
(`:57-62`).

`resolveModel` ties origin to model name: an `ai_suggestion` must name its
model and no other origin may (`worker/src/memory/facts.ts:73-85`). The origin
argument on `ClientMemory.assertFact` defaults to `mcp`. The only callers that
pass another value are `assert_fact`, through `originForEvidence`, and
`suggestFacts` (`worker/src/memory/ClientMemory.ts:83-97`, `:166-178`).

**Scope.** No memory row carries a client key. The client is the Durable Object,
chosen by `resolveAccess`. Single mode always returns `default`, with role
`admin` for `ADMIN_EMAILS`, the Registry role if one is set and `member`
otherwise. Multi mode needs a slug the person is a member of, and admins reach
every existing client (`worker/src/registry/store.ts:348-379`). The Vectorize
namespace is the slug stored in `memory_meta` at each write
(`worker/src/memory/ClientMemory.ts:216-226`, `:248-253`).

**Time.** Episodes carry `observed_at` and `recorded_at`; facts carry world
validity and three system times. `valid_from` defaults to the write time and can
be set through `assert_fact`, and `valid_to` is required for `ACCEPTED_RISK`
(`worker/src/memory/facts.ts:98-103`, `worker/src/mcp/tools.ts:81-82`).

## 6. Retrieval Mechanics

The keyword leg keeps up to 20 terms matching `[a-z0-9][a-z0-9._:@-]*` of two
or more characters, quotes each and joins them with `OR`, so punctuation in a
question cannot become FTS5 syntax (`worker/src/search/fts.ts:5-21`). It returns
50 item ids by BM25 from one table that indexes episode parts, entity keys and
each fact's predicate, keys and reason (`worker/src/search/fts.ts:24-42`,
`worker/src/memory/facts.ts:196-200`, `worker/src/memory/entities.ts:23-27`).

The vector leg embeds the question and asks Vectorize for 50 hits in the
client's namespace. Any failure is logged and recall continues as
`keyword_only` (`worker/src/search/recall.ts:171-185`). Only the first 1,500
characters of an item are embedded, so a long episode part is represented by its
opening (`worker/src/search/backend.ts:7`,
`worker/src/memory/ClientMemory.ts:271`).

`fuse` scores `1/(60 + rank + 1)` per list, and recall keeps 60 ids
(`worker/src/search/rrf.ts:11-27`, `worker/src/search/recall.ts:187`).
`rankedFactIds` keeps direct fact hits in fused order and adds facts that cite a
hit episode through `fact_evidence`, or name a hit entity, up to 60
(`worker/src/search/recall.ts:71-113`). The status and validity filter runs
after that cap, in the final `SELECT`
(`worker/src/search/recall.ts:195-205`). A query whose hits are dominated by
proposed, rejected or superseded facts can push trusted ones past the cap and
return fewer results than exist.

Results carry the fact, its original evidence episode's source and first 500
characters, its flags and a score, sorted and cut to 10 by default and 25 at
most. `related` adds up to 25 trusted facts one hop from the answer's entities
(`worker/src/search/recall.ts:29-30`, `:128-149`, `:207-219`). Every fact is
labelled `UNCONFIRMED`, `TRUSTED`, `REJECTED` or `SUPERSEDED` on the way out
(`worker/src/mcp/results.ts:27-37`). Nothing is injected automatically; every
read is a tool call.

`explore_graph` walks up to three hops over trusted facts valid at the time of
the call through a recursive CTE and returns at most 200 edges with a
truncation flag (`worker/src/memory/queries.ts:128-177`). It takes no `as_of`.

## 7. Write Mechanics

Writes happen only through tools. `record_episode` and `assert_fact` are
deterministic SQL in one Durable Object transaction each; `suggest_facts` is the
one path that calls a model, synchronously, inside the tool call.

**Redaction and flags.** Ten patterns replace private keys, AWS key ids, GitHub,
Slack, Anthropic and OpenAI tokens, JWTs, bearer headers and `key=value`
secrets with `[REDACTED:<rule>]` before the text is hashed or stored
(`worker/src/memory/redact.ts:7-54`). Six patterns mark instruction-like text
with `instruction_like`, which the review card shows and which changes nothing
else (`worker/src/memory/redact.ts:56-71`, `worker/src/web/review.ts:27-29`).

**Deduplication.** An episode with the same redacted text returns the existing
one, whoever recorded it and whatever source it declared
(`worker/src/memory/episodes.ts:57-75`). Trust follows the recorder, so an
allowlisted sync that records text an analyst stored first cites the analyst's
episode and gets `proposed` (`worker/src/mcp/context.ts:68-70`).

**Corroboration.** A second assertion of an open triple with the same
`valid_to` links the new episode, updates `last_seen_at` and appends
`fact.corroborate`, promoting a proposal when the new origin is allowlisted
(`worker/src/memory/facts.ts:140-169`). The search for that open fact admits
only `proposed` and `trusted` (`worker/src/memory/facts.ts:126-138`).

**Rate limit.** 120 writes per principal per minute by default, set per client
up to 10,000, counted inside the write transaction
(`worker/src/memory/limits.ts:3-34`, `worker/src/registry/store.ts:296-334`).

### Operational cost

Episode and fact writes block on one SQLite transaction and nothing else. A new
item is keyword-searchable when the call returns. It enters the vector queue for
an alarm one second later; `docs/verification.md` records 69 and 121 seconds
before a new vector answered queries on a live run, a figure I did not reproduce.
Nothing re-reads or rewrites the store. A recall returns at most 25 facts with
500-character quotes plus 25 neighbours, as JSON in the tool result.
`suggest_facts` costs one model call of up to 1,024 output tokens per episode
(`worker/src/search/backend.ts:142-158`).

## 8. Agent Integration

Nine MCP tools: six reads (`recall`, `find_facts`, `get_entity`,
`explore_graph`, `fact_history`, `list_proposals`) and three writes
(`record_episode`, `assert_fact`, `suggest_facts`), each with explicit
behaviour hints (`worker/src/mcp/tools.ts:11-24`, `:31-313`). Every tool takes
an optional `client`. Results that include proposals carry a `review_url` to the
browser queue (`worker/src/mcp/tools.ts:26-28`, `:113`, `:279-281`).

Sign-in is OAuth with dynamic client registration. `/authorize` shows a consent
page unless the browser's signed cookie already lists the client id, then hands
off to Cloudflare Access with PKCE. The callback verifies the RS256 ID token's
issuer, audience and expiry and issues this server's token with the email and
OAuth client as props (`worker/src/auth/handler.ts:132-262`,
`worker/src/auth/access.ts:122-180`). The same callback sets the browser session
cookie, so the person who connects an agent is signed in to `/review` too
(`worker/src/auth/handler.ts:234`, `:254`).

`SKILL.md` is a Claude Code skill for Tenable Hexa triage. It reads findings
through Tenable's own MCP server, looks each up with `find_facts`, and records
differences as episodes and proposals. It is the only agent-side integration in
the tree. There are no hooks and no session-start injection, so the agent
decides when memory is read.

The server is generic MCP over streamable HTTP, so any client that speaks OAuth
can use it. Adapting it to another domain means replacing the entity kinds and
the predicate table, both small closed lists
(`worker/src/memory/keys.ts:3-14`, `worker/src/policy/predicates.ts:44-52`).

## 9. Reliability, Safety, and Trust

**The gate holds against the agent.** The nine registered tools include no
confirm, reject or rollback, and a test pins the exact list
(`worker/tests/mcp-tools.test.ts:21-33`). `rejectFact` is called from the
review route only, `confirmFact` from the review route and the demo seeder, and
`rollbackTo` from the admin page only (`worker/src/web/review.ts:198-199`,
`worker/src/web/demo.ts:125`, `worker/src/web/admin.ts:262-266`). The review
route needs an HMAC-signed session cookie from the Access callback, a reviewer
or admin role for that client and a double-submit CSRF token
(`worker/src/auth/session.ts:28-42`, `worker/src/web/review.ts:177-190`). The
reviewer recorded is the session email, not a value from the form
(`worker/src/web/review.ts:198`). `human_review` is awarded on that path.
Nothing stops a reviewer confirming a fact their own agent proposed; the gate
separates the person from the agent, not two people.

**The allowlist is the trust boundary, and it trusts the label.** An allowlisted
identity's facts are trusted when they cite its own episode with the
allowlisted `source`, and `source` is a string that identity chooses in
`record_episode` (`worker/src/mcp/tools.ts:41-45`,
`worker/src/mcp/context.ts:71-77`). `.github/SECURITY.md:20-21` says so. The
allowlist row binds email and OAuth client id, and only the admin page writes it
(`worker/src/web/admin.ts:292-300`, `:330-336`).

**Tombstone: withheld.** A rejected fact keeps its row, reviewer and reason, and
nothing reads it on the write path. `assertFact` looks for an open fact in
`proposed` or `trusted` only (`worker/src/memory/facts.ts:126-138`). The same
triple asserted again inserts a new `proposed` row, which the review queue shows
with no mention of the earlier rejection
(`worker/src/memory/queries.ts:256-277`). From an allowlisted identity it lands
`trusted`. The rejection is keyed on the record, which is the case the
definition excludes.

**Corroboration can attach unreviewed evidence to trusted belief.** Any member's
assertion of a trusted triple links its episode to the fact without review
(`worker/src/memory/facts.ts:140-148`). Recall quotes the original
evidence, while `evidenceEpisodeIds` lists every linked episode
(`worker/src/search/recall.ts:58-60`, `worker/src/memory/factView.ts:85`).

**Rollback rewrites the decision axis.** It nulls `confirmed_at` on reverted
facts and `superseded_at` on reopened ones
(`worker/src/memory/review.ts:95-107`). `CURRENT_AT` counts trust undone by a
rollback as never granted (`worker/src/memory/factView.ts:11-17`). After a
rollback, `as_of` answers what the store holds about the past, and what was
believed before the rollback survives only in `audit_log`. `docs/design.md:46-47`
states that nothing is edited and past states stay queryable. The status,
decision and supersession columns are updated in place.

**Audit.** Every memory mutation appends in its own transaction, the chain is
verified on each admin page load, and triggers refuse UPDATE and DELETE
(`worker/src/memory/audit.ts:4-17`, `:60-99`,
`worker/src/web/admin.ts:368-369`). `fact.confirm` stores an empty detail, so
which facts a confirmation superseded is on the fact rows and not in the log
(`worker/src/memory/review.ts:34-39`). The log has no retention, as
`docs/verification.md:210` says.

**Deletion.** No statement deletes an episode, fact, entity, FTS row or audit
row, and `deleteByIds` and the queue's `delete` op have no caller
(`worker/src/search/backend.ts:133-140`, `worker/src/search/queue.ts:13`). A
credential the redaction rules miss stays in the episode, its FTS row and its
vector.

**Isolation.** A cross-client vector hit cannot resolve, because recall maps ids
against the client's own tables (`worker/src/search/recall.ts:71-113`).

## 10. Tests, Evals, and Benchmarks

I read the test files cited here, the vitest configuration and `ci.yml`; the
reading was static, and I installed, built and ran nothing. The suite uses
`@cloudflare/vitest-plugin` with remote bindings off, so Durable Objects and
SQLite are real while Vectorize and Workers AI are `fakeBackend`, which maps a
namespace to canned hit ids (`worker/tests/vitest.config.ts:5-10`,
`worker/tests/searchFixtures.ts:17-69`).

**Negative assertions, each with a control.** A proposed fact matching the
query is absent from default recall, and the same query returns it after
confirmation (`worker/tests/recall.test.ts:28-43`). A superseded `HAS_VULN` is
the only answer at February and absent at April, where `REMEDIATED` is
(`worker/tests/queries.test.ts:67-80`). An accepted risk is returned before its
expiry and not after (`worker/tests/queries.test.ts:82-97`). Another client's
proposal is absent while the owner's client returns it
(`worker/tests/mcp-tools.test.ts:157-183`). The namespace case returns nothing
where the sibling case with the right namespace returns the fact. The fake does
the filtering, so it tests that recall passes the stored slug
(`worker/tests/recall.test.ts:79-107`).

**Trust.** Tests cover a suggestion never arriving trusted, an allowlisted
source trusted only for its own identity and source, and the roles and channels
of `canReview` (`worker/tests/mcp-search.test.ts:89-106`,
`worker/tests/mcp-tools.test.ts:104-145`, `worker/tests/trust.test.ts:18-31`).
Rollback is tested to restore and revert, including a rejected fact going back
to `proposed` (`worker/tests/review.test.ts:101-144`). The audit triggers, and
a tamper detected after one is dropped, are tested
(`worker/tests/audit.test.ts:68-86`).

**Missing.** No test asserts what happens when a rejected triple is asserted
again, and no test reads `as_of` after a rollback. The documented counts
disagree: `README.md:248` and `docs/verification.md:29` say 238 tests, and
`docs/verification.md:13` says 249 passed on 2026-10-23. The files hold 244
cases and a nine-row `it.each`. `worker/tests/live/bindings.live.ts` runs only
by `npm run verify:live` against a real account
(`worker/package.json:20`). The live records under `docs/evidence/` are
sanitised JSON from single runs, and I did not recompute them.

## 11. For Your Own Build

### Steal

- **Let the server choose the origin.** The trust-bearing argument is derived
  from who recorded the cited evidence and an admin table, so no tool argument
  can name a higher origin (`worker/src/mcp/context.ts:59-78`).
- **Put the confirm verb behind a different credential.** A bearer token
  reaches `/mcp` and nothing else; review needs a browser session from the
  identity provider, and a test pins the tool list.
- **Make the closing rule part of the predicate.** A `closes` list beside each
  predicate turns supersession into a table a reviewer can read
  (`worker/src/policy/predicates.ts:44-52`, `:97-99`).
- **Filter trust after fusion, in one SQL predicate.** The vector leg can be
  down or wrong without changing what is believed
  (`worker/src/search/recall.ts:195-205`).

### Avoid

- **A rejection stored only on the row.** Key it on the triple or the value, and
  make every writer, the allowlisted one included, consult it.
- **Undo by rewriting decision times.** Append the undo as its own decision so
  `as_of` keeps answering what was believed then.
- **A candidate cap applied before the trust filter.** Cap after the status
  predicate, or the withheld rows decide how many trusted ones are returned.

### Fit

This suits a security team, or an MSSP serving several clients, that already
runs Cloudflare Access and wants analysts to approve each triage decision an
agent proposes. It assumes a person drains the queue. A team that wants agents
to learn unattended will find every write waiting, unless it allowlists the
agent and so removes the gate. Walk away if evidence must be erasable on
request, or if the deployment cannot run on Cloudflare.

## 12. Open Questions

- Does Vectorize ever return a hit outside the requested namespace, and how far
  does crowding inside one namespace reduce recall at 50 candidates?
- What happens to an open MCP session when its OAuth client is deleted while a
  token is live, beyond the 401 the end-to-end test shows?
- How often, in use, do reviewers meet a triple they already rejected?
- The `docs/evidence/` records come from sessions with private Tenable data and
  only their sanitised form is committed, so the runs cannot be reproduced from
  the tree.
- The 238 and 249 counts differ from each other and from the files, and which
  runs produced them is not recorded beside them.

## Appendix: File Index

- **Storage and schema:** `worker/src/memory/schema.ts`, `audit.ts`,
  `types.ts`, `keys.ts`, `entities.ts`, `worker/src/registry/schema.ts`,
  `worker/src/search/queue.ts`, `worker/wrangler.jsonc`.
- **Write path:** `worker/src/memory/episodes.ts`, `facts.ts`, `redact.ts`,
  `limits.ts`, `validate.ts`, `worker/src/policy/predicates.ts`,
  `worker/src/policy/trust.ts`, `worker/src/search/suggest.ts`.
- **Retrieval:** `worker/src/search/recall.ts`, `fts.ts`, `rrf.ts`,
  `backend.ts`, `worker/src/memory/queries.ts`, `factView.ts`.
- **Review and admin:** `worker/src/memory/review.ts`,
  `worker/src/web/review.ts`, `worker/src/web/admin.ts`,
  `worker/src/web/demo.ts`.
- **Durable Objects:** `worker/src/memory/ClientMemory.ts`,
  `worker/src/registry/registry.ts`, `worker/src/registry/store.ts`.
- **MCP and auth:** `worker/src/mcp/tools.ts`, `context.ts`, `server.ts`,
  `results.ts`, `worker/src/worker.ts`, `worker/src/auth/handler.ts`,
  `access.ts`, `session.ts`, `cookies.ts`.
- **Tests:** `worker/tests/recall.test.ts`, `queries.test.ts`,
  `mcp-tools.test.ts`, `mcp-search.test.ts`, `review.test.ts`,
  `facts.test.ts`, `audit.test.ts`, `trust.test.ts`, `vector-queue.test.ts`,
  `searchFixtures.ts`, `helpers.ts`, `vitest.config.ts`.

### Recorded searches

Run with `git grep` from the root of the checkout at the pinned revision.

- `git grep -n -i -E 'DELETE FROM (facts|episodes|fact_evidence|entities|fts|audit_log)' -- worker/src` — no match; control `git grep -c -E 'DELETE FROM' -- worker/src/search/queue.ts` — 1.
- `git grep -n -F "status IN ('proposed', 'trusted')" -- worker/src` — one match, `worker/src/memory/facts.ts:130`; `git grep -n -F "'rejected'" -- worker/src` — `worker/src/memory/review.ts:60` and `worker/src/memory/schema.ts:37` only, so no write path reads a rejection.
- `git grep -n -E 'confirmFact|rejectFact|rollbackTo' -- worker/src/mcp` — no match; control `git grep -c 'registerTool(' -- worker/src/mcp/tools.ts` — 9.
- `git grep -n -E 'enqueue\(.*"delete"' -- worker/src` — no match; `git grep -n 'deleteByIds(' -- worker/src` — the interface, the backend and the generated types only; control `git grep -c 'enqueue(' -- worker/src/memory` — one in each of `ClientMemory.ts`, `episodes.ts` and `facts.ts`.
- `git grep -n 'rejectFact' -- worker/tests` — `worker/tests/review.test.ts:83`, `:87` and `:137` only, none followed by a re-assertion of the rejected triple.
- `git grep -n -E 'proposed_by|proposedBy' -- worker/src/memory/review.ts worker/src/web/review.ts` — only the display at `worker/src/web/review.ts:42`, so the review path does not compare reviewer with proposer; control `git grep -c 'proposed_by' -- worker/src/memory/facts.ts` — 1.
- `git ls-files | grep -i -E '(^|/)(hooks?\.json|settings\.json|\.mcp\.json)$'` — no match; control `git ls-files | grep -c -E '(^|/)SKILL\.md$'` — 1.
- `git grep -n -i -E 'arxiv|bibtex|@article|doi\.org' -- ':!worker/src/worker-configuration.d.ts' ':!worker/package-lock.json'` — no match; control `git grep -c -i 'owasp' -- .github/SECURITY.md` — 1.

## History

**2026-12-19** — [`213ff156027851b60cc01769309221dfcdfec130`](https://github.com/Agent9AI/keendreams-security/commit/213ff156027851b60cc01769309221dfcdfec130) — first report, at `213ff15`, the head of `main`: the merge of pull request 36 upgrading `workers-oauth-provider` to 1.2.3, dated 24 October 2026. Six marks; `tombstone` is withheld because a rejection is keyed on the fact row ([section 9](#9-reliability-safety-and-trust)). Screened before reading: no auto-run surface, no build-time execution and no unpinned surface, with `worker/package-lock.json` unchanged for 55 days. Read only; nothing installed, built or run.

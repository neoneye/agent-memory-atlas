---
title: "Soup.net"
eyebrow: "Shared judgment memory for agents, where every check is also a write and a draft waits for the person it is about"
description: "A hosted, self-hostable Postgres service where agents record a person's judgment calls as evidence-backed recipes; each check searches and deposits at once."
root: ../..
page_kind: system
source_name: "AndyForest/SoupNet"
source_url: https://github.com/AndyForest/SoupNet
archive_name: "AndyForest--SoupNet"
revision: 2c5c1e079b59929ad33e68badc19255092762c46
revision_url: https://github.com/AndyForest/SoupNet/commit/2c5c1e079b59929ad33e68badc19255092762c46
analyzed_at: 2026-12-15
licence: "MIT in LICENSE for the application code only; a trademark notice in the same file withholds the name, logo, visual design and the illustrations in apps/frontend/src/assets. SECURITY.md asks for private disclosure"
size: "41,236 lines of TypeScript in apps/backend/src, 18,802 in apps/frontend/src and 10,622 in packages, tests and generated clients excluded; the memory core read here is trace.service.ts, the authz drafts and scope modules, vector-search.service.ts, the MCP routes and the db schema"
activity: "1,042 commits from 2 May to 2 November 2026, 1,039 by Andy Forest under two names, two by copilot-swe-agent and one by dependabot; the pin is the merge of pull request 156"
tests: "About 2,600 vitest cases in 195 test files; the integration suites skip without BACKEND_URL and CI sets it. Benchmark harness and frozen corpora are not committed"
capabilities: "trust_state, scope_enforced, audit_log, human_review, negative_eval"
capability_evidence:
  trust_state: "recipes, through traces.draft_state | packages/db/src/schema/traces.ts:72-89, apps/backend/src/authz/draft-sql.ts:127-143, apps/backend/src/services/vector-search.service.ts:322-323 | a recipe is NULL (ordinary), unverified, verified, rejected or not_chosen; publishedTrace admits only NULL and verified, so a rejected or not-chosen draft leaves every result set, and an unverified one reaches only its subject's and depositor's own result sets, labelled, and no shared surface. Limits: the depositing person's own agents rank their unverified drafts as if published, and a reaction of wrong on a published recipe changes no state and filters nothing | apps/backend/src/routes/drafts.test.ts:227-240"
  scope_enforced: "recipe books on every recipe read | apps/backend/src/authz/key-auth.ts:20-29, apps/backend/src/authz/scope-sql.ts:26-29, apps/backend/src/services/vector-search.service.ts:269, :322, apps/backend/src/services/search-pipeline.ts:303-306 | the key's granted books intersected with the owner's live memberships, and minus expired workspaces, become an inBooks(group_id) predicate inside the count, ANN and exhaustive vector queries and the flat listing; call-time narrowing resolves only within that set. Limits: per-user visibility of drafts is a second predicate composed beside it | apps/backend/src/routes/drafts.test.ts:420-425"
  audit_log: "claimnet.audit_log, for recipe deposits, deletions, moves and draft resolutions | packages/db/src/schema/audit-log.ts:1-50, apps/backend/src/services/audit-actions.ts:23-79, apps/backend/src/authz/draft-resolution.ts:127-157, apps/backend/src/routes/traces.ts:1097-1110 | an INSERT-only table with a closed action vocabulary checked by test; draft resolution writes its row in the same statement as the state change, and trace.deleted keeps the deleted text. Limits: the one UPDATE is the account-deletion anonymisation, which keeps every row; recipe.checked for an ordinary deposit and trace.deleted are written after their mutation commits, and writeAudit logs and swallows a failed insert | apps/backend/src/services/audit-actions.test.ts"
  human_review: "drafts deposited by a headless key or about another person | apps/backend/src/services/trace.service.ts:715-717, apps/backend/src/authz/roles.ts:160-178, apps/backend/src/services/draft-verify.service.ts:113-115, :136-138, apps/backend/src/authz/draft-resolution.ts:127-142, apps/backend/src/routes/traces.ts:583-655, :720-770 | a headless key's every deposit is unverified with no parameter that opts out, and the same key is refused by verify_draft before lookup; an on-behalf draft resolves only where the subject column equals the actor inside the UPDATE. The person resolves from a JWT-only review queue. Limits: any ordinary key of the subject may also verify, with a new quoted and cited evidence entry, so the resolver need not be a person; an ordinary key's opt-in draft can be verified by the key that deposited it | apps/backend/src/routes/drafts-headless.test.ts:366-383, :399-417"
  negative_eval: "draft visibility and scope on the check, search and by-id paths | apps/backend/src/routes/drafts.test.ts:227-240, :420-425, apps/backend/src/routes/drafts-headless.test.ts:419-431 | a collaborator's check with the draft's exact text, over a book seeded with published recipes, must not contain the draft's id or quote, and four searches by text, marker and author must not name it; a key of the depositor's own with no read scope on the book must not find it | apps/backend/src/routes/drafts.test.ts:227-240"
stack_storage: "postgres"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A recipe: one judgment call in the form As a role working on a goal, I prefer X so that reason, with evidence entries that carry a verbatim quote and a citation, in a recipe book"
  storage: "PostgreSQL 17 with pgvector: traces, evidence, references and their link tables, a four-table embedding pipeline with halfvec(3072) vectors, a content-hash vector cache, an append-only audit_log; uploaded evidence files on local disk by content hash"
  retrieval: "Pure vector cosine over HNSW with iterative scan, then a score band and MMR at lambda 0.6 for display; quoted terms and qualifiers filter by substring and list by date. Every read is ANDed with the key's effective books and the viewer's draft visibility"
  write: "check_recipe stores the agent's hypothesis as a recipe and searches with it in one call, embedding synchronously before the transaction; identical text from the same key into the same book returns the existing row"
  update_delete: "No supersession: a changed preference is a new recipe beside the old one. A person may hard-delete or move a recipe over JWT routes; drafts resolve one way to verified, rejected or not_chosen. The vector cache and uploaded files survive deletion"
  scoping: "Users, recipe books with roles, organizations; API keys granted read and write books, intersected with live membership at every request; drafts visible only to their subject and depositor"
  integration: "Remote MCP over HTTP with nine tools, a stdio MCP proxy for Claude Desktop, a /check URL page for chat agents without MCP, REST, a Claude Code plugin and a React dashboard with a draft review queue"
  background: "In-process pg-boss consumers backfill pending and experimental embeddings and rebuild on a model switch; no consolidation, summarisation or decay pass"
  trust: "Draft state with four values filters every result set; headless keys deposit only drafts and cannot resolve them; on-behalf drafts resolve only by their subject; reactions are calibration and filter nothing"
  strengths: "One predicate module for draft visibility with a test that two expressions agree; scope computed at request time from live membership; resolution and its audit row in one statement; read paths and refusals uniform for unreadable and missing ids"
  risks: "Every check writes, so an agent's guesses enter the corpus as recipes unless it uses the read-only path; no supersession or decay, so a reversed preference and its reversal rank side by side; deleted text stays in audit_log, the vector cache and uploaded files"
---

## 1. Executive Summary

Soup.net is a multi-user memory service for a person's taste and judgment, shared by every agent that person connects. Its unit is a recipe, one decision with quoted evidence, and its one write verb is also its search: `check_recipe` stores the agent's hypothesis and returns the nearest prior recipes in the same call. The notable part is the draft lifecycle around that write. A headless key can deposit only drafts, cannot resolve them, and one SQL module decides who sees an unresolved one. The weak part is correction: nothing supersedes or decays a recipe, so a reversed preference and its reversal come back together.

It runs as a hosted service at soup.net and self-hosts as a Hono backend on PostgreSQL with pgvector. There is no paper; `docs/benchmarks.md` reports self-run results on three third-party benchmarks and says the harness and corpora that produced them are not published.

**Licence.** MIT covers *"the application code only"*. The trademark notice in the same `LICENSE` file (`LICENSE:25-63`) withholds the name, the logo, *"the in-product visual style"* and *"the illustrations in apps/frontend/src/assets/"*. Those files are in the tree with no grant, and a fork that hosts an instance must replace the logo artwork before deploying. The other reservations are ordinary trademark terms.

## 2. Mental Model

A memory is a stated judgment, not an extracted fact. The agent writes it in a fixed sentence shape, with evidence entries that each carry an interpretation, a verbatim quote and a citation. `scoreFormatAdherence` refuses text below 0.3 before anything is stored (`apps/backend/src/services/format-adherence.ts:15`, `apps/backend/src/services/trace.service.ts:649-659`). No model runs on the server for this path. The server stores, embeds and searches; the agent does the reasoning.

**Searching is writing.** `check_recipe` takes the agent's current guess about the person's preference as `recipe`, stores it, and uses the same vector as the query (`trace.service.ts:732-753`, `:945-973`). The design calls this stigmergy: each check leaves a trace the next agent can find. The read-only `search_recipes` tool and the `/check` `filter` parameter exist for lookups that should not deposit (`trace.service.ts:1286`).

**A recipe has one lifecycle field, `draft_state`** (`packages/db/src/schema/traces.ts:72-89`):

- `NULL` is an ordinary recipe, visible to every reader of its book.
- `unverified` is a draft. The agent asks for one with `draft: true`; a headless key and an `on_behalf_of` deposit get one whatever the call says (`trace.service.ts:715-717`).
- `verified`, `rejected` and `not_chosen` are the one-way exits. Verified reads as an ordinary recipe everywhere.

A belief stops being served three ways: a person deletes it, a person moves it out of a reader's books, or a draft is rejected or marked not chosen. A published recipe that turns out wrong has no state to move to. The design's answer is to check a new recipe and let a planned temporal decay demote the old one, and that decay is not implemented (`docs/design-thinking.md:411-416`). A `wrong` reaction on a published recipe is recorded per reader and filters nothing.

```mermaid
%% caption: Every check stores the agent's hypothesis; the key's deposit level decides whether it lands published or as a draft, and only a draft has a way out other than deletion
flowchart TD
  call["check_recipe<br/>recipe + evidence"]
  call --> fmt{"Format score<br/>below 0.3?"}
  fmt -->|"yes"| refuse["Refused,<br/>nothing stored"]
  fmt -->|"no"| lvl{"Headless key or<br/>on_behalf_of or<br/>draft: true?"}
  lvl -->|"no"| pub["Ordinary recipe<br/>draft_state NULL"]
  lvl -->|"yes"| unv["Draft<br/>draft_state unverified"]
  pub --> readers["Every reader<br/>of the book"]
  unv --> own["Subject and depositor<br/>only, labelled"]
  own ~~~ who
  who{"Who resolves?"}
  unv --> who
  who -->|"person, JWT queue"| out["verified / rejected<br/>/ not_chosen"]
  who -->|"subject's full key,<br/>new quote + citation"| out
  who -->|"headless key:<br/>refused"| unv
  out -->|"verified"| readers
  out -->|"rejected, not_chosen"| gone["Out of every<br/>result set"]
  readers ~~~ fix
  fix["A wrong published recipe:<br/>no state, no decay;<br/>delete or check a new one"]
```

## 3. Architecture

An npm-workspaces monorepo. `apps/backend` is a Hono server holding auth, REST, the `/check` page, the remote MCP endpoint at `/mcp` and in-process pg-boss embedding consumers. `apps/frontend` is a Vite React dashboard with the recipe map and the draft queue. `apps/mcp-server` is a 759-line stdio proxy that forwards to the backend. `packages/db` holds the Drizzle schema for one `claimnet` Postgres schema, and `packages/domain` holds ranking rules and agent-facing copy with no I/O.

Persistence is PostgreSQL 17 with pgvector. Vectors are `halfvec(3072)` behind an HNSW index, reached through four tables (`embedding_sources`, `embedding_chunk_strategies`, `embedding_chunks`, `embedding_vectors`) so one recipe carries several embedding strategies. `vector_cache` keeps full-precision vectors keyed on a SHA-256 of the text, with no source text (`packages/db/src/schema/vector-cache.ts:1-16`). Uploaded evidence files go to `uploads/artifacts/{sha256}.{ext}` on local disk and are never served (`apps/backend/src/lib/file-store.ts:1-12`, `apps/backend/src/routes/uploads.ts:1-12`).

Embeddings default to Google's Gemini API. A deterministic `stub` serves tests, and `local` (an in-process ONNX model) and `openai-compatible` run without a key. Sub-3072 vectors are zero-padded into the same column.

### Deployment and ergonomics

Self-hosting is `docker compose up` for Postgres, the backend and Mailpit, plus the Vite frontend. Postgres is mandatory. Storing a recipe needs an embedding provider; with the local provider the whole path runs offline. When the provider fails, the vector row is inserted `pending` for the worker, so a write does not fail on it (`apps/backend/src/lib/embeddings/enqueue.ts:243-258`). The store is relational and repairable with SQL, and the whole corpus exports to one JSON file that `POST /import` reads back. A hosted instance is the default path in the README.

## 4. Essential Implementation Paths

- **Capture.** `submitAndSearch` (`apps/backend/src/services/trace.service.ts:560`) resolves the write book from the key's effective write set and refuses rather than redirects when there is no default (`:592-612`). It checks `on_behalf_of` against the book (`:617-633`), scores the format (`:649-659`), parses `decided_at` and refuses a future date (`:664-683`), and decides the draft state (`:715-717`). It embeds the recipe text and the full-context text in parallel before opening a transaction (`:732-753`). The insert is `ON CONFLICT (api_key_id, group_id, claim_text_hash) DO NOTHING` (`:772-777`).
- **Search on the same call.** `runSearchPipeline` with `audience: { viewerUserId }` and the pre-computed vector (`trace.service.ts:945-973`), then `findOpenQuestion` for a live draft near the check that this caller may answer.
- **Read-only search.** `searchWithoutLogging` (`trace.service.ts:1286`) routes qualifier-only queries to a flat date-ordered listing and text queries to the same pipeline, with the same scope and visibility predicates.
- **Retrieval core.** `hybridSearch` (`apps/backend/src/services/vector-search.service.ts:259`): an exact count, then an ANN top-k under `SET LOCAL hnsw.iterative_scan = relaxed_order`, with an exhaustive fallback, all sharing one predicate block (`:315-324`).
- **Draft resolution.** `resolveDraft` (`apps/backend/src/authz/draft-resolution.ts:105-160`), one data-modifying CTE that updates the row only while it is `unverified`, only where the subject equals the actor, and only with write authority on the row's current book, and inserts the audit row from the same statement. Its callers are the person's reaction and not-chosen routes (`apps/backend/src/routes/traces.ts:583-655`, `:720-770`) and the agent's `verifyDraft` (`apps/backend/src/services/draft-verify.service.ts:92-211`).
- **Delete and move.** `DELETE /traces/:id` and the move route, JWT only (`traces.ts:72`, `:1043-1114`). `deleteTraceCascade` locks the row, removes the embedding chain and prunes orphaned evidence (`apps/backend/src/services/trace-delete.service.ts:51-75`). A move rewrites `embedding_sources.group_id` (`apps/backend/src/services/trace-move.service.ts:227`, `:250`).
- **MCP surface.** Nine tools in `apps/backend/src/routes/mcp.ts`: `check_recipe` (`:368`), `search_recipes` (`:674`), `get_briefing` (`:787`), `get_recipes` (`:851`), `verify_draft` (`:901`), `list_my_recipe_books` (`:947`), `update_recipe_book_description` (`:1000`), `log_feedback` (`:1117`) and `get_profile` (`:1206`). None deletes or moves.
- **Tests.** The draft suites under `apps/backend/src/routes/drafts*.test.ts`, `draft-sql.test.ts`, `ranking-isolation.test.ts` and the audit suites; see section 10.

## 5. Memory Data Model

```text
traces          id, user_id, group_id, api_key_id, claim_text, claim_text_hash,
                format_adherence_score, decided_at, session_id, impact, uncertainty,
                draft_state, draft_resolved_at, draft_resolved_by_user_id,
                draft_resolved_by_key_id, subject_user_id, intent_id, created_at, updated_at
evidence        id, content           (linked through trace_evidence, stance 'for')
references      quote, source, file   (linked to traces and evidence)
audit_log       actor_user_id, actor_node_id, api_key_id, action, target_type,
                target_id, metadata jsonb, occurred_at
api_keys        read_group_ids, write_group_ids, default_write_group_id,
                key_type, deposit_level ('full' | 'drafts')
```

Scope is the recipe book (`group_id`), with members and roles, inside organizations. A key stores the books it was granted; what it may touch is recomputed at every request (`apps/backend/src/authz/key-auth.ts:20-29`).

`decided_at` is when the person originally made the judgment, for decisions mined from history; `created_at` stays the insertion time (`traces.ts:40-46`). Every reader and the date filters use `COALESCE(decided_at, created_at)` as one judgment date (`apps/backend/src/services/vector-search.service.ts:215-220`). `impact` and `uncertainty` are the depositing agent's own triage ratings, and the schema comment and a static test keep them out of ranking. There is no supersession pointer, validity end or version table.

## 6. Retrieval Mechanics

Retrieval is pure vector cosine over the production strategies, the recipe text and the full-recipe context; the `tsvector` column is in the schema and not queried (`vector-search.service.ts:1-13`). The pool extends to every candidate within 0.15 of the top score, clamped between 100 and 1,500, and display selection is MMR at λ 0.6 (`packages/domain/src/ranking-config.ts:187-190`). Ranking is declared a pure function of the check's inputs and the corpus: no identity state, recency or rating reorders results (`ranking-config.ts:6-14`).

Session awareness is rendering only. Recipes this session deposited or was shown in the last seven days render as id stubs, and the freed budget backfills with the next results (`trace.service.ts:914-943`). The response size is set by `verbosity` and the deprecated `max_chars`; the README's field evaluation reports one to three kilobytes returned per check.

Quoted terms and qualifiers (`author:`, `after:`, `before:`, `intent:`, `is:draft`) become SQL predicates inside the same queries, so the count, ANN and fallback agree (`vector-search.service.ts:155-222`, `:293-313`). A qualifier-only query lists every match by date rather than ranking (`trace.service.ts:1401-1426`).

The failure the project measured itself is self-pollution: an agent re-reading a corpus it keeps depositing guesses into retrieves its own fresh traces. `docs/benchmarks.md` reports 0.714 against 0.591 on PERMA between isolated and self-polluting runs, and treats it as run hygiene rather than a product defect.

## 7. Write Mechanics

Writes are hot-path and synchronous. The agent blocks on up to two embedding calls, run in parallel and skipped on a cache hit, then one transaction. A new recipe is retrievable as soon as that transaction commits, because the vectors are inserted `complete` in it (`enqueue.ts:235-249`). Six experimental strategies are backfilled by the worker about a minute later and do not compete in search.

Deduplication is exact and narrow: identical text from the same key into the same book returns the stored row, its ratings and its draft state (`trace.service.ts:859-893`). A paraphrase, another key or another book makes a new recipe. A daily key expires at midnight UTC (`apps/backend/src/services/api-key.service.ts:105-119`), so the key half of that index changes every day.

There is no update. A recipe's text, evidence and judgment date are written once; a draft's resolution and a person's move or delete are the only changes. No background pass rewrites recipe content, and no model extracts anything server-side on this path. The worker backfills embeddings, and a model switch re-embeds the whole corpus through the content-hash cache.

An agent can write shared context outside the draft machinery. `update_recipe_book_description` lets a key whose user owns or administers a book overwrite that book's description, which every member's briefing shows (`mcp.ts:985-1105`, `apps/backend/src/services/briefing.ts:302`, `:341`). The deposit level does not reach it, so a headless key of an owner rewrites it directly, with an audit row.

## 8. Agent Integration

Agents reach the store through the remote MCP server, the stdio proxy, REST, or a `/check` URL that a web chatbot builds or a person clicks. The plugin in `plugins/soupnet` registers the hosted MCP server and four skills. The model has wide agency over writes and none over deletion: it chooses when to check, what to claim, whether to file a draft, which book, and whom a draft is about.

Nothing is injected automatically by the server. `get_briefing` returns the recipe format, guidance and clustered exemplars for a session, and the README asks the person to tell the agent to use the service, again after compaction. The `session_id` and `intent` parameters carry continuity across a compaction: an intent id re-supplied after a context wipe still stubs what was delivered under it.

Adapting another agent is cheap because the surface is a URL. The cost is behavioural: the field data in the README counts 178 checks over 64 sessions from one developer, all Claude-family agents.

## 9. Reliability, Safety, and Trust

**The draft state filters, in one place.** `authz/draft-sql.ts` writes the visibility rule once as SQL fragments, and `draft-sql.test.ts` checks that it agrees with the JavaScript `mayReadTrace` on every combination and fails when another backend file writes the condition by hand (`apps/backend/src/authz/draft-sql.ts:1-42`). Shared surfaces use published recipes only; a viewer's result sets add their own live unverified drafts (`:127-143`). Rejected and not-chosen drafts leave everyone's results. This earns `trust_state`. An unverified draft is withheld from collaborators but not from its own person's agents, which rank it as if published and see a label.

**The headless key is a gate the producer cannot open.** `keyForcesDrafts` and `keyMayVerifyDrafts` read one column and fail closed on anything but `full` (`apps/backend/src/authz/roles.ts:145-179`). A headless key's deposits are all drafts, its `verify_draft` is refused before lookup, and no route changes a key's level after minting (`drafts-headless.test.ts:241-253`). The level is chosen only on the JWT key routes (`apps/backend/src/routes/keys.ts:43`); OAuth tokens take the column default, `full`. `requireAuth` accepts a signed session token, never an API key (`apps/backend/src/auth.ts:94-110`). The person resolves from the review queue. An on-behalf draft resolves only where `COALESCE(subject_user_id, user_id)` equals the actor, inside the UPDATE (`draft-resolution.ts:138-142`). These two shapes earn `human_review`.

The limits are stated in the code. Any ordinary key of the subject may verify, with a new quoted and cited evidence entry, so the resolver can be another agent (`draft-verify.service.ts:15-21`). For an ordinary key's own opt-in draft the depositing key may verify itself; the audit row records `verifiedByDepositingKey` and nothing refuses it (`draft-resolution.ts:151-152`). An ordinary key deposits published recipes with no gate at all.

**The tombstone that is an idempotency key.** Repeating a rejected draft's exact text from the same key into the same book returns the rejected row and says it was rejected; `drafts-headless.test.ts:329-346` asserts it. The key is `(api_key_id, group_id, claim_text_hash)`, an idempotency index on the record rather than a record of the rejected value. Another key, a rotated daily key, another book or one changed character re-asserts the value as a new recipe. `tombstone` is withheld.

**Judgment date is not a second clock.** `decided_at` is caller-supplied, refused in the future, and kept apart from `created_at`. Every read, filter, order and index collapses the two into `COALESCE(decided_at, created_at)`, and no field closes a recipe's validity. `bitemporal` is withheld: the store cannot answer what the corpus held on a date apart from when judgments were made.

**Scope is computed, not stored.** `authenticateKey` intersects the key's grant with the owner's live memberships and drops expired workspaces in one statement, so removing a member takes effect on the next request (`key-auth.ts:20-29`). Every recipe read ANDs `inBooks(group_id, …)`; `inBooks` of an empty list is `FALSE` (`apps/backend/src/authz/scope-sql.ts:26-29`). A move rewrites the embedding rows' book so the vector query's scope follows the recipe. This earns `scope_enforced`.

**The audit log is append-only and partly transactional.** `audit_log` has no delete anywhere in the code; its one UPDATE is the account-deletion anonymisation, which nulls the actor and strips recipe and book text while keeping every row (`apps/backend/src/services/audit-log.service.ts:59-135`). Draft resolution and the on-behalf deposit write their rows inside the mutation's statement or transaction. An ordinary deposit's `recipe.checked` and a `trace.deleted` are written after commit, and `writeAudit` logs and swallows a failed insert (`audit-log.service.ts:17-37`, `trace.service.ts:1007-1030`). A crash between the two leaves a mutation with no row. This earns `audit_log` with that limit.

**Deletion leaves three copies.** A hard delete removes the recipe and its embedding chain. The `trace.deleted` row keeps the recipe's text in `metadata.claimText` for as long as the author's account exists (`traces.ts:1097-1110`). `vector_cache` keeps the full-precision vector under a SHA-256 of the text; the schema calls it safe because *"the vector is not reversible to text"*, which is an assumption about embedding inversion and not a property the code establishes. Uploaded evidence files under `uploads/artifacts` are never unlinked by any backend path.

**Prompt-injected memories.** The format check refuses non-recipes, and every evidence entry needs a quote and a citation. Nothing checks that a quote came from the person. A published recipe written from a poisoned page is served to every member of the book until a person deletes it.

## 10. Tests, Evals, and Benchmarks

I counted about 2,600 vitest cases in 195 files. Most memory behaviour is covered by integration suites that run against a live backend and database, named after rubric ids in the project's planning documents. They open with `describe.skipIf(!BASE || !canConnect())` (`apps/backend/src/routes/drafts.test.ts:51`), so a run without a backend is green having asserted nothing; the CI workflow sets `BACKEND_URL` and starts the backend with the stub embedding provider (`.github/workflows/ci.yml:40-58`, `:178`).

The negative cases are the strongest part. `drafts.test.ts:227-240` has a collaborator check the draft's exact text and search by text, marker and author over a book seeded with three published recipes, and asserts the draft's id and quote are absent. `:420-425` asserts the depositor's own key without read scope on the book does not find it. `drafts-headless.test.ts:366-383` asserts a headless key's verify is refused with nothing changed, and `:399-417` that another key of the same person can verify. `ranking-isolation.test.ts` is a static test that ratings, draft state, subject and intent never reach ranking.

What is not tested in the tree: retrieval quality under the stub provider, whose vectors are near-orthogonal; a CI job runs a keyless local model on one paraphrase-versus-unrelated case. `npm run eval:ranking` runs the real pipeline over golden datasets in `eval/golden`. The PERMA, SWE-Lancer and π-Bench numbers in `docs/benchmarks.md` are self-run, and the page says the harness and frozen corpora that produced them are not yet published. They cannot be recomputed from this repository. I would want a test that a reversed preference is not served beside its reversal, which the design does not attempt.

## 11. For Your Own Build

### Steal

- **Put the deposit level on the credential.** A key minted for unattended runs whose every write is a draft, and which cannot resolve drafts, closes the self-approval path without trusting a parameter. Decide it in one predicate that fails closed on unknown values.
- **Write the visibility rule once and test the two expressions against each other.** One SQL module for set-returning reads, one function for by-id reads, and a test that they agree on every combination of facts and that no other file writes the condition.
- **Resolve and audit in one statement.** A data-modifying CTE that matches only an unresolved row, checks the actor and the write authority, and inserts the audit row from the same `RETURNING` cannot be resolved without a record.
- **Make unreadable and missing ids return identical bytes,** and test it by replacing the id in both answers.

### Avoid

- **A search verb that writes.** Every guess becomes corpus, and the project's own measurement shows an agent retrieving its own fresh guesses. If you want the trace, write it to a separate table the next search does not rank.
- **Correction by addition with the decay deferred.** Without a supersession link or a validity end, the old and new preference come back together, and the reader has to work out which is current.
- **Calling a content-hash vector cache PII-safe.** A hash of a short sentence confirms membership, and inversion of embeddings is an active research area. Delete the cache entry with the last referencing row, or say what the retention is.

### Fit

Soup.net suits a person or a small team who want several agents, across vendors, to consult one record of decisions, and who will look at a review queue. The hosted path is the easy one; self-hosting means Postgres with pgvector, an embedding provider and a backend that owns auth, OAuth and organizations. It is a poor fit where facts change and the current value must win, because it has no notion of current. It is also a poor fit for an agent loop that searches far more often than it decides, unless that loop is kept on the read-only path.

## 12. Open Questions

- Will temporal decay or a supersession link ship, and will it key on `COALESCE(decided_at, created_at)` as `ranking-config.ts:21-23` requires?
- Should an ordinary key be refused when it verifies a draft it deposited, rather than recorded as having done so?
- Should `update_recipe_book_description` respect the deposit level, since a book description reaches every member's briefing?
- What is the retention for `vector_cache` rows and uploaded files whose last referencing recipe is deleted?
- Do the benchmark corpora and harness get published, so the `docs/benchmarks.md` tables can be recomputed?

## Appendix: File Index

- **Storage and schema:** `packages/db/src/schema/traces.ts`, `audit-log.ts`, `vector-cache.ts`, `evidence.ts`, `packages/db/migrations/0037_traces_triage_ratings.sql` to `0040_api_keys_deposit_level.sql`.
- **Write path:** `apps/backend/src/services/trace.service.ts` (`submitAndSearch`, `insertEvidenceEntries`), `apps/backend/src/services/format-adherence.ts`, `apps/backend/src/lib/embeddings/enqueue.ts`, `apps/backend/src/lib/file-store.ts`.
- **Retrieval:** `apps/backend/src/services/vector-search.service.ts` (`hybridSearch`), `apps/backend/src/services/search-pipeline.ts`, `packages/domain/src/ranking-config.ts`, `trace.service.ts` (`searchWithoutLogging`).
- **Authorisation and drafts:** `apps/backend/src/authz/key-auth.ts`, `scope-sql.ts`, `draft-sql.ts`, `draft-resolution.ts`, `roles.ts`; `apps/backend/src/services/draft-verify.service.ts`.
- **Correction and deletion:** `apps/backend/src/routes/traces.ts`, `apps/backend/src/services/trace-delete.service.ts`, `trace-move.service.ts`, `audit-log.service.ts`, `audit-actions.ts`.
- **MCP and API:** `apps/backend/src/routes/mcp.ts`, `apps/backend/src/routes/keys.ts`, `apps/backend/src/auth.ts`, `apps/backend/src/routes/uploads.ts`.
- **Tests:** `apps/backend/src/routes/drafts.test.ts`, `drafts-headless.test.ts`, `drafts-resolution.test.ts`, `apps/backend/src/services/ranking-isolation.test.ts`, `audit-actions.test.ts`, `.github/workflows/ci.yml`.

Not read: the frontend beyond file names, OAuth, Google sign-in, organization directory and domain services, clustering and the recipe map, the import service, and the benchmark detail pages.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each pattern was first run against a term it ought to match.

- `git grep -n -i -E 'DELETE FROM claimnet\.audit_log|delete\(auditLog\)' -- .` — one hit, in `docs/backlog.md`, stating that none exists; control `git grep -c -E 'DELETE FROM claimnet\.traces' -- apps/backend/src` matches in three test files.
- `git grep -n -i -E 'UPDATE claimnet\.audit_log|update\(auditLog\)' -- apps packages scripts` — six statements in `anonymiseAuditLogOf` and the on-behalf metadata merge at `trace.service.ts:1013`.
- `git grep -n -i -E 'supersed' -- apps/backend/src packages/db packages/domain/src` — comments about superseded defaults and parameters only; no column, table or pointer.
- `git grep -n -i -E 'valid_(to|until|from)|invalid_at' -- packages/db/src apps/backend/src` — no schema hit; matches only OAuth error strings.
- `git grep -n -i -E 'decay|half.?life|recency' -- packages/domain/src apps/backend/src/services` — a standing constraint comment in `ranking-config.ts:21` and a stats comment; no decay lever.
- `git grep -n -E 'trace_reactions' -- apps/backend/src` (non-test, non-write) — the reaction read at `traces.ts:542-547`, book statistics and a changed-at sort; no result filter.
- `git grep -n -i -E 'tombstone' -- apps packages` — workspace-expiry wording in `integrity.ts` and `workspaces.ts`; nothing keyed on a recipe value.
- `git grep -n -E 'unlink|rmSync|fs\.rm|rm\(' -- apps/backend/src` (non-test) — no file removal; control `git grep -c -E 'writeFile' -- apps/backend/src/lib/file-store.ts` matches.
- `git grep -n -E 'resolveDraft\(' -- apps packages` (non-test) — `traces.ts:647`, `:749` and `draft-verify.service.ts:166`; the only callers.
- `git grep -n -E 'keyForcesDrafts|keyMayVerifyDrafts' -- apps/backend/src` (non-test) — read by the deposit, verify, briefing and `/check` page paths; decided in `roles.ts:160-178`.
- `git grep -l -i -E 'arxiv' -- .` — documentation and the recipe map page cite third-party papers; no paper for this system.

## History

**2026-12-15** — [`2c5c1e079b59929ad33e68badc19255092762c46`](https://github.com/AndyForest/SoupNet/commit/2c5c1e079b59929ad33e68badc19255092762c46) — first report, at 2c5c1e0 (the merge of pull request 156, the organization console, dated 2 November 2026). Five marks: `trust_state`, `scope_enforced`, `audit_log`, `human_review`, `negative_eval`; `tombstone` and `bitemporal` withheld ([section 9](#9-reliability-safety-and-trust)). Taken from the triage ranked pool. Screened before reading: three auto-run surfaces (`.claude-plugin/`, a `SessionStart` echo hook in `.claude/settings.json`, the plugin manifest), floating ranges in nine `package.json` files beside a lockfile, and `CLAUDE.md` read as data. Read with `git grep` and `sed`; nothing installed, built or run.

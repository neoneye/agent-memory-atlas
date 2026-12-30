---
title: Hybrid Retrieval Fusion
eyebrow: Pattern · Retrieval
description: Combine semantic similarity, lexical exactness, metadata filters, and bounded reranking instead of trusting one retrieval signal.
root: ../..
page_kind: pattern
stance: reporting
---

## Intent

Retrieve both conceptually related memory and exact facts, while enforcing scope and lifecycle constraints before results reach the agent.

## The problem

Vector search is good at paraphrase and topical similarity but weak on exact names, identifiers, dates, paths, and negation. Lexical search catches exact strings but misses paraphrase. Either signal alone produces avoidable blind spots.

The size of that blind spot is measurable. On LIMIT, a benchmark built to expose single-vector retrieval, BM25 reaches Recall@20 of 0.9490 where Contriever reaches 0.0265 ([Clavié et al., *Latent Terms*, arXiv:2605.29384](https://arxiv.org/abs/2605.29384), 28 May 2026). That paper also shows some of the gap is recoverable from the dense model — but recovering it is a second index, not a better read of the first. It trains a new sparse autoencoder on the retriever's frozen final-layer **token** activations and scores the resulting features with BM25 over an inverted index; the pooled embedding is never rescored. The recovery is partial (Contriever 0.0265 → 0.5100, still 0.44 short of BM25) and it does not hold everywhere — on a multi-vector model it loses ground on both LIMIT and BEIR. Read it as evidence that lexical structure exists in token-level activations and needs its own scoring machinery to be usable, which is an argument for keeping a lexical arm rather than for expecting an embedding to grow one.

## The pattern

Apply hard filters first, retrieve candidates through independent channels, normalize or rank their outputs, then fuse and cap the final context:

```mermaid
%% caption: hard filters run before any candidate is scored, three arms then produce candidates that are fused, optionally reranked, and cut to a token budget
flowchart TD
    Q["Query"] --> F["Hard scope, lifecycle,<br/>sensitivity filters"]
    F --> V["Vector<br/>candidates"]
    F --> L["BM25 / FTS<br/>candidates"]
    F --> E["Entity or<br/>exact-key candidates"]
    V --> R["Rank fusion"]
    L --> R
    E --> R
    R --> X["Optional reranker"]
    X --> B["Diversity +<br/>token budget"]
```

Reciprocal-rank fusion is a useful baseline because it combines rankings without pretending incomparable scores share a calibrated scale — the property its authors claim for it, "without regard to the arbitrary scores returned by particular ranking methods" ([Cormack, Clarke and Büttcher, SIGIR '09](https://dl.acm.org/doi/10.1145/1571941.1572114)). Weighted score fusion can work when every component has measured, bounded behavior.

**The constant is a default, not a measurement.** `k = 60` was fixed in a pilot that fused *thirty* configurations of a single search engine, over a curve flat from 30 to 100; the paper's own words are that 60 "was near-optimal, but that the choice was not critical", and 80 scored fractionally higher in the table it comes from.

What `k` controls is how much of an arm's rank ordering survives fusion. Within one arm, `k = 60` compresses the whole top 60 into a factor of 1.967× — so a first-place hit is worth barely more than a sixtieth-place one, and cross-arm agreement dominates rank position. How much agreement is worth is *not* a fixed factor: a document at rank `a` in one arm gains `1 + (k+a)/(k+b)` by also appearing at rank `b` in the other, which reaches 2× only when the two ranks coincide and falls to 1.06× for `a = 1, b = 1000`. Two more things the arithmetic alone will not tell you: how deep each arm's candidate list runs, since a document missing from an arm's top-*k* has no defined rank and is usually approximated over the union of the lists; and how correlated the arms are, since agreement between two views of the same corpus is much weaker evidence than agreement among many independently built systems.

Fusing rank-only also discards the score distribution, and the literature has measured what that costs. [Bruch, Gai and Ingber, *An Analysis of Fusion Functions for Hybrid Retrieval*, TOIS 2023 (arXiv:2210.11934)](https://arxiv.org/abs/2210.11934) sweeps a separate constant per arm over 1–100 across nine datasets, and finds NDCG "swings wildly" with them. Their reframing is worth the detour: allow one constant per arm and RRF has *m* parameters against a convex combination's *m*−1, so the fusion usually chosen for being parameter-free has one parameter more than the one it is chosen over. Three results worth carrying:

- A **convex combination** of normalized scores, with one tuned weight, beat RRF `(60,60)` on NDCG on **all nine** datasets, in-domain and zero-shot, and needs only a small tuning sample. Normalization choice barely mattered.
- **Symmetrically lowering the constant transferred.** RRF `(5,5)` matched or beat `(60,60)` on all nine.
- **Asymmetric tuning did not transfer.** `(10,4)`, tuned in-domain, improved MS MARCO 0.425 → 0.451 and then cost HotpotQA 0.675 → 0.621 and FEVER 0.721 → 0.649. In-domain the tuning discounts the lexical arm; out-of-domain that reverses.

[Akarsu et al. (arXiv:2604.01733)](https://arxiv.org/abs/2604.01733), 2 April 2026, agrees in one domain on two arms: convex combination at α = 0.5 reaches Recall@5 0.726, RRF `k = 10` 0.716, RRF `k = 60` 0.695.

So: keep 60 if you have nothing to tune against, and do not defend it as measured. If you can normalize scores and tune one weight on a small in-domain sample, that is the better-evidenced fusion. And if you tune per-arm constants, tune them on your own traffic and expect them not to survive a domain change.

## Why it works

The channels fail differently. Semantic search recalls meaning; lexical search protects exactness; metadata enforces boundaries; entity or key lookup handles structured identity. A reranker can resolve close candidates after cheaper retrieval has narrowed the set.

## Tradeoffs

- More channels add latency and operational complexity.
- Ad hoc score normalization makes rankings hard to explain.
- Heuristic bonuses can dominate if they are not bounded.
- Reranking without evaluation adds cost without known benefit.
- The final result and token limit must be enforced after fusion.

Do not call retrieval “hybrid” merely because two backends exist. The important behavior is intentional candidate fusion under one measured cutoff.

## Cost to adopt

**Build:** a second retrieval arm, a fusion step, and a way to inspect which arm
contributed each result. RRF is a dozen lines; the inspection is what makes it
maintainable.

**Forces elsewhere:** each arm needs its own index kept in sync with writes, and
a backend that silently lacks one of them degrades to single-arm search while
still reporting itself as hybrid — a failure this atlas has found more than once.

**Ongoing:** fusion weights are tuning surface, and nothing tells you they have
drifted except a benchmark you probably do not have.

**Skip it if** your corpus is small enough that exact search alone answers well.
Boring FTS over a few thousand records outperforms an untuned hybrid stack.

## Seen in the atlas

### Read these first

- [Gini](../../systems/gini-agent/) — a legible implementation: four channels named with their provenance in one header comment, fused by reciprocal rank, and a temporal arm that joins only when the query names a time.
- [HippoRAG](../../systems/hipporag/) — the alternative that does not fuse: relevance read off a Personalized PageRank diffusion seeded from query-linked entities.
- [AgentDB](../../systems/agentdb/) — a published fusion lift that recomputes from its committed result files, most of it from the lexical arm alone.
- [LlamaIndex](../../systems/llamaindex/) — composition under one token budget instead of fusion, and where that budget goes unenforced.

### Every instance

[Gini](../../systems/gini-agent/) is a legible implementation, because it
documents its channels and their provenance in a header comment: semantic cosine,
BM25 over FTS5, graph spreading activation seeded from the top semantic hits with
decay δ=0.5, and a temporal range match — fused with reciprocal rank fusion and
reranked. The temporal arm **only participates when the query contains a temporal
expression**, which is a small idea worth copying: a channel that cannot
contribute should not dilute the fusion.

[HippoRAG](../../systems/hipporag/) is the instructive alternative — it does not
fuse at all. It seeds a personalization vector from query-linked entities plus a
weak dense prior (passage nodes at 0.05) and reads relevance off a Personalized
PageRank diffusion. Multi-hop association becomes a property of the diffusion
rather than of a traversal policy or a weighted sum.

[LlamaIndex](../../systems/llamaindex/) composes instead of fusing: chat history
takes a fixed ratio of one token budget and the memory blocks contribute
independently into the remainder. The composition has a hole where the budget
should be enforced. `atruncate` is a contract no shipped block implements, the
default `priority` of `0` means *never truncate*, and a block the orchestrator
does truncate is dropped whole, so with default blocks the budget holds only if
chat history absorbs the overrun.

[Hindsight](../../systems/hindsight/) runs four arms with task-specific fusion and
cross-encoder reranking; [MemPalace](../../systems/mempalace/) contributes the
reusable rule that extracted indexes *boost* drawer ranking but never gate direct
evidence retrieval; [mem0](../../systems/mem0/),
[Basic Memory](../../systems/basic-memory/), [agentmemory](../../systems/agentmemory/)
and [Magic Context](../../systems/magic-context/) all fuse lexical and semantic
signals. [CowAgent](../../systems/cowagent/) has both arms over its chunk index,
and how they are combined is not traced in its report.
[OpenViking](../../systems/openviking/) embeds each query once into dense and
optional sparse vectors; its report does not call the sparse side lexical. [Honcho](../../systems/honcho/) keeps the arms
apart: message search is ILIKE over the content or an embedding query, never
both in one ranking.

Two cautions have strengthened with evidence. **Naming is not fusing** —
[Claude-Mem](../../systems/claude-mem/)'s ordinary text search selects semantic
rather than combining it with FTS, and [A-MEM](../../systems/a-mem/)'s "hybrid"
path is vector-only. And **silent degradation is worse than no fusion**:
[Holographic](../../systems/holographic/) redistributes its weights to
lexical-only when NumPy is missing while `is_available()` still returns `True`,
where [Moltis](../../systems/moltis/) makes the same situation explicit with a
`keyword_only()` constructor and a `has_embeddings()` predicate callers can
branch on.

[Cortexes](../../systems/cortexes/) adds a third caution: **a filter is only as strict as its weakest arm.** Its vector stream hands the `--repo` clause to Chroma, while BM25 and the wikilink graph evaluate it in Python, and until `cortex-vec` 0.9.0 the nested `$or` was ignored by one arm and never passed to the other. The repair keeps field names and comparisons in one table that raises on anything unmodelled, and a test fails when the clause producer emits a field that table lacks. Its degradation is explicit in code where [Holographic](../../systems/holographic/)'s is not — without a key the vector stream is skipped and the weights renormalized over the streams that answered — but not in the result: the cosine `score` the agent reads is `0.0` alike for no key, a failed backfill and a real zero. The same key gates writes to the lexical index.

Few systems defend their weights. [MetaClaw](../../systems/metaclaw/) replays
candidate policies against past turns and promotes one only on non-regression
across eight metrics. [Somnigraph](../../systems/somnigraph/) sets a separate
RRF constant per arm — about eight for FTS5, about seven for vectors — and a
vector weight by a named tuning study, each constant carrying its previous value
in a comment. [Uteke](../../systems/uteke/) tunes its fusion weights on a
LongMemEval subset and writes the tuning set and plateau beside the constant.
Most others, [Generative Agents](../../systems/generative-agents/) with its
hand-tuned `gw = [0.5, 3, 2]` among them, ship constants nobody has defended,
most often RRF's `k = 60`.

[Helm](../../systems/helm/) is a small correct instance — both arms and the
fusion are about 120 lines of JavaScript over rows already in memory, with no
FTS extension and no vector store — and it is a clear place to see that **fusion quality is bounded by candidate generation, not by the fusion
rule.** Its RRF is textbook (k=60, no score normalization, which is the right
refusal when you have no relevance data to calibrate against), and its belief
weight is applied as a multiplier rather than a filter so a low-confidence row is
penalized instead of excluded. Then every arm runs over
`SELECT … WHERE expired_at IS NULL ORDER BY updated DESC, confidence DESC LIMIT 500` — a hard
window ordered by **recency**. Past a few hundred active facts, the memories that
stop being candidates are the ones nothing has touched lately, which is precisely
the set of long-lived preferences the store worked hardest to establish. A
perfect ranker over the wrong 500 rows is still wrong, and no amount of fusion
tuning recovers a candidate that was never scored.

Helm is also a plain example of **silent tier degradation**. The
semantic arm is a cached MiniLM embedding if the model is on disk, and TF-IDF
cosine if it is not or if the import throws, because the TF-IDF scores are
computed first and an empty `catch {}` keeps them; with no model and fewer than
three active facts the arm is all zeros. Three materially different retrieval qualities sit behind one
output shape, with no signal to the caller. If a channel can degrade, the result should say which
channel ran.

**[Qwen MM Plugins](../../systems/qwen-mm-plugins/) closes a failure mode this
page has otherwise only described in its degradation form: the two arms can also
disagree about *what the vectors mean*.** Its dense arm reads an `embeddings.npz`
written at build time, its sparse arm is a BM25 index built over the same nodes,
and both are fused by RRF in the usual way. What is uncommon is
`check_dimension_compatibility`, which compares the stored matrix's width against
the embedding backend now answering queries and raises with a message naming the
likely cause — a memory "built with a different model than the current query
backend". A system that persists a dense index and embeds queries at read time
holds two artifacts that can drift apart with
no exception, no crash and no empty result: the dense arm keeps returning
neighbours, they are simply neighbours in a space the query never entered, and
RRF dutifully fuses that garbage with a sparse arm that is working correctly.
Fusion makes this *harder* to notice than a single-arm retriever would, because
the lexical hits keep the result list looking plausible. A width comparison at
load is a one-line check against the highest-cost silent failure in the pattern.
Qwen's loader catches the error, disables the dense arm and logs the cause, so
the mismatched vectors never rank anything; its `search_nodes` result carries no
field saying BM25 answered alone, which leaves it in the degraded-channel case
above.

The same system also shows why fusion earns its keep on content nobody wrote
prose for. Its two arms are searched over a video's extracted events, and the
lexical side reaches material the dense side systematically blurs — a name, a
score, a caption, a slide title, captured verbatim into an `OnScreenText` record.
The argument for hybrid here is not that one arm is better tuned; it is that
proper nouns and short strings on screen have no useful embedding neighbourhood
at all.

[Muninn](../../systems/muninn/) contributes the placement question this page has
not asked: **where does the access filter go?** Its fusion is one Postgres
statement — an FTS CTE ranked by `ts_rank`, a vector CTE ranked by
`embedding <=> $3`, each `LIMIT 30`, joined `FULL OUTER` on id and scored
`1.0/(60 + f.rank) + 1.0/(60 + v.rank)` — and the scope predicate
`bot_name = $5 AND ((scope = 'personal' AND user_id = $1) OR scope = 'shared')`
is written into **both** CTEs rather than wrapped around the join. On an
instance that authenticates the predicate becomes `bot_name = $5 AND user_id = $1`,
and the no-embedding fallback carries the same branch, because a fix applied to
one search function is inert on the path that takes the other.

The difference is not correctness, it is recall, and it falls on the caller with
the fewest permissions. Filter after the fusion and each arm still spends its 30
candidate slots on whatever ranks highest globally, including rows the caller may
not see; the survivors are whatever is left. Filter inside each arm and both
budgets are spent within the boundary. A reader comparing two systems cannot see
this in a benchmark — the post-filtered version returns fewer, worse results only
for the narrowest-scoped users, which is exactly the population least likely to
be in the golden set.

Muninn also shows the degradation worth having: the vector CTE carries
`embedding IS NOT NULL`, so a row saved when the embedding model was unavailable
is excluded from that arm and stays reachable through FTS, with
`getMemoriesWithoutEmbeddings` available to backfill it. One arm failing costs one
arm, not the query.

[repowise](../../systems/repowise/) supplies the failure this page's degradation
advice exists to prevent, measured. Its vector leg was bounded at a hardcoded
8-second timeout **inside `contextlib.suppress`**, while a cold index costs
*"6.3s + 13.4s ... where a warm query takes 0.19s"* — so, in the fix's own words,
*"the first query of every process expired, the leg returned `[]`, and search
silently degraded to full-text with nothing logged and `embedder_degraded` still
false."*

Three things compose into an unobservable outage, and each is worth checking
separately in any fused retriever. The budget was set from warm-path timings, so
it could never clear a cold start. The suppression made the expiry
indistinguishable from an empty result set — a fused query cannot tell "the
vector arm found nothing" from "the vector arm never ran". And the health flag
that exists to report exactly this stayed `false` throughout, so the one field an
operator would query to detect the degradation reported health. The remedy is the
shape to copy as much as the number: one shared budget rather than a constant at
each call site, an override for slow disks, and an unusable override that warns
and keeps the default *"rather than disabling the leg"*.

**Test that an arm's failure is distinguishable from an arm's empty result.** No
fused implementation on this page has that fixture, and it is the difference
between a retriever that degrades and one that degrades silently.

[Forgetful](../../systems/forgetful/) is the counterexample to keep beside these. Its README, the four-stage docstring on `search` in both of its repositories, and the recall skill the agent loads all describe *dense → sparse → reciprocal rank fusion → cross-encoder*, and the tree implements dense → cross-encoder: no FTS table, no `tsvector`, no fusion function. The identifiers the skill says are matched *"literally"* are matched by cosine over a 384-dimension embedding. A fusion that is documented and not built is worse than one never mentioned, because the query-shaping advice — put the exact error code and config key in the query — is written for the arm that is missing.

[Uteke](../../systems/uteke/) tunes the fusion and then leaves its scale. The default recall fuses two complete rankings — vector at weight 1.7 and a vector-plus-FTS5 RRF at 1.0, `k = 60` — with the tuning set and plateau written in the constant's comment, and the committed LongMemEval-S raw output recomputes the published 98.4% recall_any@5. After fusion a memory's score is the RRF sum, at most `2.7 / 61 ≈ 0.044`, and the default path then adds `0.1 × salience + 0.1 × recency`, which inside the 56-candidate window weighs about as much as the rank gap between first and thirty-fifth. `--strict` filters on the vector leg's cosine in its own field, but `--min` compares a cosine-scale number against the fused sum. RRF's virtue of not pretending incomparable scores share a scale lasts only until something downstream pretends again.

**[Claude Self-Reflect](../../systems/claude-self-reflect/) is the case for fusion, made accidentally by a system that does not fuse.** Its FTS5 arm runs only when the best semantic candidate scores below 0.5, and when it runs every hit enters at a constant 0.45 — FTS5's own `rank` orders the SQL and is then discarded, so BM25 never reaches the score. The project's own pre-registered benchmark built a proper fusion arm for comparison and measured all three: reciprocal-rank fusion over vector top-20 and FTS top-20 scored 0.813 over 396 receipt-lookup queries, vector alone 0.697, and FTS alone 0.162. Lexical exactness was the weakest single channel and worth roughly twelve points in combination — the shape this page predicts, published by a system whose shipped read path leaves those points on the table.

**[GrayMatter](../../systems/graymatter/) fuses three signals and tests the claim that one of them is a sliding window.** RRF over a vector cosine ranking, a TF-IDF keyword score with optional stemming, and recency. Two details are worth copying. Superseded facts are removed *before* anything is scored rather than filtered from the result, so a retired fact cannot occupy a slot a live one needed. And a decision record asserts that a sliding window is the special case of this ranking with all weight on recency, so the benchmark implements that window independently and asserts on every invocation that the recency-only weighting returns exactly the same fact set — a design claim turned into a check that fails when it stops holding. The published miss is equally instructive: the corpus's one failing query asked about *"roll back"* against a stored *"Rollbacks"*, which is what motivated stemming, gated on a strict-subset property rather than a net win count.

[Graft](../../systems/graft/) fuses a title-embedding vector list with BM25 over title and over body by reciprocal rank, and its lexical arms are narrower than they look. `build_scoped_fts_query` quotes each whitespace token and joins them with a space, which FTS5 reads as AND, so a sentence-length query matches only rows containing every word and the fusion quietly becomes the vector list alone. [Heimdall](../../systems/heimdall/), which vendors the same C, located this join as one cause of its measured recall.

[nano-brain](../../systems/nano-brain/) shows what a relaxation step does to the predicates around it. Its `HybridSearch` retries an empty AND lexical leg with a separate OR query that keeps the workspace predicate and has no time-range or tag parameters, so a time-filtered `memory_query` can fuse out-of-window lexical hits with an in-window vector leg. The same server's `memory_search` runs the same fallback and refuses it whenever a time filter or tags are set, with the reason in a comment. Build the fallback by changing only the match clause, or test every relaxed path with a filter the first query applied.

**[Vanilla RAG Memory](../../systems/vanilla-rag-memory/) proves its lexical arm contributes with an embedder built to be wrong.** It fuses cosine with BM25 by weighted reciprocal rank at k = 60, over one user's rows, so document frequencies are per user (`src/vanilla_rag/memory_store.py:486-511`). `MisleadingEmbedder` gives the one document holding the target term a vector orthogonal to every query. The test asserts dense mode misses that document and hybrid mode over the same file returns it first (`tests/test_memory_store.py:39-49`, `:183-198`). Under the default `hybrid` mode, multiple-choice options are appended to the BM25 query, so a distractor's words pull up chunks that mention the wrong answer. **Make one arm fail on purpose, and assert the fusion recovers.**

[Resurface](../../systems/resurface/) shows what a dense arm does to an expansion placed after the cut. BM25 over an OR query and an exact dense scan of one user's vectors are fused by RRF at k 60 and cut to `top_k`, and the shell then appends same-session neighbours only while fewer than `top_k` items are out (`core/engine.py:355-395`, `app/main.py:338-359`). The dense arm returns up to `max(top_k * 5, 50)` of the user's vectors for any query (`core/recall.py:124`), so once a user holds `top_k` vectors the list is full and the switch the image turns on adds nothing. Its neighbour gain was measured keyword-only (`METHODS.md:71-90`). The decision to switch dense on is the part to copy: gates fixed as constants before a held-out set was opened, and a ledger of exclusive-create files allowing each version one run (`eval/ruler/split.py:100-101`, `:188`, `:217-233`).

**[LRC](../../systems/lrc/) applies its privacy filter on every arm and its lifecycle filter on two of three.** `is_visible` runs in the TF-IDF, geometric and sentence-vector arms alike, while `lifecycle_allows`, which drops `Superseded` and `Suppressed` memories before the top-k cut, is called by the first two and not by `semantic_recall` (`src/memory_store.rs:6260`, `:7276`, `:6647-6703`). The release build fuses all three by default, so a memory a user asked to forget can return through the vector arm. Its negative test calls the TF-IDF arm alone (`src/memory_store_tests.rs:7547-7586`). **Put the exclusion in the filter every arm shares, and assert it against the fused result.**

[ECX (everything-claude-codex)](../../systems/everything-claude-codex/) routes instead of fusing. Its `smart_search_vault` tool counts matches of two regexes of signal words, "relate to" and "compare" for the graph and "find" and "what is" for vectors, and runs the larger arm, or both on a tie (`vault-search/smart_router_mcp_server.py:28-47`). On a tie it concatenates the two outputs under headings with no fusion, deduplication or budget (`:168-182`), and one of them is a model-written LightRAG answer rather than ranked passages. The description promises "vector RAG (text+visual)" while the vector arm queries the text collection only (`:62-71`, `:120-121`). **A router decides which arm a query never reaches; test the arm it skips, not only the one it picks.**

**[AgentDB](../../systems/agentdb/) publishes a fusion lift that recomputes, and most of it is the lexical arm.** Episode search pools at least 50 dense candidates from an exact cosine scan, fuses them with BM25 over task, input, output and critique by weighted reciprocal rank at k = 60 and weight 1, and with `rerank` adds a cross-encoder rank at weight 8 over the top 60 of each list (`src/controllers/episode-hybrid.ts:26-29`, `:125-170`). The README's LongMemEval_M rows, recall_all@5 0.630 dense, 0.719 hybrid and 0.789 with the cross-encoder, match `benchmarks/longmemeval/results/m-ms-marco-MiniLM-L-6-v2.json`, where BM25 alone scores 0.702. The harness reuses the product's BM25 index and tokenizer and not `retrieveRelevant`. When the embedding model is missing, the dense arm falls back to a whole-string hash and the fusion degrades to BM25 with noise, which no search reply reports.

**[NeuroStrata](../../systems/neurostrata/) fuses by default under a README that says it never does.** The README describes three alternative surfaces, an HNSW index, Tantivy and an in-house BM25, whose *"scores are never fused"* (`README.md:32`). The MCP tool's default `hybrid` mode runs an exact `array_distance` scan over every row of the namespace, with no vector index created anywhere in `src/`, fetches Tantivy ranks with the principal fixed to `admin`, and combines vector rank, lexical rank, symbol match, graph co-occurrence and feedback by reciprocal rank at k = 60 (`src/store/ladybug.rs:175-218`, `:365-368`, `:1404`; `src/graph_read/hybrid.rs:42`). The committed retrieval eval ran every arm in the unfused `default` mode, so the fused path the agent uses has no committed measurement.

**[Turbo Quant Memory](../../systems/turbo-quant-memory/) derives its own fusion ceiling, and its default call sits under it.** BM25 runs only when the top dense hit is below 0.82, and is fused by reciprocal rank at k = 60 with weight 0.9; the constant's comment records the sweep that moved it from 0.3 (notes MRR 0.402 to 0.561 at no cost on docs), and works out that at 0.3 an FTS-only row could never outrank a vector-only one, so the lane only reordered (`src/turbo_memory_mcp/retrieval_index.py:94-136`). The same arithmetic caps an FTS-only row at rank 8, and the comment says a caller asking for fewer *"will never see an FTS-only hit"*. `semantic_search` defaults to a limit of 5 and passes it to the fused cut in project scope (`src/turbo_memory_mcp/server.py:584`, `src/turbo_memory_mcp/retrieval.py:197-199`), so in the default call BM25 adds nothing the dense lane did not already return. The cut is then rescored on a distance scale, which makes the limit at the fusion step, not the final ranking, the decision about which lane contributes.

**[Czip](../../systems/czip/) re-reads every vector hit from the current source before fusing it.** Its job index fuses BM25 over title, tags and text with a local EmbeddingGemma arm by reciprocal rank at k = 60, weights 1.0 and 0.8; each semantic candidate is fetched again from the `sources` table and dropped when its stored hash differs or its extracted case list lacks the case the query named, and a query holding a number the case does not explain never takes the semantic arm (`is_kaynagi.py:80-121`). Tests require a stale vector and another case's record absent from populated results, with the semantic backend mocked (`tests/test_semantic_retrieval.py:28-35`).

**[Recall (edheltzel)](../../systems/recall-edheltzel/) shares one exclusion across its legs and writes two others per query.** The duplicate predicate is a function the FTS5 leg, the sqlite-vec leg and the brute-force scan each call, tested on each path (`src/lib/dedup.ts:252-259`, `tests/commands/dedup.test.ts:448-491`). The decision status and the project are written into the FTS5 SQL only; `hybridSearch` passes the project to the keyword leg and not to `vectorSearch`, and a vector hit's text is looked up by id with no status check, so a superseded decision or another project's record enters the fusion (`src/mcp-server.ts:303-455`, `src/lib/memory.ts:463-465`, `:716-725`). **Every predicate the keyword leg applies belongs in the function the vector leg calls.**

**[dsh-neo4j-memory](../../systems/dsh-neo4j-memory/) makes the verbatim passage its second arm and tests each arm before fusing.** Both routes are exact cosine scans over Neo4j Events, one on the extracted summary's vector and one on the best 800-character chunk of the stored source, sharing one filter predicate and taking 40 each; they fuse by reciprocal rank at k = 60 with a 0.10 query-term bonus, and MMR at lambda 0.75 counts shared chunk hashes as redundancy (`src/store.ts:392-414`, `src/retrieval.ts:31-68`). The integration case captures each route's rows before fusion and asserts every one is inside the requested session, with the comment that fusion must not hide an out-of-scope candidate (`tests/evidence-integration.test.mjs:69-73`). The scans make every query linear in the store.

**[Agent Memory Engine (ljftwq-dev)](../../systems/ljftwq-dev-agent-memory-engine/) lets the lexical arm walk around the semantic gate.** Fifteen sqlite-vec neighbours are dropped beyond L2 0.9 unless FTS5 also found them, and the BM25 query joins every token with `OR` (`engine/recall.py:164-168`, `engine/db.py:246`). RRF at k 60 is divided by `2/61` into 0..1, and an optional cross-encoder replaces that relevance for the whole gated pool, because reranking a slice under min-max scaling sank borderline rows below unreranked ones (`engine/recall.py:153-191`, `:194-221`). Half the final score is decay strength. A row sharing one ordinary word with the query passes the gate. **A gate on one arm with a bypass from the other filters the vector arm only; say so, or gate the fused list.**


**[Textrawl](../../systems/textrawl/) fuses correctly inside each store and then sorts across stores by raw score.** Its memory function runs full text and pgvector under one expiry predicate and fuses them by reciprocal rank at k 60; the document and conversation functions fuse the same way, so no fused score exceeds 2/61 (`scripts/setup-db-memory.sql:162-206`, `scripts/setup-db.sql:122-123`). The `ask` tool then appends insights at a fixed 0.5 and sorts the union, so every insight it returns outranks every fact, document and conversation, dismissed insights included (`src/tools/ask.ts:136-158`). **A merge across stores needs its own fusion; a constant beside RRF sums is the ranking.**

[Goolux](../../systems/goolux/#10-tests-evals-and-benchmarks) adds the 12 most recent eligible facts after fusing word and vector results. Its cross-session task asks about a fact just saved. To measure what fusion contributes, push the target out of the recent list and check the ids selected for the prompt.

## Tests to require

- Exact identifiers, paraphrases, dates, negation, and typo cases.
- Scope leakage and lifecycle filtering before ranking.
- Ablations for each retrieval channel.
- A sweep of the fusion constant on *your* corpus and arm count, not the paper's — and a check that whatever you pick still holds on data you did not tune against, because per-arm tuning is the setting that has been measured failing to transfer.
- Hard assertions that `@k` evaluates exactly the first `k` results.
- Token-volume and latency reporting.
- Stable tie-breaking and bounded heuristic contributions.

## Related patterns

- [Scope as a first-class key](../scope-as-a-first-class-key/)
- [Source-diverse context](../source-diverse-context/)
- [Evidence before belief](../evidence-before-belief/)

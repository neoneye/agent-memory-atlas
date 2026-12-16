---
title: "MCP Engram Memory"
eyebrow: "A .NET MCP memory server with tenant partitions, lifecycle physics and a governed knowledge sidecar"
description: "A local .NET MCP memory server with hybrid search, namespace ACLs and background decay, plus an evidence-pinned governed knowledge store recall consults."
root: ../..
page_kind: system
source_name: "wyckit/mcp-engram-memory"
source_url: https://github.com/wyckit/mcp-engram-memory
archive_name: "wyckit--mcp-engram-memory"
revision: eb8ad0125c7bc9a83aecf5ffedcb3f60285dc5f9
revision_url: https://github.com/wyckit/mcp-engram-memory/commit/eb8ad0125c7bc9a83aecf5ffedcb3f60285dc5f9
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with PackageLicenseExpression in all three csproj files; no rider. The bge-micro-v2 embedding model is downloaded at build time and bundled, under its own licence"
size: "55,156 lines of C# in 192 files under src; the memory path is CognitiveIndex.cs (2,695 lines), NamespaceStore.cs (1,391), CompositeTools.cs (1,519) and the governance stores under Services/Governance"
activity: "269 commits from 27 February to 20 November 2026, 213 by Chad Sandor, 50 by Wyck, 3 by wyckit, 2 by copilot-swe-agent[bot] and 1 by Claude; version 2.1.0"
tests: "1,921 xUnit Fact and Theory cases in 198 files; the default CI run excludes the MSA, RecallScale, IndependentRecall, T2Benchmark and LiveBenchmark categories"
capabilities: "scope_enforced, audit_log, negative_eval"
capability_evidence:
  scope_enforced: "main memory store, tenant and namespace partition | src/McpEngramMemory.Core/Services/CognitiveIndex.cs:1464-1484, src/McpEngramMemory.Core/Services/NamespaceStore.cs:566, src/McpEngramMemory/Tools/CompositeTools.cs:245, :298-301, src/McpEngramMemory.Core/Services/Sharing/NamespaceRegistry.cs:395-426 | CognitiveIndex.Search composes NsKey(TenantId, Namespace) and reads only that partition, whose members are bucketed by each entry's stored TenantId; recall checks NamespaceAccess.CanRead on a named namespace and filters the broadcast list through it. Limits: tenant and AGENT_ID are process environment, not authentication; the default identity, no AGENT_ID and no tenant, passes every HasAccess check, so the common deployment is scoped only by the namespace the model names | tests/McpEngramMemory.Tests/CognitiveIndexTenantTests.cs:79-98 Search_IsScopedToTenant"
  audit_log: "governed knowledge store, written by promote_knowledge | src/McpEngramMemory.Core/Services/Governance/Persistence/FileGovernedKnowledgeStore.cs:97-113, :232-234, src/McpEngramMemory.Core/Services/Learning/GovernedLearningCoordinator.cs:87-115, src/McpEngramMemory/Tools/GovernedLearningTools.cs:47-119 | CommitPromotionAsync appends the new content-addressed version, a DerivedFrom provenance assertion naming actor, sources, verifier and audit event, and the Commit-phase audit record numbered count+1; nothing removes a version, assertion or record, and a load rejects a snapshot whose audit sequence is not dense. Limits: covers only the governed store, reached by promote_knowledge in the full profile with AGENT_ID and MEMORY_TENANT_ID set; the snapshot is rewritten whole and is not hash-chained; the ordinary memory store has only audit.journal, which names each call's tool and principal but not the entry it changed, and the background decay, consolidation and accretion passes write with no record at all | tests/McpEngramMemory.Tests/GovernedLearningToolsTests.cs:18-57 PromoteKnowledgePublishesReceiptBoundAuditProvenanceAndActiveAsset"
  negative_eval: "main memory store, tenant and namespace partition | tests/McpEngramMemory.Tests/CognitiveIndexTenantTests.cs:79-98 | Search_IsScopedToTenant stores the same (ns, id) and vector under tenant-a and tenant-b and asserts each tenant's search returns exactly one row carrying its own text, so the case needs the right row present and the other absent. The MCP-level cases in NamespaceAclEnforcementTests.cs:112-119 and :152-160 assert only that a secret string is absent from Bob's reply, with no positive control in the same reply | tests/McpEngramMemory.Tests/CognitiveIndexTenantTests.cs:79-98 Search_IsScopedToTenant"
stack_storage: "files, sqlite"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A CognitiveEntry: free text with a 384-dimension bge-micro-v2 vector, namespace, tenant, category, flat metadata, lifecycle state stm, ltm or archived, activation energy and access count. Beside it, an optional governed knowledge version: a claim with maturity, status, validity times and hash-pinned evidence"
  storage: "In-process partitions keyed by tenant and namespace, persisted on a 500 ms debounce to one JSON file per namespace by default, or SQLite in WAL mode, or SQL Server; graph edges and clusters in global files; governance snapshots and an fsynced audit.journal under a separate governance directory"
  retrieval: "Per-partition vector search with HNSW above a size threshold, BM25 with synonym expansion fused by RRF, pseudo-relevance feedback on weak hits, token reranking, graph-neighbour expansion and spectral reranking; archived rows excluded unless deep_recall is used; an omitted namespace routes to an expert or broadcasts over readable namespaces"
  write: "The agent calls remember, store_memory or reflect; remember blocks a different id at cosine 0.95 or more in the same namespace, warns from 0.90, upserts synchronously and auto-links neighbours from 0.65"
  update_delete: "Upsert by id replaces the entry in place with no history; delete_memory hard-deletes with an edge and cluster cascade; decay, consolidation and feedback move lifecycle state; merge_memories archives the duplicate; uncollapse_cluster reverses a collapse from its record"
  scoping: "Tenant from MEMORY_TENANT_ID and agent from AGENT_ID, both process environment; namespace named by the model per call; ownership claimed on first write to an empty namespace and shared by grant; the default identity with no tenant reads and writes everything"
  integration: "A stdio MCP server with 17, 39 or 63 tools by profile, every call wrapped by a Constitution filter that audits it; harness files for Claude Code, Copilot, Gemini and Codex tell the agent to recall first; the Core library embeds in any .NET host"
  background: "Decay every 15 minutes in every profile; in standard and full, consolidation every 24 hours, auto-link every 6 hours, accretion every 30 minutes and diffusion-basis warmup; no model call in any of them"
  trust: "Lifecycle state ranks and archives, not believes; superseded is read from the text; recall annotates conflicting claims and can mark one resolved by a governed knowledge version whose evidence hashes, lineage and audit receipt re-verify, and returns both hits either way"
  strengths: "A tenant key validated against partition forgery at every boundary; denials shaped as empty results; a governed promotion that pins every source by hash and is re-verified at read time rather than trusted; dense, cross-process audit sequencing; a large suite whose isolation cases name the defect each one closed"
  risks: "Isolation is cooperative: identity is environment and the default deployment has none; the Constitution filter denies only unmapped tools in the shipped server; remember replaces an existing id with no history; the ordinary store's audit names tools, not entries; background passes rewrite lifecycle unrecorded; governed status values beyond Active and Disputed have no producer"
---

## 1. Executive Summary

MCP Engram Memory is a local .NET MCP server and library that keeps agent-written text in tenant- and namespace-keyed partitions, searched by hybrid BM25 and vectors and aged by background decay. Its boundary work is notable: tenant keys are validated against partition-key forgery, denials look like empty results, and a governed knowledge store pins its evidence by hash and re-verifies it at read time. The weakness is underneath. Identity is two environment variables that the default deployment leaves unset, `remember` on an existing id replaces it with no history, and the ordinary store's audit names the tool called, not the memory changed.

The project calls itself a "governed, local-first cognitive memory kernel". That governance is real in Core and thin in the shipped server. Every MCP call passes through `ConstitutionMcpFilter`, which writes an append-only audit record, but the only rule the server registers checks a digest the filter computes itself, so no mapped tool is ever denied. The Teacher, Verifier and promotion pipeline is reachable through one tool, `promote_knowledge`, in the full profile with a non-default `AGENT_ID` and a tenant. Its output is read in one place: recall's conflict annotation.

**Licence.** MIT, in `LICENSE` and in `PackageLicenseExpression` of all three `.csproj` files, with no rider. The one component under other terms is the bge-micro-v2 ONNX model. `McpEngramMemory.Core.targets` downloads it from Hugging Face at revision `72908b7` during the build, checks a SHA-256 and bundles it into the package (`src/McpEngramMemory.Core/build/McpEngramMemory.Core.targets:12-15`). The tree carries no copy of the model's licence; the README states it is MIT.

## 2. Mental Model

**A memory is a string the agent chose to keep.** Nothing is extracted. The agent calls `remember` with an id, a namespace and text. The server embeds `prefix + text`, refuses the write if another id in the same namespace scores 0.95 or more, and otherwise upserts it as `stm` (`src/McpEngramMemory/Tools/CompositeTools.cs:100-196`). The same id replaces the earlier entry outright. Nothing about the memory says whether it is true; the server's own security policy says it *"stores whatever text the connected agent writes and returns it verbatim"* (`SECURITY.md:66-77`).

**Lifecycle is activity, not belief.** `stm`, `ltm` and `archived` are positions on an activation-energy curve. Decay moves an `stm` entry whose energy fell below its threshold to `ltm`, and an `ltm` entry below the archive floor to `archived` (`src/McpEngramMemory.Core/Services/Lifecycle/LifecycleEngine.cs:303-308`). Consolidation promotes well-connected `stm` to `ltm` and archives `ltm` whose smoothed graph activation cooled (`:481-487`). Default search reads only `stm` and `ltm` (`src/McpEngramMemory.Core/Services/Retrieval/VectorSearchEngine.cs:60`); `deep_recall` reads archived entries and can resurrect them. A memory dies by `delete_memory`, by being replaced under its id, or never.

**Supersession is a word in the text.** `RecallFreshness.IsSuperseded` matches `[superseded]`, `obsolete:` or *"this decision is now superseded"* at read time (`src/McpEngramMemory/Tools/RecallFreshness.cs:11-34`). A matching hit ranks below current ones when the query asks about the present. Nothing stores the judgement, and nothing writes the marker except the agent.

**Contradiction is detected per recall and resolved only by governed knowledge.** Recall parses each selected hit with a closed English claim grammar and pairs conflicting claims about one subject in one namespace (`src/McpEngramMemory/Tools/RecallConflictDetection.cs:6-11`). A pair is marked `resolved` only when exactly one side carries a `recallKnowledge` metadata pointer to a governed version. That version must be `Active`, at least `Supported`, inside its validity window and free of contradicting evidence. Its provenance and audit receipt must re-verify, and every cited source must still hash to its recorded value and state the disputed claim (`src/McpEngramMemory/Tools/RecallEvidenceResolution.cs:82-151`). The resolution is an annotation. Both hits are still returned (`src/McpEngramMemory/Tools/CompositeTools.cs:1000-1021`).

**Governed knowledge is the one epistemic state machine, and it barely moves.** `promote_knowledge` writes a version with `KnowledgeStatus.Active`, or `Disputed` when contradicting sources were named, and `KnowledgeMaturity.Supported` (`src/McpEngramMemory/Tools/GovernedLearningTools.cs:144-150`). `Superseded`, `Withdrawn` and the other maturities are declared and never assigned (`src/McpEngramMemory.Core/Models/Knowledge/KnowledgeModels.cs:46-61`). A version, once committed, is immutable. A later promotion of the same artifact appends a new version and moves the active pointer.

```mermaid
%% caption: Memories are agent strings that move by activity; the governed sidecar is consulted only to annotate a conflict, and both conflicting hits are returned regardless
flowchart TD
  call["Agent calls remember<br/>id, ns, text"]
  call --> filt["ConstitutionMcpFilter:<br/>audit.journal records<br/>tool, principal, outcome"]
  filt --> acl{"NamespaceAccess<br/>may write ns?"}
  acl -->|"no"| deny["owned by<br/>another agent"]
  acl -->|"yes"| dup{"Other id in ns at<br/>cosine 0.95 or more?"}
  dup -->|"yes"| blocked["duplicate_blocked,<br/>nothing written"]
  dup -->|"no"| stm["Upserted as stm;<br/>same id replaced"]
  stm --> life["Decay every 15 min,<br/>consolidation every 24 h"]
  life --> ltm["ltm"]
  ltm --> arch["archived:<br/>out of default search"]
  arch ~~~ rec
  rec["recall: one tenant and<br/>ns partition, CanRead"]
  rec --> conf{"Two hits state<br/>conflicting claims?"}
  conf -->|"no"| out["Hits returned,<br/>access recorded"]
  conf -->|"yes"| gov{"One cites a governed<br/>version: Active, hashes,<br/>lineage, receipt valid?"}
  gov -->|"yes"| res["Conflict marked resolved;<br/>both hits returned"]
  gov -->|"no"| unres["Conflict left<br/>unresolved"]
  unres ~~~ prom
  prom["promote_knowledge:<br/>full profile, AGENT_ID<br/>and tenant set"]
  prom --> ver["Verifier: cited sources<br/>still hash the same"]
  ver --> snap["Governed snapshot:<br/>version, provenance,<br/>audit record appended"]
  snap -.->|"read by"| gov
```

## 3. Architecture

Three NuGet packages ship from one solution: `McpEngramMemory.Core`, the engine; `McpEngramMemory`, a .NET global tool running a stdio MCP server on `ModelContextProtocol` 2.2.0; and `McpEngramMemory.Synthesis.Onnx`, an optional in-process generator for hosts embedding Core. Targets are .NET 8, 9 and 10.

`Program.cs` wires everything as singletons (`src/McpEngramMemory/Program.cs:59-224`). Storage is `PersistenceManager` (one JSON file per namespace, debounced 500 ms) unless `MEMORY_STORAGE` selects SQLite or SQL Server (`:59-85`). `CognitiveIndex` holds every loaded partition in memory with a BM25 index, an HNSW index above a size threshold, and Int8-quantized vectors for `ltm` and `archived`. A `KnowledgeGraph` and `ClusterManager` keep edges and clusters in global files keyed by tenant. Governance lives in a separate directory: four file stores, an fsynced `audit.journal`, and per-artifact governed snapshots (`:172-199`). The Constitution provider is in-memory and starts from the root constitution only (`:184`).

Background work is six hosted services, gated by profile (`src/McpEngramMemory/BackgroundWorkerRegistration.cs:13-16`). The `minimal` profile runs embedding warmup and decay every 15 minutes. `standard` and `full` add accretion every 30 minutes, consolidation every 24 hours, auto-link every 6 hours and diffusion-basis warmup. None calls a model. `synthesize_memories` calls a local Ollama daemon when asked (`:136-144`).

Four registered stores have no consumer in the server: `FileConstitutionVersionStore`, `FileKnowledgeAssetStore`, `FileConstitutionDecisionStore` and `IProvenanceStore` (`src/McpEngramMemory/Program.cs:185-189`). The authorization-first `RetrievalPlanner` and `ContextCompiler` are Core APIs that the server never calls. The README says these remain for embedding hosts.

### Deployment and ergonomics

Nothing besides the process has to run. The embedding model is bundled, so storing needs no key and no network. One-line installers for Windows and POSIX clone and build the repository; `dotnet tool install --global McpEngramMemory` or a Docker image are the alternatives. The default store is human-readable JSON with checksums. SQLite rows hold the same JSON in a column. Upgrading from 2.0 needs a manual data migration, because the old package manager removed version-local data on replacement. The 2.1 server now resolves a user data directory instead (`src/McpEngramMemory/Program.cs:49-53`).

## 4. Essential Implementation Paths

- **Capture.** `CompositeTools.Remember` (`src/McpEngramMemory/Tools/CompositeTools.cs:100-196`): write check (`:113`), duplicate search at 0.90 with a block at 0.95 (`:125-135`), `CognitiveIndex.Upsert` after `TryAcquireWriteAccess` claims an empty namespace (`:138-142`), then edges at 0.65 or more unless a bare id is shared across namespaces. `store_memory` skips the duplicate check and accepts a vector and any lifecycle state (`src/McpEngramMemory/Tools/CoreMemoryTools.cs:87-98`).
- **Retrieval.** `CognitiveIndex.Search` validates the namespace, composes `NsKey(tenant, ns)` and holds the partition read lock for the whole search (`src/McpEngramMemory.Core/Services/CognitiveIndex.cs:1464-1610`). Hybrid mode fuses vector and synonym-expanded BM25 by RRF, re-runs with pseudo-relevance feedback when the top score is under 0.04, and escalates vector-only search to hybrid under 0.50.
- **Recall routing.** `RecallAsync` (`src/McpEngramMemory/Tools/CompositeTools.cs:203-328`): a named namespace is checked with `CanRead` (`:245`). With none, the legacy identity tries expert routing (`:256-258`); when no expert answers, every identity broadcasts over `GetNamespaces(tenant).Where(CanRead)` (`:298-301`).
- **Context assembly.** `get_context_block` returns `ltm` entries accessed at least twice, sorted by id for a stable prompt prefix (`src/McpEngramMemory/Tools/CompositeTools.cs:457-504`). Injection is the agent's choice; nothing hooks a turn.
- **Correction.** `delete_memory` resolves the id within the tenant, checks write access and cascades through `TopologyCascade` (`src/McpEngramMemory/Tools/CoreMemoryTools.cs:492-561`). `merge_memories` archives the duplicate. `promote_memory` and `memory_feedback` move lifecycle state.
- **Governed promotion.** `GovernedLearningTools.PromoteKnowledge` (`src/McpEngramMemory/Tools/GovernedLearningTools.cs:47-119`) builds a fixed draft, runs `CurrentEvidenceVerifier` (`:240-267`) and hands the result to `GovernedLearningCoordinator`, which audits a Precondition, mints a Commit receipt and calls `FileGovernedKnowledgeStore.CommitPromotionAsync` (`src/McpEngramMemory.Core/Services/Learning/GovernedLearningCoordinator.cs:58-117`).
- **Audit.** `ConstitutionMcpFilter.InvokeAsync` (`src/McpEngramMemory/ConstitutionMcpFilter.cs:131-204`) and `ConstitutionKernel.EvaluateAndAppendAsync` (`src/McpEngramMemory.Core/Services/Constitution/ConstitutionKernel.cs:95-149`) write to `FileConstitutionAuditStore`.
- **Tests.** `tests/McpEngramMemory.Tests/`, 198 files.

## 5. Memory Data Model

```text
CognitiveEntry  (src/McpEngramMemory.Core/Models/CognitiveEntry.cs)
  id, vector[384], text, ns, tenantId, category, metadata{string:string}, keywords
  lifecycleState: stm | ltm | archived     createdAt, lastAccessedAt, accessCount
  activationEnergy, revision, lifecycleRevision (equality-only witnesses)
  isSummaryNode, sourceClusterId, sourceClusterStamp, sourceClusterInstance

KnowledgeVersion  (src/McpEngramMemory.Core/Models/Knowledge/KnowledgeModels.cs)
  ArtifactRef(tenant, ns, Knowledge, id, version), claim
  maturity: Proposed | Hypothesized | Supported | Verified | Established
  status:   Active | Disputed | Superseded | Withdrawn
  BitemporalValidity(createdAt, recordedAt, validFrom, validUntil, verifiedAt, supersededAt)
  EpistemicProfile (six calibrated components), supporting/contradicting EvidenceReference
  (artifact, contentHash, observedAt, sourceKey, permissions), constitution hash

ConstitutionAuditRecord  (src/McpEngramMemory.Core/Models/Constitution/AuditModels.cs:6-41)
  sequence, eventId, operationId, tenantId, principalId, phase, outcome,
  constitutionVersionHashes, findingCodes, occurredAt
```

Scope is `(tenantId, ns, id)`. The tenant is trimmed, capped at 64 characters, and refused if it holds any control character, because the partition key joins tenant and namespace around U+001F (`src/McpEngramMemory.Core/Models/Tenancy.cs:36-76`). The namespace is capped at 128 characters and validated the same way (`src/McpEngramMemory.Core/Models/CognitiveEntry.cs:141-150`). Ownership and grants live as entries in a `_system` namespace (`src/McpEngramMemory.Core/Services/Sharing/NamespaceRegistry.cs:431-436`).

Graph edges and cluster memberships are keyed `(tenant, id)` with no namespace. Two entries sharing an id in different namespaces of one tenant therefore share one graph node. The topology tools refuse to act on such an id and leak one existence bit, which `SECURITY.md:157-205` documents as a residual.

The entry has one time axis. `createdAt` is set at construction and reset on every replacement. The governed version's `validFrom` is always `UtcNow` in the shipped path (`src/McpEngramMemory/Tools/GovernedLearningTools.cs:147`, `:232`).

## 6. Retrieval Mechanics

Retrieval is tool-mediated: the agent calls `recall`, `search_memory`, `cross_search` or `deep_recall`. The harness files tell it to search at the start of every conversation (`examples/CLAUDE.md:24-34`). Each search runs inside one `(tenant, ns)` partition. Candidate generation scales the vector pool with namespace size, BM25 adds keyword rescue subject to the same `minScore`, and RRF fuses them. A category boost, optional MMR diversity, a token reranker and spectral reranking over a graph-Laplacian basis follow. Graph expansion adds neighbours whose namespace the caller can read.

Recall adds a question-interpretation layer on top: `RecallQueryEvidence`, `BroadRecallIntent`, `RecallHistorySelection` and the freshness cues decide whether the query wants the current value, a history or a compound answer. These are regular expressions over English, with dedicated fixtures under `tests/McpEngramMemory.Tests/Fixtures/`. Recall records an access on every returned hit (`src/McpEngramMemory/Tools/CompositeTools.cs:1012`), which feeds decay, so reading is a write.

Nothing bounds the injected size beyond `k` and the context block's `maxEntries`. The context block is the one surface built for a provider's prompt cache: sorted by id, with an optional header that can be turned off so that a statistics change does not invalidate it.

## 7. Write Mechanics

Writes are synchronous on the tool call. The upsert lands in memory under the partition write lock and is readable by the next search immediately; the JSON or SQLite flush follows on a 500 ms debounce (`src/McpEngramMemory.Core/Services/Storage/PersistenceManager.cs:99`). A crash inside that window loses the write. The `remember` path embeds once and searches the namespace twice, so its cost is two partition searches and one local ONNX inference.

Deduplication is the 0.95 block and the 0.90 warning, both within one namespace and both on vectors. Exact text under a new id passes if the contextual prefix or category changes the embedding enough. There is no extraction prompt and no model on the write path.

The background passes rewrite lifecycle state across every loaded partition of every tenant: decay every 15 minutes, consolidation daily. They touch each entry's energy and state rather than its text. Accretion finds DBSCAN clusters every 30 minutes and queues them as pending collapses. In standard and full profiles it also writes extractive summary entries without archiving members (`src/McpEngramMemory.Core/Services/Intelligence/AccretionBackgroundService.cs:136-137`). A collapse that archives members needs `collapse_cluster`, an agent tool (`src/McpEngramMemory/Tools/AccretionTools.cs:41-62`), and is reversible from its collapse record.

Conflict handling at write time is absent: `remember` checks similarity, not contradiction. `find_contradictions` reports `contradicts` edges and high-similarity pairs on demand.

## 8. Agent Integration

The MCP surface is 17 tools in `minimal`, 39 in `standard` and 63 in `full`. The agent holds every verb in its profile, including `delete_memory`, `promote_memory`, `merge_memories`, `collapse_cluster`, `share_namespace` and, in full, `promote_knowledge`. Every tool carries read-only, destructive, idempotent and open-world metadata. Harness files for Claude Code, Copilot, Gemini and Codex describe a recall-first, reflect-at-end routine and suggest running memory calls in cheaper sub-agents (`examples/CLAUDE.md`, `GEMINI.md`). No hook injects context automatically.

Identity is bound once at startup from `MEMORY_TENANT_ID` and `AGENT_ID` (`src/McpEngramMemory/Program.cs:155-171`). A tenant without an agent id refuses to start. Several agents sharing one server share one identity, and the policy states that per-subagent identity is not available from MCP hosts (`SECURITY.md:79-87`). Core embedders supply their own `IPrincipalContext`.

## 9. Reliability, Safety, and Trust

**The read boundary is carefully built and cooperatively bound.** Every tool class takes `NamespaceAccess` as a dependency, so whether a tool checks is visible in its constructor (`src/McpEngramMemory/Tools/NamespaceAccess.cs:9-20`). Denied reads return the same text as an empty namespace, and id lookups that hit an unreadable or ambiguous entry return not-found. An identified agent cannot inherit an unregistered namespace; a write may claim one only if it is empty (`src/McpEngramMemory.Core/Services/Sharing/NamespaceRegistry.cs:407-415`). All of it keys off environment variables. The default identity passes `HasAccess` unconditionally (`:397-399`), and `SECURITY.md:225-229` records that through v1.4.0 the ACL protected nothing. That history is the reason `NamespaceAclEnforcementTests` exists.

**The Constitution filter audits; in the shipped server it does not authorize.** The filter maps 63 tool names to operation kinds and denies an unmapped name (`src/McpEngramMemory/ConstitutionMcpFilter.cs:144-179`). For a mapped tool it builds an envelope with no inputs, no target and a payload hash it computes itself (`:214-234`). The only registered rule denies an invalid digest or a cross-tenant reference (`src/McpEngramMemory.Core/Services/Constitution/AuditEnvelopeConstitutionRule.cs:26-39`). Root constraints allow every operation kind (`src/McpEngramMemory.Core/Models/Constitution/ConstitutionModels.cs:63`), and nothing in the server publishes an overlay. `SECURITY.md:212` calls preconditions *"the authorization boundary"*; with this configuration the boundary admits every mapped call, and `NamespaceAccess` does the actual refusing.

**The audit has two tiers and the useful one is narrow.** `audit.journal` is append-only, fsynced for every mutating or denied record, densely sequenced under a cross-process lock and recovered past a torn tail (`src/McpEngramMemory.Core/Services/Governance/Persistence/FileConstitutionAuditStore.cs:6-17`). A record holds the operation id `mcp:<request>:<tool>`, principal, tenant, phase and outcome. It holds neither the memory id nor the argument digest, so it answers who called `delete_memory` and when, not what was deleted. The governed snapshot does answer what changed: each commit appends a version, a provenance assertion and an audit record whose operation id names artifact and version (`src/McpEngramMemory.Core/Services/Governance/Persistence/FileGovernedKnowledgeStore.cs:97-113`). That earns `audit_log` for the governed store alone. Decay, consolidation, accretion summaries and merges write without either record.

**Governed promotion pins evidence and trusts the producer.** `promote_knowledge` refuses the legacy identity (`src/McpEngramMemory/Tools/GovernedLearningTools.cs:57-61`). It hashes each cited source and commits only if the hashes are unchanged at commit (`:240-267`, `:172-182`). The verifier checks that sources did not change, not that they support the claim. The same agent writes the sources and names the claim. The read-side check partly repairs this: a resolution needs every cited source to parse to the disputed claim (`src/McpEngramMemory/Tools/RecallEvidenceResolution.cs:143-148`). Permissions narrow to `Read` for the promoting principal, so a version cannot grant more than its sources (`src/McpEngramMemory/Tools/GovernedLearningTools.cs:203-207`).

**Prompt-injected memory is out of scope by policy.** The policy names memory poisoning and leaves content vetting to the host (`SECURITY.md:62-77`). Auto-linking and consolidation spread a poisoned entry's activation to its neighbours, as the policy says.

**Marks withheld, and why.**

- **`trust_state`.** `KnowledgeStatus` is a discrete field and `Disputed` withholds a version from resolving a conflict (`src/McpEngramMemory/Tools/RecallEvidenceResolution.cs:102`). Withheld for three reasons. The value is fixed when the version is written and no path moves it. `Superseded` and `Withdrawn` have no producer. And what the state gates is an annotation: neither governed versions nor memories are withheld from retrieval by it.
- **`human_review`.** `KnowledgePromotionEvaluator` returns `RequireApproval` unless a verifier of kind `HumanApproval` passed (`src/McpEngramMemory.Core/Services/Learning/KnowledgePromotionEvaluator.cs:67-71`). Nothing in `src` produces `RequireApproval` or a `HumanApproval` verifier; the shipped path passes one deterministic verifier. The pending-collapse queue is drained by `collapse_cluster` and `dismiss_collapse`, both on the agent's tool surface.
- **`bitemporal`.** `BitemporalValidity` separates `validFrom` from `recordedAt` and recall checks the window (`:108`). The one producer sets `validFrom` to `UtcNow` and `validUntil` to null, and `promote_knowledge` takes no validity argument.
- **`tombstone`.** `delete_memory` hard-deletes and `dismiss_collapse` excludes members by id from future scans. Nothing keyed on a value refuses a later write.

## 10. Tests, Evals, and Benchmarks

The suite is large and specific. 1,921 `[Fact]` and `[Theory]` cases sit in 198 files, and many file headers name the defect a file closes, such as the ACL that was checked in one tool only. Isolation has its own files: tenant search, ACL enforcement through the tool classes, bare-id topology, tenant structure isolation and partition-key forgery. `Search_IsScopedToTenant` stores one `(ns, id)` under two tenants and asserts each tenant gets exactly its own row (`tests/McpEngramMemory.Tests/CognitiveIndexTenantTests.cs:79-98`). That is the `negative_eval` case. The MCP-level ACL cases assert that Bob's reply lacks Alice's secret with no positive row in the same reply, so an empty recall would also pass them (`tests/McpEngramMemory.Tests/NamespaceAclEnforcementTests.cs:112-119`, `:152-160`).

Governance tests cover receipt-bound promotion, stale CAS, forged promoted outcomes, dense audit sequences across store instances and tamper rejection (`tests/McpEngramMemory.Tests/GovernedLearningToolsTests.cs:18-57`, `tests/McpEngramMemory.Tests/GovernancePersistenceTests.cs:79-242`). Recall evaluation fixtures cover noisy, realistic, historical, non-answer, compound and conflict queries, with committed baselines under `benchmarks/baselines/` gated by `scripts/check-benchmark-regression.sh`.

CI runs the suite on push with five categories excluded, and runs MSA benchmarks nightly (`.github/workflows/`). The README's recall figures, 0.792 and 0.771, come from the repository's own datasets. There is no paper for the system; the MRCR harness cites [arXiv:2409.12640](https://arxiv.org/abs/2409.12640) for the external benchmark it adapts. I ran none of it.

Missing before trusting it as a correction layer: a test that `remember` on an existing id preserves anything of the old value, and a negative case in which a superseded or disputed memory stays out of a populated recall.

## 11. For Your Own Build

### Steal

- **Validate the scope key where it is composed, not where it is stored.** Engram refuses control characters in tenant and namespace at construction and at search, because the partition key is a concatenation. Any composed key needs that rule beside the separator.
- **Make "did this tool check?" a constructor question.** One shared access object as a required dependency turns a missing check into a visible omission.
- **Shape a denial as an empty result.** A distinct "access denied" is an existence oracle.
- **Re-verify governed knowledge at the point of use.** Recall recomputes content hashes, lineage, receipt and source text before acting on a governed version, instead of trusting a flag written earlier.
- **Number an audit from the file, under a cross-process lock.** Dense sequences make a removed record visible, and in-memory counters break when two servers share a directory.

### Avoid

- **A policy engine whose only rule can never fire.** An audit filter is worth having. Calling it the authorization boundary, while a separate access object does the refusing, misleads a reader of the policy.
- **An upsert on a model-chosen id as the default write.** A reused id silently replaces a memory with no record of the old value.
- **An audit record without the target.** A journal that says a delete happened but not of what cannot answer the question an audit exists for.
- **Status vocabularies with half their values unwired.** `Superseded` and `Withdrawn` in the schema read as capability.

### Fit

This suits a single developer or a small team of cooperating agents on one machine that want fast local hybrid recall with no service and no key. It also suits a .NET shop that wants to embed a memory engine with a real tenant model. Its isolation guards cooperating agents from accidents. Mutually distrustful agents need separate processes, as its own policy says. Anyone who needs memories to be corrected rather than replaced, or a record of what changed in the ordinary store, will be building that on top. The governed layer is a well-specified Core API with one thin MCP adapter. Adopt it only if you will write the host that feeds it.

## 12. Open Questions

- Will the server register Constitution rules beyond the root envelope check, so that a precondition can deny a mapped tool?
- Is `remember` on an existing id meant to replace silently, or should it warn as the near-duplicate path does?
- Will `Superseded` and `Withdrawn` get producers, and will a governed status ever withhold a memory from recall rather than annotate a conflict?
- Issue #19 tracks namespace-qualified graph endpoints. Does it change the edge format on disk?
- How long does consolidation's spectral basis take on a namespace of tens of thousands of entries, which the in-memory design implies?

## Appendix: File Index

- **Storage and schema:** `src/McpEngramMemory.Core/Models/CognitiveEntry.cs`, `Models/Tenancy.cs`, `Services/CognitiveIndex.cs`, `Services/NamespaceStore.cs`, `Services/Storage/PersistenceManager.cs`, `Services/Storage/SqliteStorageProvider.cs`.
- **Write path:** `src/McpEngramMemory/Tools/CompositeTools.cs` (`Remember`, `Reflect`), `Tools/CoreMemoryTools.cs` (`StoreMemory`, `DeleteMemory`).
- **Retrieval:** `CognitiveIndex.Search`, `Services/Retrieval/HybridSearchEngine.cs`, `VectorSearchEngine.cs`, `BM25Index.cs`, `SpectralRetrievalReranker.cs`; `Tools/CompositeTools.cs` (`RecallAsync`, `CompleteRecallAsync`), `Tools/RecallFreshness.cs`, `Tools/RecallConflictDetection.cs`, `Tools/RecallEvidenceResolution.cs`.
- **Scope:** `Tools/NamespaceAccess.cs`, `Services/Sharing/NamespaceRegistry.cs`, `SECURITY.md`.
- **Lifecycle and background:** `Services/Lifecycle/LifecycleEngine.cs`, `DecayBackgroundService.cs`, `ConsolidationBackgroundService.cs`, `Services/Intelligence/AccretionBackgroundService.cs`, `src/McpEngramMemory/BackgroundWorkerRegistration.cs`.
- **Governance:** `src/McpEngramMemory/ConstitutionMcpFilter.cs`, `Services/Constitution/*`, `Services/Learning/*`, `Services/Governance/Persistence/FileGovernedKnowledgeStore.cs`, `FileConstitutionAuditStore.cs`, `Tools/GovernedLearningTools.cs`, `Models/Knowledge/KnowledgeModels.cs`, `Models/Learning/KnowledgeProposal.cs`.
- **Tests:** `CognitiveIndexTenantTests.cs`, `NamespaceAclEnforcementTests.cs`, `GovernedLearningToolsTests.cs`, `FileGovernedKnowledgeStoreTests.cs`, `GovernancePersistenceTests.cs`.
- **Not read:** the benchmark runners under `Services/Evaluation`, `ExpertDispatcher` and the debate tools, `ClusterManager` and `AccretionScanner` internals, the diffusion kernel and eigensolver, `KnowledgeGraph` beyond its keying, the SQL Server provider, the tenant-prefix migration tool, `Services/Assets` and `Services/Planning`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each pattern was first run against a term it ought to match.

- `git grep -n -i -E 'tombstone' -- src` — three comments in `Services/Retrieval/HnswIndex.cs` about deleted graph nodes; no value-keyed record. Control: `git grep -c -i 'archived' -- src` matches.
- `git grep -n -E 'KnowledgeStatus\.(Active|Disputed|Superseded|Withdrawn)' -- src` — `GovernedLearningTools.cs:146` assigns Active or Disputed; `RecallEvidenceResolution.cs:102` reads Active; no assignment of Superseded or Withdrawn.
- `git grep -n 'HumanApproval' -- src` — the enum value and its reader in `Models/Learning/VerificationModels.cs:10`, `:77`; no producer.
- `git grep -n -E ': IConstitutionRule|: ILearningVerifier' -- src` — `AuditEnvelopeConstitutionRule` and the private `CurrentEvidenceVerifier`; the only implementations.
- `git grep -n 'PublishOverlay' -- src` — the interface and its implementation in `ConstitutionKernel.cs:9`, `:31`; no caller.
- `git grep -n -E 'new BitemporalValidity|KnowledgeValidityInterval\(' -- src` — `GovernedLearningTools.cs:147` and `:232`, both from `UtcNow`, plus the record declaration.
- `git grep -l -E 'ConstitutionKernel|IConstitutionAuditStore' -- src` — models, the kernel, the two audit stores, `GovernedLearningCoordinator`, the MCP filter, `Program.cs` and `GovernedLearningTools`; nothing under `Services/Lifecycle`, `Services/Intelligence` or `Services/Graph`.
- `git grep -n -E 'IProvenanceStore|FileConstitutionDecisionStore|FileKnowledgeAssetStore|FileConstitutionVersionStore' -- src/McpEngramMemory/Tools src/McpEngramMemory/ConstitutionMcpFilter.cs src/McpEngramMemory/ToolProfileRegistration.cs` — no match; control: the same pattern over `src/McpEngramMemory/Program.cs` matches `:185-189`.
- `git grep -n -E 'RetrievalPlanner|ContextCompiler' -- src/McpEngramMemory` — no match; control: over `src` it matches `Services/Planning/`.
- `git grep -l -i -E '"hooks"|SessionStart|UserPromptSubmit' -- .` — no match; no hook configuration ships for any client. Control: `git grep -l -i 'recall' -- examples` matches.

## History

**2026-12-15** — [`eb8ad0125c7bc9a83aecf5ffedcb3f60285dc5f9`](https://github.com/wyckit/mcp-engram-memory/commit/eb8ad0125c7bc9a83aecf5ffedcb3f60285dc5f9) — first report, at `eb8ad01` (a storage fix migrating legacy namespace filenames and recovering verified snapshots on torn writes, dated 20 November 2026), version 2.1.0. Three marks: `scope_enforced`, `audit_log` on the governed store only, and `negative_eval`; `trust_state`, `human_review`, `bitemporal` and `tombstone` withheld for the reasons in [section 9](#9-reliability-safety-and-trust). Screened before reading: no auto-run surface, no build-time execution, one unpinned surface (`tools/graph-gif/package.json`), and `GEMINI.md` treated as data. Read with `git grep` and `sed`; nothing installed, built or run.

---
name: add-memory-system
description: Research and integrate a new agent-memory repository into Agent Memory Atlas. Use when asked to add, analyze, catalog, or compare a memory system in this repository, including its commit-pinned system report, comparative overview coverage, homepage card, generated site, and validation.
---

# Add Memory System

Add one memory system to the atlas as a code-grounded, commit-pinned analysis. Treat the individual report, comparative synthesis, homepage, and generated site as one change.

**Screen the checkout first — this is a precondition, not a suggestion.** Run the
`screen-repository` skill before reading a single file of a newly cloned tree:

```sh
python3 scripts/screen_repo.py /absolute/path/to/source-repository
```

Analysis means cloning a stranger's repository onto a personal machine and often
running its build or its tests. Auto-executing hooks fire without a command being
typed, and an unpinned dependency is a supply-chain compromise waiting on somebody
else's account. Read every `RUNS` finding before doing anything else, keep the
default posture read-only, and prefer `npm ci --ignore-scripts` and a throwaway
venv over the documented install when execution is genuinely needed. `NOTHING
SCANNED` is a finding, not a pass, and so is `FRESH` — **never install a
third-party dependency published in the last seven days**, because that window is
where an undetected registry compromise lives. `npm ci` does not protect you
there: it reproduces the lockfile faithfully however new the pin is. Record the
outcome in the report's History entry.

If the atlas already has a report for this repository, this is the wrong skill — use `reanalyze-memory-system`, which covers re-pinning, deciding whether a published claim went stale, and the rename-and-redirect convention. Check first:

```sh
rg -l '^source_url:.*<owner>/<repo>' content/systems/
```

A renamed upstream will not match on name; search the pinned `revision` as well before concluding it is new.

## Establish the inputs

Resolve these before writing:

- The Agent Memory Atlas repository root.
- A local checkout of the memory-system repository.
- A unique lowercase filename slug.
- The canonical source repository URL.
- The exact full commit ID being analyzed.

Prefer a local checkout because the report must trace implementation paths. Do not change the source repository. If only a URL is available, clone it to a temporary directory when network access and user authorization allow it.

Confirm the system is in scope before writing. The atlas compares memory that outlives a session: something is stored, retrieved later, and can be scoped, corrected, or forgotten. A framework whose "memory" only decides which messages stay in the current context window is conversation-window management, not agent memory — see the "Not in scope" entry in `content/families.md`. Such a system belongs in that section as a short example, not as a report with empty matrix columns. Compaction counts only when something survives the session with an identity that could later be corrected. Say so early if a candidate fails this bar, rather than padding a report.

**Two things are not part of that bar, and both have been mistaken for it.** *Novelty is not a criterion* — a system whose memory is a well-covered shape still gets a report, because the atlas compares implementations and a competent instance of a common design is evidence about the design. Excluding something for being unoriginal is the error that cost this repository six reports before it was reversed. And a *source-available or restrictive licence is a caveat, not an exclusion* — BSL, ELv2, PolyForm and "all rights reserved" are stated in the `licence` field and again in section 1, so a reader knows what they may do with what they read, and the mechanisms are still analysed. A licence asserted in a README whose file is absent from the tree is worth stating plainly for the same reason. The genuine exclusions are: nothing survives the session, the mechanism is closed-source behind an open wrapper, or there is no inspectable code at a pinned commit at all.

Inspect repository-level instructions in both repositories before proceeding. Check the atlas worktree and preserve unrelated changes.

## Read the licence, and say what is wrong with it

Do this while screening, before the mechanism read. Open every licence-bearing
file in full, not the badge and not GitHub's label for it:

```sh
git ls-files | grep -i -E '(^|/)(licen[sc]e|copying|notice|contributing|third.party)'
git grep -n -i -E '"licen[sc]e"|^licen[sc]e *=' -- '*.json' '*.toml' '*.cfg'
git grep -n 'filter=' -- .gitattributes
```

A permissive or copyleft licence whose file is in the tree and agrees with the
manifests needs nothing beyond the `licence` field. Anything else is checked
against this list, because each item has turned out to change what a reader may
do with what they read:

- **No grant at all, or a claimed one.** No licence file; a README or manifest
  asserting a licence the tree does not contain; two files that disagree.
- **A grant the tree does not honour.** The licence invites reading, auditing or
  contributing and the repository withholds the means: files stored as
  ciphertext (a `filter=git-crypt` line; count them by reading the first ten
  bytes of each tracked file for the `GITCRYPT` header), tests or build inputs
  absent by design, the engine closed behind an open wrapper.
- **Use restrictions.** Non-commercial, no hosted service, no competing product,
  field-of-use limits, a royalty, a user cap, a licence key the code enforces.
- **Terms that depend on the licensor.** Revocable at discretion, clauses the
  author alone defines, a scope stated as whatever the licensor chose to
  release, a conversion date that can move.
- **One-sided contribution terms.** A contributor agreement granting broad,
  irrevocable, sublicensable rights with nothing in return, most of all where
  the contributor cannot build or run the result.
- **Components under other terms.** Bundled binaries, model weights or vendored
  code whose licence differs from the repository's and is not stated.
- **A rider against analysis.** A clause barring automated or AI-directed
  analysis is the one case that stops the work: delete the clone, write no
  report, and record the exclusion in Known Limitations.

**Then write the critique, in section 1, as one paragraph opening `**Licence.**`.**
It is brief and it is harsh: a reader deciding whether to open the code is owed
the worst thing about the licence in the first sentence, not a summary of its
terms.

- **The primary issue first, alone, in a sentence that names the clause.** One
  issue. If two compete, the primary one is the one that most changes what the
  reader can do.
- **Secondary issues only if they are really bad** — each would be a primary
  issue in another repository. At most two, a sentence each. Omit minor ones:
  attribution wording, ordinary copyleft duties, trademark reservations,
  governing law and warranty disclaimers are not findings.
- **Quote or cite, do not characterise.** Section number, the phrase in italics
  where the wording is the point, and a count where the tree contradicts the
  grant. No adjectives doing the work of evidence, and no legal advice: say what
  the text grants and withholds, not whether it would hold.
- **About 120 words.** The `licence` frontmatter field carries the name and the
  one-line effect; the paragraph carries the critique; neither repeats the other.

A restrictive licence remains a caveat, not an exclusion: the report is still
written, the source is still archived, and the system is added to the table
under *What the licences actually say* in `content/appendix.md`, whose count is
written by hand in three places.

## Scaffold the report

After an initial orientation pass, choose a concise title, eyebrow, and one-sentence description. Run:

```sh
python3 .agents/skills/add-memory-system/scripts/scaffold_report.py \
  /absolute/path/to/source-repository \
  --slug example-system \
  --title "Example System" \
  --eyebrow "Local hybrid memory" \
  --description "A concise architectural description grounded in the implementation."
```

The script reads the checkout's `origin` and `HEAD`, normalizes GitHub links, stamps `analyzed_at` with today's date, and creates `content/systems/<slug>.md`. It refuses to overwrite an existing report. Use `--stdout` to inspect the generated document without writing it.

For a non-GitHub or unusual remote, pass `--source-url` with the public repository URL. Verify that `source_url`, `revision`, and `revision_url` resolve to the repository and exact analyzed commit.

## Investigate the source repository

Start broad, then trace concrete state transitions:

1. Read the README, package manifests, architecture documents, and deployment files.
2. Locate memory schemas, storage adapters, prompts, APIs, MCP tools, workers, tests, evals, and benchmark artifacts.
3. Trace capture/write, extraction/consolidation, retrieval/ranking, context injection, correction/deletion/forgetting, and background processing end to end.
4. **Find the producer of every mechanism before crediting it.** A mechanism can be fully declared — a schema column, an enum value, a function, a spec section, its own passing tests — and have nothing in the repository that ever puts a value into it. This is the most common defect in the corpus; 51 reports carry a version of it. An audit log with a closed action vocabulary where `data.written` and `data.deleted` have no producer. A tombstone whose only writer is a script whose own header says it is "NOT wired into any CLI command", and which the package manifest excludes from what ships. A reviewer quorum that always passes because the policy it consults is hardcoded `{}` at both write paths.

   **The test is not whether the symbol has callers.** All three of those have callers, and a grep for call sites reports them live. The question is whether any path a user or an agent can reach *produces* the state the mechanism acts on, which is a question about data flow rather than the call graph. Work backwards from the field to every assignment, and forwards from each entry point the system actually exposes — MCP tool, HTTP endpoint, CLI command, scheduled worker — to see whether any assignment sits on one. The shapes this keeps taking: a parameter every caller omits, a config key with no setter, a branch on a flag nothing sets, a default no caller overrides, and a writer that exists only in tests or in a file excluded from the published package.

   Then say which it is. **Do not credit a capability mark to a mechanism with no producer** — `capabilities: ""` is a real answer, and an unreachable mechanism is the case it exists for. Declared-and-unwired is not a caveat to bury in a risk bullet; it is often the most informative thing in the repository, because it means the design was understood and the wiring was not finished, which is a sharper finding than an absence.

   Every report in the corpus that finds an unwired mechanism already withholds the mark that mechanism would have earned, so this codifies the bar rather than raising it. Five say so in as many words, and they are the models to copy: kage — *"Audit log — withheld, and the reason is a second unwired mechanism"*; memoir — *"it is why the `trust_state` mark is withheld… the field exists, the reader respects it, and no writer sets it"*; NOOA Memory — *"the mark is withheld not because the design lacks the idea but because the idea is a schema comment"*; PowerMem — *"the capability is withheld twice over"*; yantrikdb — *"Bitemporal, human review, negative eval — no"*, because the review surface *"belongs to an unwired path"*. Naming the withheld mark and the reason is worth more than silence, because a reader comparing two systems can otherwise not tell a mark that was considered and refused from one nobody looked for.

   One distinction the test does not make, and you should. A mechanism whose *producer* is missing has not been built; a mechanism whose *consumer* is stale has been built and does not take effect. OmniIntelligence is the corpus's example of the second — its manual kill switch appends to `pattern_disable_events` with `reason` and `actor` both `NOT NULL`, so the producer is real, and the gate reads a materialized view nothing refreshes outside tests. That still earns the mark, and the report is required to say the override never reaches the read path.

5. **Inspect tests beside each important behavior, and check that each one can fail.** Distinguish tested behaviour from documentation claims — and then apply a second test to the test, because a suite that cannot fail reports PASS regardless of the code and reads, in a report, as coverage.

   Silica states the class exactly and is the only project in the corpus that guards against it: *"A metric that cannot fail reports PASS regardless of the arm, and the gate reads as a result."* Its `evals/negative_controls.py` pins every deterministic gate metric against fixtures of which **at least two must disagree**, and refuses to run a gate whose metric it does not recognise. Read it before writing section 10 of anything.

   Four shapes recur, and all four were found in one week across unrelated repositories:

   - **The vacuous predicate.** `results.every(m => m.status !== ARCHIVED)` over a database a `beforeEach` seeded with one archived row and nothing else. `Array.every` on an empty array is `true`, so the case passes against a retriever that returned nothing — Arcon, `memory-retriever.test.ts`, repaired at the next pin by adding `results.some(...)` for a control memory in the same test. Rust and Python spell it `is_empty()`, `all(...)`, `assert_eq!(len, 0)`.
   - **The computed-and-unasserted number.** Hillock's `verify_hillock.py` builds the score distribution the whole gate turns on, computes `passes` and `leaks` against the threshold, and asserts `len(rows) == 30` — that the distribution *ran*, not what it said. Both identifiers appear once and never again.
   - **The comment that stands in for the assertion.** Weave's `verifier_falls_back_without_llm_v4` ingests a second note under *"Unsupported claim is still quarantined deterministically"* and deletes both fixtures without checking it.
   - **The suite that skips itself.** The same file opens each case with `let Some(pool) = pool().await else { eprintln!("skipping: no reachable database"); return; }`, so a run without Postgres is green having asserted nothing. A skip is not a pass, and a report must not treat a badge as evidence the behaviour holds.

   A fifth belongs beside them because it is the same defect outside a test: **the declared threshold nothing reads**. `retrieveMemory(agent, query, topK = 5, minScore = 0.45)` in ai-agent-automation scores, sorts and slices, and `minScore` appears on exactly one line of the backend — the signature — while a caller passes `0.45` explicitly. The intent is documented at the call site and defeated in the callee.

   Cheap checks, in order of yield: for every negative assertion, ask what the fixture guarantees is *present*; grep the file for the identifiers a computed metric was bound to; read the skip path of an integration suite before quoting its pass count; and treat a stated behaviour in a comment as a claim to verify rather than a finding.

   Then say which it is. **A negative assertion that can pass on an empty result does not earn `negative_eval`** — the mark asks for a committed case establishing that particular material stayed out of a populated result set, and vacuity is the failure it exists to exclude. Arcon's first reading withheld the mark on exactly this and named the one-line repair; its second reading awarded it because the repair had landed.
6. Identify deployment assumptions, concurrency boundaries, trust decisions, provenance, privacy, and failure recovery.
7. **Look for a paper before writing section 10.** Grep the README and docs for `arxiv`, `bibtex`, `@article`, `@misc`, `Citation`, `CITATION.cff` and `doi`. A citation block at the bottom of a README is easy to scroll past, and missing it produces the specific error this step exists to prevent: a report that says "no ablation" or "no evaluation" when the ablation is in the paper. If a paper exists, read at least its abstract and any ablation table, cite it as `[arXiv:ID](https://arxiv.org/abs/ID)` with the submission date, and keep its claims separate from code claims exactly as README claims are kept separate. Two findings are worth looking for specifically: whether the paper's description of the mechanism matches the code, and whether anything the paper starts from — a seed corpus, a checkpoint, a dataset — is absent from the tree. If no paper exists, the report says so rather than staying silent, because a reader cannot tell an absent paper from an unread one.

**Follow every link to a hosted result, too, and read the artifact under it rather than the row.** A leaderboard entry, a scorecard, a hosted eval run — if the README or the project links one, open it before writing section 10. Three reports written in one sitting all cited an external ARC-AGI-3 leaderboard second-hand; the scorecards behind it carry per-environment tables from which each published mean recomputes exactly, one project's `artifacts/` held a six-arm ablation pricing its own mechanism, and one report had described a 19.80% result as "a benchmark claim" without the number. Two questions pay for the click every time: **does the headline recompute from the artifact**, and **is the metric what the ranking implies** — two entries 0.14 points apart there had solved identical task sets, the gap being action efficiency at 4.6x the cost. Record what the venue says about its own verification: a listing is often publication, not checking, and the good ones say so.

A paper is a third category beside product claims and code claims, and it is the one most likely to be missing rather than wrong: scoping an absence claim to the artifact ("no result is committed to this repository") is correct where an unscoped one ("no ablation exists") is a claim about work that was probably done elsewhere.

**Ground every absence claim with a search, and write the search down.** This is
the failure mode this atlas produces most reliably. A sweep re-reading
twenty-six reports against their pinned commits found the positive claims
almost exact — quoted comments, constants, per-file line counts, a fifty-run
benchmark table recomputed from its raw run files — and the *absence* claims
wrong over and over: an MCP server called "documented here and not implemented
here" over a complete Go server in the tree, "no LoCoMo harness or result is
committed" over a committed harness and four result files, "no supersession
record" over a table two write paths populate, "no `CREATE POLICY` names a
memory table" over two of them, "no `$slice` anywhere in the service" over six
occurrences.

The asymmetry is structural, not careless. A positive claim is grounded by
construction — the finding is what produced the sentence. A negative claim is
the residue of a search that failed, and if the search is not recorded it cannot
be re-run, reviewed, or noticed going stale. Every capability mark this atlas
withholds rests on one of these.

So, mechanically, before writing any sentence of the form *no X / only Y /
nothing does Z / X is not in this tree*:

1. Run the search at the tree root, not inside the directory whose name matched.
   Search the identifier, not the prose: `rg -n 'CREATE POLICY'`, not "policy".
2. Search the plausible synonyms and the plausible other language. A Python
   project's delete may be a Go handler; a table may be a collection.
3. Prefer the scoped claim you can support to the sweeping one you cannot.
   "`clause_store.py` contains no `$slice`" survives; "no `$slice` anywhere in
   the service" did not, and the conclusion drawn from it was the same either
   way — which is the point: the weaker sentence cost nothing and would have
   been true.
4. Keep the command. Put it in the appendix's command list, so the next reading
   re-runs it instead of re-deriving it.

A negative claim you were not willing to run a command for is one to delete
rather than publish.

A command that cannot match is no better. Under `git grep -E`, macOS git
matches nothing for `\b`, `\s`, `\w`, `\d`, `\<` or `\>`, and both greps read
`\|` as a literal pipe, so the empty result looks like an absence. Write `-w`,
`(^|[^[:alnum:]_])`, `[[:space:]]` or a bare `|`. Before recording a "no
match", run one search the same pattern ought to hit, so you know it can match.
`list_inert_recorded_commands.py` fails the build on the escapes.

Prefer code, schemas, tests, and committed artifacts over marketing language. Cite repository-relative file paths and key functions, classes, types, or endpoints. Label inferences and unknowns. Do not imply that a benchmark was rerun when only its code or committed output was inspected.

Use focused searches rather than reading every file. Useful search concepts include:

```text
memory recall remember search embedding vector rank rerank
extract consolidate summarize profile graph entity
delete forget expire ttl supersede conflict provenance trust
mcp tool api route worker queue migration schema benchmark eval
```

Run proportional smoke tests when they materially verify the architecture and are safe in the source checkout. Avoid broad installation or expensive benchmarks unless the user requested them.

## Write the individual report

Read `content/methodology/per-repo-report-format.md` completely and fill every scaffolded section:

1. Executive Summary
2. Mental Model
3. Architecture
4. Essential Implementation Paths
5. Memory Data Model
6. Retrieval Mechanics
7. Write Mechanics
8. Agent Integration
9. Reliability, Safety, and Trust
10. Tests, Evals, and Benchmarks
11. For Your Own Build, with `### Steal`, `### Avoid` and `### Fit`
12. Open Questions
13. Appendix: File Index, and the command list behind every absence claim

These are the headings `scripts/scaffold_report.py` writes. Reports read
before the format settled carry *Patterns Worth Stealing*, *Antipatterns /
Risks* and *Build-vs-Borrow Takeaways* as sections 11–13; do not copy that
shape into a new report, and fold it into section 11 when a re-read opens it.

Make the report opinionated but fair. Explain what makes the design good, what makes it weak, and for which use cases those tradeoffs matter.

**Write about the system, not about the writing of the report.** The reader wants the state of the code at the pinned commit. Sentences about what the atlas noticed, corrected, previously believed, or was right about are process narration and do not belong in a report body — they have been removed from this repository more than once. A fact about the *subject's* own history is different and often the point: "until 31 July 2026 neither variable was assigned anywhere in the repository" describes the system. The test: if a sentence would have to change when the atlas changes rather than when the system changes, cut it. Corrections to previously published claims are logged in the known-limitations list in `content/appendix.md`, not narrated in place.

**Every report carries a Mermaid diagram.** Put it at the end of section 2, before `## 3. Architecture`, and draw the mechanism the report is actually about — the epistemic state machine where there is one, the write-to-recall path where there is not, and the place the design fails where that is the finding. A generic boxes-and-arrows of components is worse than none: it takes a reader's attention and returns nothing the prose did not already say. `scripts/check_mermaid.py` fails the build on a report without one, and separately on labels that break the renderer, so quote any label containing `[](){}"` and avoid a second `:` in a stateDiagram transition.

**Draw it tall and narrow.** The report column is about 707px wide and the renderer scales a wider diagram down to fit it, so width sets the text size: a 1,797-unit diagram renders its labels at about 40%, an 827-unit one at about 85%. Height costs only scrolling. Use `flowchart TD`, never `LR` for anything past three nodes, and aim for a rendered `viewBox` taller than it is wide and no wider than about 900 units. The techniques that get there:

- Put parallel sources (several writers, several readers) in a `subgraph` with `direction TB`, stack them with invisible links (`A ~~~ B ~~~ C`), and draw one edge from the subgraph itself. Mermaid ignores the inner direction as soon as a node inside links to a node outside.
- Move detail out of edge labels into node labels broken with `<br/>`. An edge label is a few words; a sentence on an edge widens its whole rank.
- Keep each label line under about 26 characters. Mermaid re-wraps at about 200px on top of your breaks, and a line it re-wraps leaves one word stranded.
- Keep a fan-out to three siblings per rank, and chain a trailing path under the main flow with an invisible link rather than beside it.

Measure before shipping: render the candidate against mermaid 11.16.1 with the site's theme variables (a scratch page under `docs/_*` is gitignored for this), read the `svg`'s `viewBox`, and look at it at 707px. A layout that is shorter but wider is worse — a 2×2 grid of writers came out 1,084 units wide where a single column came out 827.

Before integration, verify:

- No placeholder text remains.
- The frontmatter matches nearby reports.
- Sections 2 and 3 do not tell the same story twice: section 2 is the epistemic
  state machine (how a thing becomes a belief and how it stops being one),
  section 3 is infrastructure (what has to be running, and what it costs an
  operator to stand up).
- Section 11 is one section with `### Steal`, `### Avoid`, `### Fit`. `Fit` is a
  judgement about whether the whole design suits a reader — maintenance budget,
  scale, deployment, who should walk away. If it reads as a summary of Steal and
  Avoid, it has failed and should be rewritten, not padded.
- The write section states whether writes block the agent, what the lag is
  before a memory is retrievable, and whether any background pass rewrites the
  whole store.
- The full commit ID appears in `revision`.
- The commit URL appears in `revision_url`.
- `analyzed_at` reflects the date the analysis was actually performed.
- Important architectural claims point to concrete implementation locations.
- Strengths and risks are supported by evidence.
- Every mechanism carrying a capability mark has a producer on a path a user or
  an agent can reach, and any mechanism without one is reported as declared and
  unwired rather than as present.
- `licence`, `size` and `activity` are filled in the frontmatter (`tests` when
  there is a count), and the first summary paragraph says what the system is,
  what is notable and what is weak, with no line, commit or author count.
- `description` is one sentence of at most 25 words.
- Every "elsewhere", "another system" or comparison to a named report carries a
  link.
- The prose follows *Reading order* in `per-repo-report-format.md`;
  `list_long_prose.py`, `list_voice_tics.py` and `check_report_shape.py` hold
  the countable parts.

## Integrate the comparative overview

Read `content/methodology/overview-report-format.md`, then the four files the comparison lives in: `content/overview.md` (the argument — In Short, §3–§10 and the method's History), `content/families.md` (the eight families and the scope boundary), `content/compare.md` (the generated matrix and capability tables) and `content/appendix.md` (report links, repositories inspected, licences and known limitations). Integrate the new system throughout the comparison instead of appending an isolated summary.

Review and update every applicable area:

- Title metadata and prose that states the system count.
- Taxonomy and category membership, in `content/families.md`. The taxonomy has
  eight families plus a scope boundary; fit the system into an existing family and characterize it in
  place. Do not add a family for a single system — that is what turned the
  taxonomy into a list once already.
- Comparative matrix in `content/compare.md` — **do not edit the table**. It is generated by
  `scripts/generate_matrix.py` from a `matrix:` block in each report's
  frontmatter. The scaffolder emits the block with all eleven keys
  (`memory_unit`, `storage`, `retrieval`, `write`, `update_delete`, `scoping`,
  `integration`, `background`, `trust`, `strengths`, `risks`); fill every one,
  then run `npm run build`. `npm test` fails if the table is out of sync.
- Storage census — three flat keys beside `capabilities:`, and the build fails
  if they are missing:

  ```yaml
  stack_storage: "sqlite, files"
  stack_retrieval: "lexical, vector"
  stack_source: "reviewed"
  ```

  Vocabularies are fixed and listed in `scripts/extract_stack.py`; an unknown
  value fails `npm test`. Name every store the system *itself* runs — a vector
  sidecar counts, an adapter the adopter binds is `delegated`, and a system with
  no store of its own gets `""`. Arms are `lexical`, `vector`, `graph`, and only
  those the read path actually runs: a `pgvector` column is storage, not a
  vector arm, unless retrieval queries it.

  **Set `stack_source: "reviewed"` — you read the tree.** `"seeded"` marks the
  238 rows back-filled from each report's own summary lines by
  `extract_stack.py --seed` before this key existed; those are a guess with a
  label on it, and the seeded count is only allowed to fall. If you re-analyse a
  report carrying `"seeded"`, check the two lists against the code and promote
  it while you are there.
- Capability index — **do not edit that list either**. It is generated from the
  `capabilities:` key in the same frontmatter, and the build fails if the key is
  missing. Declare only what was found in code, against the definitions below.
  `capabilities: ""` is a real answer and the common one; it says the report was
  assessed and the system carries none of these mechanisms, which is different
  from nobody having looked.

  | Flag | Present only when |
  | --- | --- |
  | `tombstone` | A durable record of a *rejected value*, keyed on the value, so later extraction cannot re-assert it. Supersession, archival, and delete-sync markers are **not** this. |
  | `trust_state` | Discrete epistemic status — at least candidate vs verified vs rejected — as a field. A confidence *score* is not a state. |
  | `bitemporal` | Validity time tracked separately from record time. |
  | `scope_enforced` | A stored scope key applied as a filter on the read path. A scope stored as a tag but not applied is not this, and **neither is a physical partition** — one database, collection, directory or file per agent, role, project or tenant, with no key on a record and no predicate on a query. That is a real and often stronger boundary; it is a different one, and it goes in the prose and the `scoping` matrix row without the mark. |
  | `audit_log` | An explicit append-only event or audit record of mutations in the system's own store. Git history alone is a different mechanism — note it in prose instead. |
  | `human_review` | A surface where a person inspects, approves, or adjudicates memory content. A memory UI that only displays is not this. |
  | `negative_eval` | Committed evaluation cases asserting that particular material must *not* be retrieved. |

  Be strict, and put the near-miss in the prose. "Almost has a tombstone" is the
  most useful sentence in several of these reports, and it is only legible
  because the flag is withheld.

  **Apply the scope test to the mechanism, not only to the system.** Admitting a
  repository is one decision; each mark is another, and a mark must be earned by
  a mechanism that is itself memory. Ask of the specific thing you are crediting:
  *could what it holds turn out to be false?* A record of which events reached
  the model in one run cannot — it happened — so an audit of that record is not
  `audit_log`, and a test that an event is absent from the assembled window is
  not `negative_eval`, however rigorous either is. This is the failure that cost
  OpenHands SDK two marks between 28 and 29 August 2026, and its direction is the
  warning: that repository defends its context window with four formal
  properties, an intersection lattice and 2,960 lines of tests, while the memory
  beside it is a text file with a character cap. A reviewer who reads for
  engineering quality follows the better code across the boundary. Check where
  each mark's evidence sits before writing the frontmatter, and say in the prose
  which side of the line the impressive machinery is on.

  **And read the whole definition, not the first clause of it.** Each row in the
  table above states what the mechanism must *do*, and the trap is a mechanism
  that has the right shape and does something else with it. `trust_state` is the
  one this keeps happening on, because its clause is the easiest to skip: it asks
  for a discrete status *"including at least one state that withholds a memory
  from being treated as true"*, and draws the line at usage — *"a confidence
  number answers 'how sure' and gets used for ranking; a state answers 'may this
  be acted on' and gets used for filtering."* NexusMem cost this repository a
  mark on exactly that on 30 August 2026: a real `candidate`/`verified`/`rejected`
  column, human-set through a CLI verdict, deliberately kept out of the upsert so
  a re-sync cannot overwrite it, selected on both retrieval arms and tagged into
  the packed context — and spent as `score * 0.3`, with nothing in the tree
  filtering on it. Everything the mark's *shape* asks for, and none of what it is
  for. The check is one grep per mark: find every read of the field and ask
  whether any of them excludes a row.
- Lifecycle, retrieval, write, correction, trust, integration, and operations comparisons.
- Implementation hotspots and patterns worth stealing.
- Risks, recommendations, and build-vs-borrow conclusions.
- In `content/appendix.md`: individual report links; repositories inspected,
  with source and exact commit links; known limitations and test/benchmark
  qualification.

Preserve nuance. A system can belong to multiple categories, and absence of a feature is not automatically a defect if it is outside the design's intended scope.

## Review the pattern library

Read `content/patterns/index.md` and every pattern page that overlaps the new system. Update the "Seen in the atlas" evidence when the repository provides a strong example, counterexample, or failure mode. Add the system to that section's *Read these first* list only if it displaces an entry on the list's own criteria — the cleanest complete implementation, the most instructive failure, the smallest version that works — and keep the list at five or fewer; `check_pattern_exemplars.py` requires the list on any catalogue over 3,000 words.

Add a dedicated pattern page only when the implementation reveals a reusable architectural move that is not already covered. A good pattern page must explain:

- Intent and the recurring problem.
- Architectural shape and important invariants.
- Why the pattern works.
- Tradeoffs and failure modes.
- Concrete systems in the atlas.
- Tests required before relying on it.
- Related patterns.

When adding a pattern, register it in the pattern index, consider featuring it on the homepage, update the homepage pattern count, and keep `scripts/test_site.sh` aligned. Do not create a new pattern name for a minor product feature or a one-off implementation detail.

## Register the system on the homepage

Add one card to `site/index.html` that matches the existing card structure:

- Pick the closest category and existing accent style.
- Use a unique sequential card number.
- Summarize the architecture, best idea, and main risk.
- Link to `./systems/<slug>/`.
- Include useful search terms in `data-search`.

Update comparison copy and the conceptual memory map when the new system materially changes a family.

**Corpus counts are placeholders, not numbers.** Prose outside the generated blocks never states the corpus
total, the repository count, the pattern count or a mark count as digits or words. It writes a token, and
`npm run build` fills it in from report frontmatter (`scripts/placeholders.py --list` prints them all):

| Token | Value |
| --- | --- |
| `PLACEHOLDER_TOTAL_COUNT` | reports in `content/systems/` |
| `PLACEHOLDER_REPOSITORY_COUNT` | distinct `source_url` values |
| `PLACEHOLDER_DESIGN_PATTERN_COUNT` | pattern pages |
| `PLACEHOLDER_MARKED_SYSTEM_COUNT` | reports carrying at least one mark |
| `PLACEHOLDER_PATTERN_<MARK>_COUNT` | reports carrying that mark, e.g. `PLACEHOLDER_PATTERN_TOMBSTONE_COUNT` |

So adding a report or moving a mark needs no count edits anywhere. `check_homepage.py` fails the build on a
corpus count written by hand ("469 systems", "44 of 469", "four hundred and sixty-nine") or an unknown token,
and `check_claim_counts.py` fails a mark token bound to the wrong mechanism. Other numbers are written as
digits.

**Never put a corpus count in a report body.** A sentence like "eighteen systems here carry `audit_log`" is
stale the next time anything is added, and it makes an unrelated report a required edit forever. Write the
comparison without the number — "in every other system here that carries `audit_log`…" — and let
`content/patterns/index.md` hold the counts, where they are generated. Placeholders are for the site's
synthesis pages; a report body names no corpus count at all.

`scripts/test_site.sh` derives its expected report and pattern counts from `content/`, so it needs no count edits; only touch it when adding a new required file or invariant.

## Archive the source

**For the maintainer's agent, a request to analyze a system includes publishing
both its source and the finished report.** Always publish the source as a
standalone repository in [agent-memory-atlas-archive](https://github.com/agent-memory-atlas-archive),
even when the report earns no marks. Set `archive_name` to `<owner>--<repo>`
using the casing in `source_url`. From the atlas checkout containing the
report and its full `revision`, run the mirror script before publishing the report.

```sh
GITHUB_TOKEN=$(gh auth token) python3 scripts/archive_mirror.py --only <owner>/<repo>
```

**A contributor without write access to the archive organisation does not create the copy.** The command needs a token with admin on `agent-memory-atlas-archive`, which only a maintainer holds, so the copy is made at review time from the pull request, not before it. The contributor:

- sets `archive_name` to the value `check_archive_names.py` derives from `source_url` (`<owner>--<repo>`, the casing the report uses), even though that repository returns 404. The check is offline and passes;
- says in the pull request that the archive copy does not exist yet, and names the pinned `revision`;
- does not add a screening-ledger record if they cannot run `screen_corpus.py`. An absent record never fails the build; the screen's outcome goes in the report's History entry either way.

The maintainer checks out the pull request in its own worktree and runs the command above from that checkout. `archive_mirror.py` reads the pins from the reports beside it (`content/systems/`, relative to the script), so the report's `revision` is pinned as `refs/tags/atlas-pin-<sha>` even when it exists only on an upstream branch. The maintainer merges after the script exits 0, which it does only when no repository ends `failed`, `refused` or `upstream-unreadable` and every pin reads back from the copy. A pull request is never merged with an `archive_name` that points at nothing.

Do not fork a new repository. A fork shares its parent's network, so GitHub resolves a short `#969` in the fork's commit messages to the upstream's issue, and every time the fork's branch moves, each commit naming an issue or a squash-merged pull request adds "neoneye added a commit to agent-memory-atlas-archive/… that referenced this issue" to that upstream thread. Seventeen sync runs did that across the archive before the Wenlan maintainer asked about it on wenlan-app/wenlan#969. A copy outside the network has no such link.

What the script does, and what to check in its output:

- **It never forks**, for the reason above. The licence is recorded and decides nothing: every report's source is archived as a copy whatever its licence says.
- **It refuses a repository whose history is over about 1.8 GB**, because GitHub rejects a single push over 2 GB and a copy's first push carries the whole history. The line reads `failed: refused-size`; nothing is archived and nothing is forked, and the completion summary says the archive does not hold the pin. CIRISAgent, at 9 GB, was the first.
- **It switches GitHub Actions off on the copy and reads that back before pushing**, so the upstream's `on: push` workflows never run in the archive organisation. It also turns off issues, projects and wiki, and tags the copy `atlas-mirror`.
- **It pushes every branch and tag plus `refs/tags/atlas-pin-<sha>` for each pinned revision**, then reads each pin back through the API. A `failed:` line means the archive does not hold the pin. Say so in the completion summary; do not publish an `archive_name` pointing at nothing.
- **It leaves an existing fork of the same name alone.** That fork already holds its fork-time pins.

One gap is untested: a commit message that writes a full reference (`owner/repo#969`) or an issue URL still cross-references from any repository. That is rarer than a short reference, and nobody has measured it.

The atlas's own commit messages are such a repository. **Never write `owner/repo#N`, or a URL to an upstream issue or pull request, in a commit message here**: it adds a line to that upstream thread the moment it is pushed. The commit that introduced this section wrote `wenlan-app/wenlan#969` in its message and put a line on that issue within a minute. Name the project and the number in words instead ("Wenlan's issue 969"). File contents, the published pages and the notes do not cross-reference; commit messages, issues, pull requests and comments do.

Never run `archive_sync.py` to bring a fork up to date as part of adding or integrating a report. It refuses to move a branch without `--allow-upstream-references`, and that flag is the person's decision, not a step in this workflow. A re-read brings the archive up to date by converting the fork to a copy with `scripts/archive_convert.py`; the `reanalyze-memory-system` skill has the steps.

## Build and validate

From the atlas root, run:

```sh
npm run build
npm test
```

Then verify:

- `docs/systems/<slug>/index.html` exists and is non-empty.
- The homepage links to the rendered report.
- The report shows source and analyzed-revision links.
- Generated `docs/` contains the updated overview and homepage.
- Relevant pattern pages include the new implementation evidence.
- No root-relative links were introduced.
- Search/filter metadata makes the new card discoverable.

Inspect the rendered page when the report contains wide tables, diagrams, or unusual markup. For the diagram, read the rendered `viewBox`: taller than wide and no more than about 900 units across, or redraw it.

## Publish the report

Review `git diff --check`, the scoped diff and repository status. For the
maintainer's agent, follow the standing instructions in `AGENTS.md` without
waiting for a separate publishing request. Once the mirror has verified the pin
and `npm run build && npm test` has passed, commit the report and its generated
pages together and push to `main`. Check the push and working tree. If the
archive cannot verify the pin, keep the report local and name the blocker.
External contributors follow the pull request workflow in `CONTRIBUTING.md`.

## Completion summary

Report:

- The new system, analyzed commit, verified archive link and report publication status.
- The report, overview, homepage, and generated site files changed.
- Tests or smoke checks run.
- Any unresolved architectural unknowns.

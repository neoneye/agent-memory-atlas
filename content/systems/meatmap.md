---
title: "Meat Map"
eyebrow: "A clean handoff can lose its evidence"
description: "Meat Map checks dependencies among Markdown articles. An empty review queue can coexist with a missing historical quotation."
root: ../..
page_kind: system
source_name: "insearcher/meatmap"
source_url: https://github.com/insearcher/meatmap
archive_name: "insearcher--meatmap"
revision: 8df76a274fd8f18453b8892a1a37fec71c6902c9
revision_url: https://github.com/insearcher/meatmap/commit/8df76a274fd8f18453b8892a1a37fec71c6902c9
analyzed_at: 2026-12-29
licence: "MIT for original code and documentation. NOTICE.md sets separate terms for branding. Inputs retain their own licences."
size: "265 tracked files, including 1,342 lines across 13 core JavaScript modules"
activity: "35 commits from 22 to 27 December 2026 at 0.4.0-alpha.30"
tests: "25 Node test files under tests/. I read the relevant fixtures without running them."
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "Per-snapshot text search and exact edition lookup | src/documents.jsx:327-334, core/document-search.mjs:44-88, core/documents.mjs:430-446, map.mjs:22-35 | A search over the current slice excludes the old wording of the same id. Historical lookup refuses a missing edition instead of substituting current text. | tests/document-search.test.mjs:100-115, tests/editions.test.mjs:45-64"
stack_storage: "files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A Markdown article with project and document ids, a full edition digest and a separate basis digest"
  storage: "A project directory with current articles, views and optional archived editions"
  retrieval: "Substring search within the displayed snapshot and exact lookup by project, id and revision"
  write: "A person or coding agent edits files. Pin emits a dependency reference."
  update_delete: "Replacing the file keeps the id. Historical lookup depends on a separately saved copy."
  scoping: "One project folder per load. Addresses require its project id. Search takes the current slice."
  integration: "Node CLI and standalone HTML viewer"
  background: "Check recomputes dependency status on demand"
  trust: "Missing and changed inputs prevent a new pin but the reader can inspect flagged articles"
  strengths: "Freshness can propagate along dependencies while unrelated articles remain current"
  risks: "A plain link carries no requirement to preserve the wording its author saw"
---

## 1. Executive Summary

Meat Map lets a coding agent leave a folder of linked Markdown articles for the next person or agent. The author chooses what to record, what each conclusion depends on and which editions to retain. **A handoff can pass its checks after losing the exact text that a reader needs.**

A useful handoff therefore has 2 acceptance tests. Check whether each conclusion rests on current inputs. Then try to recover the specific quotations a reader will need from the copy being delivered.

**Licence.** The original viewer, converter and documentation carry MIT terms. The wordmark and icon have separate redistribution conditions. Third-party components and input documents retain their own terms (`NOTICE.md`, `THIRD_PARTY_NOTICES.txt`).

## 2. Mental Model

The [reconstructed handoff by insearcher](https://github.com/insearcher/meatmap-history/tree/7ec2a46f9e25fabae743eff9c2070f23ceae78f5/handoff/second) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)) contains 15 current articles and 3 saved editions. The corrected `handover` limits a finding about installed rules to the installation that was checked. The question in `update` links to `handover` by id.

Here is what the checker asks for each way of recording that reference, assuming all other inputs are current. The first row describes the committed link. The other rows trace the alternatives in [the project's example](https://github.com/neoneye/agent-memory-atlas/issues/50).

| Reference in `update` | Old edition present | Old edition absent |
| --- | --- | --- |
| Context link by id | Current | Current |
| Context link with old `edition` | Current | Invalid context edition |
| Link plus the old pin in `uses` | Review | Missing |

Only the third row asks whether a changed input affects the question. The second requires a valid historical target without asking for reconsideration (`core/documents.mjs:210-257`).

```mermaid
%% caption: A dependency must be available, resolved and unchanged before its consumer is current.
flowchart TD
    A["Article with uses pins"] --> B{"All cited editions<br/>available?"}
    B -->|no| M["missing"]
    B -->|yes| C{"All inputs current?"}
    C -->|no| D["blocked"]
    C -->|yes| E{"Any basis changed?"}
    E -->|yes| R["review"]
    E -->|no| K["current"]
    K --> P["May issue a new pin"]
```

## 3. Architecture

The native project starts with `project.md`. The Node CLI reads `docs`, `views`, `events` and `editions` into a map and checks the project before constructing a frame. The standalone reader embeds the current articles. A historical edition needed for later lookup must travel separately (`adapters/project-files.mjs:39-66`, `adapters/document-view.mjs:7-33`, `core/document-data.mjs:30-60`).

The loader caps a note at 512 KiB, the total at 12 MiB and the file count at 5,000. The model caps the current set at 1,000 articles and 10,000 relationships. Historical copies count against the file budget (`adapters/project-files.mjs:13-31`, `:55-65`, `core/document-data.mjs:24-35`).

## 4. Essential Implementation Paths

| Question | Entry point |
| --- | --- |
| Which files count as the same article? | `core/documents.mjs:379-410` checks ids and archive filenames |
| Which edits invalidate a dependency? | `core/documents.mjs:86-103` defines the basis |
| Can a downstream article be pinned? | `map.mjs:22-35` reads the computed status |
| Which text can reach search? | `src/documents.jsx:327-334` → `core/document-search.mjs:44-88` |
| Can a missing edition silently resolve to the latest text? | `core/documents.mjs:430-446` demands exactly one match |

## 5. Memory Data Model

**The edition identifies the Markdown.** `document` hashes the full UTF-8 string before any normalized representation replaces it. The archive filename must agree with the digest. A different author field, a new link or a line-ending change can produce a new edition (`core/documents.mjs:10`, `:64-84`, `:194-208`, `:403-410`).

**The basis identifies what the reader relied on.** It includes id, role, the body with its heading, sorted dependency ids and selected material, citation and open-question fields. It normalizes line endings and trims trailing whitespace. A change to `by`, `links` or the bare `sources` list can leave this digest unchanged (`core/documents.mjs:86-103`, `tests/documents.test.mjs:80-110`).

A pin carries both digests. The downstream basis includes the ids of its own inputs, omitting their revision numbers. A reviewer can accept a corrected input by repinning it without forcing another rewrite of every downstream article when the conclusion holds.

## 6. Retrieval Mechanics

`lookup` accepts `project/id@revision` with 12 or 64 lowercase hexadecimal characters. It checks the project and document id, combines matching current and archived editions by full digest, then demands a unique result. A missing or ambiguous prefix is an error (`core/documents.mjs:430-446`).

Reader search is separate. It builds rows from the selected snapshot, orders title and number matches before captions, ids and body hits, and examines at most 160 query characters. Local body search reads displayed Markdown text. The BB host can supply ids, which the reader intersects with the current rows (`core/document-search.mjs:3-38`, `:44-90`, `src/document-search.jsx:29-40`).

## 7. Write Mechanics

An agent edits the project files. `pin` prints an object for the caller to save in `uses`. To preserve evidence, copy the exact source to `editions/<revision>.md` before replacement. The CLI writes the rendered HTML through a temporary file (`map.mjs:22-57`, `cli/html.mjs:30-44`).

The checker validates available editions against ids and digests, rejects future inputs and sorts dependencies and decision succession in topological order. Only `uses` drives the 3 non-current statuses. A `supersedes` edge preserves a previous decision in the graph without withdrawing its text from search (`core/documents.mjs:210-257`, `core/document-data.mjs:3-35`).

## 8. Agent Integration

**Read the exit code and the warning channel.** `check --json` emits `nodes`, `queue` and `pending`. Exit 0 means no queued documents, 2 means review is pending and 1 signals an error. `pin` refuses unresolved input. `lookup` can return the full text of an unresolved article with status 0 and a warning on stderr (`map.mjs:7-35`, `:46-59`).

An agent that consumes only stdout loses the distinction between historical evidence and instructions ready for use. Run the check on the delivered directory and keep the warning with each quotation.

## 9. Reliability, Safety, and Trust

The [rubric](../../methodology/atlas-rubric/) gives the search tests `negative_eval`. The freshness queue describes dependency health. An author can change the pins and clear it, and readers can inspect flagged content. That supplies neither an independent human gate nor an epistemic filter on retrieval.

Project identity qualifies the address of a file in a loaded folder. It does not impose a stored per-article tenant predicate. A step orders work without tracking validity separately from recording time. A manually saved edition documents content without recording every mutation or blocking the reintroduction of a rejected value.

## 10. Tests, Evals, and Benchmarks

I read the tests without running Meat Map. One fixture changes a ferry crossing time, requires the old lookup to fail, adds the exact edition and requires the old Markdown back. It also checks that the export contains the new time and excludes the old one. An extra newline in the archive invalidates the lookup (`tests/editions.test.mjs:23-26`, `:45-64`).

The reader test puts different text behind one id in 2 snapshots. Each search must find its own term and exclude the other. The dependency fixture changes one branch and requires an unrelated branch to remain current (`tests/document-search.test.mjs:100-115`, `tests/documents.test.mjs:112-150`).

**What the handoff preserves.** I compared the first `handover` with the [archived copy](https://github.com/insearcher/meatmap-history/blob/7ec2a46f9e25fabae743eff9c2070f23ceae78f5/handoff/second/editions/b81302565f4d408f8b6e22eeed42ca8646d8a888208ba4f1cb5ca20b2f901f34.md). They match byte for byte. The 1,405-byte file's SHA-256 matches its name. I checked the files with `cmp`, `wc -c` and `shasum -a 256`.

[The companion script](https://github.com/insearcher/meatmap-history/blob/7ec2a46f9e25fabae743eff9c2070f23ceae78f5/handoff/audit.mjs#L37-L85) varies which editions travel with the original links. It expects equal check output for all 3 packages and successful historical lookup only in the 2 that contain that edition. Its header names alpha.25. The report follows alpha.30. I did not run the script or the project's link variants.

## 11. For Your Own Build

### Steal

Give evidence recovery its own test. Copy a handoff without the archive, then demand an exact historical address and check that failure returns no substitute text.

### Avoid

Treating a warning on stderr as a retrieval gate. A program accepting only actionable instructions should inspect the article's status explicitly.

### Fit

This suits deliberate project handoffs where someone maintains the source directory. The author controls what survives and the next agent must choose to read it.

## 12. Open Questions

Which citations must remain available when a team sends only an HTML export? Would a release manifest listing those exact editions catch an incomplete handoff before delivery?

## Appendix: File Index

- `map.mjs` handles command dispatch and exit status.
- `core/documents.mjs` defines article identity, assessment and resolution.
- `core/document-data.mjs` supplies the renderer with current records.
- `tests/editions.test.mjs` exercises the CLI with temporary copies.

### Recorded searches

- `git grep -nE 'writeFile(Sync)?[(]|copyFile(Sync)?[(]' -- map.mjs core adapters cli` traced native output writes.
- `git grep -inE 'tombstone|valid_(from|to)|audit.log|pending_review|approved_by|scope_id|tenant_id|user_id|reject(ed)?_value'` checked for additional persistence and review mechanisms.
- `git grep -inE 'arxiv|bibtex|@article|@misc|citation|doi.org' -- README* 'docs/*'` identified the citation and handoff documentation.

## History

**2026-12-29** — [`8df76a274fd8f18453b8892a1a37fec71c6902c9`](https://github.com/insearcher/meatmap/commit/8df76a274fd8f18453b8892a1a37fec71c6902c9) — First reading. Screening found no automatic launch or build-time execution, 5 dependency surfaces inside the cooldown and 1 unpinned surface. The companion example returned NOTHING SCANNED. I inspected its tree and replay files as text. I installed and ran nothing from the checkout.

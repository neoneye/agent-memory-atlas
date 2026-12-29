---
title: "frugal-memory"
eyebrow: "An edit leaves two searchable rows"
description: "An MCP server keeps original text in SQLite and hides retired entries from ordinary search. Undo can leave both answers visible."
root: ../..
page_kind: system
source_name: "komakeule57-maker/frugal-memory"
source_url: https://github.com/komakeule57-maker/frugal-memory
archive_name: "komakeule57-maker--frugal-memory"
revision: 88b539668137ea5d7b60d4188445f862d1ee4128
revision_url: https://github.com/komakeule57-maker/frugal-memory/commit/88b539668137ea5d7b60d4188445f862d1ee4128
analyzed_at: 2026-12-29
licence: "MIT in LICENSE and pyproject.toml"
size: "14,304 lines in 14 top-level Python files including tests. The MCP server accounts for 4,517."
activity: "58 commits from 16 September to 29 November 2026 at v0.5.1"
tests: "296 top-level test functions across 3 Python files. I read the tests and ran none."
capabilities: "trust_state, scope_enforced, negative_eval"
capability_evidence:
  trust_state: "Literature archive | memory_server.py:315-318, :2119-2141, :2466-2472, :4121, :4370-4387 | Archive writes and reclassification set art. Ordinary recall withholds unchecked leads and rejected citations. Explicit requests can recover them. | test_archiv.py:267-276"
  scope_enforced: "Requested project tag on the primary hit list | memory_server.py:531-562, :2468-2472, :3246-3277, :3607-3693 | A supplied marke limits the FTS5 matches by tag phrase. It is optional and a separate advice line can show an unfiltered hit. | test_memory.py:380-404, :418"
  negative_eval: "Editing and reversing an edit | memory_server.py:2119-2141, :2444-2484, :3137-3194 | The original drops out of recall while its replacement is required to appear. The fixture then reverses the pair and checks both ids again. | test_memory.py:740-758"
stack_storage: "sqlite"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A numbered text entry with tags, kind and optional chain position"
  storage: "SQLite eintrag with an external-content FTS5 index and separate retirement records"
  retrieval: "Phrase hits ahead of all-term results, any terms on a miss, then compound parts and stems"
  write: "An MCP call inserts text and derivatives. Triggers maintain suche."
  update_delete: "Editing adds a successor. Forget hides an id. Undo restores that id independently."
  scoping: "Optional FTS tag phrase on the list. Advice can show another tag. Separate files for operating modes."
  integration: "Python MCP over stdio with English and German tool names"
  background: "Index checks on open. The caller initiates consolidation and optional model checks."
  trust: "Literature mode excludes unchecked and rejected entries from default recall"
  strengths: "Reversals preserve every withdrawn retirement reason"
  risks: "A restored predecessor and its successor can both answer the same question"
---

## 1. Executive Summary

frugal-memory is a local MCP notebook for an assistant that can choose what to save. SQLite keeps each version of an entry searchable. An edit changes which version ordinary recall can return. Restoring the original can leave **both answers eligible**.

Use it when the person who owns the file also controls the assistant. A project tag narrows the hit list, but a suggestion below it can quote a different project. A guest has read access to the file, including its history.

## 2. Mental Model

Suppose entry 1 says the heating needs service in autumn. Entry 2 narrows that to October. The correction creates one link from 1 to 2. To go back to autumn alone, the caller must retire 2 as well as restore 1.

```mermaid
%% caption: Undo removes the exclusion on the old id without creating an exclusion on the new id.
flowchart TD
    A["Entry 1<br/>Service in autumn"] --> B["Edit writes entry 2<br/>Service in October"]
    B --> C["Same commit<br/>retire 1 through 2"]
    C --> D["Ordinary recall<br/>2 eligible"]
    D --> E["Undo retirement of 1<br/>archive its reasons"]
    E --> F["Ordinary recall<br/>1 and 2 eligible"]
    F --> G["Forget 2"]
    G --> H["Ordinary recall<br/>1 eligible"]
```

## 3. Architecture

The `frugal-memory` command starts `memory_server:main`. Python 3.11 or later and the MCP SDK are the declared runtime requirements. The process opens the SQLite database locally. Literature and measurement modes use their own files and tool vocabularies (`pyproject.toml:5-35`, `memory_server.py:4271-4285`, `:4370-4394`, `:4462-4497`).

This report follows the notebook and literature modes. The separate measurement book records experiments, criteria and verdicts (`messbuch.py:2-16`).

## 4. Essential Implementation Paths

| Question | Where to follow it in `memory_server.py` |
| --- | --- |
| Can a guest change the file? | `_connect_lesend` at 711 and `_gast_einrichten` at 4189 |
| Which text is indexed? | `_ableitungen` at 1851, `_merken` at 2407 and the triggers at 1450–1473 |
| What hides a row? | `_veralten` at 2599 and `_filter` at 2119 |
| What can undo expose? | `_aufheben` at 2619 and `vergessen` at 3076 |
| What appears outside the list? | `recall` at 3273–3277 and 3362–3364 |

## 5. Memory Data Model

The `eintrag` row carries the display text, tags, timestamp, kind (`art`) and optional chain head and position. Generated columns normalize text and tags. The writer computes stems and compound parts separately. Insert, update and delete triggers keep `suche` aligned with those columns. A direct SQL change to text can therefore leave old stems indexed if the caller omits their recomputation (`memory_server.py:1413-1473`, `:2466-2472`).

Retirement has its own identity, `vermerk`. Several rows can name the same id. Each records time, reason and an optional successor. Undo copies all of them to `veraltet_aufgehoben` with a reversal time before removing the active marks (`memory_server.py:1341-1363`, `:2599-2642`).

## 6. Retrieval Mechanics

**A phrase gets first place.** For ordinary multiword input the server runs an all-term query and moves phrase matches ahead of the other hits. It tries any term only on an empty result. Compound parts and stems fill spare places after chain deduplication. Explicit FTS syntax takes a separate path (`memory_server.py:3607-3724`).

**A project tag is a search aid.** The server puts a phrase on `ntags` inside `MATCH`. The token `ai` can match `home-ai`. After a successful any-term fallback, recall also looks for the best unfiltered hit. If it lies outside the requested tag, the reply includes a preview under the results (`memory_server.py:531-562`, `:3273-3277`, `:3362-3364`).

The `scope_enforced` mark covers the conditional predicate on the list. A client requiring isolation must also account for the preview, untagged calls and direct lookup by id.

## 7. Write Mechanics

`bearbeiten` passes the predecessor into the write path. Under `BEGIN IMMEDIATE` the writer checks whether another edit retired it, inserts the successor, transfers chain information and retires the predecessor in the same commit. A missing replacement target stops the write (`memory_server.py:2439-2487`, `:3137-3194`).

`vergessen` can retire an entry without a successor. The default SQL predicate rejects a row if **any** active mark exists. Setting `mit_veraltet=True` lifts that predicate. Direct inspection through `zeige` can show the original and the reason it was replaced (`memory_server.py:2119-2141`, `:3076-3110`, `:3918-4038`).

## 8. Agent Integration

The server translates tool names, including `bearbeiten` to `edit` and `vergessen` to `forget`. Guest mode removes tools outside the recall, show and topics list, opens SQLite with `mode=ro` and refuses a schema that needs migration (`memory_server.py:163-178`, `:711-748`, `:4189-4200`).

Ordinary lexical recall works locally. The optional fact checker can send entry pairs to a configured endpoint. Its comparison advises the caller, which must make a separate change to the notebook (`memory_server.py:2267-2278`, `:2945-3025`, `faktencheck.py:257-289`).

## 9. Reliability, Safety, and Trust

**The literature archive gives a category epistemic force.** A writer can file a citation as `spur` (unchecked lead) or `verworfen` (rejected). Both disappear from default recall. Explicit selection retrieves them and `einordnen` can change the category. The notebook instead suppresses `verlauf` (chronology) by default (`memory_server.py:299-318`, `:2119-2141`, `:4121`, `:4384-4387`).

This earns `trust_state` in the archive. The same agent can change the category, so it supplies no independent human gate. The retirement record follows an id. A fresh copy of the text has a new id and escapes that exclusion.

The [rubric](../../methodology/atlas-rubric/) also distinguishes retirement history from an append-only mutation journal. Undo moves rows between tables and reclassification updates `art` in place. The dates describe storage operations without a separate interval for when the assertion held.

## 10. Tests, Evals, and Benchmarks

I read the tests and ran none. The edit test requires the old id absent and the new id present for the same query. It then forgets the successor, restores the predecessor and checks the inverse. The undo test checks that all 3 reasons survive a reversal (`test_memory.py:740-758`, `:787-818`).

Other fixtures remove an index or trigger, race 2 edits and attempt guest writes and migrations (`test_memory.py:944-974`, `:3135-3188`, `:3464-3499`). The project-tag test explicitly expects an outside hit in the advice line (`test_memory.py:380-404`). The literature test requests the suppressed kinds by name (`test_archiv.py:267-276`).

[The project's measurements](https://github.com/komakeule57-maker/frugal-memory/blob/88b539668137ea5d7b60d4188445f862d1ee4128/docs/MEASUREMENTS.md) use one installation and a growing German dataset. Reading fewer tokens than a Markdown baseline and finding the correct answer are separate outcomes.

## 11. For Your Own Build

### Steal

Keep a control entry visible in every negative recall test. Reverse the operation and require the opposite pair of ids.

### Avoid

Calling restore a rollback. A rollback must also decide what happens to later entries, preferably in a single transaction.

### Fit

A personal research notebook benefits from preserving a rejected source. A service promising erasure needs a deletion path through the text and index.

## 12. Open Questions

Should undo accept a successor id and refuse to proceed if that successor has itself been replaced? Which result should a reader get during a two-call reversal?

## Appendix: File Index

- `memory_server.py` owns SQLite, MCP tools, search and retirement.
- `morphologie.py` supplies language processing. `werkzeuge_en.py` describes the English tools.
- `test_memory.py` and `test_archiv.py` exercise the two retrieval policies.

### Recorded searches

- `git grep -inE 'tombstone|valid_(from|to)|audit.log|pending_review|delete from eintrag'` checked the whole tree for alternative lifecycle mechanisms.
- `git grep -inE 'arxiv|bibtex|@article|@misc|citation|doi.org' -- README* 'docs/*'` located the literature examples and measurement notes.

## History

**2026-12-29** — [`88b539668137ea5d7b60d4188445f862d1ee4128`](https://github.com/komakeule57-maker/frugal-memory/commit/88b539668137ea5d7b60d4188445f862d1ee4128) — First reading. Screening found a uvx launch in server.json, 2 unpinned surfaces and no dependency inside the cooldown. I installed and ran nothing from the checkout.

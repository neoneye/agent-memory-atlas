---
title: "Meta-Harness"
eyebrow: "What the next experiment can read"
description: "A coding agent searches past experiments for ways to improve a classifier that saves and reloads labeled examples."
root: ../..
page_kind: system
source_name: "stanford-iris-lab/meta-harness"
source_url: https://github.com/stanford-iris-lab/meta-harness
archive_name: "stanford-iris-lab--meta-harness"
revision: 2e14c541c1499e00eef7e8ffdf5ed77b6b7bca16
revision_url: https://github.com/stanford-iris-lab/meta-harness/commit/2e14c541c1499e00eef7e8ffdf5ed77b6b7bca16
analyzed_at: 2026-12-29
licence: "MIT"
size: "117 tracked files, including 12,062 lines in 51 Python files."
activity: "44 commits under 5 author names from 14 April to 25 December 2026."
tests: "81 Python test functions, including 41 in the classification example. I read the relevant tests without running them."
capabilities: ""
capability_evidence: {}
stack_storage: "files"
stack_retrieval: ""
stack_source: "reviewed"
matrix:
  memory_unit: "Candidate program, hypothesis and score for the proposer. Labeled examples for the classifier"
  storage: "Python files, JSONL histories and JSON checkpoints"
  retrieval: "Proposer browses prior work. FewShotAll shuffles demonstrations deterministically per input"
  write: "Append hypotheses and score deltas after evaluation. Save learned state before the final validation pass"
  update_delete: "Restore a whole checkpoint. Fresh start removes generated code across runs and selected logs in one run"
  scoping: "Run, dataset, candidate, model and seed directories with a shared agents directory"
  integration: "Coding agent proposes Python subclasses. Separate workers train, validate and test them"
  background: "Parallel evaluation workers, synchronous learning between batches"
  trust: "Dataset labels supervise learning. Validation scores rank programs and leave explanations unverified"
  strengths: "A new search can inspect why a losing program was tried"
  risks: "The classification worker drops per-example validation evidence and can reuse a score after a source edit"
---

## 1. Executive Summary

Meta-Harness lets a coding agent improve the program around a fixed model by reading past attempts. Even a regression leaves code and a hypothesis for the next experiment. In the released classification example, the worker constructs the evidence needed to diagnose a wrong prediction and discards it when saving validation results.

The [paper](https://arxiv.org/abs/2603.28052) makes a strong case for letting the proposer inspect raw traces during classification search. The selected classifier also beats ACE on average across 9 unseen datasets. [The experiments](#experimental-validity) leave 2 questions open. How much of that transfer comes from trace access? Does the search advantage survive at equal total inference cost?

The [starter template](https://github.com/stanford-iris-lab/meta-harness/blob/2e14c541c1499e00eef7e8ffdf5ed77b6b7bca16/template/evaluate.py) shows how to persist a case. The classifier also has to do more than recall labels. On USPTO, [none of the 100 test answers](#how-far-can-a-remembered-label-take-you) appears in training.

## 2. Mental Model

Two readers inherit different things. A later coding session can revisit the conjecture that a change helped, compare its score with the previous best and try another explanation. A test worker inherits the classifier's learned examples and trusts their labels. A disappointing score changes the program's rank. A mislabeled example can survive intact.

Consider a disease classifier that confuses two labels. The next proposer can find the validation accuracy, the program and the training examples. Finding which demonstrations preceded that particular mistake requires the missing link between the query, its prompt and the wrong answer.

```mermaid
%% caption: A test worker can reload the examples. The next proposer gets the validation score, while the prompt and prediction that explain one mistake stay in the worker.
flowchart TD
    A["Labeled training batch"] --> B["Append examples"]
    B --> C["Save memory.json"]
    C --> D["Predict validation labels"]
    D --> E["Prompt, answer, target<br/>and correctness"]
    E --> F["Aggregate into val.json"]
    E -.-> G["Individual rows end<br/>with the worker"]
    F --> H["Rank candidates and<br/>record the hypothesis"]
    H --> I["Next proposer reads<br/>scores and code"]
    C --> J["Selected test worker<br/>restores examples"]
```

## 3. Architecture

The Python CLI in `template/` runs with the standard library and an offline mock proposer. A real proposer runs as a subprocess in the working directory. Reusing the directory resumes the search. The mock writes predetermined candidates, so a rising score in that mode tests orchestration (`template/proposer.py:426-513`).

The rest of the implementation paths below are relative to `reference_examples/text_classification/` unless qualified. This example uses Python 3.11 or later, `uv`, Claude Code for proposals and LiteLLM for the classifier. The default solver is `openrouter/openai/gpt-oss-120b`. A compatible endpoint can replace it. The files need no service or API key to read. Evaluating the classifier requires model access.

The scheduler allows 16 concurrent workers by default and requests up to 2 retries per job. Each worker can evaluate several cases concurrently against the same memory object. A candidate that mutates state during `predict` needs its own synchronization (`benchmark.py:89-147,944-954`, `inner_loop.py:424-469`).

## 4. Essential Implementation Paths

| Operation | Follow the code |
| --- | --- |
| Resume | `meta_harness.py:136-189,364-408,448-470` selects `logs/<run>/`, finds the largest recorded iteration and gives Claude the history paths. |
| Propose | `run_evolve` reads `pending_eval.json`. `validate_candidates` checks imports. The worker's `load_memory_system` selects a locally defined `MemorySystem` subclass (`inner_loop.py:480-510`). |
| Train and save | `benchmark.py:480-547` builds a validation command with `--save-memory`. The worker writes `get_state()` after training (`inner_loop.py:695-743`). |
| Score | `evaluate_memory` returns rows. `make_result` reduces them and `_build_output` writes totals, accuracy and usage ([inner_loop.py:745-827](https://github.com/stanford-iris-lab/meta-harness/blob/2e14c541c1499e00eef7e8ffdf5ed77b6b7bca16/reference_examples/text_classification/inner_loop.py#L745-L827)). |
| Compare | `print_frontier` replaces `frontier_val.json`. `update_evolution_summary` appends a row per candidate passed to it (`benchmark.py:627-726`, `meta_harness.py:222-258,535-568`). |
| Test | `finalize_run` takes baselines, Pareto candidates and dataset winners. `build_test_runs` supplies `--load-memory` and the worker calls `set_state`, skipping training (`meta_harness.py:290-361`, `benchmark.py:550-620`, `inner_loop.py:685-690`). |

## 5. Memory Data Model

The outer loop keeps the source in `agents/`. A summary row records `system`, `iteration`, `axis`, `hypothesis`, `avg_val`, `delta` and `outcome`. Comparing siblings against the same starting score makes the sign of a change independent of evaluation order. The explanation comes from the proposer, the score from the evaluator.

The inner loop lets each program serialize its own state. `FewShotMemory` saves a JSON object with an `examples` array. Each entry has `input`, `target` and optionally `raw_question`. Replacing the list on restore preserves order and duplicates. The baseline drops extra metadata such as the `source_id` used in the data contract fixture (`tests/test_evolution_contracts.py:35-50`, `inner_loop.py:152-161`, `agents/fewshot_memory.py:106-124`).

## 6. Retrieval Mechanics

**The proposer chooses what to open.** `render_task_prompt` names the summary, frontier and reports. The proposer can read, glob and grep files. The Pareto list identifies programs for which no competitor improves accuracy or context cost without worsening the other. It leaves losing source files accessible. In the template, the similarly named frontier is simply every evaluated program sorted by score.

**The baseline chooses demonstrations by a stable shuffle.** `FewShotAll` raises the example limit to 9,999. `predict` seeds a local random generator from the first 8 bytes of the input's SHA-256 digest. The formatter samples above the limit and shuffles otherwise. It prefers `raw_question` and stops at the first pair that would exceed 30,000 characters, even if a shorter pair would fit later (`agents/fewshot_all.py`, `agents/fewshot_memory.py:33-104`).

The context metric can miss an entire retrieval. `MemorySystem.call_llm` overwrites the last prompt on each thread. `evaluate_memory` subtracts the input length from that last prompt length and floors the difference at zero. A 2-call classifier can spend most of its context on the first call without that cost reaching the frontier. Template text counts, and the length is taken before the provider wrapper truncates long prompts (`memory_system.py:72-87`, `inner_loop.py:440-476`, `llm.py:368-386`).

## 7. Write Mechanics

Learning blocks the next batch. With `config.yaml` defaults, the worker makes 1 offline pass in batches of 1. It supplies the ground truth as both prediction and target, with `was_correct=True`. Online mode predicts before receiving feedback. An algorithm that learns from errors therefore gets different training evidence in the two modes (`inner_loop.py:142-173,324-413`).

The baseline appends immediately without a model call. Offline training can restore the epoch with the best validation accuracy. The worker serializes state for the logger after each batch even when `checkpoint` declines to write it. For a growing example list, serializing every prefix costs quadratic work in the number of equal-sized examples (`inner_loop.py:38-40,164-206`). A later test process reads the separate final snapshot. These writes run in the worker without a background consolidation pass.

**A fresh run has two different deletion boundaries.** `fresh_start` removes generated Python files in the shared `agents/` directory, then clears selected metadata and validation results under the chosen run. Its cleanup leaves `memory.json` and training logs behind. Another run can retain its score and checkpoint while losing the code needed to read them (`meta_harness.py:25-37,261-287`).

## 8. Agent Integration

What a new proposer can inspect depends on which evaluator produced the files.

- The template removes the label from each task before calling `predict` and saves input, expected label, prediction, correctness and exception in `iterations/iter_NNN/traces.jsonl`. The next prompt directs the agent there (`template/evaluate.py:57-93`, `template/meta_harness.py:80-144`).
- The classification worker creates `prompt_text`, `prediction`, `target` and `was_correct` per validation case in RAM. Its offline `log.jsonl` carries batch timings, selected checkpoints and epoch metrics. The offline `eval_step` rows cover training examples, and validation jobs skip that pass. Online training can log a 200-character preview and prediction. Neither training log supplies the discarded validation rows (`inner_loop.py:164-254,373-384,424-477,702-714`).
- The Terminal-Bench example uses Harbor trial directories. It aggregates per-task outcomes and usage and explicitly names `baseline_kira.py` as the parent in its prompt (`reference_examples/terminal_bench_2/meta_harness.py:274-354,543-558,802-852`). The paper’s general algorithm leaves parent selection open.

## 9. Reliability, Safety, and Trust

**A name can outlive the code it scored.** `build_val_runs` skips a path if `val.json` parses and contains a numeric `accuracy`. The path encodes dataset, memory name, the final component of the model name and seed. Editing the candidate in place leaves that key unchanged. Even a missing checkpoint passes this reuse check. The test scheduler warns and skips a missing checkpoint, and finalization checks for missing result groups (`benchmark.py:23-24,155-192,500-507,580-587`).

A failed job can also change the denominator. `load_results` requires all configured seeds within a dataset. Both `print_frontier` and `run_evolve` average the available datasets. A candidate missing its hardest dataset can therefore compete with a sibling measured on all 3 (`benchmark.py:195-258,691-706`, `meta_harness.py:514-555`).

The separate experimental Harbor controller offers a useful comparison. It computes `source_sha256` from the same string it copies into the evaluation directory and includes that digest in its result (`experimental/harbor_meta_harness/controller.py:264-304`). The classification cache check uses the path and accuracy alone.

**Test isolation depends on workflow.** A completed `finalized.json` blocks further evolution under that name. A failed completeness check leaves `in_progress`, which permits evolution even if some test results were written. The proposer has filesystem tools in a checkout containing the test splits. Treat this as a trusted research workspace. Checkpoints contain training text, and the separate response cache defaults to `~/.cache/text-classification/litellm` (`meta_harness.py:39-47,314-360,395-409`, `llm.py:28-36,171-203,264-280`).

Under the [rubric](../../methodology/atlas-rubric/), directory selection gives physical separation. The example reader restores a whole list without a record-level scope predicate. Scores rank programs, and finalization governs runs. I found no belief state, independent review gate, separate validity clock or rejected-value check on the example path. The evolution journal records experiment outcomes and the logger truncates on initialization. Neither provides an append-only audit of changes to examples. The tests below cover other boundaries.

## 10. Tests, Evals, and Benchmarks

### What the paper measured

Lee et al., *Meta-Harness: End-to-End Optimization of Model Harnesses* ([arXiv:2603.28052](https://arxiv.org/abs/2603.28052), submitted 30 March 2026), used Claude Code with Opus 4.6 to change harness code while keeping the solver fixed. The [project page](https://yoonholee.com/meta-harness/) estimates up to 10 million tokens of material available per evaluation. That estimate describes the size of the searchable collection.

[Table 8](https://arxiv.org/pdf/2603.28052#page=15) measures actual reads in a 10-iteration Terminal-Bench search. The proposer opened a median of 82 files per iteration. Source accounted for 41% of reads, traces 40% and score or summary files 6%. These are file counts. They leave the token budget and the distribution of reads in classification open.

The classification ablation in [Table 3](https://arxiv.org/pdf/2603.28052#page=7) keeps code available in every arm. The median candidate with traces beats the best candidate in either reduced condition.

| Evidence available with code | Median accuracy | Best accuracy |
| --- | ---: | ---: |
| Scores | 34.6% | 41.3% |
| Scores and generated summaries | 34.9% | 38.7% |
| Scores and raw traces | 50.0% | 56.7% |

### Experimental validity

**What transfers?** The proposer can use one candidate’s failures to design the next. The 40 candidates belong to an adaptive search, so their spread cannot tell us how much the result varies across independent searches. [Table 4](https://arxiv.org/pdf/2603.28052#page=7) also ranks optimizers on the search set. The best scores are 56.7% for Meta-Harness, 45.6% for the TTT-Discover selection rule and 43.3% for OpenEvolve.

The held-out comparisons change the question. I recomputed the [Table 2](https://arxiv.org/pdf/2603.28052#page=6) macro average from the displayed percentages. Label-Primed Query scores 14.0 on USPTO, 86.8 on Symptom2Disease and 45.0 on LawBench, averaging **48.6%**. ACE averages 40.9%. The mean gain of 7.7 points hides a loss on USPTO. On 9 unseen datasets, [Table 5](https://arxiv.org/pdf/2603.28052#page=8) reports 73.1% against 70.2% for ACE.

These results show that a selected program transfers. Both tables compare it with fixed harnesses. Neither gives the held-out scores of the programs selected by the other optimizers or by each trace ablation. A search that scores lower during development could select a program that generalizes just as well.

[Appendix B.1](https://arxiv.org/pdf/2603.28052#page=18) explains the winner. One prompt lists the labels, gives a TF-IDF match for each known label and pairs close examples with different labels. Draft Verification instead asks for a prediction and retrieves examples supporting and challenging it. Table 9 gives the winner 45.5 thousand additional **characters**. Table 2 reports 11.4 thousand additional **tokens** against 50.8 thousand for ACE.

**How much did initialization help?** [Algorithm 1](https://arxiv.org/pdf/2603.28052#page=5) starts with an empty experiment directory, evaluates each initial program and stores its code, score and traces before the first proposal. The classification search starts from zero-shot, few-shot, ACE and MCE. Their different mistakes can guide the first edit. A 5× budget would require counting 4 complete search histories on top of the new search. The algorithm evaluates the supplied programs once each.

[Section 4.1](https://arxiv.org/pdf/2603.28052#page=6) specifies the same proposer configuration and proposal evaluation budget for each optimizer. It leaves unclear which initial programs each optimizer received and how the authors charged for evaluating them. A shared starting population would let each optimizer tackle the same improvement problem. A separate comparison starting every method from zero-shot alone would measure how much the stronger starting programs matter.

**What does 10× count?** [Figure 4](https://arxiv.org/pdf/2603.28052#page=15) shows Meta-Harness reaching the final search scores of OpenEvolve and TTT-Discover within 4 candidate evaluations out of 40. The [project page](https://yoonholee.com/meta-harness/) describes 20 iterations of 2 candidates each, yet its chart caption gives about 60 proposals and counts 4 iterations. At 2 candidates per iteration, 4 iterations allow 8 evaluations. The paper’s 10× figure follows from counting candidates (40 ÷ 4). Total inference cost and elapsed time remain unmeasured by that ratio.

**How to test the value of traces.** Give each condition the same starting programs and search cases. Vary only the evidence the proposer can read. Count initialization, proposer reads and generation, and solver calls against a common cost limit. Repeat the entire search independently, select a winner per run using search scores alone and compare those winners on the same untouched cases. Report how much the paired differences vary across runs.

**What the release can establish.** The released configuration starts from `no_memory` and `fewshot_all`. Its [proposer instructions](https://github.com/stanford-iris-lab/meta-harness/blob/2e14c541c1499e00eef7e8ffdf5ed77b6b7bca16/reference_examples/text_classification/.claude/skills/meta-harness/SKILL.md) request 3 candidates. I found the baseline code and data splits at this pin, but neither of the 2 named Appendix B.1 programs nor the original candidate traces. The README describes a cleaned-up release. Its validation writer cannot establish which traces the authors used in the paper run.

### Math and Terminal-Bench

**Math.** The discovered policy routes by subject before selecting and reranking BM25 hits. On 200 unseen problems it improves on no retrieval for every model. Its lead over dense retrieval depends on including GPT-OSS-20B, the model used to select the policy. I averaged the displayed pass@1 scores in [Table 6](https://arxiv.org/pdf/2603.28052#page=8) with equal weight per model.

| Models included | No retrieval | BM25 | Dense, k = 5 | Meta-Harness | Gain over dense |
| --- | ---: | ---: | ---: | ---: | ---: |
| All 5 | 34.1% | 37.5% | 38.1% | 38.8% | +0.7 points |
| GPT-OSS-20B alone | 47.6% | 48.9% | 46.7% | 50.6% | +3.9 points |
| 4 unseen during search | 30.8% | 34.7% | 35.9% | 35.8% | −0.1 points |

On the 4 unseen models Meta-Harness wins on both GPT-5.4 variants and dense retrieval wins on both Gemini variants. The small mean difference gives little reason to prefer either on accuracy alone. Table 6 tests dense retrieval and BM25 separately, leaving the comparison with a hybrid open. Appendix B.2 describes the routing rules. I found no corresponding math harness at this pin.

**Terminal-Bench 2.** The authors use the same 89 tasks for search and scoring. They inspect the code for task-specific strings, but a general rule can also fit the particular mix of tasks. The experiment measures improvement on that benchmark and leaves transfer to new tasks untested ([§4.3](https://arxiv.org/pdf/2603.28052#page=9)).

[Table 7](https://arxiv.org/pdf/2603.28052#page=9) compares Meta-Harness with leaderboard results. Haiku 4.5 scores 37.6% against 35.5% for Goose and 33.7% for Terminus-KIRA. Opus 4.6 scores 76.4% against 74.7% for Terminus-KIRA. ForgeCode leads at 81.8%. The authors report that they could not reproduce that score from its public code alone. The separate [optimized agent](https://github.com/stanford-iris-lab/meta-harness-tbench2-artifact/blob/57fefdb2ff84af3fd81b69d67814acbe69bd0743/agent.py#L910-L914) inserts an environment snapshot before the first turn.

Weighting the [artifact's difficulty splits](https://github.com/stanford-iris-lab/meta-harness-tbench2-artifact/tree/57fefdb2ff84af3fd81b69d67814acbe69bd0743#results) by 4, 55 and 30 tasks gives 76.4% for Opus 4.6 after rounding. That checks the aggregate, leaving the underlying 5 trials per task unverified. The 1.7-point lead over Terminus-KIRA cannot tell us how many distinct tasks changed from failure to success. The [project demo](https://yoonholee.com/meta-harness/) covers a separate 19-task run.

[Appendix A.2](https://arxiv.org/pdf/2603.28052#page=16) illustrates what failed programs contribute. Two early attempts bundled different control changes with a common prompt edit. Reverting the prompt recovered much of the loss. After 6 regressions the proposer tried supplying environment information up front, leaving the completion logic alone. The sequence explains the next experiment without isolating the effect of every edit.

### How far can a remembered label take you?

I compared whole answer strings in the released splits with the [script below](#answer-overlap). The configured sizes take every row in each split (`config.yaml`, `data/api.py:107-137`). Label coverage has a different meaning on each task.

| Dataset | Distinct training answers | Test cases whose full answer occurs in training | Gain over ACE in Table 2 |
| --- | ---: | ---: | ---: |
| Symptom2Disease | 22 | 212/212 | +9 points |
| LawBench | 143 | 45/100 | +16 points |
| USPTO | 50 | 0/100 | −2 points |

On USPTO, even allowing the evaluator's case folding and reordering of the dot-separated reactants leaves zero matching training answers. A classifier restricted to copying a complete training answer would fail every test case. A retrieved example can instead show how to construct a new answer (`data/loaders.py:87-130`, `data/evaluators.py:62-77`).

LawBench answers can contain multiple charges. A new combination can contain familiar charges. The count of 45 repeated answers happens to match the reported 45 correct predictions. Without case-level results we cannot tell whether the classifier solved those same cases.

### What the tests establish

I inspected the fixtures, counted answer overlap and recalculated published aggregates. I did not run Meta-Harness, its test suite or the benchmarks.

- `tests/test_evolution_summary.py` moves the mocked best from 60 to 75. A sibling scoring 70 must record +10. Comparing with the new winner would give −5.
- `tests/test_evolution_contracts.py` exercises both completed and incomplete finalization. Its default isolation test sets `skip_baseline=True` and `iterations=0`. The assertion can pass with an empty list of benchmark calls.
- `tests/test_benchmark.py` checks that a numeric result skips validation and that a lower score at equal cost loses its frontier place. `template/tests/test_template.py` checks label removal from task inputs and file existence for traces. I found no populated recall test requiring a particular stored demonstration to stay out of a prompt.

## 11. For Your Own Build

### Steal

Record the starting score once for every group of sibling proposals. Save a case ID, program digest, retrieved example IDs, prediction and target beside each validation score. Give the next agent a way to open one failure directly.

### Avoid

Do not treat the presence of a trace file as proof that a failure is diagnosable. Seed 2 cases with one deliberate mistake. Close the worker and require a fresh reader to identify the failed case and reconstruct the exact demonstration order. Change the program under the same name and require a cache miss.

### Fit

This design suits a research team with repeatable tasks, a reliable scorer and a budget for repeated inference. It gives the team inspectable Python policies to carry into deployment. A service that must retract one person's record across checkpoints and logs would need a different storage contract.

## 12. Open Questions

- Which validation fields and candidate versions were visible to the proposer in each Table 3 condition?
- Which initial programs and evaluation costs did each optimizer share in Table 4?

## Appendix: File Index

| Concern | Files from the repository root |
| --- | --- |
| General search | `template/meta_harness.py`, `template/evaluate.py`, `template/proposer.py` |
| Classification | Under `reference_examples/text_classification/`, see `meta_harness.py`, `config.yaml`, `benchmark.py` and `inner_loop.py` |
| State and inference | In that directory, `memory_system.py`, `agents/fewshot_memory.py`, `agents/fewshot_all.py` and `llm.py` |
| Tests | `template/tests/test_template.py` and `reference_examples/text_classification/tests/` |
| Other evaluators | `reference_examples/terminal_bench_2/meta_harness.py` and `experimental/harbor_meta_harness/controller.py` |

### Answer overlap

I used Python's standard library from the repository root. The published splits map to tasks in `data/loaders.py:43-54`. This counts test rows, so a repeated answer counts once per case.

```python
from pathlib import Path
import json
base = Path('reference_examples/text_classification/data')
for task in ('uspto', 'symptom_diagnosis', 'crime_prediction'):
    field = 'target' if task == 'uspto' else 'answer'
    def read(split):
        rows = (base / task / (split + '.jsonl')).read_text().splitlines()
        return [json.loads(row)[field].split('罪名:')[-1].strip() for row in rows]
    train, test = read('train'), read('test')
    seen = set(train)
    print(task, len(seen), sum(x in seen for x in test), len(test))
    if task == 'uspto':
        def reactants(x):
            return frozenset(t.strip().lower() for t in x.split('.') if t.strip())
        print(len(set(map(reactants, train)) & set(map(reactants, test))))
```

### Recorded searches

I followed `prompt_text` from prediction through the validation writer to find where the case rows disappear. The same search finds persisted rows in the template. The searches for the named classifiers and retrieval methods check whether the release includes the programs behind the reported scores. The digest search finds a positive control in the Harbor controller for the [classification cache check](#9-reliability-safety-and-trust).

```sh
git ls-files
git grep -n -i -E 'prompt_text|logger[.]|predictions|trace[s]?[.]jsonl|evolution_summary|frontier_val|memory[.]json|--load-memory|set_state'
git grep -n -i -E 'tombstone|retract|supersed|reject|forget|delete|unlink|rmtree|expire|valid_(from|to)|trust|approv|review|audit|tenant|scope|mutat|quarantine'
git grep -n -i -E 'assertNot|assertFalse|assert.*not |assert.*!=|def test_'
git grep -n -i -E 'label.prim|draft.verif|tf.?idf|bm25|olympiad|arxiv|bibtex|citation|doi:|scores.only|scores.plus|ablation'
git grep -n -i -E 'learn_from_batch|_format_examples_section|predict[(]|get_last_prompt_info|memory_context_chars|llm_input_tokens|finalized|fresh_start'
git grep -n -i -E 'fingerprint|sha256|source_hash|code_hash|checksum|digest|cache_dir|cache_path'
```

## History

**2026-12-30** — [`2e14c541c1499e00eef7e8ffdf5ed77b6b7bca16`](https://github.com/stanford-iris-lab/meta-harness/commit/2e14c541c1499e00eef7e8ffdf5ed77b6b7bca16) — I checked the [evaluation protocol](#experimental-validity) against the search algorithm and project page. I separated evidence for the selected program from evidence for the optimizer and recalculated [Table 6 for the 4 unseen models](#math-and-terminal-bench).

**2026-12-29** — [`2e14c541c1499e00eef7e8ffdf5ed77b6b7bca16`](https://github.com/stanford-iris-lab/meta-harness/commit/2e14c541c1499e00eef7e8ffdf5ed77b6b7bca16) — First reading. I screened the checkout before reading it and found 0 auto-run surfaces, 0 build-time execution findings and 3 manifests without adjacent lockfiles. I installed and ran nothing from the checkout. I awarded no marks. [Section 10](#10-tests-evals-and-benchmarks) separates the paper's trace ablation from the released evaluator.

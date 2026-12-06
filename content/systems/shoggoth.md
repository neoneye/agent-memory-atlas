---
title: "Shoggoth"
eyebrow: "A local AI app whose agent proposes skills a person reads in full before any is kept"
description: "An MIT Linux app for local models and the Pi agent, whose memory is model-written skills saved only after a person reads each proposal."
root: ../..
page_kind: system
source_name: "yudhanjaya/Shoggoth"
source_url: https://github.com/yudhanjaya/Shoggoth
archive_name: "yudhanjaya--Shoggoth"
revision: 2722fdee9603ad2e09126353e333956afdec4f3d
revision_url: https://github.com/yudhanjaya/Shoggoth/commit/2722fdee9603ad2e09126353e333956afdec4f3d
analyzed_at: 2026-12-06
licence: "MIT in LICENSE, copyright Yudhanjaya Wijeratne; no rider"
size: "19,578 lines of Python in 45 modules under shoggoth/, 686 lines of JavaScript in five Pi extensions under shoggoth/pi, and an 8,894-line index.html; the memory is skills.py (566 lines), shoggoth-skillsmith.js (146) and shoggoth-gate.js (298)"
activity: "336 commits dated 20 October to 4 December 2026, all by one author entry; server version 5.0.0"
tests: "277 Python test methods in 53 files and 9 node test files under tests/ui, run on every push by .github/workflows/test.yml; none run here"
capabilities: "human_review"
capability_evidence:
  human_review: "a model-written skill — the `save_skill` tool blocks on a card showing the whole SKILL.md and every extra file, and writes nothing until a person picks Save, Save and turn on, or Replace | shoggoth/pi/shoggoth-skillsmith.js:118-144, shoggoth/pi/shoggoth-gate.js:198-212, :238, shoggoth/agent.py:838-839, :964-970, shoggoth/server.py:528, shoggoth/cli.py:898-917 | the card is a Pi `ctx.ui.select` answered on the UI's authenticated `/ui/cowork/answer` route; only an offered choice counts and a dismissed card is a no; the tool refuses when there is no UI to ask; the gate waives its own card only for the bundled tool file; a background job is never given the tool; the CLI refuses to answer from inside an agent's shell | tests/ui/skillsmith.test.mjs:61-76, tests/ui/gate-skillsmith.test.mjs:22-37. Limits: the card guards the tool, not the folder. A SKILL.md written with the ordinary `write` tool into the skills store is switched on by default and loaded into every later chat; the gate checks Shoggoth's own data folder only on reads, so a home-folder chat on Edit freely or Do everything writes it without any card, and on Ask first it shows the generic write card naming the path"
stack_storage: "files"
stack_retrieval: ""
stack_source: "reviewed"
matrix:
  memory_unit: "A skill: a folder holding a SKILL.md with a name and a when-to-use description, numbered steps, up to five small extra files and, for a model-written one, a source.json naming the chat, model, date and whether to switch it on"
  storage: "Plain folders under the XDG data directory's shoggoth/skills, split into bundled sets, installed sets, My skills and Written by your models, beside one state.json listing switched-off and switched-on keys"
  retrieval: "None in the memory sense: at each task start enabled skills are linked into one folder Pi loads with discovery off, Pi lists each by name and description, and the model reads a SKILL.md when it decides one applies"
  write: "The save_skill tool proposes a skill and blocks the turn on a review card; Save, Save and turn on or Replace stages the folder and renames it into place; a Make a skill button sends a fixed prompt asking for a proposal"
  update_delete: "The person edits a model-written skill's text or deletes its folder and switches on the Skills page; switching off keeps the folder; a declined proposal leaves nothing behind"
  scoping: "None: every enabled skill reaches every chat and job; projects carry person-written standing instructions and a folder, not a skill set"
  integration: "Pi in RPC mode with five Shoggoth extensions: an approval gate, skill injection, web search, job proposals and save_skill; skills reach the model as Pi skills"
  background: "None over the store; saving a skill or switching one restarts idle tasks so their next message sees the new list"
  trust: "A model-written skill is kept only after a person reads the full text and files and chooses; source.json records which chat and model wrote it; nothing marks a skill as checked or doubted"
  strengths: "A review card that shows the exact bytes that will be stored, refuses when it cannot ask, counts only an offered answer and is withheld from unattended jobs; an atomic replace that keeps the old skill when the new one fails"
  risks: "The review guards one tool, not the folder: any SKILL.md written there is on by default, and the gate's private-place check covers reads only; a declined skill is refused again only by prose; no test covers a direct write into the store"
---

## 1. Executive Summary

Shoggoth is a Linux desktop app for running local models: one Python process
serves an HTML interface, manages llama.cpp, and runs the Pi agent runtime for
chats and background jobs in a person's folders. Its durable agent memory is
procedural. A model distils something that worked into a skill, a short
`SKILL.md` with steps, and every later chat loads it.

Notable: a model-written skill is kept only after a person reads it. The
`save_skill` tool blocks on a card that shows the full text and every extra
file, accepts only an answer it offered, refuses when there is nobody to ask,
and is not offered to unattended jobs. A save stages the folder and renames it
into place, and a failed replace keeps the old skill.

Weak: the card guards the tool, not the store. A `SKILL.md` written into the
skills folder with the ordinary `write` tool is switched on by default. In a
home-folder chat set to Edit freely or Do everything, that write raises no card,
because the gate checks Shoggoth's own data folder only on reads. A declined
skill is refused again only by a sentence asking the model not to.

**Licence.** MIT in `LICENSE`, copyright Yudhanjaya Wijeratne, with no rider.
`docs/SECURITY.md` describes the security model and names no reporting channel.

## 2. Mental Model

There is no fact store here and nothing is extracted from conversation in the
background. What outlives a chat is a folder of instructions. A skill becomes
something the agent acts on when it sits in one of the skill sets under
`~/.local/share/shoggoth/skills/` and its key is not switched off in
`state.json`. It stops being acted on when a person switches it off, rewrites
it or deletes it.

A skill gets into the store four ways:

- **A model proposes it.** `save_skill` takes a name, a when-to-use description,
  steps and up to five files, and waits for a person to choose. This is the
  designed path and the only one the code labels as model-written.
- **A person adds it.** A folder dropped into My skills, a set installed from a
  GitHub link, or a Pi package that ships skills.
- **A stray is adopted.** A skill folder found directly in the folder Pi loads
  from is moved into My skills instead of being deleted.
- **Any file write lands it.** The skill sets are plain directories, and
  enablement is an off-list: a folder with no key in `state.json` is on.

The last path is the finding. Everything the review card promises holds for the
first path and does not apply to the fourth.

```mermaid
%% caption: a proposed skill is written only after a person answers its card, then loads into every later chat unless switched off; a skill written straight into the folder skips the card and is on by default
flowchart TD
  chat["A chat's Pi agent"]
  chat --> tool["save_skill proposal<br/>name, description,<br/>steps, up to 5 files"]
  tool --> card["Review card<br/>full SKILL.md and files"]
  card -->|no| none["Don't save or dismissed:<br/>nothing written; the<br/>tool result asks the model<br/>not to propose it again"]
  card -->|yes| own["Save or Replace:<br/>sets/own/skills/name<br/>SKILL.md + source.json"]
  own --> toggle["skills.saved<br/>switch on or off<br/>as the person chose"]
  toggle --> state["state.json<br/>off-list of keys"]
  state --> live["skills-live<br/>links to every key<br/>not switched off"]
  live --> later["Every later chat and job<br/>Pi lists name and<br/>description"]
  later ~~~ direct
  direct["The same agent's write<br/>or edit tool into<br/>the skills folder"]
  direct --> gate["Approval gate<br/>private places<br/>checked on reads only"]
  gate --> silent["Home chat on Edit freely<br/>or Do everything:<br/>no card"]
  gate --> generic["Ask first:<br/>generic write card<br/>showing the path"]
  silent --> nokey["Folder with no<br/>state.json key:<br/>on by default"]
  generic --> nokey
  nokey -.->|next task start| live
```

## 3. Architecture

`shoggoth/server.py` is one `ThreadingHTTPServer` on `127.0.0.1:13306` that
serves `shoggoth/index.html` and the `/ui/*` routes, behind a session cookie or
a bearer secret kept in `~/.config/shoggoth/ui-token` (`shoggoth/uiauth.py`).
It downloads and runs llama.cpp, an optional OpenAI-compatible gateway, and
speech and web-reading helpers. None of that is memory.

The agent is Pi, an npm package Shoggoth downloads and checks against the
registry's SHA-512 value. `shoggoth/agent.py:817` starts one Pi process per
chat or job in RPC mode, with project trust declined and five extensions:

| Extension | What it does |
| --- | --- |
| `shoggoth-gate.js` | The approval gate on every tool call |
| `shoggoth-skills.js` | Injects a bundled entry skill into each conversation |
| `shoggoth-search.js` | `web_search` and `read_page` |
| `shoggoth-job.js` | `propose_job`, which only opens a form |
| `shoggoth-skillsmith.js` | `save_skill` |

Pi's own skill discovery is off (`--no-skills`). Shoggoth passes one folder
with `--skill`, rebuilt as symlinks at each task start (`agent.py:819-821`).
Sessions are Pi JSONL transcripts under
`~/.local/share/shoggoth/cowork/sessions/<task>/`, resumed with `--continue`.

An operator stands up nothing else: no database server, no embedding model and
no worker. The only SQLite file is `cowork/search.db`, an FTS5 index over chat
titles and text for the person's own sidebar search (`shoggoth/searchindex.py`,
`shoggoth/projects.py:219-258`); no Pi extension reads it.

## 4. Essential Implementation Paths

**Proposing a skill.** `save_skill.execute` validates the proposal first, and a
bad name or size never reaches the person (`shoggoth-skillsmith.js:118-120`).
The limits are a 40-character slug, a 300-character description, 8 KB of steps,
and five files of 16 KB, with no control or direction-changing characters. It
refuses when `ctx.hasUI` is false (`:121`). It then calls `ctx.ui.select` with a
card holding the rendered `SKILL.md` and every file's content (`:124-129`).
Pi's RPC mode turns that into an `extension_ui_request`, which `agent.py:968-970`
records as pending until the UI answers on `/ui/cowork/answer`.

**Saving.** Only an offered choice counts; anything else, a dismissal included,
returns the refusal text (`:130-132`). On a yes, `write` stages the folder in a
temporary directory, moves an existing skill aside, renames the new one into
place, and restores the old one if the rename fails (`:60-87`). When Pi reports
the tool finished, `agent.py:964-967` calls `skills.saved(name)`. That reads
`turn_on` from the `source.json` on disk rather than from Pi's message, sets the
switch, and restarts idle tasks (`skills.py:246-263`).

**Loading.** `skills.live_dir` walks every set, skips switched-off keys and
placeholder skills, and links the rest into `cowork/skills-live/`
(`skills.py:292-319`). `_off` is the person's off-list plus the keys a bundled
set ships off (`:178-184`). Nothing puts a model-written or person-added skill
on an off-list by default.

**Editing and deleting.** `POST /ui/skills/own/save` rewrites a model-written
skill's text under the same limits and leaves `source.json` as it was
(`skills.py:514-550`). `POST /ui/skills/own/delete` removes the folder and both
its switches (`:553-566`). Switching off keeps the folder.

**Asking for a skill.** `POST /ui/chat/make-skill` sends `MAKE_SKILL_PROMPT`, a
fixed request to look back over the chat and call `save_skill`, and ignores any
text the page sends (`agent.py:48`). A job is refused.

## 5. Memory Data Model

```text
~/.local/share/shoggoth/skills/
  state.json                    {"disabled": [...], "enabled": [...], "sets": {...}}
  mine/<name>/SKILL.md          My skills: a person's own
  sets/<set>/skills/<name>/     installed from a link
  sets/own/skills/<name>/       Written by your models
    SKILL.md                    name, description, steps
    source.json                 {"chat", "model", "date", "turn_on"}
    <up to 5 extra files>
~/.local/share/shoggoth/cowork/skills-live/<set>__<name> -> one of the above
```

A key is `<set>/<name>`. `disabled` lists keys a person switched off.
`enabled` lists keys a bundled set ships off that a person switched on. A skill
that appears in neither is on unless its bundled set says otherwise.

`source.json` is provenance written once by `save_skill` and shown on the Skills
page (`skills.py:236-243`). A Replace writes a new one, so the earlier chat and
model are lost. A person's edit leaves it unchanged, so a skill the person
rewrote is still labelled with the model that proposed it.

Two other things persist and reach a model. A project's standing instructions,
at most 4,000 characters written by the person (`projects.py:22`, `:76-112`),
are appended to the system prompt of every chat in the project
(`agent.py:827-832`). A job's round notes and the one-line notes of a stuck
attempt are carried into the next round's prompt within that job
(`agent.py:1595-1650`). Neither is model-written memory that outlives its
container.

## 6. Retrieval Mechanics

There is no retrieval in the sense this atlas usually means: no query, no
ranking and no recall per message. Every enabled skill is handed to Pi at task
start, Pi lists each by name and description, and the model chooses whether to
`read` a `SKILL.md`. The injected preamble in `shoggoth-skills.js:9-11` tells it
to read the file first when a skill applies.

One bundled entry skill is injected whole into the first message of each
conversation and re-injected after Pi compacts it (`shoggoth-skills.js:32-42`).
That path reads only bundled sets (`skills.py:322-345`), so a model-written skill
is never injected in full; its description is what competes for the model's
attention.

## 7. Write Mechanics

A proposal blocks the agent's turn until the person answers, because the tool
call awaits the card. A saved skill is not visible to the chat that wrote it:
`saved` restarts idle tasks, and the tool result says the skill *"will be used
from the next conversation"* (`shoggoth-skillsmith.js:140-141`). The lag before a
skill is loaded is the next task start, or the next message of an idle task.

A model can call `save_skill` whenever it judges something reusable. A person
can ask from the chat's menu. The system prompt pushes neither way beyond the
tool description. No background pass reads, merges or rewrites the store.

Jobs are the deliberate exception. `agent.py:838-839` passes no skills folder to
a job, and without `SHOGGOTH_OWN_SKILLS` the extension registers no tool
(`shoggoth-skillsmith.js:91-93`), because a job has nobody watching to answer
the card.

## 8. Agent Integration

The model's tools are Pi's `read`, `write`, `edit`, `bash`, `grep`, `find` and
`ls`, plus `save_skill`, `web_search`, `read_page` and `propose_job` from
Shoggoth. None of them answers a card, switches a skill or edits one in place.

The command line can answer a pending card (`shoggoth answer`), and it needs the
UI secret. `cli.py:898-917` refuses that command when the Pi environment
variables are set. `docs/SECURITY.md` calls that check *"a policy control, not
a boundary"* and names the gate as the boundary: outside Do everything, running
`shoggoth` from the agent's shell asks first.

The gate's modes are Ask first (`ask`, the default for a home-folder chat),
Edit freely (`edits`), Do everything (`auto`) and Look only (`plan`). A chat
with no folder works in the person's home directory (`agent.py:660-676`). A job
always runs in `edits` (`agent.py:1313-1314`) and is refused in the home directory
(`:1276-1277`).

## 9. Reliability, Safety, and Trust

**`human_review` — credited, with the limit stated.** The rubric asks whether a
memory waits until an actor the producer cannot be resolves it. A
`save_skill` proposal waits in a blocked tool call. Only the UI's authenticated
answer route resolves it, and the agent holds no verb that reaches that route.
The gate lets the call through without a second card only when the
registered tool's real path is the bundled skillsmith file, so a package's
lookalike is gated (`shoggoth-gate.js:198-212`, `:238`).

**The limit is that the card guards the tool and not the folder.** A skill the
model writes with `write` or `edit` does not pass through the card. The gate
checks the private places, Shoggoth's own config and data folders among them,
only in `checkLook`, which runs for `read`, `grep`, `find` and `ls`
(`shoggoth-gate.js:216-223`, `:254-257`). A write is checked against the chat's
folders and nothing else (`:263-271`).

The write path, by mode, for a home-folder chat:

| Mode | A write into the skills folder |
| --- | --- |
| Ask first | The generic write card, showing the path; after Allow for this session, none |
| Edit freely | No card: the home directory is a write folder |
| Do everything | No card |
| Look only | Refused |

A chat in a project folder is asked before writing outside it, in every mode
but Do everything. The written folder has no `state.json` key, so it is on, and
`live_dir` links it into the next task. `docs/AGENT-RUNTIME.md:41` says the
private places are *"refused in every mode except auto"*. In the code, that
holds for reads.

This follows the atlas's line on a general shell: a write tool is not an approve
verb, and the mark stands. A reader should weigh it as a review of proposals,
not of the store.

**`tombstone` — withheld.** A declined proposal writes nothing. The refusal
survives only as tool-result prose, *"Do not propose it again unless they ask"*
(`shoggoth-skillsmith.js:131`), and only for the rest of that conversation.
Deleting a skill removes its folder and both its switches, so nothing records
what was removed.

**`trust_state` — withheld.** The on and off switch is a load switch a person
sets, not an epistemic status. Nothing marks a skill as checked, doubted or
superseded.

**`audit_log` — withheld.** `source.json` records which chat and model proposed
a skill. A Replace overwrites it, and an edit, a switch or a delete appends
nothing anywhere.

**`scope_enforced`, `bitemporal` — no.** Every enabled skill reaches every chat
and job. Projects scope instructions and folders, not skills, and nothing
carries a validity time.

**What the design gets right.** The card shows the exact bytes that will be
stored, including every extra file, rather than a summary. Validation runs
before the card, so a person never approves something that would then fail.
The tool refuses outright where no person can answer. The gate's exemption is
bound to a file path, not a tool name.

## 10. Tests, Evals, and Benchmarks

The suite is 277 Python test methods in 53 files and nine node test files.
`.github/workflows/test.yml` runs it on every push and pull request. I ran none
of it, and installed, built and ran nothing from the tree.

The memory's tests:

- `tests/ui/skillsmith.test.mjs`, under `test_skillsmith.py`. It runs with the
  approval mode set to `auto` and asserts the tool still asks. It checks every
  validation limit, that a declined or dismissed card writes nothing, that a
  validation failure never asks, that a missing UI refuses, that Save is not
  accepted where Replace is offered, and that a failed rename keeps the old skill.
- `tests/ui/gate-skillsmith.test.mjs`. The gate lets the bundled tool through
  in all four modes without its own card, and gates a same-named tool from any
  other path.
- `tests/test_skills_own.py`. An edit keeps `source.json`, a delete removes the
  folder and both switches, and Make a skill ignores text from the page.
- `tests/ui/gate.test.mjs:91-115`. Private places are refused on `read` and
  `grep`, even inside a chat folder.

Nothing tests a `write` or `edit` into Shoggoth's data folder. No test asserts
that a switched-off skill is missing from `skills-live` while an enabled one is
present. `negative_eval` is withheld: the absence assertions here are about
files a declined proposal does not write, which is a write decision, not
retrieval. `test_pi_wiring.py` defines an `own()` fixture that no test calls.

No paper is cited and there is no `CITATION.cff`. No benchmark is claimed.

## 11. For Your Own Build

### Steal

- **Show the stored bytes, not a summary, on the approval card.** The card
  renders the exact `SKILL.md` and every file's content.
- **Validate before asking.** A person should never approve something the
  writer will then refuse.
- **Refuse when nobody can answer.** Throw on a missing UI, and do not offer
  the tool to unattended work at all.
- **Accept only an offered answer.** A dismissal is a no, and `Save` is invalid
  where `Replace` was the choice.
- **Bind a gate exemption to a real file path.** A tool name can be
  impersonated by any package.

### Avoid

- **Guarding the tool and leaving the store as an ordinary folder.** If the
  agent holds a general file-write tool, put the store outside its reach, or
  make enablement an on-list that only the review path writes.
- **An off-list for model-reachable memory.** Default-on means anything that
  lands is live at the next task start.
- **A declined proposal that leaves no record.** One line keyed on the
  proposal's name, or on a hash of its text, would let the tool refuse a repeat
  without relying on the model to remember.
- **Provenance that a replace overwrites.** Keep the history of who proposed
  each version.

### Fit

This suits one person on one machine who wants an agent to accumulate a small,
readable library of procedures and who reads every proposal. It is not a fact
memory and offers nothing for recall, correction of beliefs or multiple users.
Anyone who runs chats in the home folder on Edit freely or Do everything should
treat the review as advisory, because the agent can write a skill without it.

## 12. Open Questions

- Should the gate apply the private-place list to `write` and `edit`, as the
  runtime documentation's wording suggests? That would close the direct path
  for every mode but Do everything.
- A skill saved with plain Save is switched off by `skills.saved`, which runs
  after Pi reports the tool finished. If that event is lost, for example if
  Shoggoth stops between the rename and the report, the skill has no key and
  is on. Is that intended?
- Would an on-list for the model-written set, written only by `skills.saved`,
  cost anything a person would notice?

## Appendix: File Index

- **Skill store and loading:** `shoggoth/skills.py`, `shoggoth/store.py`,
  `shoggoth/pi/shoggoth-skills.js`.
- **Proposing and saving:** `shoggoth/pi/shoggoth-skillsmith.js`,
  `shoggoth/agent.py` (`_env`, task start, `tool_execution_end`,
  `MAKE_SKILL_PROMPT`), `shoggoth/server.py` (`/ui/skills/own*`,
  `/ui/chat/make-skill`, `/ui/cowork/answer`).
- **Approval gate:** `shoggoth/pi/shoggoth-gate.js`, `shoggoth/cli.py`
  (`inside_agent`), `docs/AGENT-RUNTIME.md`, `docs/SECURITY.md`.
- **Projects, jobs, chat search:** `shoggoth/projects.py`,
  `shoggoth/searchindex.py`, `shoggoth/agent.py` (`create_job`,
  `_round_prompt`, `_fresh_start`).
- **Tests:** `tests/ui/skillsmith.test.mjs`, `tests/ui/gate-skillsmith.test.mjs`,
  `tests/ui/gate.test.mjs`, `tests/test_skills_own.py`,
  `tests/test_skillsmith.py`, `tests/test_pi_wiring.py`,
  `.github/workflows/test.yml`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root.

- `git grep -n -E 'isSecretPath\(' -- shoggoth` — the definition at `shoggoth-gate.js:147` and one call, at `:220` inside `checkLook`; no write path consults it.
- `git grep -n -i -E 'declin|rejected|tombstone|deny-?list|blocklist' -- shoggoth/pi shoggoth/skills.py shoggoth/agent.py shoggoth/server.py` — the page-reading refusal in `shoggoth-search.js` and the project-offer decline in `server.py`; nothing for skills.
- `git grep -n -E 'appendFile|open\([^)]*"a"\)|"a", encoding' -- shoggoth/skills.py shoggoth/server.py shoggoth/agent.py shoggoth/pi` — no match.
- `git grep -n -E 'source\.json' -- shoggoth` — written only at `shoggoth-skillsmith.js:73`; read by `skills.py` for display and for `turn_on`.
- `git grep -n -E 'live_dir|skills-live' -- tests` — no match.
- `git grep -n -i -E 'valid_?from|valid_?until' -- shoggoth` — no match.
- `git grep -l -i -E 'bibtex|@article|@misc|CITATION|doi\.org' -- .` — `shoggoth/websearch.py` and two search fixtures; no paper.

## History

**2026-12-06** — [`2722fdee9603ad2e09126353e333956afdec4f3d`](https://github.com/yudhanjaya/Shoggoth/commit/2722fdee9603ad2e09126353e333956afdec4f3d) — first reading, at the head of `main`. One mark, `human_review`, with the direct-write path recorded as its limit ([section 9](#9-reliability-safety-and-trust)). Screened before reading from a full clone: no auto-run surface, no build-time execution, no dependency file inside the cooldown and no floating surface. `LICENSE` is MIT with no rider. Read with `git grep` and `sed`; nothing installed, built or run.

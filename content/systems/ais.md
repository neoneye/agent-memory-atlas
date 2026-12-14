---
title: "ais"
eyebrow: "A personal key index in plain text, served to agents over MCP with no delete on the agent's side"
description: "A C plain-text index filing values under a person's own keys, served to coding agents over MCP, read-only by default with one save verb."
root: ../..
page_kind: system
source_name: "Anode1/ais"
source_url: https://github.com/Anode1/ais
archive_name: "Anode1--ais"
revision: 55fc6bddc6d7ae956c7a11ef572fe0694efbd9e5
revision_url: https://github.com/Anode1/ais/commit/55fc6bddc6d7ae956c7a11ef572fe0694efbd9e5
analyzed_at: 2026-12-14
licence: "Dual, the recipient's choice: GPL-2.0-or-later (COPYING) or MIT (LICENSE-MIT), stated in README.md and packaging; legacy/ is Apache-2.0; no rider"
size: "19,962 lines of C in c/*.c besides tests, with mcp.c (1,419), ais.c (3,063), store.c (889) and compact.c (1,775) the memory path; 11,947 lines of Dart in the Flutter app"
activity: "684 commits from 4 May to 11 December 2026, 683 by Vasili Gavrilov; latest tag v0.3.48 (30 November 2026)"
tests: "c/tests.c, 204 engine test functions and 1,277 CHECK lines, run under ASan and UBSan in CI; tests/cli.sh, 659 assertions on the real binary, including 173 on --mcp; sync, mesh and GUI suites beside them"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "engine recall after a delete | c/tests.c:882-908 | test_del builds six records, ids 1 and 2 both under linux and network, deletes id 1 and asserts the AND query [linux network] returns exactly {2}, and that the dump omits smb.conf while still holding /etc/exports. Limits: the case pins the person's delete; nothing pins that an agent's MCP save cannot bring the value back, and test_readd_after_delete (c/tests.c:1369-1400) pins the opposite for any local save | c/tests.c:test_del"
stack_storage: "files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A record: id, save time, a set of keys and one value, which is a link, a path, a short note, an inline-encrypted secret, or a blobs/ path to a multi-line document"
  storage: "One directory per index: an append-only store file of id|ts|keys|value lines, one posting file per key under idx/, an id-to-offset file, and tomb, ktomb, katt and edits files that carry deletes, key detaches, key attaches and value edits for sync"
  retrieval: "Exact key lookup: a k-way streaming AND or OR merge over sorted posting lists, tombstoned ids dropped; a case-folded substring scan over values; a newest-first timeline; reminders under due:DATE keys"
  write: "The person at the CLI, web GUI or phone app; an agent through the MCP save tool only when the server was started as ais --mcp rw; a value already held gains the new keys instead of a second record"
  update_delete: "Delete appends id, time and value hash to tomb and compaction drops the line; key detach and value edit are logged for sync. None is on the MCP surface. A fresh local save of a deleted value, an agent's included, brings it back"
  scoping: "One directory per index, chosen at server start with -f or the home default; the server refuses an index found by walking up from the working directory. No scope key on records; a project key is prepended on CLI writes and never filters a read"
  integration: "An MCP stdio server inside the binary (recall, find, tags, timeline, due, and save with rw), an MCPB bundle, a Claude Code skill that drives the CLI, a loopback web GUI, Flutter apps over an FFI seam, and LAN or shared-folder sync"
  background: "None; compaction and sync run when the person starts them"
  trust: "No status on a record. Encrypted values reach a model as a fixed marker and a blobs/ path that leaves the index is withheld; nothing marks an agent's save apart from a person's"
  strengths: "Exact recall with a miss that says so; a read-only default, one write verb and no delete or edit for the agent; refusal of an index nobody named; a merge whose deletes survive compaction against stale peers; a large engine and CLI suite under sanitizers"
  risks: "An agent's save resurrects a value the person deleted and the reply reads as a key added; nothing records who wrote a record; the delete marker that stops a stale peer yields to any local save by design"
---

## 1. Executive Summary

ais is a personal index in plain text. A person files a value (a link, a path,
a note, a secret) under keys of their choosing and recalls it by intersecting
those keys. The same binary serves the index to a coding agent over MCP, so an
agent reads, and with permission writes, memory that outlives its session. The
notable part is the agent boundary. The server is read-only unless started as
`ais --mcp rw`, it has no delete or edit verb at any setting, and it refuses to
serve an index nobody named. The weak part sits under that boundary: a person's
delete is a timestamped marker keyed on the value's hash, and any local save
outranks it. An agent's `save` of a value the person deleted brings it back,
and the reply reads as a key added to an existing record.

The engine is C99 with no dependencies and no database. The README's
measurement of key recall against grep comes from a paper,
*Key Lookup versus File Search for a Coding Agent* (Vasili Gavrilov, Zenodo
DOI 10.5281/zenodo.20764255, published 3 November 2026). It measures read cost
only, and its harness lives in a separate repository.

**Licence.** The memory code carries no licence notice of its own. `c/ais.c`,
`c/mcp.c`, `c/store.c` and the rest of `c/*.c` open with a module comment and
no header. The dual grant, GPL-2.0-or-later or MIT, rests on `README.md:177`,
`commercial/README.md` and `packaging/obs/debian.copyright:6-8`. The only
in-file notices in `c/` are SPDX `GPL-2.0-or-later OR MIT` on the crypto
wrapper and 2001 GPL-only headers on `c/Makefile:1-7` and the unbuilt
`c/attic/`. GitHub labels the repository GPL-2.0, which hides the MIT option.
Monocypher is vendored as BSD-2-Clause or CC0, and `legacy/` is Apache-2.0.

## 2. Mental Model

A memory is a value filed under keys. Nothing is extracted, summarised,
embedded or judged. The person chooses the words, and the index returns
exactly what was filed under them, or nothing (`README.md:63`).

Who chooses the keys depends on which index the agent is given. On the
person's own index the server tells the model to ask the person for keys and
never to invent them (`c/mcp.c:1106-1108`, `:1122-1128`). On an index named
with `-f` it tells the model the keys are a group's vocabulary, to reuse keys
`tags` lists, and to save unasked what a later session would otherwise work
out again (`c/mcp.c:1116-1120`, `:1130-1137`; `c/main.c:1222-1233`).

A record has three states: live, deleted and compacted away. Delete appends
`id|ts|hash` to `tomb`, and every read drops the id (`c/compact.h:1-8`,
`c/merge.c:22-32`). Compaction drops the store line and keeps the
hash-bearing tomb entry, so a peer that never saw the delete cannot push the
value back (`c/ais.c:497-523`). A save of the same value with a newer time
wins, and a local save carries no time, which counts as newest
(`c/ais.c:441-451`, `:514-516`). An agent's `save` is a local save.

The person is the only actor who can delete, detach or edit. The MCP surface
has no such verb (`c/mcp.c:1376-1386`). The person's own delete asks for
confirmation on a terminal unless `-y` is passed (`c/main.c:471-496`). The
bundled Claude Code skill drives the CLI, so an agent with a shell can delete
with `-y` (`.claude/skills/ais/SKILL.md:36`).

```mermaid
%% caption: An agent's save and a person's delete meet at the value hash in tomb; a local save always wins, a stale peer's copy does not
flowchart TD
  subgraph writers["Writers"]
    direction TB
    agent["Agent over MCP<br/>ais --mcp rw<br/>tool_save"]
    person["Person at the CLI<br/>--del asks unless -y"]
    peer["Peer device<br/>sync bundle"]
    agent ~~~ person ~~~ peer
  end
  agent --> put["ais_put with no time:<br/>counts as newest"]
  person --> del["ais_del appends<br/>id, time, value hash<br/>to tomb"]
  peer --> mput["merge put with<br/>the peer's line time"]
  del --> tomb[("tomb file")]
  put --> chk{"value hash<br/>in tomb?"}
  mput --> chk
  tomb -.-> chk
  chk -->|"no"| store[("store line plus<br/>posting per key")]
  chk -->|"local save"| res["tomb entry removed,<br/>record restamped:<br/>back, no warning"]
  chk -->|"peer copy older<br/>than the delete"| stay["stays deleted"]
  res --> store
  store --> recall["recall: AND or OR merge<br/>tombstoned ids dropped"]
  recall --> out["out_value: secrets as<br/>a marker, escaping<br/>blobs/ paths withheld"]
```

## 3. Architecture

One C binary, `ais`, is the engine and every front end. The CLI is the
contract (`c/main.c`). `--mcp` runs a stdio JSON-RPC server inside the same
process (`c/mcp.c:1388-1419`, dispatched from `c/main.c:1202-1236`).
`--serve` runs a single-user web GUI bound to 127.0.0.1 (`c/serve.c`). The
Flutter apps reach the engine through an FFI seam that materialises results
for a garbage-collected host (`c/embed.c:1-6`). An MCPB bundle wraps
`--mcp` with two settings, an index and a write switch (`mcpb/manifest.json`,
`mcpb/ais-mcp`).

An index is a directory of plain-text files (`doc/dev/LAYOUT.md:7-32`). The
`store` holds one `id|ts|keys|value` line per write. `idx/<prefix>/<key>`
holds a sorted posting list per key, and `off` maps an id to its byte offset.
`tomb`, `ktomb`, `katt`, `edits`, `mts` and `sts` carry the facts that sync
needs: deletes, key detaches and attaches, value edits and their times.
Multi-line values go to `blobs/` and the store holds the path.

Writers take an exclusive `flock` per operation and re-read `next_id` under
it, and readers take no lock (`c/store.h:11-13`, `c/ais.c:403-418`). Several
agents can each run their own `ais --mcp` against one index. Rewrites are
written beside the old file and renamed over it (`doc/MCP.md:140`).

### Deployment and ergonomics

Nothing has to run. There is no database, no model, no API key and no
network unless the person starts `--serve` or `--sync`. Install is one
binary; wiring an agent is `claude mcp add ais -- ais --mcp`. The store is
readable and repairable with a text editor, and a damaged line is skipped by
offset rather than failing the read (`doc/dev/LAYOUT.md:34-41`).

## 4. Essential Implementation Paths

- **Agent write.** `handle` dispatches `tools/call` named `save` to
  `tool_save` (`c/mcp.c:1384`, `:971-1093`). It refuses when the server is
  read-only (`:987-990`), an empty or blank value, a value starting with the
  secret marker `aisc:` or with `blobs/` (`:1008-1015`), and any key the
  store would rename (`key_ok`, `:576-589`). It then calls `ais_put_value`
  (`:1045`), which sends a multi-line value to a blob and a single line to
  `ais_put` (`c/doc.c:485-511`). `ais_put` passes no timestamp
  (`c/ais.c:560-563`).
- **Engine write.** `ais_put_at_k_resolved` (`c/ais.c:420-558`) finds the
  value by a store scan (`store_find_value`, `c/store.c:514`). A held value
  gains the new keys. A tombstoned one is resurrected when the save is newer
  (`:441-489`); a compacted one is checked by hash in `tomb` (`:497-523`). A
  new value gets an id reserved before the line is written (`:525-541`).
- **Recall.** `tool_recall` validates keys, `match` and `limit`, then calls
  `ais_get_page` (`c/mcp.c:763-806`). `ais_get` opens one posting stream per
  key and runs the merge (`c/ais.c:2036-2061`); `merge_emit` drops any id in
  `tomb` (`c/merge.c:22-32`). Each row goes out through `out_value`, which
  replaces ciphertext with a marker and withholds a `blobs/` path that does
  not resolve inside the index (`c/mcp.c:445-456`).
- **Other reads.** `find` is a case-folded substring scan over values
  (`c/find.c:1-4`, `c/mcp.c:808-849`); `tags`, `timeline` and `due` page the
  key list, the newest records and records under elapsed `due:DATE` keys
  (`c/mcp.c:851-913`).
- **Delete.** `ais_del` appends to `tomb` under the writer lock, clears the
  record's edit and attach clocks, and discards a blob or secret payload
  (`c/ais.c:1465-1511`). `ais_compact` drops tombstoned lines and keeps the
  hash-bearing entries (`c/compact.h:3-7`).
- **Index choice.** `ais_locate_how` reports which precedence step chose the
  index, and `--mcp` exits 2 on step 2, a `.ais/` found by walking up
  (`c/main.c:741-750`, `:1211-1220`). `-f` other than the home index sets
  `shared` (`:1222-1233`). The `initialize` reply names the index's absolute
  path (`c/mcp.c:1332-1346`).

## 5. Memory Data Model

A store line is `id|ts|keys|value`, with `ts` the save time in UTC to the
second (`c/store.h:3-9`). Ids are monotonic. A record can hold several value
lines under one id. Keys are lower-cased over ASCII only, and a key is also a
filename, capped at 255 bytes (`doc/limitations.txt:13-20`).

There is no scope field. The index directory is the boundary, chosen when the
server starts. A default project key, `INDEX/project`, is prepended to the
keys on CLI writes (`c/main.c:217-283`, `:1327`, `:1359`). It never filters a
read, and the MCP save ignores it, so it is a habit of tagging rather than a
scope.

There is no epistemic field, no validity time and no author. One timestamp
per line records when it was saved; `mts` records the last local edit and
`sts` the time a resurrection must export at (`doc/dev/LAYOUT.md:17-18`). A
record an agent filed is indistinguishable from one the person filed.

## 6. Retrieval Mechanics

Recall is an exact key lookup: an AND or OR k-way merge over sorted posting
files, streaming, with memory proportional to the number of keys
(`c/merge.h:1-8`). There is no ranking, no fuzziness and no embedding. A miss
returns `no match`. The server's instructions tell the model to retry with
`match any`, then read `tags`, then fall back to `find`
(`c/mcp.c:1148-1164`).

Each tool takes a row budget from 1 to 1000 and refuses anything else rather
than clamping it (`doc/MCP.md:63-70`). A reply that stopped at the budget
says so, and only when another row exists (`c/mcp.c:755-761`, as tested
at `tests/cli.sh:1845-1856`). The payload is the rows that matched. The paper's
headline is about this property: the payload per question shrinks by about
69 times when the key returns a note rather than a path to read.

## 7. Write Mechanics

Writes are synchronous and cheap: one store scan for the value, one append,
one posting insert per key, under one `flock`. A saved record is recallable
as soon as the call returns. No background pass touches the store; compaction
and sync run when a person starts them.

A value already held is not stored twice: the save adds its keys to the
existing record and the reply names every key the record now carries
(`c/mcp.c:1031-1072`). So an agent with `rw` can attach a key to any record
whose value it can reproduce, a person's included.

**An agent's save outranks a person's delete.** `ais_put` calls the engine
with a null time, and a null time is treated as newest
(`c/ais.c:442`, `:514`). If the deleted line is still in the store, the
tomb entry is removed and the line restamped (`:441-489`). If compaction
already dropped it, the hash in `tomb` is found, removed, and a new record
written (`:497-523`). The MCP reply for the first case is the
existing-record branch, `added KEYS to existing record N`, because the
pre-check that would say `already holds` reads through the tomb filter and
finds nothing (`c/mcp.c:1041`, `:1050`, `:1067-1072`). The engine tests pin
this as intended for a person re-saving (`c/tests.c:1386-1395`,
`:6411-6429`). Nothing separates the agent's save from the person's.

Inputs are filtered for shape, not content. The two reserved prefixes, key
characters, key length, key count and request size are refused with a
sentence the model can act on (`doc/MCP.md:163-178`). A prompt-injected value
under the person's keys is stored like any other.

## 8. Agent Integration

The MCP server offers five read tools and, with `rw`, `save`
(`c/mcp.c:1358-1366`). Read-only replaces the save paragraph in the
instructions with one saying saving is off and how to turn it on, rather than
appending a contradiction (`c/mcp.c:1143-1146`). There is no automatic
injection: the agent decides when to call. The project's own measurement,
cited from `doc/MCP.md:111-115`, found that an agent left alone rarely saves.

The second door is `.claude/skills/ais/SKILL.md`, which a person copies into
a project. It drives the CLI, so it can update and delete by id, and it
teaches `ais --del <id> -y` (`SKILL.md:36`, `:41-43`), which skips the
terminal confirmation.

Adapting this for another agent costs nothing beyond the stdio config. The
design assumes one person per index, or a group that trusts every writer
equally.

## 9. Reliability, Safety, and Trust

**What the agent cannot do is enforced by absence.** No delete, edit,
detach or rename handler is registered on the MCP surface, and `save` exists
only when the server was started with `rw` (`c/mcp.c:1362-1366`,
`:1376-1386`). That is a structural boundary, not a flag the model sets.

**The index nobody named is refused.** A cloned repository can ship a
`.ais/`, and its values would reach the model as tool output. `--mcp` exits 2
on the walked-up step and names `-f` instead (`c/main.c:1211-1220`). The
client configuration that names the index is the permission.

**What the model never sees.** Ciphertext goes out as `aisc: (encrypted,
hidden)` from every tool, `find` included, and a `blobs/` value outside the
index directory comes back withheld (`c/mcp.c:445-456`). Cleartext appears
only at a terminal and never on a pipe (`doc/MCP.md:197-201`).

**What nothing records.** A record carries no writer. No append-only log of
mutations exists: `tomb` is rewritten when a value is saved again
(`tomb_remove`, `tomb_remove_hash`, `c/compact.c:191`, `:236`), compaction
drops non-hash tomb entries, and `--compact --forget-deleted` purges the
`edits` log (`c/compact.c:728`). These files are merge state for sync, not an
audit.

**Concurrency and loss.** Writers serialise on `flock` and re-read `next_id`
under it; the id is reserved before the line is written, so a crash skips an
id rather than reusing one (`c/ais.c:534-541`). Merge is last-write-wins on
wall-clock UTC, and the code names the consequence: a peer with a fast clock
can resurrect a record deleted after its save (`c/ais.c:445-450`).

## 10. Tests, Evals, and Benchmarks

The engine suite, `c/tests.c`, holds 204 test functions and runs under
AddressSanitizer and UBSan in CI (`.github/workflows/sanitizers.yml:34-36`).
`tests/cli.sh` drives the built binary with 659 assertions, including 173 on
`--mcp`, and runs on Windows in CI (`.github/workflows/native-windows.yml:83-84`).
I ran neither.

**The negative retrieval case.** `test_del` files ids 1 and 2 under `linux` and
`network`, deletes id 1, and asserts the AND query returns exactly the survivor, and
that the dump drops the deleted path while keeping the other
(`c/tests.c:882-908`). The result is populated, so the case cannot pass on an
empty retriever. `test_sync_stale_peer_cannot_resurrect` asserts a stale
peer's bundle leaves a deleted value deleted after compaction
(`c/tests.c:6382-6405`).

**The MCP boundary.** `tests/cli.sh` asserts that a read-only save is refused
and writes nothing (`:1768-1771`), that the walked-up index exits 2 with
nothing on stdout (`:2087-2104`), that ciphertext and an escaping path never
appear in a reply (`:1902-1914`), and that AND recall leaves the other
record out (`:1746-1748`).

**What is missing.** No case asserts what an agent's save does to a value the
person deleted, and the two engine tests that cover a local re-save assert
that it comes back (`c/tests.c:1386-1395`, `:6411-6429`). The paper measures
retrieval cost over a private 100k-line project; its harness and a public
stand-in are in a separate repository, which I did not open. The README's
link for the save measurement, `experiment/memory/README.md`, names a
directory not in this tree; `doc/MCP.md:114` links the articles repository
instead.

## 11. For Your Own Build

### Steal

- Put destructive verbs off the agent's tool surface entirely, and make the
  write verb a startup switch the client configuration carries, not an
  argument the model passes.
- Refuse to serve a memory store discovered from the working directory. Serve
  only what the configuration names, and say its absolute path in the
  server's instructions.
- Replace the save paragraph when writes are off, rather than appending a
  "no save" note after it, so the model is never told both.
- Withhold, rather than redact, any stored value that names a path outside
  the store, and keep the row's id so the model can report it.

### Avoid

- A delete marker keyed on the value that any local write outranks. It stops
  stale peers and not the agent; if an agent writes, give it a time that
  cannot beat a person's delete, or refuse the value and say so.
- A save reply that describes a resurrection as a key added. The agent
  cannot tell the person that something they removed is back.
- Records with no writer field once a second kind of writer exists.

### Fit

This suits one person who wants their own filing, in their own words, to be
cheap for an agent to read, and who is content to be the only one who
corrects it. It also suits a small group that trusts every writer alike.
Walk away if an agent must not reintroduce what a person removed, or if you
need to know later which records an agent wrote: neither is representable
here without new fields.

## 12. Open Questions

- Whether a planned writer field or agent-stamped time exists in an issue or
  branch; `doc/ROADMAP.md` was not read for it.
- Whether the paper's later versions change the recall measurement; the
  Zenodo landing page now resolves to version 4.
- How the Flutter apps present an agent-written record on the phone after
  sync; the app source was not read.

## Appendix: File Index

- **Storage and schema:** `c/store.h`, `c/store.c`, `c/compact.h`,
  `c/compact.c`, `doc/dev/LAYOUT.md`, `doc/dev/LOCKING.md`.
- **Write path:** `c/ais.c` (`ais_put`, `ais_put_at_k_resolved`, `ais_del`),
  `c/doc.c` (`ais_put_value`).
- **Retrieval:** `c/ais.c` (`ais_get`, `ais_get_page`), `c/merge.c`,
  `c/find.c`.
- **MCP and integration:** `c/mcp.c`, `c/mcp.h`, `c/main.c` (`CMD_MCP`,
  project keys), `mcpb/manifest.json`, `mcpb/ais-mcp`,
  `.claude/skills/ais/SKILL.md`, `doc/MCP.md`.
- **Tests:** `c/tests.c`, `tests/cli.sh`, `tests/README.md`.

### Recorded searches

Run from the tree root at the pinned revision. Each pattern was first run
against a term it ought to match.

- `grep -o -E 'name\\":\\"[a-z_]+' c/mcp.c | sort -u` — `ais`, `due`, `find`, `recall`, `save`, `tags`, `timeline`; no delete, edit or update tool.
- `git grep -n -E 'ais_del|ais_set_value|ais_update|ais_untag' -- c/mcp.c` — no match; control `git grep -c 'ais_put_value' -- c/mcp.c` — 3.
- `git grep -n -i -E 'valid_from|valid_to|valid_at|validity' -- c` — no match; control `git grep -n -i valid -- c/ais.h` — matches.
- `git grep -n -i -E 'confidence|verified|unverified|candidate' -- c` — build, vendoring and compaction comments only; no status field.
- `git grep -c -i -E 'embedding|cosine' -- 'c/*.c' 'c/*.h'` — no match; control `git grep -c -i tomb -- c/merge.c` — 2.
- `git grep -n -i project -- c/mcp.c` — instruction text and a comment only; the MCP save never reads `INDEX/project`.
- `git ls-files | grep -c '^experiment/'` — 0; control `git ls-files | grep -c '^tests/'` — 70.

## History

**2026-12-14** — [`55fc6bddc6d7ae956c7a11ef572fe0694efbd9e5`](https://github.com/Anode1/ais/commit/55fc6bddc6d7ae956c7a11ef572fe0694efbd9e5) — first report, at 55fc6bd (a README edit after the v0.3.48 release), dated 11 December 2026. One mark, `negative_eval`. Screened before reading, nothing executed: a `.claude/settings.json` PostToolUse hook, Makefiles and an `AGENTS.md`, all read as data. Read only with `git grep` and `sed`; nothing installed, built or run. The paper's Zenodo record was read for its abstract.

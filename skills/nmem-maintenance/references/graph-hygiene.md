# Graph hygiene: labels, entities, and communities

Read after the pass types in `SKILL.md`. This file adds the owner's decisions and incident lessons on label vocabulary, entity deduplication, non-entity pruning, and community refreshes to [Memories](https://mem.nowledge.co/docs/memories), [Knowledge Graph](https://mem.nowledge.co/docs/knowledge-graph), [Background intelligence](https://mem.nowledge.co/docs/concepts/background-intelligence), and the [CLI](https://mem.nowledge.co/docs/cli).

**Built-in first:** for routine drift, check `/labels/health` and Mem's built-in `Label Consolidation` (cross-language and canonical duplicates after preview), and rely on `agenticKgExtraction` + Ontology ([settings-surfaces.md#ontology](settings-surfaces.md#ontology)) so extraction reuses existing entities and types. Use Graph Intelligence or targeted merges for routine drift; reserve whole-store sweeps for large historical backlogs.

## Labels

### Basics and merge contract

Label normalization finds candidates; the tagged records decide. `health` and `fitness`, or `migration` and `visa`, can mean different things. Zero usage in one listing neither authorizes deletion nor proves a label unused across all resource types and Spaces.

Reuse existing labels, at most five under the owner's Rule. Existing names are visible at `nmem fs ls /memories/by-label` or through `list_memory_labels` where exposed (`nmem labels` has no list command). Label health — vocabulary size, singletons, labels per memory — is read from `/labels/health`. A label's ID can carry a `label_` prefix that its name does not, so names are compared after normalization. Progression can inherit labels, so read back the resulting set.

A label merge (`nmem labels merge`) previews and applies the exact plan with `--apply <PLAN_ID>`.

`nmem memories update <id> -l` and `--labels` take label names. An API label id passed as a name, such as `label_work`, creates a second label literally called `label_work` (id `label_label_work`), and repeating the mistake compounds the prefix; one batch left hundreds of polluted labels across dozens of records. Resolve ids to names before a batch and read `labels` back after it. The MCP `memory_add` takes `labels` as one string and echoes it back inside `assigned_labels`; judge an assignment by the memory's `labels`, read back.

### Cleaning the label vocabulary

A label is a **domain**: a topic the owner would pick from a filter list expecting a group of memories ([Memories](https://mem.nowledge.co/docs/memories)). Clean in order: malformed names → orphans (usage 0) → plural/spelling forks → labels whose only carrier is out of recall → active singletons judged by meaning.

**Judge a singleton by the first step that fits:**

1. **Duplicate spelling** — another case, plural, punctuation, language, or domain plus year/version/status (`HSC 2025` → `HSC`, `APA格式` → `apa7`). Test: swapped for the target, the memory says the same thing. **Merge.**
2. **Incidental words** — counts, dates, file/code fragments, issue references, cited authors, status markers, compressed titles, or source tool names. Test: the owner would never pick it from a filter list. **Delete.**
3. **Real topic** (even if used once so far). **Keep.**

**Look-alike codes:** two codes differing by a digit or position can be distinct subjects (e.g. `CS101` vs `CS110`). Verify against the handbook/title before merging. Move one memory between labels via `POST` and `DELETE /memories/{memory_id}/labels/{label_id}` (assign the right one first) so neither body nor crystal review status is touched.

**Apply merges before deletes, one verdict at a time with read-back:**

- `nmem labels delete <id>` detaches the label while preserving memories (`memories_preserved: true`). Hold any delete that would leave a memory bare until the memory carries its domain label.
- `nmem labels merge <id> --into <target id>` moves non-duplicate assignments and deletes the source.
- Read back `GET /labels/{id}` (expect 404; percent-encode non-ASCII/space IDs) and the carrier's `labels:`. A `PUT /labels/{id}` rename returning 409 means the canonical target already exists — merge instead.
- After any memory deletion pass, re-check `/labels/health` for newly orphaned labels.
- **Stopping rule:** stop a label-merge pass once the remaining candidates are only cosmetic single-memory renames or one-off domains.

### Markers

A **marker** is a label that fits any topic: workflow state (`verified`, `blocked`, `superseded`), version (`v4-3`), speaker (`user-confirmed`), or record kind (`fact`, `context`, `insight`, `lesson` — already stored in `unit_type`). Standing rule: remove markers and keep the memory on its domain labels.

- **Scope test:** if the label could sit on any unrelated topic without sounding wrong, it is a marker (`status` goes; `visa-status` stays). Word patterns only find candidates (`fact` is a marker, `fact-check` is a domain).
- **Bare-check per memory, not per label:** if removing a marker would leave a few memories bare, assign their domain label first, then delete the marker across all carriers.
- **Rename twin trap:** renaming a localized label to match an English label can leave two label IDs with the same name. After any rename pass, group by name and verify removals by name, not only by ID.
- **Verify pagination totals** against `/labels/health`; a truncated page read makes removed labels look present or hides remaining ones.

### Coarse before fine

Merge a narrow child label into its parent when it **only narrows** the parent by platform, variant, part, routine step, or state (e.g. `tool-desktop` → `tool`, `skill-directory` → `skill`). Keep a child label when it **names a distinct activity or concept** the owner would filter by (`teaching-placement`, `email-classification`, `cron-failure`).

- **Method-word suffixes stay concepts:** `-strategy`, `-design`, `-principle`, `-policy`, `-methodology`, `-governance`, `-review`, `-testing`, `-analysis`, `-optimization` are subjects, not parts.
- **Read families against titles:** inspect a parent with all candidate children and their memory titles together. For labels whose only carrier is an older version-chain record (invisible under `/memories/by-label`), read titles through the merge preview before judging.
- **Mislabelled is a third verdict:** when a good label sits on the wrong memories, relabel the memories instead of merging the label away.

### Five labels per memory

Keep up to five labels per memory (not down to one; a memory with three real domains keeps three):

- **About, not mentioned:** keep labels naming the subject first, then the setting (course, tool, project); drop tools, libraries, or examples only mentioned in passing.
- **Course codes are exempt:** keep every course code (e.g. `cs101`) and do not count them against the five-label cap.
- **Judge per memory, not by banlist:** do not strip a label globally just because it is often dropped; keep it where it is the primary subject.
- **Do not coin missing labels on the spot:** reuse existing labels; a label needed by one memory is a singleton by construction.
- **Clean newly emptied orphans** after a five-label pass (backup vocabulary first). Do not judge record worth during a label pass.

## Entities and communities

### Merge and community contracts

An entity merge (`nmem entities merge`) shows an impact preview by default and executes with `--force`: it has no plan token, so the reviewed diff is the only guarantee — recheck the exact targets right before, and leave it proposed if the write cannot be constrained to what was approved. A community refresh (`nmem c detect`) changes the graph, so it runs for an authorized purpose, with a preview when one is offered.

### Entities written twice

List entities through Nowledge FS (`nmem fs ls /wiki/entities`, cursor, up to 1,000 a page) and read wiki pages with `GET /fs/cat?path=`: type, aliases, description, and mentioning memories. The REST listing caps at 200 per type and ignores `offset`, so a sample built from REST misses most same-name groups — enumerate via KFS for whole-store checks.

One entity splits two ways: the same name under several types, or the same thing under several wordings (abbreviation beside full form, qualifier added, translation). Build candidates by normalized name, word overlap (≥ 60%), or alias match (where that alias names ≤ 3 entities); skip weak overlaps that join short substrings (`README` vs `README.md`).

Distinguish one thing written twice from two things sharing words: a part or feature, a version/edition/date, a sibling differing by one word, a document/plan/decision/event about the thing, a file path beside the thing it holds, or a person beside a product/organization stay apart. Settle doubt toward leaving them apart: `metadata.merged_from` records absorbed nodes so a wrong merge can be rebuilt by hand, but there is no unmerge command.

- **A merge moves aliases, not the source name.** After merging a differently spelled source, add that source name to the survivor's aliases (`nmem entities aliases <id> --add <name> --force`, then read back) so the old spelling resolves. A case-only difference adds none.
- **Merges are within one Space.** Cross-Space merges return 422. Use the merge preview as the existence check (`GET /entities/{id}` returns 405).
- **Carry prior `APART` verdicts forward.** Pass previously separated pairs into subsequent passes so a later run does not re-propose or break a settled separation.

### What is not an entity

Before merging, ask whether a node should be an entity at all. Extraction creates nodes for noun phrases without a strict threshold unless `agenticKgExtraction` + Ontology are active.

Judge an entity by its live memory mentions, read from `GET /entities/{id}/relationships` (run bulk scans on the server where calls take milliseconds):

- **0 live memories:** content noise, safe to delete regardless of entity-to-entity links (`/graph/orphans` counts only linkless nodes, so it misses linked zero-mention noise).
- **1 live memory:** judge by two independent tests below — stored type alone settles nothing (`ACTIVITY` can hold both `cycling` and `Activity 3`).
- **2+ live memories:** keep.

- **Do not trust preview `mentions` as the delete guard.** Preview counts `MENTIONS` rows including archived memories, so a zero-live-memory entity can preview as `1`. Guard deletes with `/relationships` (live memories); use preview to confirm `memories_preserved`.
- **A failed call is not a 404.** Mark an entity deleted only when preview returns 404; treat dropped connections as retries.
- **Delete one entity at a time behind its own preview and read back afterwards** (deleted IDs absent, kept IDs present). `nmem entities delete` preserves memories, labels, and communities.
- **Run zero-mention pruning after merges**, since merges move mentions onto the survivor.

### One-memory entity criteria

A one-memory node stays only when it passes two independent tests:

1. **Description test:** the description defines *what* the thing is, not merely *what happened* in one session (`DID`).
2. **Name test:** the name is a real-world entity (`NAME`), not a phrase coined by one memory (`PHRASE`). Directories, file paths, flags, config/header keys, functions, and single-record IDs (commit hashes, issue/order numbers, CRNs) are `PHRASE`; full repository names (`Owner/Repo`), MIME types, and slash commands are `NAME`.

When judging bulk packets, keep to **one packet per turn and do not fan out concurrently** (bundling multiple packets degrades per-line judgement and misses path/flag errors; high concurrency triggers 429 rate limits). Run a mechanical check after each packet for path-, file-, key-, or flag-shaped entries marked `NAME`.

Before applying a bulk delete, preview every ID against the snapshot and re-check live memory count via `/relationships` (a node that gained a second memory during the pass leaves the delete list). Run full exports alone on the server — starting an export beside heavy concurrent preflight calls contends on the graph lock and can time out client-side while continuing in the background (refusing a second start with 409).

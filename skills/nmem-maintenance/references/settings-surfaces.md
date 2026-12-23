# Settings surfaces: Rules, Skills, Memory Policy, and Ontology

Read after the pass types in `SKILL.md`. This file governs Mem's four configuration and control surfaces, adding the owner's decisions and incident lessons to [Rules](https://mem.nowledge.co/docs/concepts/rules), [Skills](https://mem.nowledge.co/docs/concepts/skills), and [Ontology](https://mem.nowledge.co/docs/ontology).

## Rules

A Rule is a short standing behavior instruction across many tasks, at the narrowest scope where it is true: Everyone, one AI Identity, or one Space ([Rules](https://mem.nowledge.co/docs/concepts/rules)). A release rule can be conditional on release work. A suggested Rule is read for its actual behavior, scope, redundancy, and approval state before it is accepted, and a draft that carries a real fact is saved as a Memory first.

### Writing a Rule

Write Rules following concise agent-instruction craft (`writing-for-agents`). For example, a label Rule rewrite (417 → 301 characters) illustrates the pattern:

- **Say what the default does not.** Page the store before keeping a clause: the label Rule's count, reuse and kebab-case clauses restated the distiller's built-in behaviour (the docs: *the system assigns 2–4 labels and reuses your existing labels*; over-five labels were 0% before the Rule existed). What only a Rule could say was that a label is a *domain* and what stays out of one. A clause the reader already obeys is a no-op that spends every turn's context.
- **One leading word, defined in the owner's terms.** `domain` carries the owner's own definition (a word they would pick from a filter list to recall a group of memories); the Rule uses the word and the definition once.
- **Prefer the positive form; use `Do not` sparingly.** Default to stating what to do ("Give it 2–4 labels", "stays out"), because a prohibition drags the forbidden move into context. Add an explicit prohibition ("Do not…") only with caution, for a verified high-cost boundary where positive phrasing alone does not hold (as in official [Rules](https://mem.nowledge.co/docs/concepts/rules) examples).
- **No environment in the text.** A command name is a lookup the environment answers and a cache that goes stale; the Rule carries the reason, not the command.
- **One place per meaning.** The profile's custom instructions are for briefings, background processing and AI Now; a labelling rule there would be the Rule written twice, for a reader that already does it.
- **Read it back where the agent reads it.** `nmem context` renders the bundle; the Rule should appear under Everyone with its new text, and the table should hold the same number of Rules as before.

### Learned candidates

`autoGuidanceSuggestions`, `autoSkillSuggestions`, and `autoSkillCurator` stay switched off under the owner's setup (high noise: three memories from one thread about one deliverable are one fact seen three times, not a standing rule).

- **Read the Rule, then its evidence, then the file that enforces it.** Confidence scores do not separate standing rules from one-off deliverables, retired setups, or facts already held by a skill or config file.
- **Delete low-quality Rules; do not archive them.** Save full text first, probe-delete one and read back that evidence memories stay untouched, then delete the rest and page `/settings/rules` to confirm the count.
- **Protect Rule evidence only for activatable Rules.** A draft slated for deletion protects nothing.

## Skills

Mem's default model ([Skills](https://mem.nowledge.co/docs/concepts/skills)) treats Mem as the primary Skill store with Checked/Proven trust badges, automatic Sharpening, and host projection. **Local-override pattern:** when a local library (such as Magpie) is the single source of truth on macOS (symlinked into local hosts), keep Mem host projections disconnected and use Mem Skills as a cloud mirror for remote MCP/KFS sessions that cannot read local symlinks.

- **Dismiss candidates; archive enrolled skills.** `DELETE /skills/{id}` is 405. Use `nmem skills dismiss <id> --reason "…" -y` (stamps `rejected`, resurfaces only on a new distinct occasion). Where a duplicate suggestion adds useful evidence to an active Mem Skill, `POST /skills/{skill_id}/strengthen-instead` folds its evidence in and dismisses the suggestion. Enrolled skills are `archive`d instead.
- **Fold into existing skills rather than multiplying standalone skills.** Check live skills first, verify who the actor is (e.g., teaching vs personal writing), and check uncommitted `git diff` before adding.
- **Import only portable skills for Cloud sessions.** `nmem skills enroll <dir> -y` lands as a draft (`write_origin: imported`); read `nmem skills show` back against local `SKILL.md`. Leave machine-bound skills (local paths/credentials) local. Mem refuses leading-underscore filenames (`_foo.py`), so enroll from a temp copy without them rather than renaming in Magpie.
- **Keep host projections disconnected.** `nmem skills hosts` lists registered hosts; disconnect `client_projection` hosts (`nmem skills disconnect <host>`) and remove `~/.nowledge-mem/skill-projections/` so they do not collide with Magpie symlinks. Cloud sessions read active skills directly via `GET /skills`, `nmem skills match`, and KFS `/skills`.
- **Three conditions before moving a memory's fact into a skill (all three must hold):** the skill lacks it (read `SKILL.md`, `SPEC.md`, and relevant `references/` in full, not just keyword search), a later task will meet it again, and the environment/tool cannot answer in one lookup. Verify any stricter default against regressions before shipping.

## Memory Policy

Extraction is governed by the Memory Policy, at `GET`/`PUT /settings/memory-policy` with `scope` `global` or a single Space (writable in practice, though absent from `llms.txt`, the API index, the CLI, and KFS; its contract is the desktop app's Settings page — 记住什么 / What to remember — and its copy is the only definition of the fields). Its store has the same shape as the ontology's (`store`, `effective`, `revision`, `fingerprint`), so the same loss and the same read-back apply.

| Field | Values | Limit | What it decides |
|---|---|---|---|
| `density` | `focused`, `balanced`, `comprehensive` | 1, 3, 5 records per extraction | How many records one run may produce. |
| `detail` | `concise`, `balanced`, `detailed` | — | How much context each record keeps. |
| `priorities` | one kind of knowledge per line | 12 lines, 200 characters each | What extraction favors. |
| `exclusions` | one exclusion per line | 12 lines, 200 characters each | What extraction leaves out. |
| `additionalInstructions` | free text | 2000 characters | Guidance for extraction only. |

The policy reaches extraction and nothing else. Rules guide the agents a client runs; the profile's custom instructions reach briefings, the Knowledge Agent, and AI Now. Neither is a substitute for the other, and a write to one is not visible in the other's read.

`density` bounds one run, not one thread. A thread synced twenty times in a day is distilled twenty times, within the limit each time; its records are shaped by `exclusions` and `additionalInstructions`, and its sync frequency is a client setting. Read the per-run count in `thread_distillation_follow_up` before crediting a density change with a fall in records.

**Write sentence rules into `additionalInstructions` and leave `exclusions` and `priorities` empty.** The desktop policy page splits `exclusions`/`priorities` on spaces despite its "one per line" placeholder, so sentence-length API items break UI saves. Send a full `policy` object with `PUT /settings/memory-policy` including `scope`, `spaceId`, and `expectedBasis` (`{scope, spaceId, global: store.global, space}`); a mismatched basis returns `409`. Read `store` first, edit that copy, and read back `effective` and `revision`.

Mem's own Memory Health moves only old, unvisited `fact` and `event` records out of recall after review — never `decision`, `context`, `procedure`, `preference`, `plan`, or `learning` (which is what distillation files one-off instructions as). Clean distilled noise by shape, not by freshness.

## Ontology

Judge every vocabulary change against live counts and examples (`nmem --json ontology show`, effective view under `.effective`, and `nmem ontology proposals`) and [Ontology](https://mem.nowledge.co/docs/ontology). `apply --scope` defaults to `global` (`--scope space` for one Space). Agents only propose (`ontology_propose` over MCP); the owner applies changes (`ontology apply`, `accept`, `dismiss`, and `ontology curator` are writes; run `ontology draft` without `--apply`, review the file, then `apply --file`).

**A vocabulary is not used during extraction until two switches are on:**
1. `knowledgeProcessing.agenticKgExtraction` via `POST /settings/knowledge-processing` (GET full settings object first, then POST). Without it, extraction stays one-shot and ignores the vocabulary.
2. *Use my types on new content* (`POST /settings/ontology/extraction {"enabled": true}`). Verify via `nmem --json ontology show` under `.extraction` (`gate: pass`, `adjudicatesTypes: true`). Requires a remote background model with `supports_tool_use`.

**The REST contract lives in the app, not in `_llms/api.md`:** `GET`/`PUT /settings/ontology`, `POST /settings/ontology/import` + `/import/apply` (guarded by `baseRevision`), `POST /settings/ontology/retype/preview` + `/apply`, `GET /settings/ontology/export`. Type keys are `UPPERCASE_WITH_UNDERSCORES`. Undeclared-type policies are `observe` (grey), `guide` (propose), or `strict` (store as `CONCEPT` and hold for review); no policy ever fails a background write.

- **Validate before previewing:** keys and aliases well-formed and unique, no alias also a key, every alias a real stored type, every example a live entity name (enumerated via KFS, since REST caps at 200 per type).
- **Preview both import and retype** before applying, and verify `coverage.after.claimed`. After enabling extraction switches, verify with one probe memory, then delete the probe and read back 404 via KFS.
- **Judge curator proposals against live examples; do not trust them blindly.** `dismiss` takes no reason, prevents signature resurfacing, and leaves ontology revision unchanged (proposal counts are live, while rationales are frozen).
- **Retype moves whole stored types, never single entities.** `nmem ontology retype --from X --to Y` has no plan token — apply immediately after reviewing the preview, and note skipped same-name conflicts for entity merge.
- **Standalone types need a claim plan; aliases move whole source types.** Alias a stored type only when almost all of its entities belong there; keep grab-bag generic types declared-but-unclaimed as the work queue.
- **Queue curator runs asynchronously** (`nmem ontology proposals` later); do not block in the foreground.

**Copy of record:** keep a local copy of `ontology.yaml` (`nmem fs cat /ontology/ontology.yaml`; see the anonymized example in `references/ontology.yaml`). Compare `.store.revision` (`nmem --json ontology show`) against your copy of record after every server upgrade, restore, or migration.

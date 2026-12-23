# Scoped cleanup and reconciliation

Read after the pass types in `SKILL.md` when a cleanup spans many records. Four entry points share one method: a full inventory the owner asked for, a mixed cluster, a reconciliation of disagreeing verdicts, or an approved route into another owner. The lane produces a proposal; execution starts when the owner approves clusters from the complete ledger.

## When to clean

Clean low-quality records by measurable kind, in this order:

1. **First the source.** While a setting still produces the noise, measure it (new records per day by source and shape) and stop it; a cleanup that runs before that is refilled as it runs.
2. **Then the shapes that mislead.** Records that assert something false now or that another record contradicts, because they change what an agent answers. One shape per pass, with its cluster proposed as a whole.
3. **Then the shapes that only add noise.** Duplicates, mirrors of files that live on disk, one-off instructions, transient state. They cost ranking and tokens but rarely change an answer, so they wait for a quiet slot and are batched.
4. **Last the queue Mem raises itself.** Its candidates are mostly older facts and events; read them as one more proposal, never as a target to empty.

A kind with no measurable signature is sampled first to decide whether a signature exists. Keep a decision record for a decision that still holds, not merely for being the owner's: before keeping or re-creating one, verify that the thing it decided still exists and the owner still wants it decided that way; otherwise it is history and stays out of recall.

## Enumerate the whole candidate set

`nmem fs grep` and memory search are candidate recall: they return active, archived, superseded, and stale paths alike, and every listing is one bounded page. Only a request for a full inventory reads every record one by one; a scoped request states the scope it read.

A shape found by a script is a candidate until a second read path confirms it. On 2026-11-24 a body-length scan reported 492 active records as empty; `fs cat` showed all twelve sampled ones carried a body that repeated the title, which the scan had subtracted. The one record that was truly empty (`content: ""` in the stored record) was confirmed that way before deletion.

A keyword match names a phrase, not a meaning. On 2026-11-24 the phrase "一次性" (one-off) selected 94 records; 40 were read as a sample and the batch was deleted, and 17 of the unread ones turned out to be decisions, methods, audit findings, and review conclusions in which the phrase described something else — a one-shot classification run, a one-time script, a single recovery step, defining terms once. Before a deletion, every record in the batch is read in full; a sample sizes the problem and does not discharge it. Where a phrase is the selector, the read asks what the phrase refers to in that record, not whether it appears.

Deletion is the one disposition with no way back: `nmem memories delete` removes the record and cascades its edges, and neither the CLI nor the API restores it. The snapshot taken before the pass is the only copy; a record wrongly deleted can be re-created from it with its body intact, under a new ID and without its edges.

A near-duplicate title is a candidate for reading two bodies side by side, never for removal. Of seven clusters with title similarity above 0.8, two held the same claim twice; the rest were complementary records, two different reviews of one report, or three unrelated facts that a sync had given the same title.

A multi-keyword sweep deduplicates by record and notes whether a keyword matched the title, the body, or a label. Event-specific keywords collect better than generic ones. Synonyms escape it, so its misses are not evidence of absence, and a title rule both over-keeps and over-kills, so its hits are hand-corrected before anything is presented. Membership in an earlier triage cluster says nothing about current lifecycle: each hit gets a live read.

A retired tool's name reaches live records as well as dead ones. A sweep over it first sets aside what is still current — current infrastructure, preferences about the owner, active-crystal sources — then separates the dead system's internals (its cron bugs, app architecture, persona config) from course-writing and other material that belongs to another round, and presents the per-keyword counts before the item lists.

Before asking for approval, read every candidate in full (raw bodies and crystal syntheses, with crystal source edges), give each a ledger row, and show the complete table at once. The owner approves clusters, never a keyword list. Raw memories and crystals are separate lanes: sources of active crystals and keepers that serve several domains are protected in a raw cleanup. A crystal's restatement of a source is the synthesis itself, so it stays, and a source rewritten here carries the crystal's section with it on the owner's word for that crystal (see [crystals.md](crystals.md)).

A single search hit does not make a record a duplicate. Walk the graph neighbours of each hit before judging: in an October 2026 migration of automatic memories the walk overturned four early calls, among them the reading that Alma had been retired in Nowledge Mem when it had returned to the Mac on 2026-09-24.

## Ledger

A cleanup uses the ledger line from `SKILL.md`. `dispositions` carries exactly one token from the vocabulary below. `carrier` is the canonical owner when the owner is a record (its full ID) and `none` when the owner is a skill or a document; the owner evidence goes in `reason`. An executed row turns `applied` only after its read-back, and its reason then ends with the authorization it ran under. A graph repair keeps its own per-event entries and is not forced into this ledger.

Matching the grammar proves the shape of a line. Execution still depends on reading each full ID back in the right Space and confirming the record it names.

## Keep the four axes apart

`owner` (upstream skill, document-type overlay, domain context, durable judgment, closed process, protected fact, crystal), `lifecycle` (from a live read), `disposition` (below), and `risk` (practical-context corrective, defensive framing, or none) are independent. A keyword such as `Humanizer` or `Turnitin` fills none of them.

## Mixed clusters

A mixed cluster separates into current-status carriers, programme-level facts, single-listing observations, decisions or exclusions, abandoned administrative processes, duplicate playbooks, and crystals or crystal sources. Its unique destinations are salvaged first. Different projects stay apart even when they share words. A multi-school programme is judged apart from one of its listings: one unsuitable regional posting says nothing about the programme's metropolitan schools. Current facts and decisions survive the death of the process around them.

## Automatically distilled noise

Most new records arrive from background distillation: each incremental sync of a thread distills a few memories from the new messages. They carry `source=agent` with the thread as their source, and the feed lists each run as `thread_distillation_follow_up` with its `distillation_origin`. A long thread synced through a day yields one record per step. Three shapes recur:

- **A host configuration mirror** — the text of a file a runtime reads before every run (`HEARTBEAT.md`, `SOUL.md`, `AGENTS.md`). The file is the source of truth, so its copies age into contradictions; ten copies of one heartbeat file produced a third of a day's flags. The copies are archived once the file is named, and only a cross-tool preference distilled from them stays.
- **A one-off instruction or temporary authorization** — an approval for one batch, a grant for one session, a "this once" request. The text often says so itself. It is an archive or forget candidate under the owner's approval, and never a standing preference.
- **Transient state** — a status that was true for an hour. It is archived once a dated `event` carries what happened.

A cleanup of this lane starts from the thread sources with the most records, reads every record in full, and proposes clusters. The settings that produce the noise — including extraction Memory Policy (`GET`/`PUT /settings/memory-policy`) and why Memory Health does not catch distilled noise — live in [settings-surfaces.md#memory-policy](settings-surfaces.md#memory-policy).

## Abandoned paths

Once the owner decides against a path, the store stops staging the how-we-didn't — in that path or in a neighbouring one. Keep one current-fact carrier per abandoned path, holding who confirmed the decision, whether anything was submitted, and why. Keep the unique dated anchors that answer "when did X start or finish", with parallel events and roles told apart. Archive the closed administrative process.

Real history is archived, which keeps it readable by ID; deletion is reserved for records with no reason to exist, and the shape of an ID is not evidence of that. A stub is judged by what it holds, and its removal needs the deletion approval. An old dry-run list is rebuilt from live state before it is reused, because its IDs and lifecycles have moved.

## Thread deduplication

`nmem threads delete` runs without `--cascade` in a dedup pass: the cascade also deletes the memories already extracted from the thread, and memory deduplication is a separate phase. Take a full backup first (`nmem export`, or the host's checkpoint script).

Identity comes from the source's own identifier, such as ChatGPT's `conversation_id` or, for a branched conversation, that id plus the current branch leaf. A title or a generated `ext-openai-*` id collides across distinct threads. When two threads hold the same messages, keep the later import; when one thread's messages are a subset of the other's, even a non-contiguous subset, keep the complete one; when each has unique messages or different branch tails, keep both. Keep source boundaries apart, so a cross-tool forward or a legitimate fork is never merged with its original.

Delete only a pair whose full message sequences were read and found identical. A thread whose list count is non-zero while `threads show` returns no messages is isolated for investigation; a single-message cron and a same-title pair with different content stay.

## Dispositions

```abnf
cleanup-disposition = %s"ARCHIVE_COVERED_BY_CANONICAL" / %s"ARCHIVE_NO_MIGRATION" / %s"MIGRATION_NEEDED"
                    / %s"SPLIT_KEEP_PENDING" / %s"KEEP_ACTIVE" / %s"KEEP_CURRENT_PROJECT_EVIDENCE"
                    / %s"KEEP_PROTECTED" / %s"REVISE_KEEP_CANONICAL" / %s"FORGET_CANDIDATE" / %s"NO_ACTION"
```

| Token | Use when |
|---|---|
| `ARCHIVE_COVERED_BY_CANONICAL` | A live owner carries the same rule with the same scope and caveats, and the source adds no independent nuance. |
| `ARCHIVE_NO_MIGRATION` | A closed process, tooling snapshot, or administrative ledger needs no durable carrier. |
| `MIGRATION_NEEDED` | A reusable rule or insight has no verified carrier; the source stays active until the migration is verified. A row may stay here because no trustworthy owner exists: the gap is reported, not filled with a plausible path. |
| `SPLIT_KEEP_PENDING` | One record mixes owners; it stays until the parts are separated or rejected. |
| `KEEP_ACTIVE` | A canonical overlay, self-understanding, or durable judgment still holds nuance carried nowhere else. |
| `KEEP_CURRENT_PROJECT_EVIDENCE` | Current-project material outranks cleanup pressure while the project is live. |
| `KEEP_PROTECTED` | Official, policy, source-integrity, or active-crystal-source material is kept. |
| `REVISE_KEEP_CANONICAL` | The record holds a unique durable boundary and one wrong claim; revise before any lifecycle change. |
| `FORGET_CANDIDATE` | A harmful false guarantee or misleading pseudo-rule with no unique historical value. It is a candidate: forgetting needs its own approval. |
| `NO_ACTION` | A live check shows it already archived, deprecated, or superseded. |

"Covered" is decided by reading the owner, not the record's topic words. Ask whether the same rule is present with the same scope and caveats, whether a mixed record's unique fragment is really carried, whether the owner fits this document type and audience, and whether the owner is itself still active. A plausible owner that has not absorbed the rule makes the row `MIGRATION_NEEDED`.

A retirement reason naming a canonical record is a claim to verify, not a verdict. Of fourteen records archived in August 2026 as `covered by canonical X`, read again on 2026-11-24, two were covered (the named record was active and carried most of the retired record's content) and nine carried a third to a half of their distinctive content nowhere else — a Chinese example, a numbered list, a scoring breakdown that had never been moved. Those nine are `MIGRATION_NEEDED`; the retirement had been recorded as complete before it was. Three named no record at all. A retirement reason is read as the start of the check, and the row is closed only after the owner has been read.

## Reconcile disagreement by cluster

When two reviews of a ledger disagree, cluster by action pair and subject, then read every full record in the cluster. An action-family match is not agreement: `ARCHIVE_COVERED_BY_CANONICAL` versus `ARCHIVE_NO_MIGRATION`, or a route versus a direct archive, stays a material distinction until the owner and carrier are verified. Give a second reviewer the complete raw content, both verdicts with their rationale, the live candidate owners, and the allowed dispositions. An interactive second pass on *where the knowledge belongs* is worth more than another blind vote.

## Protect mixed and dangerous content

A record can hold a valid principle and an invalid explanation. Salvage the valid part into a verified owner before archiving, or mark it `REVISE_KEEP_CANONICAL` when the source is the only carrier. False guarantees, bypass recipes, and rigid rules detached from document type are not propagated; valid boundaries and practical judgment (objective, audience, risk allocation, trade-offs) stay in their decision or domain layer.

## Check an external skill before calling a memory a duplicate

Record the installed skill's live version and hash, and re-check its actual rules and audience immediately before mutation: an external updater can change an installation during an audit. Compare the memory's actual claims with the current skill; read an externally owned installation, never edit it to make the comparison fit.

## Route, then archive

`ROUTE_THEN_ARCHIVE` is an executable compound action: preserve the reusable knowledge in the named owner, archive the historical source, verify both. The approval names both the destination write and the archive.

1. Read the source memory and its current successors in full, and separate reusable facts, decisions, procedures, and lessons from one-off history.
2. Resolve the owner: the current skill or reference for a method, a canonical memory for a durable fact. Prefer an existing owner over a new duplicate.
3. Check that the owner is writable. A protected or missing owner is reported as the blocker it is.
4. Migrate only the reusable material, in the domain's own terms, and read the destination back.
5. Preflight the source's full ID right before the mutation: readable, expected active lifecycle, expected raw or crystal layer.
6. Write the execution script, inspect it for corrupted IDs and truncated lines, and run the archive with a reason naming the destination, the approval, and the date.
7. Verify in a separate command — `lifecycle_state=archived` and the expected layer — and keep destination, source ID, reason, and results in the log.
8. Update the row's result.

A mid-way failure is reported in its actual state — migrated but not archived, or executed but not verified — and the live records are recovered by full ID before any retry. A 404 on a source or a destination can be Space, permission, layer, or network, so it is not read as deletion. An approval that times out leaves the batch blocked until the owner answers.

`KEEP_DURABLE_OUTSIDE_<DOMAIN>` is an ownership judgment that can coexist with `ARCHIVE_*` once the lesson has a verified carrier; when two reviewers pick different ones, canonical coverage decides.

## Deletion and provenance guards

- **Conduct files and harness settings outrank memories.** Before keeping or promoting a constraint about an agent or tool, read the file it actually loads (`SOUL.md`, `HEARTBEAT.md`, `AGENTS.md`, or harness config such as `~/.claude/settings.json`). The file on disk is the source of truth; when they disagree, the file wins and the memory is a stale mirror. A memory may hold a pointer to where a setting lives, not the setting's value as a rule.
- **Snapshot EVOLVES neighbors before deleting.** `nmem memories delete` cascades edges; snapshot every edge-sharing neighbor before deleting, read them back unchanged afterwards, and re-check `/labels/health` for newly orphaned labels.
- **Provenance, dates, and speaker attribution.** `created` is when the record was saved, not when an event happened — do not stamp an event date when the original had none. For any `preference` or rule about the owner, check the source thread for who spoke and whether a time limit applied. Third-party tool facts (flags, APIs, versions) belong to project files or live `--help` lookups, not Mem.
- **Protect Rule evidence only for activatable Rules.** Before holding a record solely as evidence for a `learned_candidate` Rule draft, check `/settings/rules`: drafts are not in the Context Bundle, and protecting evidence for a draft that will be deleted protects nothing.
- **Archived records stay archived when edited.** `nmem memories update` on an archived record changes title/content without restoring it to recall; there is no un-archive command, so bringing a standing rule back requires a new active record.

## Completion test

The ledger is ready for approval when every candidate has exactly one disposition, every `MIGRATION_NEEDED` row names an owner or an explicit gap, every `KEEP_*` row has a reason stronger than a keyword match, every `FORGET_CANDIDATE` is flagged apart, and no mutation is implied by the ledger itself.

## Execute and verify

After approval, re-run the live lifecycle preflight, since ledgers go stale: a target might have been archived, or a successor might not carry the claimed section. A batch starts with one item, verified, before the rest runs. Execute with an auditable script, verify each item with a separate read, and re-read the live lifecycle and destination wherever the ledger and the execution log disagree.

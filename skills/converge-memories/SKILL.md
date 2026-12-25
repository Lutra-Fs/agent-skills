---
name: "converge-memories"
description: "Converge Nowledge Mem records about one term (a course, project, person or topic) into a few authoritative records, superseding process notes, after the owner approves a plan."
license: MIT
---

# Converge memories

Given a **term**, leave Mem holding a few **authoritative records** about it, every other record about it **superseded** into one of them, and every general method routed to the skill that owns it. Review its crystals in the same pass. Regular memories are not deleted: a superseded record stays readable behind the record that replaces it. The only deletion is of a **disposable** crystal, as defined under Vocabulary.

Run one term per pass. The owner approves each plan before anything changes.

## Vocabulary

- **Authoritative record**: the record a future search should land on. Usually one per outcome (a result, a decision, a finished deliverable), one per reusable body of content (an argument, a design), and the owner's **reflections** kept inside the outcome they came from.
- **Process record**: drafts, interim estimates, checklists, session notes. Its lasting facts move into an authoritative record; the record itself is superseded.
- **Method record**: a general how-to that would apply beyond this term. It belongs in a skill, not in memory.
- **Cross-term record**: one that spans this term and others. Leave it for a final pass across all terms.
- **Crystal**: a synthesis derived from source records. One that carries `metadata.text_author` was written by hand: keep it or supersede it, never delete it. A crystal without `text_author` is **disposable** only when all four hold: no incoming `EVOLVES` edge, no `source_to_crystal` dependency, no unreviewed `EVOLVES` edge to an active memory, and its lasting content already covered by an authoritative record or a skill. Delete a disposable crystal with `memory_delete` only after the owner has approved the list. Any other crystal that is not authoritative is superseded into its named record or stays archived.
- **System of record**: where a value lives that can change with no one updating Mem (a grade portal, a calendar, a file). Mem keeps a pointer to it, not a copy.

## Steps

### 1. Load the standing context

Read `/context/bundle.md` and `/context/rules/` with `mem_fs`. The rules there bind every write in this pass (label vocabulary, read-back, pointers). List `/skills` and note which skill owns which kind of method.

Done when you can name the rules that apply and the skills that could own a method record about this term.

### 2. Gather the inventory

Search with `memory_search` from several angles: the term's code and full name, the names of its parts (each assignment, phase, person), its key words in every language the owner writes in, and its date range with `event_date_from`/`event_date_to`. Also list `/memories/by-label` for its label. Save large results to a file and parse them rather than reading them inline.

Review the term's crystals before its other records. For each crystal among the hits, read the live record, not the search hit: `get_memory_by_id` for `is_latest` and `metadata.text_author`, and `mem_fs` on `/memories/by-id/<id>` for the top-level `lifecycle_state` in its frontmatter (with direct REST access, `GET /memories/<id>` returns `lifecycle_state`, `is_latest` and `review_status` together). Count a crystal in the active set only when `lifecycle_state == "active"` and `is_latest == true`; any other crystal is kept archived as it is. Do not read currency from `metadata.state`: only archiving and an `EVOLVES` revision write that field, so a new or merely edited active record has none. Whether a person confirmed a record is a separate question, answered by `review_status` or `metadata.text_author`.

Read each crystal's edges from a source that keeps every edge with its direction. With direct REST access, read `EVOLVES` edges from `GET /agent/evolves`, paged with `limit` up to 200 and `offset`. `memory_neighbors` (`depth: 1`) reports an incoming `EVOLVES` edge with the other record in `source_id` and `target_id: null`, and a `source_to_crystal` edge with the citing crystal only in `crystal_id`, so a reader of `target_id` alone finds neither. Read `source_to_crystal` from `memory_neighbors` (`edge_types: "CRYSTALLIZED_FROM"`) together with the `sources` of every crystal in `list_crystals` (omit `space_id`; page with `limit` 100 and `offset`). Note for each crystal its incoming `EVOLVES` edges, its `EVOLVES` edges to active memories and their review state, its `source_to_crystal` dependencies, and the authoritative record or skill that covers its lasting content, or that none does.

Build one inventory table: id, title, kind (outcome, reflection, process, content, method, cross-term, crystal), created date.

Done when two further searches with new wording add no new id, every crystal in the table has been read live with its edges, and each one's place in or out of the active set comes from that read's `lifecycle_state` and `is_latest`.

### 3. Check method records against skills

For each method record, read the owning skill's reference files (`mem_fs cat`). If the skill already says it, the record is superseded with nothing carried over. If the skill lacks it, add a suggestion to the skill-suggestions file — `skill-suggestions.md` in the working directory unless the owner names another location — each with: where it would go, suggested wording, where it applies, where it does not, and its source ids. When the term's requirement contradicts another term's, add a row to that file's conflict table, written as a default plus the condition that switches it.

The skill itself is the owner's to edit. Suggestions only.

Done when every method record has either a covering skill passage or a suggestion entry.

### 4. Plan and get approval

Choose the authoritative records, preferring existing records over new ones. Map every inventory id to one fate: authoritative, superseded into a named record, left for the cross-term pass, left alone with a reason, deleted (disposable crystals only), delete-candidate (a disposable crystal this session cannot verify; step 5), or kept archived. Show the owner:

- each authoritative record's content before and after
- the supersede list with counts
- the crystal deletion list: each disposable crystal with the authoritative record or skill that covers its lasting content, marked delete-candidate where its edges were not verified from `/agent/evolves`
- the crystals kept archived, each with its `lifecycle_state` and the reason it stays
- facts you could not verify, marked as inferred, with how you inferred them
- the skill suggestions and conflicts

Wait for the owner's yes in their own words. Their corrections become part of the plan.

Done when the owner has approved this plan.

### 5. Apply

First rewrite each authoritative record with `memory_update`. Read it with `get_memory_by_id` immediately before, and pass its `revision` as `expected_revision`; every supersede bumps the revision, so re-read after each conflict. Verify every number, date and quotation against its original (file, portal, sent mail) before writing it: a figure copied from an older record carries that record's mistakes. An edit moves a hand-written record's `metadata.text_author` time to the edit, so keep the earlier time in the pass log.

Then delete the approved disposable crystals, before any source record is superseded, and only from a session with direct REST access that has verified their edges from `/agent/evolves`: call `memory_delete` on each id in the approved list, a crystal that cites another id on the list before the one it cites, and read it back with `get_memory_by_id` until it returns not found. A session that cannot read `/agent/evolves` (MCP only, or Cloud) calls no `memory_delete`: it hands its delete-candidate list to a session with direct REST access, which reads each crystal live again before deleting it. Of the active crystals that remain, the authoritative ones stay; each other one is not disposable, so supersede it into its named record with the call below and delete none. A disposable crystal's own `EVOLVES` edges go with it when it is deleted, and `memory_evolves_revise` refuses a pair whose other record is archived or deprecated, so release before the deletion only the edges that call accepts.

Then supersede each process record: `memory_evolves_revise` with `memory_ids` (exactly two), `decision: keep_memory`, `authoritative_memory_id`, as a dry run; read both contents in the dry run to confirm nothing unique is lost; then apply with `dry_run: false` and the returned `plan_id`. Leave `reason` empty. Run about five pairs in parallel.

If a dry run returns `can_apply: false` with `would_create_cycle`, inspect the blocking path with `memory_evolves_chain` or `memory_neighbors` (`edge_types: "EVOLVES"`). Find the stale or misclassified `EVOLVES` edge forming the loop (commonly an auto-detected `challenges` or `enriches` edge pointing to an already-superseded summary). Show the owner the cycle path and get approval before breaking it with `memory_evolves_revise` (`decision: mark_unrelated`, dry run then apply), then re-run the blocked supersede.

Done when every id the plan marks superseded reads `lifecycle_state: superseded`, and every deleted crystal returns not found from `get_memory_by_id`.

### 6. Read back

Repeat the step 2 searches. Every hit about the term is now an authoritative record, a record the plan left alone, or a record you have not seen. List the unseen ones for the owner with a proposed fate for each, and act on them only after their yes.

Done when the owner has decided every unseen record, or chosen to leave them for the cross-term pass.

### 7. Log the pass

In the pass log — `converge-log.md` beside the skill-suggestions file unless the owner names another location — record the term, the authoritative ids, the superseded count, records left for the cross-term pass, and any correction the owner made. The next pass starts from this log.

## Writing an authoritative record

- Lead with the outcome: what it was, the official figures, where the system of record lives.
- Keep the owner's reflections in their own words, including direct quotes.
- Mark inferred facts as inferred, with the basis.
- Keep only what changes a future decision: calibration (predicted against actual), what lost marks or time, what to repeat.
- Point to related authoritative records by id rather than repeating them.
- Labels name the domain the record is about, reusing existing label names.

Keep secrets, ID and account numbers, and other people's health and private details out of every record.

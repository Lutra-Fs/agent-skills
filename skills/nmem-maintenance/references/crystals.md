# Crystals and memory types

Read after the pass types in `SKILL.md`; version or conflict work also reads [evolution-review.md](evolution-review.md). This file adds the owner's decisions and incident lessons to the official pages on [Crystals](https://mem.nowledge.co/docs/concepts/crystals), [memory lifecycle](https://mem.nowledge.co/docs/concepts/memory-lifecycle), and the [CLI](https://mem.nowledge.co/docs/cli).

## Crystals: three independent axes

1. **Synthesis review** — unreviewed, confirmed, or dismissed. Confirm means the synthesis was read and reflects the owner's understanding; dismiss means it missed the mark. Editing a crystal's title or content confirms that crystal; editing a raw record confirms nothing.
2. **Claim trust** — asserted, explored, proposed, planned, or unverified where the schema supports them. A proposal stays a proposal inside a well-written synthesis.
3. **Currency** — current knowledge, retained history, or explicit removal, read from lifecycle and topology and changed with the supported lifecycle or revision command. When an archive was mistaken, the supported restore path is used and verified: a content edit does not bring a record back into recall, and a restore the deployment does not offer is reported rather than bypassed.

Each axis is decided for its own reason: a confirmed synthesis can still hold a proposal, and `unverified` is a trust status rather than a stale flag.

Standing boundary: a bulk crystal change waits for the owner's review of the concrete list — full IDs, claims, source coverage, current successor, and intended disposition — presented per cluster so that one judgment covers several items. For a private preference or an uncertain synthesis, the review status stays as it is until they read it.

Read the full synthesis and its `CRYSTALLIZED_FROM` sources before judging it; a provenance field missing from one response is a reason to use the graph or source tools (`GET /library/crystal/{crystal_id}/source-memories` where exposed). Same topic, same title, or high text similarity makes a candidate, never a successor: two near-identical syntheses are read as two records before either is called a duplicate, and a reviewer's duplicate verdict is checked against both bodies. Salvage comes first: when a snapshot holds a method its successor lacks, the successor gains that section, is approved, and is verified before the snapshot is replaced. A replaced system's memory stays off an unrelated crystal. Raw sources of active crystals belong to the cleanup lane, not to crystal review.

A crystal restates its sources by design: a synthesis that stands on its own, linked back to each source by `CRYSTALLIZED_FROM`, so a section that repeats a source is the crystal doing its work and the pair is read for agreement. When a source is rewritten, the section drawn from it is rewritten to match in the same pass, on the owner's word for that crystal: that edit confirms the crystal, and the system itself only flags it stale and proposes a re-evaluation.

A method that mentions a retired tool as history stays current; the operational snapshot of that tool is what gets archived. Research into a product never bought is `explored`, not `asserted`.

## Reviewing and editing crystals

- A review or trust status written by a batch — a mass assert, a confirmation approved by mistake — is not evidence that the owner read the synthesis.
- **Pagination, graph nodes, and stats lag:** `/memories/crystals` is a graph view (`<slug>~<base64 id>.crystal.md`; no `.crystal.md` file exists on disk), and `nmem fs ls` returns a bounded page without warning — page with `-n 100 --cursor` (oversized `-n` errors) until exhausted, and treat a count equal to the page limit as a truncation warning. Both `nmem stats` and listing totals lag after deletes; verify counts by paging IDs and reading deleted IDs back as 404. Because an archived crystal leaves the crystal directory while staying readable by ID, reconcile directory counts with by-ID reads.
- **Crystal deletion backup and edge direction:** `memories delete` on the crystal node removes it cleanly. Before deleting, back up both `memories show` (JSON; resolves prefixes) and `fs cat /memories/by-id/<full-id>` (canonical document + frontmatter; requires full ID), and count `in` vs `out` edges one hop out so no downstream crystal loses a source. Mark a crystal that disagrees with a moved environment (e.g. `build/` → `artifacts/build`) as out of date rather than invented.
- Read IDs from the returned path or the frontmatter `id:` (which can be quoted). A file name carries a short suffix of the ID, a reason column may mention a different record, and a transcribed ID has pointed at the wrong crystal; a batch with an unresolved ID is not presented.
- When two review rounds disagree, read every target from both rounds before replacing anything: a successor chosen by one round cannot be a record another round is about to archive. A record whose successor lives outside Mem (a document, a skill) is archived with the reason recorded instead of being linked to an unrelated crystal.
- Title and content are separate fields. A batch script asserts the expected match count before each write, so a stray match aborts instead of editing the wrong record; after a partial failure, the items marked done are re-read before the rest resumes.
- A numbered approval is decoded back to its full IDs before execution, and an ambiguous mapping is confirmed again.
- Edit in the record's own voice and language, keeping domain terms in their original language.
- Prefer the memory commands for writes: in the August 2026 cleanup an alias path under `/memories/crystals/` rejected them.
- Respect the owner's privacy boundaries: a record about another person stays out unless it carries a decision the owner shares, and material tied to a single dated event (an exam, a filing) is archived once the event has passed, with the outcome kept in a current-state record.

## Memory types

`nmem memories reclassify-types` previews weakly typed memories and applies only high-confidence, metadata-only fixes with `--apply`; it never rewrites body text. Run it from the CLI, read the preview, and apply once the change is understood, because a full scan touches many records. A valid `procedure` memory is kept like any other (see [saving.md](saving.md)).

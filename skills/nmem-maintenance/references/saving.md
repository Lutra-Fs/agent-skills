# Saving during execute passes

Read at Step 8 (`Close`) of an execute pass. Routine capture belongs to the plugin's `distill-memory`. An inspect or propose pass saves nothing: it changed no record, and its findings are the report.

## Saving cases

During an execute pass, a write to Mem belongs to the work only when it keeps knowledge intact. Each case SHOULD be saved when its condition holds; answer "no" when it does not. A no-change pass with nothing learned leaves only its Timeline note.

1. **A successor** — a record states something true of the past and reality has changed: a new dated record linked with `replaces` or `enriches`, the earlier body left as written.
2. **A salvaged carrier** — an abandoned path or a mixed record is about to leave recall: one record holding the still-valid facts, decisions, and time anchors, read back before anything is archived.
3. **A recovered fact** — a dismissed Rule draft, a closed defect, or a dismissed flag carried something durable: the takeaway is saved before the noise is discarded.
4. **A boundary the owner confirmed** during the pass, as a `decision` — a standing one; an approval given for one batch is not a boundary.
5. **The pass's outcome** — the pass changed records in a way a later session would otherwise reopen: one `event` saying what was decided and what was deliberately left.

## How to save

- Search first with two or three phrasings, and update a record that already covers the ground before adding one.
- Ledgers, previews, receipts, and call logs stay in the report and the thread; methods go into the owning skill file.
- Choose the type by meaning: `decision` for a choice the owner made, `event` for a dated outcome, `learning` for a durable lesson, `fact` for a supported reference claim, `preference` for an expressed preference.
- **Rediscovery test:** save when a later session could not find the point in the file that holds it, in the thread, or by asking the tool. A runtime config file yields at most the distilled preference; a single-batch approval yields an event only when its outcome changed something durable; work in progress stays in the thread.
- Make each saved record standalone without the conversation that produced it. Preserve actual source and time evidence; pass no importance unless the owner calls the record critical; set `source` to the host name.
- Label under the active label Rule from the Context Bundle. Progression can propagate labels, so read back the final set along with the saved IDs and titles.
- Read `graph evolves` on a new record to see which edge the save produced; a `challenges` edge goes to the review queue. Report an unexpected result rather than silently making a second correction.

## Where knowledge lives

A method lives in the skill that performs the task, and Mem carries a pointer to it — "for X, invoke Y", or "for X, remind the owner to invoke /Y" when Y sets `disable-model-invocation: true` — rather than the method's text. Read a procedure memory against the owning skill: drop what the skill already says, add any missing line to the skill, and keep the memory only for the pointer. The owner's decisions, preferences, and lessons live in Mem; a standing behavior instruction is a Rule at the narrowest scope where it is true; today's focus is Working Memory.

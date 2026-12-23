---
name: nmem-maintenance
description: "Nowledge Mem maintenance: review flags and repair EVOLVES history, govern crystals/labels/entities/Rules/Policy/ontology, run scoped cleanups, and diagnose KFS/Library/cron/retrieval failures. Not for routine memory recall or saving."
license: MIT
---

# Nowledge Mem Maintenance

Conventions: BCP 14 (RFC 2119, RFC 8174) and ABNF (RFC 5234, RFC 7405).

The owner's store has three surfaces — everyday recall, retained history, and the review inbox — and work on it ends with evidence read from the live store. Routine recall, capture, and thread saving belong to the plugin skills (`search-memory`, `distill-memory`, `save-thread`); single-term memory convergence belongs to the Mem skill `converge-memories`. This skill covers reviewing, repairing, governing, and diagnosing.

## Pass types

Identify the requested outcome first. Every pass runs the same steps; the pass type decides how far they run and what the report holds.

| Pass type | The owner asked to | Steps | Ends with |
|---|---|---|---|
| Inspect | explain, triage, audit, advise | 1–5 | Each item: full ID, current state, evidence, meaning, and unknowns, with the pages and limits read. The store and its queues are untouched. |
| Propose | plan, list options, prepare a cleanup | 1–5 | Each item: the exact change, its side effects, and its authorization status. Nothing is applied. |
| Execute | resolve, repair, archive, merge, apply | 1–8 | Each applied item is read back and matches; failures, unknown outcomes, already-resolved, expired, and untouched items are listed apart. |
| Diagnose | find out why it fails or returns nothing | 1–3, then probes | The read-only phenomenon is reproduced, the failing layer is named or left unknown, and the probe's coverage is stated. |

## The pass

A step is finished only when its artifact exists.

| Step | Act | Done when |
|---|---|---|
| 1 Scope | Read the Context Bundle, or `nmem --json context`. | One sentence names the pass type, what the request authorizes, and the owner, AI identity, Space, and retrieval policy in force. |
| 2 Health | `nmem --json status`. | `status` is `ok`; otherwise the pass becomes diagnosis, because an empty result during an outage says nothing. |
| 3 Evidence | Page through the lane's candidate source; read each record in full with `nmem fs cat`, its sources, its EVOLVES edges in both directions, and its current successors. | Listings were read to the last page when the request asks for everything; otherwise the pages and limits read are written down. Counts per type are written, and every candidate has a ledger row filled from live reads. |
| 4 Classify | Compare what the claims mean and when each applied. | Every row names one case — misrecorded, changed knowledge, already superseded, peer, misattributed — with the evidence that rules out the others. |
| 5 Decide | Choose the smallest change that fixes each case. | Every row has a disposition and an authorization status: already authorized, needs the owner, or not requested. |
| 6 Apply | Finish body edits and read them back; preview the graph effects; apply. | Each preview matches its row, the mutating flag was confirmed from `--help` in this session, and each mutation ran as the exact reviewed plan. |
| 7 Read back | Re-read edges, bodies, lifecycle, labels, and receipts. | The live state matches every applied row; a 409, a changed body, or a timeout leaves its row `unknown` until a live read settles it. |
| 8 Close | Record the Timeline action, answer the [saving cases](references/saving.md), deliver the report. | The receipt is recorded, each saving case is answered yes or no, and the report has every part of its grammar. |

### Ledger

A ledger row has these fields in order (write `unknown` if unfilled, never omit). Shown to the owner as columns (`state` as `raw/active/pending`); handed to a script as:

```abnf
ledger-line  = event HTAB id HTAB title HTAB state HTAB carrier HTAB claim
               HTAB dispositions HTAB reason line-end
event        = id / "-"                     ; review-inbox event, when the row comes from one
id           = 1*VCHAR                      ; the full ID exactly as a live read returned it
title        = field-text
state        = layer "/" lifecycle "/" outcome
layer        = %s"raw" / %s"crystal" / %s"unknown"
lifecycle    = %s"active" / %s"archived" / %s"deprecated" / %s"superseded" / %s"unknown"
outcome      = %s"pending" / %s"applied" / %s"failed" / %s"unknown"
carrier      = id / %s"self" / %s"none" / %s"unknown"
claim        = field-text                   ; what the record says now, in one sentence
dispositions = token *( SP token )          ; the lane's vocabulary; a cleanup row carries one
token        = 1*( ALPHA / "-" / "_" )
reason       = field-text                   ; the evidence that rules out the other cases
field-text   = 1*( VCHAR / SP / UTF8-2 / UTF8-3 / UTF8-4 )   ; UTF8 rules: RFC 3629
line-end     = CRLF / LF
```

### Report

```abnf
report    = scope changes remainder [drift]
scope     = <pass type, lane, what was authorized, counts per type, pages and limits read>
changes   = %s"none" / 1*( id SP action SP receipt line-end )    ; one per applied row
remainder = %s"none" / 1*( item SP reason line-end )   ; pending, failed, unknown, blocked, expired, untouched
drift     = <where this skill and the live contract differ>
item      = id / 1*DIGIT                             ; a full ID, or a count of untouched items
receipt   = id / %s"none"                              ; "none" for a write with no plan token
```

Deliver the parts in this order. Write `none` for an empty part; include `drift` only when something drifted.

## Boundaries

You MUST uphold every row below; the last column states the incident or contract that requires it.

| Boundary | Rule | Because |
|---|---|---|
| Scope | Keep the owner, AI identity, Space, and retrieval policy from step 1 for the whole pass. | A wider query succeeds by answering with another lane's knowledge. |
| Read-only | An inspect or propose pass leaves the store and its queues as it found them. A note on a review, a Memory Link, a dismiss, and a curator run are writes. | A request to explain or advise was never a request to change. |
| Authorization | Treat the request's lane as the limit of what it authorizes; archive, forget, bulk crystal changes, whole-store cleanup, and ontology changes start only when the owner asks for them. Each effect — a body edit, a successor, an edge, a closed review, a label change, a queued run — is covered by its own approval; a summary approval, an ambiguous number, an expired token, or an archive-only approval reaches none of the others. An approval already given for an unchanged plan stands and is asked for once. | A review queue and a cleanup list look alike, and authorization leaked from one effect to the next in the August 2026 batches. |
| Forget and delete | Have the owner's approval for the exact IDs, separate from an archive approval. | Archive has a way back; deletion does not. |
| Full IDs | Use each record's full ID as a live read returns it. | File names and reason columns carry a short suffix, and a prefix has resolved to the wrong record. |
| Evidence | Read every endpoint's full body and its existing EVOLVES edges before proposing a change to either. | A flag compares snippets, and the snippet omits the successor that already resolves it. |
| Plans | Apply exactly the displayed plan: same arguments, same `plan_id`. After a 409, a changed body, or a timeout, read the live state and receipt, then preview again and show the new plan. | A plan is bound to the state it previewed; a silently refreshed one applies something nobody saw. |
| No plan token | Where a surface has no plan token (a Memory Link, an entity merge, a retype), the reviewed diff is the only guarantee: recheck the exact targets right before the write, and leave it proposed if the write cannot be constrained to what was approved. | Nothing on the server binds this write to what was seen. |
| Timeline | Send a graph-changing Timeline action with the `plan_id` of the plan the person saw. Leave to the owner every review in `person_only_review_ids` and any suggestion that would change a decision they made (`--as-person`). | Same as Plans. The second sentence is the CLI's own contract. |
| History | Record a change in knowledge as a successor and keep the earlier body's text; correct in place only a misrecording. | Rewriting both endpoints manufactures agreement that never existed. |
| Superseding is one-way | Before a graph revision, list each touched record's incoming `replaces` edges and read its `lifecycle_state`; after it, read the state again. A revision that leaves a record `superseded` without the owner having chosen that is reported as an incident, because nothing restores it. | On 2026-11-24 a pair repair pushed two active records to `superseded` through edges the preview did not show, and upstream has no restore ([#932](https://github.com/nowledge-co/community/issues/932)). |
| Crystals | Wait for the owner's review of the concrete list before any bulk crystal change; remember that editing a crystal's title or content confirms it, and a status left by a mis-approved batch is not their review. | A stale flag is not a reviewed list, and an edit is a review verdict. |
| Read-back | Report a change only after re-reading the live record, the destination included. | A 200, a help page, an absent field, or a 404 says nothing about stored state. |
| Secrets | Keep credentials inside the tool process. | Printed keys end up in threads, logs, and memories. |

## Live contract check

You MUST look up the live contract before running a command, building a request, or claiming a feature is unsupported whenever you are uncertain of a flag/enum/guard, see an unfamiliar event/schema/error, observe output differing from an example, or see a new version pair in `nmem --json status` — a guessed flag or remembered limit caused the incidents behind this skill. Lookup order (installed runtime → official docs → desktop app `web-dist/assets`) and conflict rules live in [operations.md#live-contract-check](references/operations.md#live-contract-check).

## Lanes

Read the reference for the lane, then no others. Each file stands on its own and adds the owner's decisions and incident lessons to the official docs.

| The request is about | Read | It settles |
|---|---|---|
| Single-term memory convergence (search → canonicalize → supersede/archive) | Mem skill `converge-memories` | single-topic convergence without loading bulk maintenance rules |
| Review-inbox flag, contradiction, EVOLVES link, attribution, unit type, or trust status | [evolution-review.md](references/evolution-review.md) | flag meaning, relationship, smallest change, attribution, type, grounding |
| Crystals (review/trust/currency axes, editing, deletion) or memory type reclassification | [crystals.md](references/crystals.md) | crystal review axes, provenance/backup guards, `reclassify-types` |
| Labels (vocabulary, markers, coarsening, 5-label cap), entities (dedup, non-entities, 1-memory criteria), or communities | [graph-hygiene.md](references/graph-hygiene.md) | domain/marker tests, coarse-before-fine, KFS enumeration, merge/delete guards |
| Rules, Mem Skills, Memory Policy, or Ontology vocabulary & switches | [settings-surfaces.md](references/settings-surfaces.md) | Rule writing, candidate dismissal/deletion, extraction policy, ontology copy of record |
| Multi-record scoped cleanup, prioritization (`When to clean`), mixed clusters, deletion guards, routing into skills | [scoped-cleanup.md](references/scoped-cleanup.md) | cleanup priority order, `cleanup-disposition` ABNF, deletion/provenance guards, route-then-archive |
| `nmem` failing/slow, empty search, cron/tasks, remote mode, KFS, Library, threads, live contract lookup | [operations.md](references/operations.md) | deployment capabilities, outages, and live contract precedence |
| Step 8 saving decisions during an execute pass | [saving.md](references/saving.md) | what SHOULD be saved, rediscovery test, and where knowledge lives |

## Finish

Finish an inspection with its evidence, coverage, and unknowns; finish a proposal with its exact changes and outstanding decisions. For execution, distinguish verified changes, failures, unknown outcomes, and untouched items. Neither an empty queue nor a new memory is a completion requirement.

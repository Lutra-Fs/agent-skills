---
name: calendula
description: "Manage calendars, events, and VTODO reminders via calendula: list, read, create, update, fix due dates, edit iCalendar payloads, and reconcile CalDAV writes."
license: MIT
metadata:
  hermes:
    tags: [calendar, todo, vtodo, icalendar, caldav, reminders]
---

# Calendula

CLI interface for calendars, events, and VTODOs. Keep target collection, time zone, and task ownership explicit.

## Requirements language

`MUST`, `MUST NOT`, `SHOULD`, and `MAY` carry BCP 14 meanings ([RFC 2119](https://www.rfc-editor.org/rfc/rfc2119), [RFC 8174](https://www.rfc-editor.org/rfc/rfc8174)) only when capitalized.

## Preflight and reads

Use `calendula` (on `PATH`) in scripts and scheduled runs. Check `--version` and `<subcommand> --help` whenever flags or binary behavior are uncertain; install or reconfigure only when explicitly requested. Maintenance baseline lives in `SOURCES.md`.

```bash
calendula calendar list --json
calendula event list -k <CAL-ID> --from YYYY-MM-DD --to YYYY-MM-DD --json
calendula todo list -k <LIST-ID> --json
```

- **Collection routing:** Verify exact collection IDs and ownership boundaries via `calendula` list commands together with any user-provided routing notes or memory (for example, distinguishing personal vs. shared/partner calendars before raising conflict warnings or reminders), then pass the exact collection ID (similar names can have different owners or sharing rules).
- **Backend pinning:** Pin the account/backend when multiple are configured (`auto` searches `vdir`, `pimdir`, `CalDAV`, `Google Calendar`, `Microsoft Graph` in that order). Verify remote writes against the remote backend.
- **Pagination:** Unfiltered `todo`/`event`/`item` listings paginate (`--from`/`--to` windows lift the page-size cap); walk `--page` / `--page-size` to completion before concluding an item or UID is absent.
- **IDs vs. UIDs:** Pass the backend's exact resource `id` verbatim for read/update/delete (on CalDAV it is the server resource name and may differ from the iCalendar `UID` or omit `.ics`). Track both: resource `id` addresses the server object; `UID` tracks logical identity across moves and retries.

## Writes and reconciliation

Read [`references/write-contract.md`](references/write-contract.md) before any create/update or after a failed/uncertain write (covers complete-resource replacement, ETag handling, stdin/file payloads, UID reconciliation, and failure classes). For new VTODO lists or interrupted cross-collection moves, read [`references/fastmail-collections.md`](references/fastmail-collections.md).

1. Resolve exact collection ID, owner, and intended time from the source notice.
2. Keep personal VEVENT bodies minimal (`SUMMARY`, time, `LOCATION`). You SHOULD keep prep notes, scripts, and checklists out of `DESCRIPTION`, because notifications and other calendar readers surface that text; add them only on explicit request (source-notice daily access windows on multi-day events remain allowed per `Dates and reminders`).
3. Follow [`references/write-contract.md`](references/write-contract.md) for complete-resource payloads, ETags, and retries. On uncertain writes, you MUST retain the original `UID` (generating a new `UID` creates duplicate server objects on retry).
4. Re-read the resource or collection from the remote backend and verify `UID` plus changed fields before reporting completion.

## Dates and reminders (RFC 5545)

- Preserve existing [RFC 5545](https://www.rfc-editor.org/rfc/rfc5545) value types (`DATE`, floating `DATE-TIME`, UTC, or `TZID`) unless asked to change them; interpret floating reminder times (no `Z`) in the user's local timezone.
- Use explicit IANA `TZID` values (e.g., `TZID=Australia/Sydney`) for timezone-bound appointments; use a single multi-day event only when the source notice specifies one, placing daily access windows or attendance notes in the description.
- Take event times from the event's own source notice (domain-specific or course deadline rules belong to their respective workflows).
- Apple clients do not guarantee firing notifications for every stored `VALARM` in VTODO payloads.

## Done when

Target collection and backend are verified, every write is confirmed by a remote read-back matching `UID` and changed fields, and any partial or unverified outcome is reported from observed CLI fields.

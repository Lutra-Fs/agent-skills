# Calendar write contract

Use this procedure for event/todo creates, updates, and uncertain-write reconciliation. CalDAV writes perform a complete-resource PUT (any omitted property is dropped). Completion requires a remote read-back matching `UID` and every intended field, or an explicit unresolved-write report.

## Inputs and object identity

- The `[ICAL]` argument accepts an existing file path, `-` for stdin, or literal text starting with `BEGIN:VCALENDAR` (wrap a VTODO in `VCALENDAR`; bare literal `BEGIN:VTODO` is rejected at v0.2.0). A nonexistent path returns an input error. `event`/`todo` create and update also allow omitting `[ICAL]` to mint or start from the stored object (`item create` requires `[ICAL]`).
- Validate bytes locally before transmission. Serialize complete `VCALENDAR` bytes with CRLF endings, escaped text (`\`, `,`, `;`, embedded newlines), required component properties, and any needed `VTIMEZONE`. With shell `printf`, keep data out of the format string: `printf '%s' "$ical_text"`. JSON `\r\n` escaping is normal; decode once and keep the decoded iCalendar text verbatim.
- On update, preserve `UID`, `CREATED`, unrelated properties/parameters, `VALARM`/recurrence/timezone components, and `X-APPLE-SORT-ORDER`; change only requested fields and modification timestamps.
- CalDAV create proposes a resource name from a safe item `UID` (or a content hash when absent; a regenerated `DTSTAMP` changes the hash), and the server may assign a different resource ID. Use the returned `id` verbatim.

## Update from a consistent snapshot

1. Locate the resource with `item list -k <LIST-ID> --page N --page-size 100 --json` (walking pages as needed). Each `items` entry uses camelCase keys: `id`, `calendarId`, nullable `etag`, and `contents` (byte array).
2. Keep **contents and ETag from the same entry**. Decode `contents` as bytes, save the original, and edit a copy.
3. Diff intended changes and preserved properties locally, then write:

```bash
~/.local/bin/calendula todo update <TODO-ID> edited.ics -k <LIST-ID> --if-match '<ETAG>' --json
```

Use `event update` for `VEVENT` resources. Pass the observed ETag including any weak indicator (the CalDAV builder handles quoting), using the same account/backend as the snapshot.

4. `--if-match` is optional when omitting `[ICAL]` lets the command read and reuse the current ETag. Passing replacement bytes without `--if-match` makes a CalDAV update unconditional (`vdir` ignores it). When an ETag is absent, report that limitation, check for concurrent edits before overwriting, and keep any failed ETag with its evidence.
5. Read back and compare `UID` plus requested properties. `todo read` / `event read --json` return `{"contents": "<iCalendar text>"}` (no ETag); create/update return `{"id": "<resource id>"}`, which confirms acknowledgement only until read-back succeeds.

## Create once and retain a reconciliation anchor

Prepare the target collection, `UID`, intended content, and payload file before create:

```bash
~/.local/bin/calendula event create -k <CAL-ID> event.ics --json
~/.local/bin/calendula todo create -k <LIST-ID> todo.ics --json
```

CalDAV create sends `If-None-Match: *` for its proposed resource (per-resource overwrite protection only, not account-wide UID uniqueness). Keep the returned `id`, then read that `id` back and verify `UID`, time, and content in the same collection.

## Failure or uncertain completion

These classifications are agent decisions from exit status, response body, and transport evidence (not fields emitted by `calendula`):

| Evidence | What is known | Next action |
|---|---|---|
| Local validation failed before write, or an input/config error proves no request was sent | No calendar mutation from this attempt | Fix the input/setup and run the already-authorized write |
| CalDAV HTTP 412 on an ETag-protected update | Server rejected the precondition | Re-read body and ETag, inspect the concurrent change, merge/recompute, and retry within scope with the new guard |
| CalDAV HTTP 412 on create | Proposed resource already exists | Read and reconcile that resource and its UID before creating anything |
| HTTP 400/401/403/404 | Server rejected the request; cause depends on response | Check input, account, collection, component support, and permissions; inspect the response before calling 403 a UID collision |
| Timeout, disconnect, interrupted output, or transport failure after send may have started | Write outcome is unknown | Retain original UID/payload. Read the known ID or walk all pages of the collection, unfolding iCalendar continuation lines to match by UID (summary matching is insufficient) |
| Create/update acknowledged, but read-back fails or visibility is unresolved | Write acknowledged; content/visibility unverified | Retry read/reconciliation when appropriate; report “write acknowledged, read-back unverified” and recover using the existing ID and payload |
| Read-back matches UID and intended properties in target collection | Object content verified in that collection | Report the verified change, scoped to the observed object and collection |

If reconciliation cannot establish presence, absence, or current version, restrict further actions to reads and report the exact uncertainty. Retry create only after exhaustive read-back confirms absence, retaining the original UID and payload; an update timeout likewise requires read-back before another replacement. Keep recovery scoped to the affected object, account, and request.

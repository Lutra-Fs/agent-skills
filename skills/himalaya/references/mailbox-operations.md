# Mailbox reads and organization

Finish only after the requested messages are observed in their intended mailbox state and every followed-up ID belongs to that state.

These examples use IMAP; select the configured backend appropriate to another account.

## Read and search

```bash
himalaya envelope list -a ACCOUNT -b imap -m INBOX --json
himalaya envelope list -a ACCOUNT -b imap -m Sent -s 50
himalaya envelope search -a ACCOUNT -b imap -m INBOX from alice subject invoice
himalaya message read -a ACCOUNT -b imap -m INBOX MESSAGE_ID
himalaya message read -a ACCOUNT -b imap -m INBOX --raw MESSAGE_ID
```

Envelope lists return `{"queued":0,"envelopes":[...]}`. Check pagination when the task needs all matches. Reading leaves flags alone unless `--seen` is supplied. For raw MIME parsing, omit `--json`; `--raw --json` produces a JSON string instead of raw email bytes.

### Large read-only IMAP audits

- Fetch bodies with `BODY.PEEK[]` in UID batches, one server round-trip per batch. On Fastmail this moved throughput from ~244 messages per 5 minutes to ~1,412 per minute without altering seen state.
- Size batches to the server. Fastmail runs over IMAP and stalls or times out on large `FETCH` batches (~3 minutes, SSL hangs); fall back to smaller batches or single-UID requests with a shorter timeout, retry, and checkpoint reuse until complete.
- Raw IMAP `APPEND` (outside `himalaya message add`, whose shared parser normalizes line endings) rejects LF-only `.eml` files on Fastmail and other RFC-compliant servers; convert line endings to CRLF in transport and leave the source file unchanged.
- Outlook: fetch serially by independent folder groups (parallel fetching returned duplicate and incomplete shards), starting with failure-prone folders.
- Himalaya's envelope pagination has hung on Outlook's `Deleted` folder at page size 5000; read UIDs and Message-IDs over raw IMAP for validation, normalizing Message-IDs because Outlook strips angle brackets in folder listings.

## Organize

Reuse an existing explicit authorization for the same operation.

```bash
himalaya message copy -a ACCOUNT -b imap MESSAGE_ID --from INBOX --to Archive
himalaya message move -a ACCOUNT -b imap MESSAGE_ID --from INBOX --to Archive
himalaya flag add -a ACCOUNT -b imap -m INBOX MESSAGE_ID --flag seen
himalaya flag remove -a ACCOUNT -b imap -m INBOX MESSAGE_ID --flag seen
himalaya message delete -a ACCOUNT -b imap -m INBOX MESSAGE_ID
```

`message delete` moves messages to Trash unless they are already there. Deleting a Trash copy removes it or marks it `\Deleted` pending expunge, depending on the backend. Re-list Trash and use its current IDs before permanent deletion; an ID from the original mailbox may no longer identify the moved copy. Establish an expunge scope before use, because it can affect every message already marked deleted. Limit cleanup to messages and send evidence inside the authorized scope.

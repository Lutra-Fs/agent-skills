# Compose, submit, archive, and recover

This procedure targets the installed revision recorded in [SOURCES.md](../SOURCES.md). Himalaya's native `compose`, `reply`, and `forward` build RFC 5322/MIME messages, including repeatable `--attach`. `message send` and `message add` consume raw email. For HTML multipart, MML, or signing, use a separately verified composer and inspect the compiled MIME artifact before sending.

## Prepare one artifact

Completion criterion: one private artifact parses locally and matches the authorized recipients, body, threading, and decoded attachments.

Choose a private working directory and file for this operation; keep it until the outcome is reconciled. In the examples, `message.eml` is that file and `fastmail` is the account alias. Run one selected preparation command and check its exit code before continuing. Redirect stdout to the file, with no `--send`, `--save`, or `--json`.

New message with native attachments:

```bash
himalaya message compose -a fastmail -b smtp \
  -t recipient@example.com -s "Subject" \
  --body-file body.txt --attach document.pdf --attach chart.png \
  > message.eml
```

Reply to an IMAP source:

```bash
himalaya message reply -a fastmail -b imap -m INBOX SOURCE_UID \
  --body-file reply.txt --attach document.pdf > message.eml
```

Forward to a chosen recipient:

```bash
himalaya message forward -a fastmail -b imap -m INBOX SOURCE_UID \
  -t teammate@example.com --body-file forward.txt > message.eml
```

Reply derives recipients from the source's `Reply-To` or `From`, and derives `In-Reply-To`, `References`, and `Re:` subject. Explicit `-t` overrides the derived primary recipients. Forward derives `References` and `Fwd:` subject, and needs its intended recipients. Label a reply “reply all” only after explicitly determining and checking the authorized `To`/`Cc` set. Forward quotes source text; add any required original attachments explicitly.

Other native options include repeatable `-t`, `--cc`, `--body` (exclusive with `--body-file`), `--signature`, and `--signature-file`. In the current shared SMTP path, `--bcc` creates a `Bcc:` header that supplies envelope recipients; io-smtp removes that header from the bytes transmitted in DATA. Preserve the raw artifact for reconciliation, but note that the separately appended Sent copy retains the `Bcc:` header. Explicit `smtp send` keeps supplied bytes unchanged and should only be used when its explicit envelope is deliberately chosen.

Parse the resulting MIME locally before submission. Check `From`, `To`, `Cc`, any `Bcc`, subject, nonempty `Message-ID`, body, reply threading, and each attachment's decoded bytes, filename, and media type against the intended files. Count decoded attachment parts rather than grepping rendered text. Record the Message-ID and artifact hash privately for reconciliation; neither is an idempotency key enforced by the server.

Compose exactly once. The builder generates a new Message-ID and MIME boundaries when invoked again, so composing after a send cannot recreate the message that was submitted. Editing recipients or content invalidates the earlier inspection: inspect the changed artifact again before sending within the user's authorization.

## Submit once, then archive

Completion criterion: the send acknowledgement and matching Sent copy are both recorded, or the result is reported with one of the phase outcomes below.

On an IMAP+SMTP route (no native submission backend), submit with SMTP and archive with IMAP as two separate steps. Keep a record of the send command's exit status and output before any later command can overwrite them. Run these as separate, conditional steps, not an unconditional command sequence:

```bash
# Submit only after preparation, inspection, and send authorization.
himalaya message send -a fastmail -b smtp < message.eml

# Only after the send backend acknowledged submission:
himalaya message add -a fastmail -b imap -m Sent --flag seen --json < message.eml
```

Redirection makes a missing file fail before the CLI runs. If passing a prepared file as a positional argument, first verify it is readable and use `message send -- /path/message.eml`: a nonexistent positional path otherwise becomes literal message text. The shared parser normalizes line endings to CRLF; retain the same artifact and normalization path for submission and archival.

`message add` returns an `id` and `sent: false` when used without `--send`. This `sent` field describes that add invocation; it does not undo or describe the earlier send. Preserve the returned ID with its account/backend/mailbox, and recover archival with `message add` while omitting `--send`.

Before appending, check whether the provider already filed a matching Sent copy, or whether a previous append might have succeeded despite a lost response. Inspect candidates' raw messages using the original Message-ID and content. Reuse a verified match instead of creating a duplicate. Finding a copy establishes archival only; submission still requires evidence from the send attempt.

After an acknowledged append, read back the returned Sent ID; if an existing provider copy was used, read that ID:

```bash
himalaya message read -a fastmail -b imap -m Sent --raw SENT_UID > sent.eml
```

Compare exact Message-ID, sender and intended recipients, subject, body, threading headers, and decoded attachment filenames/content; permit transport-added headers and encoding normalization to differ. Subject search alone, attachment count alone, and the rendered `message read` view are insufficient. If the server omitted an ID, enumerate/search Sent and read candidates across every relevant page. Treat an absent match as unresolved archival, and use the send evidence to classify submission.

For an account with a native submission backend (`jmap`/`gmail`/`msgraph`/`pimdir`), apply [backend-selection.md](backend-selection.md), then verify the provider's own Sent-copy behavior; the two-step procedure above belongs to IMAP+SMTP routes only.

## Interpret failures by phase

Report every send outcome with one of these four logical statuses (workflow vocabulary, not Himalaya JSON fields). Himalaya JSON operational errors carry `error`, `sources`, and `backtrace` and exit with code 1. Keep phase context, exit status, stdout, and stderr without exposing secrets.

- **Before submission (`precondition_failed`):** failed composition, attachment read, or backend precondition — no send was attempted. At v2.2.1, `-b smtp --save Sent` has no storage backend and fails before submission.
- **Acknowledged submission, archival failed (`archive_failed`):** state explicitly that sending was acknowledged and only archival remains. Repair or repeat archival from the preserved `.eml` after checking for an existing Sent copy.
- **Ambiguous submission (`unknown_delivery`):** a timeout, broken connection, lost response, or output failure leaves acceptance uncertain unless a protocol error conclusively proves pre-acceptance rejection. You MUST NOT retry submission after an ambiguous send until provider transaction evidence or recipient confirmation rules out duplicate delivery. Sent presence or absence alone cannot settle delivery.
- **Verified completion (`sent`):** acknowledged submission plus matching Sent read-back (SMTP success proves server acceptance, not recipient delivery or reading).

Separate submission and archival retain clear recovery boundaries: in v2.2.1 the shared handler sends first and saves second, so a single combined exit code obscures whether submission or archival failed. `-b smtp` excludes storage and `-b imap` excludes SMTP; `message send --no-save` skips a configured `message.send.save-copy`, leaving the two-step recovery rules above unchanged.

The v2.2.1 JMAP adapter imports a draft before `EmailSubmission/set`. An `"Email/import did not stage the outgoing email"` error occurs before submission; other errors can be ambiguous. During recovery, stay on the account's configured route.

## Save a draft without sending

```bash
himalaya message add -a fastmail -b imap -m Drafts --flag draft --json < message.eml
```

Keep the returned draft ID with its mailbox/backend. Saving a draft does not authorize submission. SMTP submission does not itself stage a Drafts copy in this implementation; investigate draft cleanup only when the workflow actually created one and cleanup is authorized.

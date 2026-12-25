# Backend and mailbox selection

Finish selection only after the account, backend, and mailbox are pinned for every command in the operation.

## Mailbox names

Aliases are case-insensitive. `-m` resolves an alias, then a backend-reported role such as `inbox` or `sent`, then passes an unmatched value through as a native ID; omitting `-m` on shared listings falls back to `inbox`. Account aliases override global `[mailbox.alias]` values. Look up provider-specific folder names or IDs from that account's `mailbox list` rather than guessing them. Name the intended mailbox explicitly when a role matches several mailboxes.

## Backend capability

Global `-a/--account` and `-b/--backend` can appear before or after subcommands. Protocol-specific subcommands always use their own backend; `-b` controls shared commands only.

At v2.2.1 (`SOURCES.md`), `auto` selects the first configured, compiled storage backend in order: `maildir`, `m2dir`, `mbox`, `pimdir`, `jmap`, `gmail`, `msgraph`, `imap`. Earlier configured backends take precedence without automatic fallback on failure. SMTP is a separate lazy transport used only under `auto` or `-b smtp`. Sending uses `jmap`/`gmail`/`msgraph`/`pimdir` natively (or via queue) when selected, otherwise SMTP, with no automatic fallback to SMTP after a native send error.

| Selection | Relevant capability |
|---|---|
| `-b imap` | Storage, source fetch, and append; no SMTP submission. |
| `-b smtp` | SMTP submission; no storage for reply source fetch, `--save`, or `message add`. |
| `auto` (IMAP+SMTP only) | IMAP storage and SMTP submission; combined save+send sends before saving. |
| `jmap` / `gmail` / `msgraph` | Native submission; verify provider-specific Sent behavior. Gmail supports shared `message add`; Graph lacks shared `message add` (use `msgraph messages create` for drafts). |

Pin the backend throughout any ID-based operation.

## Fastmail routes

Fastmail serves both IMAP+SMTP and JMAP; the configured account decides which route applies.

- **IMAP+SMTP route** (`imap.*` + `smtp.*`, no `jmap.*`): use `-b imap` for reads, reply source fetches, and Sent archival, and `-b smtp` for submission. Submission and archival are separate steps; follow [message-composition.md](message-composition.md#submit-once-then-archive).
- **JMAP route** (`jmap.*`): submission is native and the adapter imports a draft before `EmailSubmission/set`, so the two-step procedure does not apply; verify the provider's own Sent-copy behavior.

Switching an existing account between routes is a configuration change: it needs an explicit request and validation against the installed revision.

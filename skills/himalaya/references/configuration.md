# Configuration and credentials

Use this reference when changing configuration, credentials, authentication, or provider setup. Read existing configuration only as needed; route secrets and token output directly between the credential provider and Himalaya. Treat examples as templates, and request explicit authorization before installing software, changing accounts, or enabling a backend. Runtime account, mailbox, and backend selection lives in [backend-selection.md](backend-selection.md).

Finish setup when `himalaya account list` parses, the intended account selects its expected backend route, and every credential remains inside its configured provider.

## Locate and check configuration

- macOS: `~/Library/Application Support/himalaya/config.toml`.
- Linux: `~/.config/himalaya/config.toml`.
- Explicit override: `himalaya -c /path/config.toml`; colon-separated paths are merged in order, later values overriding earlier ones.
- The configuration library also checks the home `.config/himalaya/config.toml` and `.himalayarc` fallbacks when the platform's primary file is unavailable.

Use `himalaya account list` to check parsing. No-command discovery and `himalaya configure` are interactive setup actions; use them when the user requests configuration. For schema details, read `config.sample.toml` at the revision recorded in [SOURCES.md](../SOURCES.md), then check local help.

## Credentials and TLS

Credential fields support a raw value or a command provider. Prefer keychain/password manager command providers. Use an argument array to avoid shell interpolation when the credential tool supports it. These examples belong inside an account block:

```toml
imap.server = "imaps://imap.example.com:993"
imap.sasl.plain.authcid = "user@example.com"
imap.sasl.plain.passwd.command = ["security", "find-generic-password", "-a", "mail-account", "-s", "himalaya-mail", "-w"]

smtp.server = "smtps://smtp.example.com:465"
smtp.sasl.plain.authcid = "user@example.com"
smtp.sasl.plain.passwd.command = ["security", "find-generic-password", "-a", "mail-account", "-s", "himalaya-mail", "-w"]
```

For explicit STARTTLS, use `imap://…:143` or `smtp://…:587` and set the respective `starttls = true`. Consult the pinned schema and installed features for TLS provider, custom certificate, and SASL options.

OAuth token providers have the same command form, for example `imap.sasl.xoauth2.token.command = ["ortie", "token", "show", "-a", "gmail"]`, with `imap.sasl.xoauth2.username` set to the account address. Verify `ortie` and its configuration before use. Route its token output directly to Himalaya. Use the provider's approved OAuth client and scopes, and start browser authorization only as part of an authorized setup.

## Existing local Fastmail account

This example shows the local layout with placeholder identity. The active routing policy lives in [backend-selection.md](backend-selection.md):

```toml
[accounts.fastmail]
default = true
email = "user@fastmail.com"
mailbox.alias.inbox = "INBOX"
mailbox.alias.sent = "Sent"
mailbox.alias.drafts = "Drafts"
mailbox.alias.trash = "Trash"

imap.server = "imaps://imap.fastmail.com:993"
imap.sasl.plain.authcid = "user@fastmail.com"
imap.sasl.plain.passwd.command = ["security", "find-generic-password", "-a", "fastmail", "-s", "himalaya-fastmail", "-w"]

smtp.server = "smtps://smtp.fastmail.com:465"
smtp.sasl.plain.authcid = "user@fastmail.com"
smtp.sasl.plain.passwd.command = ["security", "find-generic-password", "-a", "fastmail", "-s", "himalaya-fastmail", "-w"]
```

Leave `jmap.*` commented or absent for this account unless the owner explicitly requests revalidation and re-enabling.

## Optional JMAP setup for another authorized account

```toml
jmap.server = "https://provider.example/jmap/session"
jmap.auth.bearer.token.command = ["credential-tool", "read", "jmap-token"]
# Optional explicit IDs belonging to this account:
# jmap.identity-id = "IDENTITY_ID"
# jmap.drafts-mailbox-id = "DRAFTS_ID"
```

Prefer the provider's documented session URL. At the recorded revision, omitted identity and Drafts IDs are discovered: sending selects the first returned identity and the Drafts role mailbox. With multiple identities, configure the intended sender's exact identity. Take identity and mailbox IDs from the same account. The JMAP send adapter uploads/imports a draft before submission; a staged draft or manually saved Sent copy provides archival evidence only.

## Gmail and Microsoft Graph

Use `gmail.user-id = "me"` or `msgraph.user-id = "me"` with the corresponding `auth.token.command` wired to a verified credential provider. Mailbox IDs and Sent behavior are provider-specific. At v2.2.1, Graph supports shared `envelope search` with partial query limits (for unsupported flag filters, use `himalaya msgraph messages list --filter`) and lacks shared `message add` (use `himalaya msgraph messages create` for drafts); check the backend's `--help` before assuming IMAP-equivalent support.

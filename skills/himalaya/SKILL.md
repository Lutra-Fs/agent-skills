---
name: himalaya
description: "Read, search, draft, send, and organize email in configured mailboxes via the Himalaya CLI."
license: MIT
metadata:
  homepage: https://github.com/pimalaya/himalaya
  openclaw:
    emoji: "📧"
    requires:
      bins: [himalaya]
    install:
      - id: cargo
        kind: cargo
        package: himalaya
        bins: [himalaya]
        label: Install Himalaya (cargo)
---

# Himalaya

CLI interface for configured email accounts. Resolve account, mailbox, and backend internally, then report the outcome and any incomplete side effects.

## Requirements language

`MUST`, `MUST NOT`, `SHOULD`, and `MAY` carry BCP 14 meanings ([RFC 2119](https://www.rfc-editor.org/rfc/rfc2119), [RFC 8174](https://www.rfc-editor.org/rfc/rfc8174)) only when capitalized.

## Reference router

| Need | Read |
|---|---|
| List, read, search, flag, copy, move, or delete messages | [`references/mailbox-operations.md`](references/mailbox-operations.md) |
| Compose, reply, forward, save draft, send, or recover an incomplete send | [`references/message-composition.md`](references/message-composition.md) |
| Pick account, mailbox, or backend (including the Fastmail routes) | [`references/backend-selection.md`](references/backend-selection.md) |
| Change config, credentials, auth, or provider setup | [`references/configuration.md`](references/configuration.md) |
| Check binary revision baseline during skill maintenance | [`SOURCES.md`](SOURCES.md) |

## Account and ID hygiene

- Run `himalaya account list` when routing is unclear; pass an explicit account whenever multiple exist.
- Compare `himalaya --version` (exact revision, not just semver) against `SOURCES.md` when a rule depends on binary behavior.
- Pair every message ID with its `(account, backend, mailbox)` tuple (IMAP UIDs and JMAP IDs occupy separate namespaces).
- You MUST NOT print credentials or tokens in tool arguments, logs, or output, because anything printed reaches the conversation and its logs; keep them inside their configured secret providers.

## Send and mutation boundaries

- **Send authorization:** You MUST have explicit user authorization covering the identified message and recipients before sending (a request to draft authorizes saving a draft only; reuse an existing explicit send authorization across steps of the same send).
- **Safe send workflow:** Compose once into a private working `.eml`, inspect it, and keep it until SMTP/JMAP submission and `Sent` archival are both verified per [`references/message-composition.md`](references/message-composition.md). Recover archival failures from the preserved `.eml`.
- **Mailbox mutations:** Act strictly within the requested account, mailbox, and message IDs; resolve missing scope before broad moves or deletes.

## Done when

Account, backend, and mailbox are verified, any send or mailbox mutation is confirmed by read-back, and every outcome (including incomplete side effects) is reported cleanly.

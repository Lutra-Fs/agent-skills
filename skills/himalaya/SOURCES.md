# Implementation provenance

Updated 2026-11-15. This is maintenance evidence; normal email tasks load the entrypoint and the relevant workflow reference.

## Installed binary and source

- Binary: `himalaya` (on `PATH`).
- `--version`: v2.2.1, release tag `v2.2.1`, revision `5b12b2a8c2c253b98f15c46610ad74cba2a182bc`, macOS aarch64.
- Binary SHA-256: `1aab9d58c5c2e31b8e4ad91c71f3556296c3d281f09dda1e8643e4012d6ea1a0`.
- Source: GitHub release-tag tarball endpoint [`v2.2.1`](https://api.github.com/repos/pimalaya/himalaya/tarball/v2.2.1), SHA-256 `9161cc0d66be0e9ff1893428e858c48c95596c06b16bb021d79653323b773ee8`. The annotated tag dereferences to the revision above.
- Build: Rust/Cargo 1.99.1, `cargo build --release --locked`, default feature set. A tarball has no Git metadata, so `GIT_DESCRIBE` and `GIT_REV` were supplied from the dereferenced tag. This records provenance but is not a reproducible-build cryptographic proof.
- The same release is published on crates.io; a future reinstall can use `cargo install himalaya --version 2.2.1 --locked`, normally with `GIT_DESCRIBE=v2.2.1 GIT_REV=5b12b2a8c2c253b98f15c46610ad74cba2a182bc` if embedded revision metadata is wanted.

## Source evidence

The references own their runtime rules. Use these pinned files only to re-check a rule against source:

| Reference | Source evidence |
|---|---|
| [backend-selection.md](references/backend-selection.md) | [`src/shared/client.rs`](https://github.com/pimalaya/himalaya/blob/5b12b2a8c2c253b98f15c46610ad74cba2a182bc/src/shared/client.rs), [`src/shared/envelope/list.rs`](https://github.com/pimalaya/himalaya/blob/5b12b2a8c2c253b98f15c46610ad74cba2a182bc/src/shared/envelope/list.rs). |
| [mailbox-operations.md](references/mailbox-operations.md) | files under [`src/shared/message`](https://github.com/pimalaya/himalaya/tree/5b12b2a8c2c253b98f15c46610ad74cba2a182bc/src/shared/message). |
| [message-composition.md](references/message-composition.md) | [`src/shared/message/handler.rs`](https://github.com/pimalaya/himalaya/blob/5b12b2a8c2c253b98f15c46610ad74cba2a182bc/src/shared/message/handler.rs), [`src/shared/message/builder.rs`](https://github.com/pimalaya/himalaya/blob/5b12b2a8c2c253b98f15c46610ad74cba2a182bc/src/shared/message/builder.rs), [`src/smtp/backend.rs`](https://github.com/pimalaya/himalaya/blob/5b12b2a8c2c253b98f15c46610ad74cba2a182bc/src/smtp/backend.rs). |
| [configuration.md](references/configuration.md) | [`config.sample.toml`](https://github.com/pimalaya/himalaya/blob/5b12b2a8c2c253b98f15c46610ad74cba2a182bc/config.sample.toml). |

## Validation and boundaries

- Verified clean release build, installed version/revision/features, arm64 Mach-O file type, and macOS code-sign validity.
- Checked offline help for top-level commands plus message send/add and envelope list.
- Live mailbox, credential, SMTP-submission, and recipient-delivery checks stayed out of scope. Logical outcome names in the skill remain workflow vocabulary rather than Himalaya JSON fields.

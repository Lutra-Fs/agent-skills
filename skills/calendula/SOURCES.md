# Source baseline

Updated 2026-11-15. Ordinary calendar runs need only `SKILL.md` and the routed write contract.

## Installed binary and source

- Executable: `~/.local/bin/calendula`, SHA-256 `ddedb018d5d3aa30e46ea6c24d64063671b5a8e2c5ce7982397af8d572bd7043`.
- `--version`: v0.2.0, release tag `v0.2.0`, revision `24fc282a6f1913a45b89bd64328f9ce6b7a4d76d`, macOS aarch64, features rustls-ring/caldav/gcal/msgraph/pimdir/vdir/vendored.
- Source: GitHub release-tag tarball endpoint [`v0.2.0`](https://api.github.com/repos/pimalaya/calendula/tarball/v0.2.0), SHA-256 `4c428d7fbd3de143f8dbb63db9f42f0972deb9794ca52ff2a19c51e2eea26384`. The annotated tag dereferences to the revision above.
- Build: Rust/Cargo 1.99.1, `cargo build --release --locked`, default feature set. A tarball has no Git metadata, so `GIT_DESCRIBE` and `GIT_REV` were supplied from the dereferenced tag.
- The same release is published on crates.io; a future reinstall can use `cargo install calendula --version 0.2.0 --locked`, normally with `GIT_DESCRIBE=v0.2.0 GIT_REV=24fc282a6f1913a45b89bd64328f9ce6b7a4d76d` if embedded revision metadata is wanted.

## Source evidence

The references own their runtime rules. Use these pinned files only to re-check a rule against source:

| Reference | Source evidence |
|---|---|
| [SKILL.md](SKILL.md) | [`src/shared/client.rs`](https://github.com/pimalaya/calendula/blob/24fc282a6f1913a45b89bd64328f9ce6b7a4d76d/src/shared/client.rs). |
| [write-contract.md](references/write-contract.md) | files under [`src/shared/item`](https://github.com/pimalaya/calendula/tree/24fc282a6f1913a45b89bd64328f9ce6b7a4d76d/src/shared/item), [`src/shared/client.rs`](https://github.com/pimalaya/calendula/blob/24fc282a6f1913a45b89bd64328f9ce6b7a4d76d/src/shared/client.rs), [`src/caldav/backend.rs`](https://github.com/pimalaya/calendula/blob/24fc282a6f1913a45b89bd64328f9ce6b7a4d76d/src/caldav/backend.rs). |
| [fastmail-collections.md](references/fastmail-collections.md) | [`src/caldav/create.rs`](https://github.com/pimalaya/calendula/blob/24fc282a6f1913a45b89bd64328f9ce6b7a4d76d/src/caldav/create.rs), plus dated local observations recorded in that file. |

## Validation and boundaries

- Verified clean release build, installed version/revision/features, arm64 Mach-O file type, and macOS code-sign validity.
- Checked offline help for top-level commands, calendar/item/todo reads and updates, and CalDAV collection creation.
- Live calendar, credential, provider-write, and Apple-notification checks stayed out of scope.

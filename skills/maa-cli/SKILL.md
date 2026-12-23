---
name: maa-cli
disable-model-invocation: true
description: "Configure, dry-run validate, or run Arknights tasks with the MAA CLI (task/profile files, connection presets, resources)."
license: MIT
---

# MAA CLI

Configure, dry-run validate, and (when the user authorizes it) run Arknights tasks with `maa`. Scheduled runs and watchdog failures are outside this skill.

Commands and flags: trust the installed `maa --help` / `maa <cmd> --help` over any doc. Task, profile and cli.toml schemas: `crates/maa-cli/schemas/*.schema.json` in github.com/MaaAssistantArknights/maa-cli. Verified pitfalls and operator mastery: [`references/pitfalls.md`](references/pitfalls.md).

## Edit and validate

1. Change only the requested task/profile file; keep unrelated tasks, display gates, retry budgets and connection presets (PlayCover uses PlayTools, not ADB).
2. Check param names against the core docs: maa-cli does not validate them.
3. Validate with `maa run <name> --dry-run`, then read its Summary for the final task order and stages. `maa list` only lists file names.
4. State the scope: a dry-run proves parsing and MaaCore's append-time acceptance (unknown stage or task type), not live behaviour.

## Execution boundaries

- A config edit or diagnosis authorizes validation only. A live game task needs the user's explicit go.
- Within an authorized run, don't raise sanity-potion/originite budgets, enable recurrence, or run `maa update` as an implicit retry.
- Before retrying a game action, check for another `maa` process: two runs fight over the PlayTools connection.
- Confirm an authorized run from its own log and subtask summary.

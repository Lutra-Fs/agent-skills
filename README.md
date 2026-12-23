# agent-skills

Open-source [Agent Skills](https://agentskills.io) for everyday CLI workflows, personal knowledge management, macOS messaging, secret isolation, and browser automation.

## Skills

| Skill | Use it for |
|---|---|
| `browser-quirks` | Verified browser-automation quirks for rich-text editors (Kahoot, Slate/React `contenteditable`) and slider/WAF walls. |
| `calendula` | Managing calendars, events, and VTODO reminders via the `calendula` CLI with explicit CalDAV write and read-back contracts. |
| `converge-memories` | Converging Nowledge Mem records for a single term (course, project, person, or topic) into a few authoritative records after owner approval. |
| `himalaya` | Reading, searching, drafting, sending, and organizing email via the `himalaya` CLI with safe two-step submit-and-archive recovery. |
| `job-application-prep` | Assessing job ads and preparing traceable CVs (XeLaTeX), cover letters, selection criteria, short statements, and screening answers. |
| `maa-cli` | Configuring, dry-run validating, and running Arknights tasks via `maa-cli` with verified macOS/PlayCover pitfalls and explicit execution boundaries. |
| `messages` | Reading, searching, watching, and sending Apple Messages (iMessage/SMS) on macOS via `imsg` CLI and `cua-driver` GUI (`tapback`/`edit`). |
| `nmem-maintenance` | Reviewing Nowledge Mem flags, repairing `EVOLVES` history, governing crystals/labels/entities/Rules/Policy/ontology, scoped cleanups, and diagnostics. |
| `proton-pass-agent` | Least-privilege, audited secret access using Proton Pass CLI AI-agent accounts, isolated session directories, and scoped grants. |

## Install

### Claude Code / Claude Plugin

```bash
claude plugin marketplace add Lutra-Fs/agent-skills
claude plugin install agent-skills@lutra-agent-skills
```

### Magpie

Add `https://github.com/Lutra-Fs/agent-skills` as a skill repository in Magpie, or clone it into your local library and link the skills you want.

### Generic Agent Skills clients

Clone the repository and copy or symlink individual folders under `skills/` into your agent's skills directory (for example, `~/.agents/skills/`):

```bash
git clone https://github.com/Lutra-Fs/agent-skills.git
ln -s "$PWD/agent-skills/skills/<skill-name>" ~/.agents/skills/<skill-name>
```

## License

MIT — see [LICENSE](LICENSE).

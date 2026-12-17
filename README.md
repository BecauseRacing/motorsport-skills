# motorsport-skills

Open-source [Agent Skills](https://agentskills.io) for motorsport electronics:
ECUs, PDMs and dashes. A skill gives an AI agent a checked method and sourced
facts for reviewing a tune, reading a log or proposing a change.

They work in Claude Code, Codex and any tool supported by
[`npx skills`](https://github.com/vercel-labs/skills).

> **Unofficial.** This project is not affiliated with, endorsed by or supported
> by any vendor. Product names belong to their owners and are used only to say
> which device a skill is about.

## Safety

**Wrong settings can destroy an engine and injure people.**

- AI agents make mistakes. Treat every output as a suggestion, not an answer.
- A person who understands the engine must review and apply every change.
- Never let an agent write to a running engine.
- Keep a backup of the tune you started from.
- Do not rely on a skill marked *draft*. It is incomplete.

The software comes without warranty. See [LICENSE](LICENSE).

## Skills

| Skill | Plugin | Covers | Status | Tested firmware |
| --- | --- | --- | --- | --- |
| [`engine-tuning`](plugins/ecu/skills/engine-tuning/SKILL.md) | `ecu` | General method, any ECU | Draft, no tuning content yet | Not device-specific |
| [`rusefi`](plugins/ecu/skills/rusefi/SKILL.md) | `ecu` | rusEFI | Draft, no device content yet | None |

There are no PDM or dash skills yet. [Contributions](CONTRIBUTING.md) are welcome.

## Install

### Claude Code

```shell
claude plugin marketplace add BecauseRacing/motorsport-skills
claude plugin install ecu@motorsport-skills
```

### Codex

```shell
codex plugin marketplace add BecauseRacing/motorsport-skills
codex plugin add ecu@motorsport-skills
```

### Any other tool, with `npx skills`

```shell
# See what is available
npx skills add BecauseRacing/motorsport-skills --list

# Install one skill into the current project
npx skills add BecauseRacing/motorsport-skills --skill rusefi
```

Add `--agent <name>` to choose the tool, for example `--agent claude-code` or
`--agent codex`. Add `--global` to install for every project.

## Use

Export the tune and logs to files, then ask in plain words, for example:
"Review this rusEFI tune" or "What does this log show?". The agent should ask
for the firmware version if it cannot find it, and should answer with a diff for
you to review.

## Repository layout

| Path | Contents |
| --- | --- |
| `plugins/<plugin>/skills/<skill>/` | The skills |
| `templates/device-skill/` | Starting point for a new device |
| `shared/` | Source of scripts used by several skills |
| `tools/`, `tests/` | Validation and packaging |

The marketplace and plugin manifests are generated. Edit
[tools/catalog.toml](tools/catalog.toml), not the JSON files.

## License

[MIT](LICENSE)

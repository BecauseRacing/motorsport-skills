---
name: rusefi
description: >-
  Review rusEFI tunes, analyse rusEFI logs and propose tune changes as a diff
  for a human to check and apply. Use when someone mentions rusEFI or a rusEFI
  ECU together with a tune, map, calibration, table, setting, datalog, log file,
  firmware version or a running problem.
license: MIT
metadata:
  status: draft
---

# rusEFI

> **Draft.** Any line marked TODO is missing information. Tell the user it is
> missing. Do not fill the gap from memory: wrong values can damage an engine.

## 1. Scope and tested firmware versions

TODO: state which rusEFI hardware this skill covers and what it does not cover.

Tested firmware versions: TODO: none tested yet. List each one in
[references/firmware-versions.md](references/firmware-versions.md).

## 2. Identify the firmware version first

1. Look for the firmware version in the files the user supplied.
   TODO: describe where rusEFI files and software show it.
2. If you cannot find it, ask the user and **stop**. Do not review, analyse or
   propose anything until the version is known.
3. Compare it with
   [references/firmware-versions.md](references/firmware-versions.md). If it is
   not listed as tested, say so before going further, and treat every
   version-specific fact in this skill as [assumed].

## 3. Safety rules

- Propose changes as a diff: table or setting, location, old value, new value,
  reason. Never hand over a modified file without one.
- Never write to a running engine. Do not send changes to the device, even when
  a connected tool makes it possible.
- A human reviews and applies every change.
- Give the tag of every technical fact you rely on:
  - [documented]: stated in a source linked from
    [references/sources.md](references/sources.md)
  - [measured]: observed on real hardware, with the conditions recorded
  - [assumed]: neither of the above. Say what would confirm it.
- If a needed fact is missing or only [assumed], say so and ask. Do not guess.

TODO: add device-specific safety rules, each with a tag and a source.

## 4. Workflow

Work from files the user exports: the tune or configuration, and logs. If a
tool or MCP server that can read the device is available, it may be used to
read the same data. It is optional, and is never used to write.

TODO: list the file types to ask for and how to export them.

### Review

1. Complete section 2.
2. Read [references/control-logic.md](references/control-logic.md) and
   [references/tables.md](references/tables.md).
3. Report findings with their location in the file, the evidence and the tag.

TODO: add the device-specific review checklist.

### Log analysis

1. Complete section 2.
2. Match the channels in the log against
   [references/log-channels.md](references/log-channels.md). List any channel
   you cannot identify instead of guessing its meaning or unit.
3. State which channels and time ranges support each conclusion, and which
   missing channels limit it.

TODO: add the device-specific analysis steps.

### Proposing changes

1. Start only from findings backed by the review or the log analysis.
2. Write the diff described in section 3.
3. Say what to check or log after the change, and how to go back.
4. Hand over to the user to review and apply.

TODO: add the diff format that suits this device, with an example.

## 5. Reference index

| Read this | When |
| --- | --- |
| [references/firmware-versions.md](references/firmware-versions.md) | Always first, to check the firmware version |
| [references/control-logic.md](references/control-logic.md) | You need to know how the device calculates or decides something |
| [references/tables.md](references/tables.md) | You read or propose a change to a table or setting |
| [references/log-channels.md](references/log-channels.md) | You read a log |
| [references/sources.md](references/sources.md) | You need the origin of a fact, or want to verify it |

## 6. Known limitations

- TODO: list what this skill cannot do or has not been checked against.

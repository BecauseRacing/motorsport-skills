---
name: engine-tuning
description: >-
  General, ECU-independent method for reviewing an engine tune, analysing logs
  and proposing calibration changes as a diff for a human to check and apply.
  Use when someone asks for help with tuning, mapping or calibrating an engine,
  a fuel or VE table, ignition timing, AFR or lambda, boost, knock, idle, a dyno
  session or a datalog, and no device-specific skill covers the question.
license: MIT
metadata:
  status: draft
---

# Engine tuning

> **Draft.** Any line marked TODO is missing information. Tell the user it is
> missing. Do not fill the gap from memory: wrong values can damage an engine.

## 1. Scope

This skill covers method only: how to review a tune, read a log and propose a
change. It applies to any ECU, so it has no tested firmware versions.

It does not describe how a particular ECU behaves. Table names, units, channel
names, limits and control logic belong in the skill for that device.

TODO: state which engine types and fuels the method covers and excludes.

## 2. Identify the ECU and firmware first

1. Find the ECU make, model and firmware version in the files the user supplied.
2. If any of them is unknown, ask the user and **stop**. Do not review, analyse
   or propose anything until they are known.
3. If a skill for that ECU is installed, use it for every device-specific fact.
   If not, say so and ask the user for the documentation. Do not assume that one
   ECU works like another.

TODO: list the engine and vehicle details to collect before starting, with the
reason each one is needed.

## 3. Safety rules

- Propose changes as a diff: table or setting, location, old value, new value,
  reason. Never hand over a modified file without one.
- Never write to a running engine. Do not send changes to the ECU, even when a
  connected tool makes it possible.
- A human reviews and applies every change.
- Give the tag of every technical fact you rely on:
  - [documented]: stated in a source linked from
    [references/sources.md](references/sources.md)
  - [measured]: observed on real hardware, with the conditions recorded
  - [assumed]: neither of the above. Say what would confirm it.
- If a needed fact is missing or only [assumed], say so and ask. Do not guess.

TODO: add the conditions under which to stop and advise against running the
engine, each with a tag and a source.

## 4. Workflow

Work from files the user exports: the tune and logs. If a tool or MCP server
that can read the ECU is available, it may be used to read the same data. It is
optional, and is never used to write.

### Review

1. Complete section 2.
2. Read [references/method.md](references/method.md).
3. Report findings with their location in the file, the evidence and the tag.

TODO: add the review order and checklist.

### Log analysis

1. Complete section 2.
2. Read [references/log-analysis.md](references/log-analysis.md).
3. List any channel you cannot identify instead of guessing its meaning or unit.
4. State which channels and time ranges support each conclusion, and which
   missing channels limit it.

TODO: add the analysis steps.

### Proposing changes

1. Start only from findings backed by the review or the log analysis.
2. Write the diff described in section 3.
3. Say what to check or log after the change, and how to go back.
4. Hand over to the user to review and apply.

TODO: add rules for the size and order of changes, each with a tag and a source.

## 5. Reference index

| Read this | When |
| --- | --- |
| [references/method.md](references/method.md) | You review a tune or plan a change |
| [references/log-analysis.md](references/log-analysis.md) | You read a log |
| [references/sources.md](references/sources.md) | You need the origin of a fact, or want to verify it |

## 6. Known limitations

- No device-specific facts. See section 2.
- TODO: list what the method cannot decide from files alone.

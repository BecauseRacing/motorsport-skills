# Contributing

Wrong information here can damage an engine. A missing fact is better than a
guessed one: leave a TODO.

By taking part you agree to the [code of conduct](CODE_OF_CONDUCT.md). Report a
security problem privately (see [SECURITY.md](SECURITY.md)), not in an issue.

## What we cannot accept

- **Copied vendor manuals.** Write facts in your own words and link to the source.
- **Tunes or logs you have no permission to publish.** Remove VINs and customer
  names first, including from file names and metadata.
- **Decompiled or leaked firmware**, or facts taken from it.

For factory ECUs, you may cite item names, addresses and scalings from definition files that
a tuning community publishes openly, for example TunerPro XDF files. Never add the files
themselves, firmware images, or vendor A2L or DAMOS files to this repository: scripts read
the user's own copies.

## Tag every technical fact

| Tag | Meaning | Also needed |
| --- | --- | --- |
| [documented] | Stated in a published source | A link to the source |
| [measured] | Observed on real hardware | Firmware version and conditions |
| [assumed] | Anything else | What would confirm it |

A skill with many facts may define a short citation marker in its `sources.md`,
as [rusefi](plugins/ecu/skills/rusefi/references/sources.md) does. A fact with a
marker is then [documented], and a fact without one is [assumed].
[engine-tuning](plugins/ecu/skills/engine-tuning/references/sources.md) cites
`[src: key]`; add each new key to its source list, or the tests fail.

This includes facts written by an AI tool. Without a source you have checked
yourself, they are [assumed].

## Set up

You need Python 3.11 or later, and Node.js 22.20 or later for the last check.

```shell
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
python -m pip install -r requirements-dev.txt
```

## Add a device

1. Copy `templates/device-skill/` to `plugins/<plugin>/skills/<vendor>-<product>/`,
   where `<plugin>` is `ecu`, `pdm` or `dash`. Example: `ecumaster-emu-black`.
   Leave firmware versions out of the name.
2. In `SKILL.md`, set `name` to the folder name and delete the
   `internal: "true"` line. Replace `TODO-NAME` in every file.
3. Write the `description`: what the skill does and when to use it, in words a
   tuner would type.
4. Fill in what you can source. Leave the TODO markers where you cannot, and
   keep `metadata.status: draft`.
5. Add the skill to the table in [README.md](README.md) and to the `Skill` list in
   [the wrong-fact issue form](.github/ISSUE_TEMPLATE/wrong-fact.yml).
6. Run `python tools/build_manifests.py`, then the checks below.

When no TODO is left and the skill has been tested on real firmware, remove the
draft notice and set `status: stable`. Validation fails if a TODO remains.

## Skill rules

- Skill names are unique in the whole repository. Installers drop duplicates
  without a warning.
- Frontmatter has `name`, `description` and `license`, and optionally
  `compatibility` and `metadata`. Nothing else.
- `SKILL.md` stays under 500 lines. Details go in `references/`, one level deep.
- Each reference file stays under 450 lines and 36,000 bytes. Split a larger one
  by subject. A reference of 100 lines or more starts with a `Contents` list
  (within its first 10 lines) naming every `##` section, so an agent can read
  one section instead of the whole file.
- A skill never refers to files outside its own folder. For a script used by
  several skills, see [shared/README.md](shared/README.md).
- No slash commands, and no tool names that exist in only one AI product.
- MCP is always optional. Describe how to do the same work from files.

## Checks

```shell
python -m unittest discover -s tests
python tools/validate.py
python tools/sync_shared.py --check
python tools/build_manifests.py --check
python tools/check_discovery.py     # runs npx skills
```

CI runs the same commands on every push and pull request.

The `rusefi` skill cites lines of the rusEFI firmware. If you change it and have
the firmware and wiki repositories, also check that every citation still exists:

```shell
python tools/check_rusefi_sources.py --firmware <rusefi> --wiki <rusefi_documentation>
```

The `maxxecu` skill cites the vendor's help, manuals and the data files that MTune
installs. If you change it and have MTune, check that every citation still exists:

```shell
python tools/check_maxxecu_sources.py --mtune <MTune program folder>
```

The `emu-pro` skill cites the built-in help, the definition files, the base maps and the
presets of the EMU PRO client, and the vendor's PDFs. If you change it and have the client,
check that every citation still exists. To check PDF page numbers too, pass the PDFs as text
made by `pdftotext -layout`:

```shell
python tools/check_emupro_sources.py --client <EMU PRO program folder> --pdf <folder of .txt files>
```

Add `--datamaster <Data Master program folder>` to check the `[client:]` paths in
`shared-data-master.md` too.

The `emu-black` skill cites the definition files and the help of three clients (EMU Black
V3, EMU Black V2, EMU Classic), the vendor's PDFs and base maps. If you change it, pass the
sources you have. Citations of a source you do not pass are skipped, not failed:

```shell
python tools/check_emublack_sources.py --black3 <V3 client folder> --black2 <V2 client folder> \
  --classic <Classic client folder> --pdf <folder of .txt files> \
  --datamaster <Data Master program folder> --maps <folder of base maps>
```

It also checks that the five `shared-*.md` references are identical in `emu-pro` and
`emu-black`. Edit them in both skills or in neither.

The `link-g4x-g5` skill cites the help that PCLink installs, files in the PCLink program
folder, the vendor's PDFs and web pages. If you change it, unpack `Help_File_ENG.chm` (for
example with `7z x`), name each PDF text file after its key in the skill's `sources.md`, and
pass the sources you have. The result names the citations it skipped because you did not pass
their source:

```shell
python tools/check_link_sources.py --help-dir <unpacked help> --pclink <PCLink program folder> \
  --pdf <folder of .txt files>
```

The `bmw-ms41` skill cites the MS4X wiki, the MS41 definition files (TunerPro and RomRaider), a
BMW training document, published images, logs and tools. If you change it, pass the folder that
holds them. Its layout is in the script's `--help`:

```shell
python tools/check_ms41_sources.py --sources <folder>
```

The `bmw-ms43` skill cites the MS4X wiki, the community definition files, patchlists and
published images. If you change it, pass the folder that holds them. Its layout is in the
script's `--help`:

```shell
python tools/check_ms43_sources.py --sources <folder>
```

The `bmw-ms45` skill cites the same wiki, the MS45 definition files (TunerPro and RomRaider),
log definitions and published images. Its checker takes the same folder:

```shell
python tools/check_ms45_sources.py --sources <folder>
```

## Release

Raise the plugin's `version` in [tools/catalog.toml](tools/catalog.toml) and run
`python tools/build_manifests.py`. People who installed the plugin get changes
only when the version changes.

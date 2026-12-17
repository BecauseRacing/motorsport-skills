#!/usr/bin/env python3
"""Generate both marketplaces and all plugin manifests from tools/catalog.toml.

Plugins without a skill are left out. With --check, change nothing and fail if
any generated file is missing, different or should not exist.

Formats:
  Claude Code   https://code.claude.com/docs/en/plugin-marketplaces
  Codex         https://developers.openai.com/plugins/build/plugins
  Agent Plugins https://agent-plugins.org/schemas/1.0.0/plugin.schema.json
"""

from __future__ import annotations

import argparse
import json
import tomllib
from pathlib import Path

from repo import ROOT, ConfigError, report, skill_dirs

PORTABLE_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
CLAUDE_MARKETPLACE = ".claude-plugin/marketplace.json"
CODEX_MARKETPLACE = ".agents/plugins/marketplace.json"
PLUGIN_MANIFESTS = ("plugin.json", ".claude-plugin/plugin.json", ".codex-plugin/plugin.json")


def plugin_manifests(market: dict, plugin: dict) -> dict[str, dict]:
    """The three manifests of one plugin, keyed by path inside the plugin."""
    identity = {
        "name": plugin["name"],
        "version": plugin["version"],
        "description": plugin["description"],
        "author": market["owner"],
        "repository": market["repository"],
        "license": market["license"],
        "keywords": plugin["keywords"],
    }
    interface = {
        "displayName": plugin["display_name"],
        "shortDescription": plugin["short_description"],
        "longDescription": plugin["description"],
        "developerName": market["owner"]["name"],
        "category": plugin["category"],
        "capabilities": [],
        "websiteURL": market["repository"],
    }
    return {
        # Portable manifest, the format the Codex docs recommend.
        "plugin.json": {
            "$schema": PORTABLE_SCHEMA,
            **identity,
            "extensions": {"com.openai": {"interface": interface}},
        },
        ".claude-plugin/plugin.json": identity,
        # Fallback for Codex versions that do not read the portable manifest.
        ".codex-plugin/plugin.json": {
            **identity,
            "skills": "./skills/",
            "interface": interface,
        },
    }


def build(root: Path) -> dict[Path, str]:
    """Return the expected content of every generated file."""
    catalog = tomllib.loads((root / "tools" / "catalog.toml").read_text(encoding="utf-8"))
    market = catalog["marketplace"]
    with_skills = {path.parent.parent.name for path in skill_dirs(root)}
    names = [plugin["name"] for plugin in catalog["plugins"]]
    if len(names) != len(set(names)):
        raise ConfigError("tools/catalog.toml: plugin names must be unique")
    if missing := with_skills - set(names):
        raise ConfigError(f"tools/catalog.toml: no entry for plugin(s) {', '.join(sorted(missing))}")

    plugins = [plugin for plugin in catalog["plugins"] if plugin["name"] in with_skills]
    files: dict[str, dict] = {
        CLAUDE_MARKETPLACE: {
            "name": market["name"],
            "description": market["description"],
            "owner": market["owner"],
            "plugins": [
                {
                    "name": plugin["name"],
                    "source": f"./plugins/{plugin['name']}",
                    "description": plugin["description"],
                    "category": plugin["category"],
                }
                for plugin in plugins
            ],
        },
        CODEX_MARKETPLACE: {
            "name": market["name"],
            "interface": {"displayName": market["display_name"]},
            "plugins": [
                {
                    "name": plugin["name"],
                    "source": {"source": "local", "path": f"./plugins/{plugin['name']}"},
                    "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                    "category": plugin["category"],
                }
                for plugin in plugins
            ],
        },
    }
    for plugin in plugins:
        for path, manifest in plugin_manifests(market, plugin).items():
            files[f"plugins/{plugin['name']}/{path}"] = manifest
    return {
        root / path: json.dumps(data, indent=2, ensure_ascii=False) + "\n"
        for path, data in files.items()
    }


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if any manifest is out of date")
    args = parser.parse_args(argv)

    try:
        expected = build(root)
    except KeyError as error:
        return report([f"tools/catalog.toml: missing key {error}"], "")
    except (ConfigError, OSError, tomllib.TOMLDecodeError) as error:
        return report([str(error)], "")

    outdated = [
        path
        for path, text in expected.items()
        if not path.is_file() or path.read_text(encoding="utf-8") != text
    ]
    unexpected = [
        path
        for name in PLUGIN_MANIFESTS
        for path in sorted((root / "plugins").glob(f"*/{name}"))
        if path not in expected
    ]
    if args.check:
        errors = [f"{p.relative_to(root)}: missing or out of date" for p in outdated]
        errors += [f"{p.relative_to(root)}: plugin has no skills" for p in unexpected]
        if errors:
            errors.append("run: python tools/build_manifests.py")
        return report(errors, f"manifests: {len(expected)} files up to date")

    for path in outdated:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(expected[path], encoding="utf-8", newline="\n")
        print(f"wrote {path.relative_to(root)}")
    for path in unexpected:
        path.unlink()
        print(f"removed {path.relative_to(root)}")
    return report([], f"manifests: {len(expected)} files up to date")


if __name__ == "__main__":
    raise SystemExit(main())

# Shared scripts

`shared/scripts/` holds the source of scripts used by more than one skill. Each
skill must work on its own, so it gets a copy instead of a link to this folder.

1. Put the script in `shared/scripts/`.
2. List it under each skill that needs it in [scripts.toml](scripts.toml).
3. Run `python tools/sync_shared.py` and commit the copies.

Edit only the version in `shared/scripts/`. CI fails if a copy differs.
There are no shared scripts yet.

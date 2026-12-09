# AGENTS.md

## Do NOT change (would alter behavior)

- `dest_path.exists()` in `AcsDirLink.link`/`unlink` (~79, ~95) is false for broken symlinks; fixing it changes behavior.
- `AcsDirLink.parse_dir` (~52-66): different key sets per branch; do not simplify to `zip`.

## Explicitly excluded

- Item 6 (flattening the `to_action` delegation chains) was rejected.

## Completed

- Item 1: tag-lookup block extracted to `_load_build_config(path, tag, label)`, used by both build actions, `_resolve_kit_args`, and `build_sbx3_common`. No-tag case still picks `configs[-1]`.
- Item 2: docker Popen/stream/wait/check block extracted to `_run_build(cmd, what)`, used by both compose builds (`"docker build"`) and both buildx builds (`"docker buildx build"`).
- Item 3: `.env` writer split into generic `_write_env_file(path, build_env, tag, version_key)` plus schema-aware `_write_build_env_from_config(path, build_config, version_key)`, used with `SBXOC_VERSION` / `MBSOC_VERSION`. `DOCKERFILE` is injected into the env dict, so it still precedes the version line (msb ordering changed; semantically irrelevant).
- Item 4: the three argparser loops in `_make_argparser` collapsed into one loop over `(classes, subparsers, parent)` tuples.
- Item 5: prepare link loops use `_link_all`; unprepare unlink loops use `_unlink_all`. `SbxocUnprepareAction` now holds the shared `do()`, with `COMMON_LINKS` / `LABEL` set by `SbxoldocUnprepareAction` and `Sbx3ocUnprepareAction`.
- Item 7: `if dir_links`, `mount_flags` via `"".join(...)`, dropped the no-op `unprepare_shcmd[...]` assignment in sbxold prepare, and `shlex.join(map(shlex.quote, ...))` -> `shlex.join(...)` in `_run_build` and sbx3 unprepare's `unprepare_shlex`. The dead sample inside the `Sbx3ocBuildAction.do` triple-quoted comment was left as-is.
- Fix: sbxold prepare now substitutes `BaseUnprepareConfig.NAME`, so the generated `acs_unprepare` actually unprepares (matches sbx3).
- Feature: `unprepare sbxoc|sbxoldoc|sbx3oc --remove-broken-symlinks` removes acs-owned broken symlinks; without the flag they are still skipped with a warning. Broken symlinks pointing elsewhere raise `FileExistsError`.
- Moved `--unlink-config` from `BaseUnprepareConfig` to `SbxocUnprepareConfig` (and descendants), so `unprepare msboc` no longer accepts it. Name unchanged.

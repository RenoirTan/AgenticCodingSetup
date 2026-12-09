# AGENTS.md

## Current tasks

Behavior-preserving refactor of `acs.py`. No docstrings. Do not change observable behavior (including log messages and emitted `.env` content) except where noted.

### 4. Collapse the three identical argparser loops
- (~578-607). One loop over a list of `(config_list, subparsers, parent)` tuples.

### 5. Unify link/unlink loops and unprepare actions
- Prepare (~912-916) and (~986-990): one `_link_all(common_links, dir_links, pretend)`.
- Unprepare (~1082-1088) and (~1098-1104): one `_unlink_all(...)`.
- `SbxoldocUnprepareAction` and `Sbx3ocUnprepareAction` then differ only by log string and `COMMON_LINKS`; share a base `do()`.

### 7. Small cleanups (each one line)
- (~1040) `if len(dir_links) >= 1` -> `if dir_links`.
- (~1037-1039) build `mount_flags` with `"".join(f"\n    --mount-dir {d} \\" for d in dir_mounts)`.
- (~918-921) delete the no-op `unprepare_shcmd[...] = str(BasePrepareConfig.NAME)` assignment (writes `"prepare"` over `"prepare"`); output stays byte-identical.
- (~731, ~796, ~866, ~1154, ~1182) `shlex.join(map(shlex.quote, cmd))` -> `shlex.join(cmd)`.
  - Caveat: changes the logged command string for args containing spaces (log-only).

## Do NOT change (would alter behavior)

- `dest_path.exists()` in `AcsDirLink.link`/`unlink` (~79, ~95) is false for broken symlinks; fixing it changes behavior.
- sbxold prepare (~918-922) generates an `acs_unprepare` that actually re-runs `prepare`; sbx3 (~992-996) correctly substitutes `"unprepare"`. Separate bug fix, not this refactor.
- `AcsDirLink.parse_dir` (~52-66): different key sets per branch; do not simplify to `zip`.

## Explicitly excluded

- Item 6 (flattening the `to_action` delegation chains) was rejected.

## Completed

- Item 1: tag-lookup block extracted to `_load_build_config(path, tag, label)`, used by both build actions, `_resolve_kit_args`, and `build_sbx3_common`. No-tag case still picks `configs[-1]`.
- Item 2: docker Popen/stream/wait/check block extracted to `_run_build(cmd, what)`, used by both compose builds (`"docker build"`) and both buildx builds (`"docker buildx build"`).
- Item 3: `.env` writer split into generic `_write_env_file(path, build_env, tag, version_key)` plus schema-aware `_write_build_env_from_config(path, build_config, version_key)`, used with `SBXOC_VERSION` / `MBSOC_VERSION`. `DOCKERFILE` is injected into the env dict, so it still precedes the version line (msb ordering changed; semantically irrelevant).

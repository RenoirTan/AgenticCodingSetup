# AGENTS.md

## Current tasks

Behavior-preserving refactor of `acs.py`. No docstrings. Do not change observable behavior (including log messages and emitted `.env` content) except where noted.

### 1. Extract the tag-lookup block (4 copies)
- `SbxoldocBuildAction.do` (~696-709), `MsbocBuildAction.do` (~831-844), `Sbx3ocPrepareAction._resolve_kit_args` (~961-976), `build_sbx3_common` (~1119-1133).
- Helper takes the YAML path and a label so the existing `Bad {path}` / `Could not find {label}:{tag}` messages are unchanged.
- Keep the no-tag behavior: pick `configs[-1]`, not the first.

### 2. Extract the docker Popen/stream/wait/check block (4 copies)
- (~732-741), (~867-876), (~1155-1164), (~1183-1192).
- Parameterize the "No output from …" and `ChildProcessError` strings (`docker build` vs `docker buildx build`).

### 3. Extract the `.env` writer (2 copies)
- `SbxoldocBuildAction.do` (~711-720) and `MsbocBuildAction.do` (~846-855).
- Parameterize the version key (`SBXOC_VERSION` vs `MBSOC_VERSION`).
- A single line order is acceptable; `.env` line order is semantically irrelevant.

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

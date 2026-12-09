# AGENTS.md

## Project

`acs.py` is a single-file CLI that prepares a host and builds images for running
coding agents inside local sandboxes: Docker `sbx` (kits v1/v2 and v3) and
Microsandbox. OpenCode is currently the only harness with a setup in this repo,
but the CLI is not tied to it — the `opencode/` tree holds that harness's kits and
configs. `README.md` explains the motivation and platform quirks;
`opencode/README.md` covers current usage.

## Layout

- `acs.py` — the entire CLI.
- `opencode/sbxold/` — kits v1/v2: `build-args.sbxoc.yaml`, compose file, Dockerfiles, templates.
- `opencode/sbx3/` — kits v3: `build-args.sbx3oc.yaml`; kit source in `kits/sbx3oc-set/`.
- `opencode/msb/` — Microsandbox: `build-args.msboc.yaml`, compose file, Dockerfiles, templates.
- `universal/` — harness-agnostic pieces: `sbx3/` core/ddgs mixins and `config/v2/.agents`, linked to `/home/agent/.agents`.
- `log/` — per-run logs (gitignored).

## Running

```sh
uv run python acs.py --help
uv run python acs.py {build,prepare,unprepare} {sbxoc,sbxoldoc,sbx3oc,msboc} [flags]
```

- `-n/--dry-run` — log actions without touching the filesystem or Docker.
- `-t/--tag` — pick a `configs` entry from the relevant `build-args.*.yaml`; defaults to the last entry.
- `-d/--dir src[:dest[:ro|rw]]` — repeatable additional directory link; one component means `src == dest`.
- `-U/--unlink-config` and `--remove-broken-symlinks` — Docker-sbx `unprepare` only.
- Needs Python >= 3.14 and `pyyaml`. `uv` is the intended runner. Docker / `sbx` / `msb` are only needed for real builds and sandbox creation.

## Code structure

- `*Config` dataclasses: one per `{command, setup}` pair, hold parsed args, and return an action via `to_action()`.
- `*Action` dataclasses: `do()` performs the work; `do_all()` wraps it with `handle_exception` / `do_finally`.
- `CONFIG_MATCHING` maps `command -> setup -> Config`; `_parse_namespace` selects and builds it.
- `_make_argparser()` registers the top-level commands, then per-command setup subparsers, then per-class flags through `add_flags_to`.
- `Base*Config` / `Base*Action` hold shared fields, flags, and behaviour; setup classes override only what differs.

## Conventions

- Dataclasses + Python 3.14 typing; class-level metadata uses `ClassVar` (`NAME`, `HELP`).
- Log through the module `logger`. User-facing shell snippets go through `print_all_std`, which also writes to stderr when stdout is not a TTY.
- Subprocess output is streamed line-by-line into `logger`; build helpers log the command before running it.
- Keep edits behavior-preserving unless the task asks otherwise. No docstrings.
- There is no test suite. Validate with `python -m py_compile acs.py`, `uv run python acs.py --help`, and `-n` dry runs.

## Gotchas

- Do not simplify `AcsDirLink.parse_dir` to a bare `zip`: the 1-part form duplicates `src` into `dest`, and more than 3 parts must raise `ValueError`.
- `AcsDirLink.link` / `unlink` compare resolved paths and refuse to touch anything that is not the expected symlink. Broken symlinks are skipped unless `--remove-broken-symlinks` is passed.
- Symlinks exist because `sbx` cannot remap host mount paths inside the sandbox.
- `build-args.*.yaml` has an ordered `configs` list; tags name both the selected config and the image version.
- `.env` files are generated during build and gitignored; the compose files consume them.
- `--unlink-config` lives on `SbxocUnprepareConfig` and descendants, not on the Microsandbox config.

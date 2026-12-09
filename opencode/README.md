# OpenCode

Setup for OpenCode. Currently, only OpenCode v2 is supported. Previously, OpenCode v1 was supported but then I removed the code for that so...

## Configuration

Your configuration for OpenCode should be stored under `./config/v2/opencode`. If you already have an OpenCode configuration on your host machine, you can simply run:

```bash
cp -r $HOME/.config/opencode ./config/v2/
```

The `.agents` directory is also supported.

```bash
cp -r $HOME/.agents ../universal/config/v2/
```

## `msboc`

This setup targets [Microsandbox](https://microsandbox.dev/). Microsandbox is generally **MUCH** more stable than Docker Sandbox, but lacks a few key features laid out in the root README.md.

```bash
# Build image
./acs.py build msboc

# Prepare host for sandbox
./acs.py prepare msboc -t 2.5.0-1 -d $HOME/example:/home/agent/projects/example

# To assist you to create the sandbox,
# acs will helpfully print out commands you should run
msb create \
    --name opencode-example \
    --replace \
    --cpus 2 \
    --memory 2G \
    --root-disk 4G \
    --net "public,private,host" \
    --mount-dir /path/to/config/v2/opencode:/home/agent/.config/opencode:rw \
    --mount-dir /path/to/config/v2/.agents:/home/agent/.agents:rw \
    --mount-dir $HOME/example:/home/agent/projects/example \
    --workdir /home/agent/projects/example \
    msboc:2.5.0-1

# Stop and remove sandbox
msb stop opencode-example
msb rm opencode-example

# Nothing to tear down when using msboc
```


## `sbxoc`

`sbxoc` is the setup for the latest version of [Docker Sandboxes](https://docs.docker.com/ai/sandboxes/) (`sbx`). Because `sbx` is so unstable, expect the behaviour of this setup to change wildly and unexpectedly. Currently, `sbxoc` is just a shim for the `sbx3oc` setup.

## `sbx3oc`

As of writing (2026-12-09), the agent images used by Docker Sandboxes run on kits v3, which are not backwards-compatible with kits v1 and v2.

```bash
# Build mixins
./acs.py build sbx3oc --build-sbx3-universal

# Prepare host for sandbox
./acs.py prepare sbx3oc -d $HOME/example:/home/agent/projects/example

# To assist you to create the sandbox,
# acs will helpfully print out commands you should run
sbx create sbx/opencode --name opencode-example /home/agent/projects/example /home/agent/sandbox/opencode/config /home/agent/.agents
sbx kit add opencode-example /path/to/opencode/sbx3/kits/sbx3oc-set --kit-arg coreTag=0.2.3 --kit-arg ddgsTag=9.16.1-4

# Stop and remove sandbox
sbx stop opencode-example
sbx rm opencode-example

# Tear down setup on the host
./acs.py unprepare sbx3oc -U -d $HOME/example:/home/agent/projects/example
```

## `sbxoldoc`

This setup was originally meant for kits v1 and then v2. The images for OpenCode have been superseded by kits v3. Do not use this setup.

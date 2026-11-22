# AgenticCodingSetup

This repository stores my configs and scripts for agentic coding or vibe coding however you want to call it.

Currently, only docker sbx (kits v3) and microsandbox are supported. Due to how new these local sandboxing technologies are, they are quite unstable (looking at you Docker >:().

## Docker SBX

Due to sbx's current instability (I have had to rewrite ./acs.py several times over a month), some things may not work even a week from now.

You will notice an `sbx3` and maybe an `sbx` version for each agent. This is because of the change from sbx kits v1/v2 to kits v3. v3 is not backwards compatible with v1/v2, so I had to separate out both configs. You should only use sbx3oc.

### sbx3oc

#### Build

Note that we are using the `sbx3` universal setup which contains mixins that are common to all agents.

```bash
./acs.py build sbx3 -t 0.2.1
```

#### Preparation

```bash
./acs.py prepare sbx3oc -d $HOME/project:/home/agent/project
```

#### Usage

```bash
sbx create sbx/opencode:2.3.0 --kit /path/to/ACS/opencode/sbx3/kits/sbx3oc-set --kit-arg coreTag=0.2.1 --kit-arg ddgsTag=9.16.1-4 /home/agent/project
```

### sbxoc

```bash
./acs.py prepare sbxoc --dir $HOME/project:/tmp/project
```

```bash
./acs.py build sbxoc --tag 1.18.10-1 # runs: docker build -t custom-opencode:latest ./opencode/sbx/
docker image save custom-opencode:latest -o ./opencode/sbx/templates/custom-opencode.tar
sbx template load ./opencode/sbx/templates/custom-opencode.tar
sbx create --template custom-opencode:latest opencode
```

## Microsandbox

Microsandbox feels more like you typical docker workload where you mount some directories and create a container based on an image. However, it is lacking quite a lot of features that are quite important.

1. Update port forwarding rules live (while machine is running). As of 0.7.9, microsandbox allows modification of ports, but this requires the sandbox to be restarted (although not recreated).
2. Cannot update network egress rules at all. You must allow all destinations beforehand.

### OpenCode

#### Build

```bash
./acs.py build msboc -t 2.3.2-1

# Import the image to microsandbox.
# Follow the instructions at the end of ./acs.py build.
docker image save [IMAGE] -o ./[IMAGE].tar
msb load --input ./[IMAGE].tar
```

#### Usage

```bash
./acs.py prepare msboc --dir $HOME/project
```

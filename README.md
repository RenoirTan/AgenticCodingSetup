# AgenticCodingSetup

This repository stores my configs and scripts for agentic coding or vibe coding however you want to call it.

Currently, only docker sbx (kits v3) and microsandbox are supported. Due to how new these local sandboxing technologies are, they are quite unstable (especially Docker).

## Agents

Currently, only [OpenCode](https://opencode.ai) is supported. Take a look at the `./opencode` directory for a usage notes.

## [Docker Sandboxes](https://docs.docker.com/ai/sandboxes/)

Due to sbx's current instability (I have had to rewrite ./acs.py several times over a month), some things may not work even a week from now.

It has utterly insane quirks like:

1. Cannot mount host directories to a different path inside the sandbox.
    1. For example, `/home/user/project` on the host can only be mounted to `/home/user/project` in the sandbox. In order to "mount" to a different location, I had to resort to creating symlinks to the intended directory `/home/agent/projects/project -> /home/user/project`. This is the implementation in `acs`.
2. In order to add mixin kits to an existing sandbox, the sandbox's name must be completely lowercase.

In order to maintain your sanity, please use the sandboxing solutions below.

Also, it is [*proprietary*](https://github.com/docker/sbx-releases).

Example of point 2:

```
$ sbx kit add opencode-Website /path/to/opencode/sbx3/kits/sbx3oc-set
error: recreate sandbox: swap-image: commit original container: commit original container b9ab96fe35cf879c6f980c22530f466a2cb1033d66a188e60e6a269eecaf8201: invalid reference format: repository name (sandboxes-swap/opencode-Website) must be lowercase

$ sbx kit add opencode-website /path/to/opencode/sbx3/kits/sbx3oc-set
error: sandbox 'opencode-website' not found
```


## [Microsandbox](https://microsandbox.dev/)

Microsandbox feels more like your typical docker workload where you mount some directories and create a container based on an image. However, it is lacking quite a lot of features that are quite important.

1. Update port forwarding rules live (while machine is running). As of 0.7.9, microsandbox allows modification of ports, but this requires the sandbox to be restarted (although not recreated).
2. Cannot update network egress rules at all. You must allow all destinations beforehand.

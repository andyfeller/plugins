# Manual test harness - <PR or feature>

This harness verifies <one-paragraph description of the changed behavior and
the regression or risk it is designed to expose>.

## Quick start

```bash
cd ~/Documents/testing/<harness>

./run-scenario.sh launch
./run-scenario.sh list
./run-scenario.sh steps <scenario>
./run-scenario.sh run <scenario> --build
./run-scenario.sh verify <scenario>
```

Interactive runs print a sectioned scenario card with numbered action steps,
then wait for Enter before any helper process or product starts.

After confirmation, `run` and `launch` automatically install missing or stale
project and harness dependencies before building or launching. No separate
package-install command is needed. The launch summary identifies planned
downloads and builds; cancellation performs neither.

`launch` starts the selected development build without a scenario or required
options, so it can be run directly from this harness directory instead of
changing to the source checkout. It uses fresh scenario-free isolated state
beneath `.work/runs/launch/`. It reuses an existing compatible build or creates
one when missing; use `launch --build` to force a fresh build.

## Scenarios

| Scenario | What it proves | Verification |
| --- | --- | --- |
| `01-...` | <single behavior claim> | <durable oracle plus manual check> |

## Requirements

- <source checkout requirement>
- <platform requirement>
- <host runtime, package manager, or system prerequisite that cannot be
  bootstrapped locally, if any>
- <authentication or private-registry access requirement, if any; never include
  credential values>

The runner installs <project/helper packages> using <declared package manager
and reproducible install command>. Dependencies live in <owned environment
beneath .work/builds/> and are reused while manifests, lockfiles, toolchain,
and platform remain compatible. The first run requires <network access or
offline package source>. On installation failure, the runner stops before
launch; fix the reported access or host prerequisite and rerun the same command.

Use `--runtime /path/to/checkout` to select another checkout. Use `--copilot`
only when an installed-version baseline is meaningful.

## What to observe

`run` prints each exact action as an ordered step, followed by the expected
result, failure signature, and durable verification. It then waits for explicit
confirmation before launching the product. After exiting, `verify` checks
<files/logs/traffic/processes/schema>. The remaining manual check is <specific
unavoidable visual or interaction judgment>.

## Safety and cleanup

- Generated state lives beneath `.work/`.
- Scenario-free development launches use separate workspaces beneath
  `.work/runs/launch/`; they never run in the authored harness directory.
- Real user settings and project files are not modified.
- Read-only commands do not mutate machine or harness state.
- Dependency installation never changes the source checkout or global packages.
- Read-only commands never install or download dependencies. If `verify` needs
  an environment that has not been prepared, it exits nonzero with the runner
  command needed to prepare it.
- `clean` previews its target.
- `clean --run` removes generated runs, including scenario-free launch state,
  preserves reusable builds and dependency environments, and restores any
  explicitly documented global files.

```bash
./run-scenario.sh clean
./run-scenario.sh clean --run
```

## How it works

Keep this section short. Explain only the isolation, mock/probe, or delivery
mechanism an operator needs to understand when diagnosing a result.

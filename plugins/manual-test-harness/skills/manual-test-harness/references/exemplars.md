# Harness archetypes

Earlier harnesses fell into a few recurring shapes. Match the task to the closest archetype, then reuse its lesson rather than its code. If the user already has harnesses beneath `~/Documents/testing/`, inspect only the one or two whose complexity matches the task.

| Need | Archetype | Reuse the lesson, not necessarily the code |
| --- | --- | --- |
| Small focused regression | A few isolated command-driven cases | Minimal commands, exact prompts, isolated workspaces, explicit control case |
| Interactive UI plus post-run inspection | A settings or configuration screen | Action/Expected/Verify cards, `inspect`, mixed interactive and automated scenarios |
| Durable lifecycle verification | Enabling or disabling a feature while work is running | Sentinels, PID ownership, PASS/FAIL/SKIP, automatic verification after exit |
| Multi-source composition | Settings merged from several sources | Asymmetric inputs, `--swap` metamorphic test, installed CLI A/B control |
| Complex managed policy, proxy, or secret behavior | Administrator-managed policy delivered through a proxy | Source inspection, backup/restore, readiness checks, traffic baselines, assertions |
| Visual terminal behavior | Link or text styling in terminal output | Fixed terminal expectations, local offline provider, precise visual checks |
| Long interactive workflow | A multi-step list or sorting interaction | Separate card headings, declarative `ACTION_1`, `ACTION_2`, ... steps, and a scenario-free `launch` command |
| Declarative early-generation structure | A command that adds a resource to a workspace | Scenario metadata, fresh fixture copies, concise briefing |
| Unsupported-host and recovery behavior | Detecting host support before enabling a feature | Deterministic environment seam and persisted-state verification |

## Patterns to preserve

- `scenario.conf` or equivalent metadata rendered by `list`, `steps`, and `run`.
- `.work/` isolation and fixture copying.
- `--runtime`, `--build`, and `--copilot` where useful.
- A zero-argument `launch` subcommand for starting the development build from
  the harness directory without scenario fixtures.
- Shared automatic dependency preparation for `run` and `launch`, using
  reproducible installs in reusable harness-owned environments.
- Exact operator cards rather than broad prose.
- Separate card sections with ordered action steps.
- Deterministic mocks and probes.
- Explicit safety boundaries and cleanup behavior.

## Patterns to improve rather than copy

- A `verify` command that only reprints prose.
- Unconditional `rm -rf` cleanup without an explicit execution flag.
- Reusing checked-in scenario directories as live application state.
- Large scripts whose complexity is unrelated to the behavior under test.
- Broad process termination by name.
- Duplicate scenario instructions in README, notes, and shell `case` blocks.
- Assuming an existing build is fresh without an explicit rebuild path.
- Asking the tester to install project or helper packages manually.
- Checking only that a dependency directory exists, or installing packages
  globally or into the user's source checkout.
- Treating missing environmental evidence as a product pass.

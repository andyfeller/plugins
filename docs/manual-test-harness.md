# Manual test harness

Make a pull request easy for another person to exercise safely. This plugin creates a runner, controlled inputs, scenario cards, evidence checks, and cleanup. It automates setup and durable assertions so the tester can focus on behavior that needs human judgment.

## Example: settings should survive malformed input

> Create a manual test harness for this pull request. Cover a valid settings update, malformed input, and persistence after restart. Use isolated application state, check the saved file automatically, and tell me exactly which visible behavior I need to judge.

The following previews are illustrative output for a fictional settings application. They are not screenshots of an executed harness, and the example scenario names are not commands installed by this plugin. A real harness is generated for the repository and change you provide.

![Illustrative command walkthrough: list scenarios, inspect steps, confirm launch, run verification, and preview cleanup.](examples/figures/harness-commands.png)

## What gets created

A focused harness typically looks like this:

```text
<harness>/
├── README.md
├── .gitignore
├── run-scenario.sh
├── fixtures/
├── scenarios/
│   ├── 01-valid-update/scenario.conf
│   ├── 02-invalid-input/scenario.conf
│   └── 03-restart/scenario.conf
└── .work/                         Generated state, not authored fixtures
    ├── builds/                   Reusable builds
    └── runs/                     Isolated application state and evidence
```

Personal harnesses normally live under `~/Documents/testing/`. More complex changes may need probes, local mock servers, or before-and-after controls; a small change should not require a large test framework.

## Commands you can expect

Run these from the generated harness directory, not this plugin repository:

| Command | What it does |
| --- | --- |
| `./run-scenario.sh help` | Show commands, options, requirements, and side effects. |
| `./run-scenario.sh list` | List the available scenarios. |
| `./run-scenario.sh steps <scenario>` | Print the complete run card without launching or creating state. |
| `./run-scenario.sh run <scenario>` | Prepare isolated state, print the card, wait for confirmation, and launch the product. |
| `./run-scenario.sh launch` | Start the development build without a scenario, in separate disposable state. Reuse a compatible build or build if needed. |
| `./run-scenario.sh verify <scenario>` | Assert durable evidence; report `PASS`, `FAIL`, or `SKIP` with a reason. |
| `./run-scenario.sh inspect <scenario>` | Print focused evidence for diagnosis. |
| `./run-scenario.sh clean` | Preview cleanup without removing anything. |
| `./run-scenario.sh clean --run` | Remove generated runs while preserving reusable builds. |
| `./run-scenario.sh clean --builds --run` | Explicitly include builds in cleanup. Preview with `clean --builds` first. |

Use `--build` when a fresh build is needed, `--runtime <path>` to select a checkout, and `--copilot` for an installed-version comparison when that comparison is meaningful. Product arguments go after `--`. Non-interactive launches require an explicit opt-in such as `--yes`; redirected input does not bypass confirmation.

## Dependency setup is automatic

`run` and `launch` install missing or stale project and helper dependencies after confirmation, before building or starting dependent processes. The runner uses the repository's declared package manager and lockfiles, keeps installations in harness-owned environments beneath `.work/builds/`, and reuses compatible dependencies on later runs. You should not need to run package-install commands separately or change your source checkout.

The launch summary discloses downloads and builds. Cancellation and read-only commands never install packages. Installation failures stop execution with a clear error and a runner command to retry. Requirements distinguish packages the harness installs from host tools, authentication, and private-registry access you must provide; global installation or privileged setup requires explicit approval.

## A scenario card tells the tester what matters

![Illustrative scenario card with purpose, preconditions, four numbered actions, expected visible behavior, a failure signature, durable verification, and recovery information.](examples/figures/harness-scenario.png)

The expected result and failure signature must differ: "the application opens" is not enough to prove a settings fix. In this example, a tester judges the error message, while a verifier checks that the saved file still contains the original preferences.

## Safety and limits

The plugin checks source freshness before deriving scenarios. Runs use copied fixtures and isolated application state beneath `.work/`, not your real settings. Cleanup previews its targets, and ordinary cleanup preserves reusable builds and dependency environments.

The harness is not a substitute for unit or end-to-end tests, and a plumbing check is not a passed product scenario. Platform dependencies, credentials, privileged setup, and any unavoidable manual checks must be documented. Machine-global changes need explicit approval and backup/restore behavior.

After [installing the plugin](../README.md#install), ask for a harness against a specific pull request or your current change. See the [skill instructions](../plugins/manual-test-harness/skills/manual-test-harness/SKILL.md) for the full command and safety contract.

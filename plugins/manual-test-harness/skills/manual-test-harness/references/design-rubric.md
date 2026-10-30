# Manual Harness Design Rubric

Use this rubric while deciding what to build. It is a selection tool, not a
requirement to include every category.

## Scenario dimensions

| Dimension | Include when | Strong form |
| --- | --- | --- |
| Primary workflow | Always | Exact user action against the real product |
| Negative/denied path | Failure handling changed | Denial is visible and leaves no unintended state |
| Default or missing input | Defaults changed or configuration is optional | Compare omitted, false, and explicit values where they differ |
| Malformed/partial input | Parsing, migration, or schema behavior changed | Preserve valid siblings while rejecting the bad fragment |
| Precedence/composition | Multiple settings or policy sources interact | Inputs are asymmetric so replace and compose produce different results |
| Persistence | Save, migration, or settings shape changed | Inspect the exact post-save file and restart behavior |
| Lifecycle/timing | Startup, refresh, queueing, or live transition changed | Use counters, sentinels, or held processes rather than timing guesses |
| Recovery | Users can enter a bad or unsupported state | Prove the documented recovery action persists |
| Security/secrets | Credentials, paths, URLs, or privileged state are involved | Assert secrets are absent from output, logs, and plain-text settings |
| SDK/noninteractive | The PR changes shared contracts or prompt mode | Probe the actual generated schema or public API |
| Visual/interaction | Rendering, focus, navigation, or terminal behavior changed | Pin terminal/environment inputs and state exact visual criteria |
| Compatibility control | A released version exhibits the regression | Run installed and branch builds in separate workspaces |
| Metamorphic control | Behavior should be invariant to ordering or equivalent inputs | Swap channels/order and require identical results |

## Selection rules

1. Start with the behavior explicitly promised by the PR.
2. Add the path most likely to regress because of the implementation.
3. Add a control that would expose an overbroad fix.
4. Add malformed, lifecycle, persistence, or precedence cases only when the
   changed code owns those semantics.
5. Remove any scenario whose proof is already fully contained in another.

A typical focused harness has three to six scenarios. More scenarios are
reasonable for a policy matrix or multi-source integration, but scenario count
is not a quality metric.

## Discrimination test

For each scenario, fill in:

```text
New behavior:
Old/broken behavior:
Observable difference:
Durable evidence:
```

Reject the scenario if the observable difference depends on model wording,
network luck, an arbitrary timeout, or an operator inferring success from the
absence of an error.

## Oracle hierarchy

Prefer evidence higher in this list:

1. Structured API/schema/probe result.
2. Exact file state.
3. Deterministic marker or counter.
4. Process identity/lifecycle.
5. Network request/traffic log.
6. Structured application log/event.
7. Terminal text.
8. Human visual judgment.

The bottom two remain essential for UI work, but pair them with higher-level
evidence whenever the feature also changes state.

## Good verification

```text
PASS feature.enabled=true
PASS 2 distinct helper-server startup generations
PASS held process terminated before release
SKIP helper-server startup counter: server blocked by policy in this environment
```

Good failures include expected and actual values:

```text
FAIL expected feature.enabled=false, found true
FAIL expected no CONNECT traffic on the loopback proxy, found 2 scenario requests
```

Avoid:

```text
Looks good
Verify that the dialog behaved correctly
PASS if the output seems right
```

## Run-card quality

A tester should be able to read the card once and act without returning to the
README:

```text
01-enable-immediate
Enable while a shell tool is held

Purpose
  Prove the slash command executes immediately rather than queueing.

Preconditions
  The feature starts disabled, and the fixture shell is visibly running.

Actions
  1. Enter /<feature> enable with plain Enter.

  2. Wait for the command to finish.

  3. Exit the CLI.

Expected visible behavior
  No "Queued (1)" appears. The shell is terminated, and enable succeeds.

Failure signature
  The command queues until the held shell exits.

Durable verification
  settings=true, hold-completed absent, replacement startup recorded.

Workspace and recovery
  .../.work/runs/01-enable-immediate/runtime
  Cleanup: ./run-scenario.sh clean --run
```

Use separate section headings, indentation, and blank lines rather than dense
`Label: value` rows. Actions are always an ordered list, including single-step
scenarios. Give each action, wait, observation, and exit its own item. Use exact
prompts and paths. Avoid "try something like" when a deterministic command can
be supplied.

## Complexity checks

Before adding machinery, ask:

- Can a fixture file replace a mock service?
- Can a local loopback server replace a real remote dependency?
- Can a deterministic environment seam replace host-specific setup?
- Can one shared helper replace per-scenario scripts?
- Can a focused Node/TypeScript probe verify the runtime contract directly?
- Is a machine-global write truly required for the delivery path under test?

If a test needs a real managed channel, credential store, or proxy, keep that
complexity but make every source inspectable before mutation.

## Safety review

Before finishing, confirm:

- [ ] Real user settings are not copied or modified.
- [ ] Secret values cannot appear in terminal output, logs, assertions, or
      fixtures.
- [ ] Generated state is under a resolved `.work/`.
- [ ] Read-only commands are actually read-only.
- [ ] `run` and `launch` install required project and helper dependencies
      automatically after confirmation, without manual package-install steps.
- [ ] Installs honor declared toolchains and lockfiles, stay in owned
      environments, and never modify the user's checkout or global packages.
- [ ] Compatible dependencies are reused; missing packages or changed
      dependency inputs invalidate reuse.
- [ ] Setup failures stop dependent processes with nonzero exits and actionable,
      credential-safe diagnostics.
- [ ] Cleanup is dry-run by default.
- [ ] Ordinary cleanup preserves reusable dependency environments and builds.
- [ ] Recursive deletion targets one known harness directory.
- [ ] Only harness-owned PIDs are stopped.
- [ ] Global files are backed up and restored.
- [ ] Privileged changes are announced before execution.
- [ ] Baseline and branch runs cannot overwrite one another.

## Documentation review

- [ ] Quick start is the first operational section.
- [ ] Scenario matrix states what each case proves.
- [ ] Requirements distinguish host/authentication prerequisites from
      automatically installed dependencies and disclose first-run downloads.
- [ ] Manual observations are explicit.
- [ ] Every run card has separate sections and ordered action steps.
- [ ] Durable verification is explained.
- [ ] Cleanup and recovery are unambiguous.
- [ ] Scenario details are not duplicated across several documents.

---
name: manual-test-harness
description: Create or update safe, isolated manual testing harnesses for pull requests. Use when building PR runbooks, interactive CLI test scenarios, regression reproductions, durable verification probes, before-and-after controls, or harnesses under ~/Documents/testing.
user-invocable: true
---

# Manual Test Harness

Create or update a working manual test harness that makes a pull request's
behavior easy to exercise, hard to misinterpret, and safe to clean up.

The harness is a small test system, not merely a document. Automate setup,
dependency installation, isolation, evidence collection, verification, and
cleanup. Leave only the judgment that genuinely requires a human - usually
visual appearance, terminal interaction, timing, or usability.

Invoking this skill is the request to implement the harness. Do not stop at a
plan and do not ask about routine design choices. Ask only when a wrong
assumption could mutate machine-global state irreversibly or waste substantial
effort.

## Defaults

- Treat the current repository and branch as the code under test unless the
  user supplies a checkout, PR, or branch.
- Before reading the change or editing a harness, fetch the relevant remote and
  prove that the checkout contains the latest remote PR head or upstream
  commit. Do not design a harness from stale source.
- Resolve PR context with `gh pr view` when possible. Read the title, body,
  changed files, diff, relevant tests, and code paths before choosing scenarios.
- Put personal harnesses beneath `~/Documents/testing/`.
- Prefer an existing harness directory whose name starts with the PR number. For
  a new harness, use `<pr-number>-<short-kebab-title>`; without a PR number, use
  a concise branch or feature slug.
- Ignore generated `.work/` contents while learning the harness design. Treat
  authored scripts, scenario definitions, fixtures, probes, and documentation
  as the source of truth.
- Preserve an existing harness's useful command interface and user-authored
  behavior when updating it. Make surgical improvements rather than replacing
  it wholesale.

Read [references/exemplars.md](references/exemplars.md) and match the task to
the one or two archetypes whose complexity fits it. Do not copy a large harness
when a small one will prove the change.

## Workflow

### 1. Synchronize the source under test

Do this before reading the PR diff, deriving scenarios, or editing an existing
harness:

1. Resolve the exact checkout under test and confirm it is a Git worktree.
2. Resolve the authoritative remote commit:
   - for a pull request, use `gh pr view` to get the current head repository,
     branch, and head commit;
   - otherwise, use the branch's configured upstream;
   - if neither exists, state that freshness cannot be proven and ask the user
     only when continuing could waste substantial testing effort.
3. Fetch the relevant remote branch. A previous local remote-tracking ref is not
   evidence that the checkout is current.
4. Inspect the worktree status and compare `HEAD` with the freshly fetched
   commit:
   - if the remote commit is already an ancestor of `HEAD`, continue; local
     commits may be ahead of the remote;
   - if the checkout is clean and can be updated with a fast-forward only,
     fast-forward it;
   - if the checkout is dirty, diverged, detached at another commit, or would
     require a merge, rebase, reset, stash, or force operation, do not mutate it
     automatically. Stop and use the structured user prompt to choose how to
     synchronize it.
5. Record the resolved source path, branch or PR, and remote head commit used
   for the analysis.

Never use destructive Git commands to make the checkout match the remote.
Never silently switch the code under test to another checkout. After
synchronizing, refresh the PR metadata and diff because the fetched head may
have changed what the harness needs to cover.

### 2. Derive testable claims from the change

Understand the PR before writing the runner:

1. Identify the user-visible or externally observable behavior that changed.
2. Identify the old or broken behavior the PR is intended to replace.
3. Trace configuration, persistence, lifecycle, policy, provider, SDK, CLI, and
   UI surfaces touched by the change.
4. Find deterministic seams already present in the codebase: environment
   overrides, mock endpoints, local providers, stubs, fixture servers, generated
   schemas, logs, event streams, or runtime probes.
5. Separate behavior already proven by unit/E2E tests from behavior that needs
   end-to-end human confirmation.

For every candidate scenario, be able to state:

| Field | Question |
| --- | --- |
| Claim | What single behavior does this scenario prove? |
| Setup | What controlled inputs create the condition? |
| Action | What ordered sequence of exact commands, prompts, keypresses, or UI actions occurs? |
| Expected | What should the tester observe? |
| Failure signature | What would the old or broken implementation do instead? |
| Evidence | What durable state can confirm the result after the UI exits? |

If the failure signature is indistinguishable from success, redesign the
scenario.

### 3. Select the smallest discriminating scenario set

Use [references/design-rubric.md](references/design-rubric.md) to choose only
relevant scenarios. Favor a compact behavior matrix over exhaustive
combinations.

Strong scenario sets commonly include:

- the primary happy path;
- the highest-risk negative or denied path;
- a default, missing, malformed, or partial-input case;
- a precedence, persistence, lifecycle, or recovery case when the PR changes
  those semantics;
- a control that fails on the old implementation.

Use stronger controls when they materially increase confidence:

- `--copilot` or another installed-version A/B baseline;
- swapped input order to prove composition is order-independent;
- a no-policy or no-feature control;
- an explicit caller-requested restriction proving the fix is not overbroad;
- a second invocation proving persisted state or restart behavior.

Do not create scenarios merely to cover every branch. Each scenario must prove a
meaningful claim that another scenario does not already establish.

### 4. Choose an appropriate harness tier

Start with the lowest tier that can prove the PR:

| Tier | Use when | Typical shape |
| --- | --- | --- |
| Focused | A few isolated interactive or command-driven cases | `README.md`, `run-scenario.sh`, scenario metadata, fixtures |
| Evidence-driven | Behavior leaves inspectable files, logs, processes, events, or API output | Add `verify`, `inspect`, probes, sentinels, explicit PASS/FAIL |
| Orchestrated | The test needs mocks, proxies, multiple policy sources, credentials, privileged files, or long-lived processes | Add source inspection, backup/restore, readiness checks, run metadata, machine assertions |

Complexity is justified only by the system under test. Keep a three-scenario
regression harness near the focused tier.

### 5. Use a consistent command contract

Unless the feature requires something different, implement:

```text
list
steps <scenario>
run <scenario>
launch
verify <scenario>
inspect <scenario>
clean
clean --run
clean --builds --run
help
```

Requirements:

- `list`, `steps`, `verify`, and source-inspection commands are read-only unless
  `verify` explicitly runs a documented automated check in isolated state.
- `steps` prints a concise, operator-first run card without creating files. Use
  the required layout in "Write operator-first documentation"; do not compress
  the card into inline `Label: value` rows.
- `run` prepares isolated state and launches the real product.
- `launch` starts the selected development build without a scenario, scenario
  fixtures, or required options. `./run-scenario.sh launch` must work from the
  harness directory so the operator never needs to change to the source
  checkout merely to start the development build. It uses a fresh,
  scenario-free isolated application home and disposable working directory
  beneath `.work/runs/launch/`; it is a convenience launch, not a scenario
  result.
- `launch` defaults to the development runtime, reuses a compatible existing
  build, and creates the build with the repository's normal build command when
  none exists. Both `run` and `launch` automatically install missing or stale
  dependencies before building or starting anything that needs them.
  `--build` forces a fresh build. Accept the same optional
  `--runtime`, `--copilot`, `--yes`, and `-- <product args>` controls as `run`,
  but require none of them for the normal development launch.
- Interactive `run` must print the complete run card and then block before
  starting helper processes or the product until the operator deliberately
  confirms. For normal local harnesses, prefer the familiar prompt "Press Enter
  to launch; type anything to cancel" rather than requiring a magic word.
- Interactive `launch` must print a concise summary of the selected build,
  isolated state, working directory, and retained evidence, then use the same
  deliberate confirmation gate as `run`. Both summaries must disclose planned
  dependency installation, downloads, and builds. Perform that setup only after
  confirmation or explicit `--yes`, before starting helpers or the product.
- EOF, an explicit cancellation response, or an interrupt must cancel without
  launching anything and remove state created solely for that aborted run.
  Non-interactive callers must use a conspicuous opt-in such as `--yes`; never
  bypass the gate merely because stdin is not a terminal.
- `verify` performs every possible durable assertion. It must not print `PASS`
  when it only restates manual instructions.
- `inspect` prints focused post-run evidence, not every generated file.
- `clean` is a dry run. Destructive cleanup requires `clean --run`.
- `clean --run` removes completed run evidence and transient scenario state,
  but **must preserve reusable builds and detached build worktrees**. A normal
  cleanup must not force every later `run` to rebuild.
- Removing builds requires a separate, conspicuous opt-in such as
  `clean --builds --run` (or an equivalently explicit command). Its dry-run
  preview must identify both the build cache and any detached worktrees it will
  remove.
- Support `--runtime <path>` or the repository's equivalent.
- Support `--build` when a fresh build can be required.
- Support `--copilot` or an equivalent baseline when old-versus-new behavior is
  useful and reliable.
- Forward product arguments only after `--`.
- Implement self-contained `usage()` output describing commands, options,
  environment variables, side effects, and examples.

Add specialized commands such as `status`, `watch`, `release`, `explain`,
`inject`, `server`, or `flat` only when they serve a real operator need.

#### Bootstrap dependencies automatically

The normal quick start must work without asking the tester to run a package
manager, create a virtual environment, or install helper packages manually.
An optional `setup` command may expose the same preparation, but `run` and
`launch` must call it automatically when needed.

- Inspect the selected checkout's manifests, lockfiles, runtime constraints,
  package-manager configuration, and existing setup scripts. Use its declared
  package manager and normal reproducible install command, including required
  build-time dependencies. Honor lockfiles without rewriting them; do not
  substitute a different package manager or resolve arbitrary latest versions.
- Install harness-only dependencies for mocks, probes, and verification in a
  harness-owned environment. Declare and pin them in authored dependency files,
  with lockfiles where supported; do not rely on globally installed packages
  or packages left over from the author's machine.
- Keep installed dependencies and environments beneath `.work/builds/` so
  ordinary cleanup preserves them. When source dependencies must be installed
  beside the source, use a harness-owned build checkout there; do not install
  into the user's source checkout or change its manifests and lockfiles.
- Share preparation between `run` and `launch`. Reuse compatible installations,
  and reinstall when manifests, lockfiles, runtime or package-manager versions,
  or platform requirements change. Check required packages and executables,
  not just the existence of an environment directory or success marker.
  Mark an installation reusable only after the install and checks succeed.
- Prepare only what the selected execution path needs. A standalone existing
  build or installed baseline must not trigger an unrelated source dependency
  install. `verify` may use an environment prepared by `run`, but must not
  silently install packages; if required dependencies are unavailable, exit
  nonzero with the exact runner command that prepares them.
- Distinguish automatic project/helper packages from host prerequisites such as
  a supported runtime, package manager, compiler, or system library. Use a
  repository-supported local bootstrap when available. Otherwise, report the
  missing prerequisite and actionable recovery before installing anything.
  Never use `sudo`, global package installation, or host configuration changes
  without explicit approval. Credentials and private-registry access remain
  external prerequisites; never copy or print secrets to make installation work.
- Report installation progress and failures without exposing credentials. On
  network, registry, permission, or install failures, exit nonzero before any
  dependent build, helper, or product starts. State what failed and how to retry
  through the runner; do not fall back to an incompatible environment or leave
  manual dependency installation as the normal recovery path.
- Keep `help`, `list`, `steps`, `inspect`, source inspection, and cleanup
  previews free of dependency installation, downloads, and build side effects.

### 6. Make scenarios declarative

Prefer:

```text
<harness>/
|-- .gitignore
|-- README.md
|-- run-scenario.sh
|-- fixtures/
|-- scenarios/
|   `-- 01-descriptive-name/
|       |-- scenario.conf
|       |-- home/                 # optional
|       |-- repo/                 # optional overlay
|       |-- assertions.json       # optional
|       `-- verify.*              # optional focused probe
`-- helpers or probes             # only when shared
```

Use [templates/scenario.conf](templates/scenario.conf) as a field guide, not a
mandatory schema. Keep scenario metadata static and reviewable. A sourced
`scenario.conf` is executable shell: allow only simple assignments, never paste
unescaped PR text into it, and prefer JSON metadata if values come from an
untrusted source.

Represent interactive instructions as contiguous `ACTION_1`, `ACTION_2`, ...
fields, with one operator action per field. Use an optional
`ACTION_<n>_COMMAND` field when an exact command or prompt should appear on its
own indented line. Do not put a multi-step sequence into one `ACTION` sentence.
When updating an older harness, a runner may retain `ACTION` as a compatibility
fallback, but all new or rewritten scenarios must use numbered fields.

The shared card renderer must enumerate from `ACTION_1` through the first
missing numbered field, print a blank line between items, and print any matching
`ACTION_<n>_COMMAND` unchanged on the next indented line. Treat a missing
`ACTION_1` as invalid in a new harness. Do not impose an arbitrary maximum that
can silently omit authored steps.

Keep shared mechanics in the runner and behavior-specific inputs in scenario
directories. Avoid large scenario `case` statements when data can express the
difference.

### 7. Isolate every run

- Put generated state beneath the harness's `.work/`.
- Copy fixtures before launch; never let the product mutate checked-in fixtures.
- Use a throwaway repository when Git behavior matters.
- Use an isolated `COPILOT_HOME` or equivalent application state directory.
- Do not copy the user's real settings. Copy only the minimum account-selection
  configuration when authentication requires it, and document that choice.
- Never copy or print tokens, passwords, Keychain contents, credential files, or
  secret-store values.
- Prefer loopback mocks, offline providers, credential-safe stubs, deterministic
  environment overrides, and non-routable domains.
- Keep runtime and installed-baseline workspaces separate.
- Keep scenario-free `launch` workspaces separate from scenario evidence and
  from earlier launches. Do not run the product directly in the authored
  harness directory.
- Prefer refusing to overwrite existing evidence. If repeated runs need reset
  behavior, make it explicit and narrowly scoped.

For every run, record the tested source path and commit. For complex runs, also
record the mode, platform, authoritative remote commit, and important
environment assumptions in a small metadata file.

### 8. Design verification before writing instructions

Use the strongest available oracle:

1. Exact persisted state or generated schema output.
2. Filesystem sentinels and content.
3. Process lifecycle and distinct PIDs.
4. Mock-server, proxy, or API traffic.
5. Structured logs or event records.
6. Product terminal output.
7. Human visual or interaction judgment.

Combine manual and machine oracles when appropriate. For example, a tester may
confirm a dialog is locked while `verify` confirms the persisted file and proxy
traffic.

Verification output must:

- use explicit `PASS`, `FAIL`, or `SKIP: <reason>`;
- report expected and actual values on failure;
- exit nonzero for machine-verifiable failures;
- distinguish an environmental skip from a product pass;
- avoid leaking secrets while inspecting logs and files;
- leave enough evidence for another person to audit the conclusion.

Convert transient behavior into durable evidence whenever possible. Examples
include startup counters, marker files, release sentinels, captured stdout and
stderr, before/after settings, traffic baselines, and generated policy snapshots.

### 9. Make execution safe by default

- Start shell runners with `set -euo pipefail`.
- Resolve paths from the runner's own directory.
- Validate scenario names, required files, runtime paths, host prerequisites,
  ports, and platform requirements before mutation. After confirmation,
  bootstrap dependencies and validate the resulting environment and build
  outputs before starting dependent helpers or the product.
- For servers and proxies, use readiness checks and traps that stop only PIDs
  started by the harness.
- Never use broad process termination by name.
- Before terminating a recorded process, prove it belongs to the harness using
  its PID, command line, working directory, or a similarly strong identifier.
- Restrict recursive deletion to the resolved harness `.work/` path.
- Never combine recursive deletion with wildcards or unresolved variables.
- Keep reusable builds separate from per-run evidence, normally under
  `.work/builds/` and `.work/runs/`. `clean --run` may delete the latter but
  must not delete the former.
- Delete cached builds or detached build worktrees only when the operator
  explicitly requests build cleanup in addition to destructive execution, for
  example `clean --builds --run`.
- Machine-global files require explicit paths, backup-before-write,
  restore-on-clean semantics, and a conspicuous warning before mutation.
- Do not run privileged or machine-global scenarios while creating the harness
  unless the user explicitly asks to execute them.
- `clean --run` must restore pre-existing global state rather than merely delete
  it.

### 10. Write operator-first documentation

Use [templates/README.md](templates/README.md) as the default outline.

The README should normally contain:

1. One paragraph explaining what the harness proves.
2. A copyable quick start.
3. The scenario-free `./run-scenario.sh launch` development shortcut.
4. A compact scenario matrix.
5. Requirements and platform limitations.
6. Verification/oracle guidance.
7. Safety and cleanup behavior.

Keep the tester's next action prominent. Put detailed mechanics under
`explain`, `inspect`, or a short "How it works" section rather than dumping them
before the run instructions.

Separate host prerequisites and authentication from dependencies installed
automatically by the runner. Explain first-run downloads, installation locations,
reuse, and retry behavior. Do not put manual package installation in the quick
start, scenario actions, or ordinary preconditions when the harness can do it.

Create `SETUP.md` only when privileged or external setup is genuinely
substantial. Create `TESTING_NOTES.md` only for important sharp edges that would
make the README unwieldy. Avoid documentation sprawl and duplicated scenario
wording.

Every run card should make these easy to scan:

```text
Scenario
Purpose
Preconditions
Actions
Expected visible behavior
Failure signature
Durable verification
Workspace / recovery information
```

Use this layout for both `steps` and the pre-launch output from `run`:

```text
01-first-turn-while-config-held
First turn completes while a remote configuration request is held

Purpose
  Prove interactive startup and the first model turn do not wait for remote
  configuration.

Preconditions
  Start with a fresh isolated configuration cache.

Actions
  1. At the prompt, enter exactly:
     Reply with exactly HARNESS_FIRST_TURN_OK and nothing else.

  2. Wait for HARNESS_FIRST_TURN_OK.

  3. Enter /exit.

Expected visible behavior
  The CLI becomes usable and replies before the held request is released.

Failure signature
  Startup remains blocked before the prompt or first response.

Durable verification
  The transcript contains HARNESS_FIRST_TURN_OK and the proxy log records the
  held request.

Workspace and recovery
  .work/runs/01-first-turn-while-config-held/runtime
  Cleanup: ./run-scenario.sh clean --run
```

Run-card formatting requirements:

- Put each section heading on its own line, followed by indented content and a
  blank line before the next section. Do not render dense lines such as
  `Action: ... Expected: ... Verify: ...`.
- Render actions as an ordered list even when there is only one action. Keep
  each user action, observation, wait, and exit/recovery operation in a
  separate numbered item.
- Put exact prompts and commands on an indented continuation line when that
  makes them easier to copy or distinguish from the instruction.
- Keep the next action visually prominent. Avoid tables, decorative boxes, and
  long divider lines in run cards.
- ANSI bold may emphasize headings in an interactive terminal, but spacing and
  indentation must remain readable when color is disabled or output is
  redirected.
- Keep prose concise and wrap explanatory text for a normal terminal when a
  runner already has a wrapping helper. Never wrap or alter exact commands,
  prompts, paths, expected strings, or evidence values.

### 11. Validate the harness

Perform the smallest meaningful validation that does not require unrequested
privileged or interactive actions:

- fetch and compare the authoritative remote commit again before finalizing;
  if it changed during harness creation, update the checkout safely, re-read the
  diff, and revise the scenarios before continuing;
- confirm the commit recorded by the harness matches the commit actually used
  for its build or run;
- run the shell syntax check;
- run `help`, `list`, and representative `steps` commands;
- confirm `launch` accepts no scenario or options, defaults to the development
  build, and resolves that build without requiring the caller to change
  directories;
- exercise `run` and `launch` from a dependency-free harness-owned environment;
  confirm each installs required source and helper dependencies automatically
  before building or starting dependent processes, without manual setup;
- confirm a second compatible invocation reuses dependencies, a missing package
  or changed lockfile/runtime invalidates reuse, and a failed install cannot
  leave a reusable success marker;
- simulate an installation failure and a missing host prerequisite; confirm
  nonzero exits, actionable diagnostics, and no dependent process starts;
- exercise the interactive `launch` cancellation path with EOF or an explicit
  cancellation response, and confirm it starts no product or helper process and
  performs no installation, download, or build and leaves no per-launch state;
- inspect at least one multi-step `steps` card and confirm it uses separate
  sections, blank lines, indentation, and a contiguous ordered action list;
- confirm `steps` and `run` call the same card renderer so their instructions
  cannot drift;
- confirm read-only commands work before dependency preparation and do not
  create `.work/`, install or download packages, or mutate external state;
  dependency-dependent verification must instead fail with preparation guidance;
- exercise automated probes and assertion helpers where possible;
- check failure paths return nonzero;
- inspect `clean` to ensure it is a dry run;
- confirm `clean --run` preserves reusable builds and that the next compatible
  `run` reuses them and their dependency environments without rebuilding or
  reinstalling;
- confirm the explicit build-clean command previews and removes only owned
  build artifacts and detached worktrees;
- run project formatting or linting only when the harness lives in a repository
  that already provides those tools;
- remove accidental temporary files while preserving intentional evidence.

Do not claim a scenario passed if only the harness plumbing was validated.

## Updating an existing harness

Before editing:

1. Complete the source synchronization workflow above. Do not compare an
   existing harness with a stale local diff.
2. Read its `README.md`, runner, scenario metadata, fixtures, probes, and helper
   scripts in one pass.
3. Ignore `.work/` except when the user explicitly asks to diagnose a captured
   run.
4. Compare the harness against the current PR diff; remove stale assumptions and
   add only newly relevant scenarios.
5. Preserve useful commands and scenario names unless they are misleading.
6. Prefer upgrading a prose-only `verify` into durable checks over adding more
   explanatory text.
7. Consolidate duplicated instructions so the scenario metadata is the primary
   source rendered by both `steps` and `run`.
8. Replace dense `ACTION` prose with one `ACTION_<n>` field per operator step
   and render those fields as an ordered list.
9. Replace manual dependency-installation instructions and missing-package-only
   checks with shared automatic preparation for `run` and `launch`. Preserve
   genuine host prerequisites, authentication requirements, and approval gates.

## Completion criteria

The task is complete when:

- the checkout was fetched and proven to contain the latest authoritative
  remote commit before analysis, and that comparison was repeated before
  finalizing;
- the harness files exist in the requested personal testing directory;
- each scenario has a discriminating failure signature;
- setup and application state are isolated;
- `run` and `launch` install required dependencies automatically in owned
  environments, reuse compatible installations, and stop clearly on setup
  failures without requiring manual package installation;
- machine-verifiable outcomes are asserted;
- remaining manual checks are precise and unavoidable;
- every run card uses separate readable sections and ordered action steps;
- cleanup is safe by default;
- normal cleanup preserves reusable builds unless build removal was explicitly
  requested;
- `./run-scenario.sh launch` starts the scenario-free development build without
  requiring a scenario, options, or a directory change;
- the quick-start path is short enough for another engineer to follow without
  reading the implementation;
- non-destructive validation succeeds.

In the final response, state the harness path, summarize the scenario coverage
and verification approach, and give the shortest command that starts testing.

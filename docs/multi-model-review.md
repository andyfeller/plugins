# Multi-model review

Get three independent model perspectives on the same change while you do your own review and testing. The plugin combines overlapping findings into one report, preserves disagreements and uncertainty, and leaves approval and publication to you.

![The same frozen diff is independently reviewed by three model families, then consolidated into an evidence-backed report. The human continues testing and owns approval.](examples/figures/review-workflow.png)

## Try it

After [installing the plugin](../README.md#install), explicitly invoke the `multi-model-review` skill with a request such as:

> Review my uncommitted changes.

Or:

> Review this branch against the pull request base. Keep code-path inferences separate from reproduced failures.

This skill requires explicit invocation rather than automatic selection from an ordinary conversation. Its [skill instructions](../plugins/multi-model-review/skills/multi-model-review/SKILL.md) define scope selection and the pinned model families. The environment needs access to the reviewer models and subagents; unavailable families or model substitutions must be reported. Three reviews consume more time and credits than one review.

For a pull request, the skill captures the base and head commit IDs and checks the merge base before launching reviewers. A clean checkout reviews the captured GitHub PR head even when the local checkout is behind. Local-review scopes preserve staged, unstaged, and untracked changes separately, and reviewers read source from that captured snapshot rather than a moving worktree. The capture requires Git, GitHub CLI, Python 3, access to the PR, and the exact commits in the local repository; it stops rather than guessing when a snapshot cannot be verified.

## What an actionable finding looks like

The following is a fictional report excerpt demonstrating the format. No reviewers were run, and it is not a finding about this repository.

Here, "code-path inference" means the concern follows from reading the code, but the failure has not been reproduced.

### F1 — Invalid input can replace the last valid settings

**Severity:** High · **Confidence:** Medium · **Evidence status:** Code-path inference

**Location:** `settings/save.ts:42` (fictional) · **Reported by:** OpenAI, Gemini (illustrative attribution)

**Discussion status:** New (illustrative)

**Problem**

The example save path writes the submitted text before checking that it is valid JSON.

**Failure scenario**

Save malformed text over a valid preferences file, then restart the application.

**Evidence**

In the fictional code path, the write precedes parsing. No production code was inspected or executed for this example. Reviewer agreement would not establish that the failure was reproduced.

**Impact**

A rejected edit could still destroy preferences that worked before the edit.

**Recommendation**

**Fix in this PR**, if confirmed: validate before replacing the file. First reproduce the malformed-input case against the production save path and check that the original file survives.

## What you receive

| Output | Why it is useful |
| --- | --- |
| Complete findings in the CLI | Understand the problem, evidence, impact, and recommendation without opening another file. |
| Durable `report.md`, `review.diff`, and snapshot manifest | Resume the review against the exact scope and commit IDs the reviewers saw. |
| Stable finding IDs and reporting-model attribution | Discuss `F1` without losing track of which reviewers raised it. |
| Coverage and limitations | Know what was excluded, what was tested, and what remains an inference. |
| Visual brief when warranted | Explain mechanisms worth drawing; small or documentation-only reviews may skip the brief. |
| Staged comment and figure exports when prepared | Review material locally before choosing whether to publish it. |

Artifacts normally live under `~/Documents/reviews/<repo>-pr<number>-<head-short>/`. Follow-up questions can be routed to the original reviewers while those agents remain available.

## What it does not do

Three models agreeing is not proof. A reproduced single-model finding can carry more weight than an unverified consensus. The plugin does not replace your build, test pass, or judgment, and it does not automatically approve, merge, or post its staged comment.

The review is bounded to the selected change and directly relevant context. Large changes trigger a scope decision rather than silently launching three expensive reviews.

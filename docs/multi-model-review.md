# Multi-model review

Get an independent assessment of whether a pull request solves its stated problem, followed by several model perspectives on defects, while you do your own review and testing. The plugin combines overlapping findings into one report, preserves disagreements and uncertainty, and leaves approval and publication to you.

![The same frozen diff is independently reviewed by three model families, then consolidated into an evidence-backed report. The human continues testing and owns approval.](examples/figures/review-workflow.png)

## Try it

After [installing the plugin](../README.md#install), explicitly invoke the `multi-model-review` skill with a request such as:

> Review my uncommitted changes.

Or:

> Review this branch against the pull request base. Keep code-path inferences separate from reproduced failures.

This skill requires explicit invocation rather than automatic selection from an ordinary conversation. The environment needs access to the reviewer models and subagents; unavailable models and missing reviewers are reported. Each reviewer adds time and credits.

For a pull request, the skill captures the base and head commit IDs and checks the merge base before launching reviewers. A clean checkout reviews the captured GitHub PR head even when the local checkout is behind. Local-review scopes preserve staged, unstaged, and untracked changes separately, and reviewers read source from that captured snapshot rather than a moving worktree. The capture requires Git, GitHub CLI, Python 3, access to the PR, and the exact commits in the local repository; it stops rather than guessing when a snapshot cannot be verified.

## Configure the reviewer models

By default, the skill runs three reviewers: Grok (`grok-4.7`), OpenAI (`gpt-6.2-astra`), and Claude (`claude-sonnet-5.6`). Gemini is opt-in. The [skill instructions](../plugins/multi-model-review/skills/multi-model-review/SKILL.md#models) list the default fallbacks.

To choose your own reviewers, create `reviewers.conf` in a `multi-model-review` folder inside your configuration directory:

| Operating system | Default path |
| --- | --- |
| macOS and Linux | `~/.config/multi-model-review/reviewers.conf` |
| Windows | `%USERPROFILE%\.config\multi-model-review\reviewers.conf` |

If the `XDG_CONFIG_HOME` environment variable is set to an absolute path, the skill looks in that directory instead of `.config`. The agent reads this plain-text file directly, so no extra tools are needed. The file stays outside the repository under review, and it doesn't depend on Copilot home.

Write one reviewer per line: a label, `=`, the preferred model, and then any fallbacks in order. Lines starting with `#` are comments. For example, to use two Claude reviewers alongside OpenAI and Gemini:

```text
# label  = preferred model, fallbacks...
opus     = claude-opus-5.6, claude-opus-5.5
sonnet   = claude-sonnet-5.6, claude-sonnet-5.5
openai   = gpt-6.2-astra, gpt-6.2-sol
gemini   = gemini-4-carbon
```

Labels identify each reviewer in the report and must be unique. Define at least two reviewers; each one adds time and credits. Use model IDs that your harness can pin for subagents, not `auto`.

The skill tries only the models listed on each line and never gives two reviewers the same model. A model can appear on more than one line as a fallback. If its earlier choices are unavailable and the remaining ones are already in use by other reviewers, that reviewer is reported as missing. When reviewers share a provider, such as Opus and Sonnet, the report notes that they may share blind spots.

If the file exists but has a mistake, the skill reports the line and stops before starting any reviewers. It doesn't fall back to the defaults. Delete the file to go back to the defaults.

The configuration file works with any agent tool. The review itself still needs a tool that can run subagents on specific models and collect their results, as Copilot CLI does.

## The report starts with the problem, not the defect count

Each reviewer independently reconstructs the problem and intended outcome from the pull request, any unambiguously linked issue, and directly relevant contracts. They trace the captured production path to assess whether the whole pull request delivers that outcome, not just whether a changed helper looks correct. The orchestrator consolidates their evidence rather than treating the author's claims or reviewer agreement as proof.

The report opens with **Addresses the problem**, **Partially addresses the problem**, **Does not address the problem**, or **Cannot assess**, followed by confidence, evidence quality, and a requirement-by-requirement table. Each requirement is **Met**, **Partially met**, **Not met**, or **Unverified**, with source citations and implementation evidence. Missing context, conflicting requirements, and differences between reviewer verdicts remain visible.

This assessment is separate from defect severity or approval. A pull request can solve its original problem and introduce another defect; it can also have no actionable findings without enough evidence that the problem is solved. Static reasoning is labeled as an inference, and author-reported tests are not presented as independently executed validation.

For uncommitted-only, path-limited, or split reviews, the assessment stays within the reviewed scope and withholds a whole-pull-request conclusion unless the necessary full captured pull request evidence was also reviewed. A missing optional issue does not block assessment when the pull request provides sufficient intent; if no intended problem is available, the report says so.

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
| Opening problem-solving assessment | See whether the stated outcome is addressed, what remains unmet or unverified, and how the reviewers reached their verdicts. |
| Complete findings in the CLI | Understand the problem, evidence, impact, and recommendation without opening another file. |
| Durable `report.md`, `review.diff`, and snapshot manifest | Resume the review against the exact scope and commit IDs the reviewers saw. |
| Stable finding IDs and reporting-model attribution | Discuss `F1` without losing track of which reviewers raised it. |
| Coverage and limitations | Know what was excluded, what was tested, and what remains an inference. |
| Visual brief when warranted | See boundaries, timing, disagreements, or state changes that are hard to follow in prose. The brief uses visuals selectively instead of drawing every finding; small or documentation-only reviews may skip it. |
| Staged comment and figure exports when prepared | Review material locally before choosing whether to publish it. |

The CLI report, durable report, visual brief, and any staged comment carry the same opening assessment. Artifacts normally live under `~/Documents/reviews/<repo>-pr<number>-<head-short>/`. Follow-up questions can be routed to the original reviewers while those agents remain available.

Useful comparison tables live in `report.md`, not just in the visual brief. Review-wide explanations go in the main body of a staged comment or a separately requested formal pull request review. Finding-specific explanations stay with their findings.

## What it does not do

Several models agreeing is not proof. A reproduced single-model finding can carry more weight than an unverified consensus. The plugin does not replace your build, test pass, or judgment, and it does not automatically approve, merge, or post its staged comment.

The review is bounded to the selected change and directly relevant context. Large changes trigger a scope decision rather than silently launching several expensive reviews.

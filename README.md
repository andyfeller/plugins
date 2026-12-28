# Plugins

Turn a code change into something you can explain, test, or review. These GitHub Copilot CLI plugins create visual explanations, repeatable manual tests, and evidence-backed code reviews.

## Plugins

| Plugin | Use it when you want to... |
| --- | --- |
| [`infographic`](docs/infographic.md) | Explain an architecture, compare behavior, walk through an experience, or step through a race one frame at a time. |
| [`manual-test-harness`](docs/manual-test-harness.md) | Give someone a safe, repeatable way to exercise a pull request, recognize a regression, and inspect evidence. |
| [`multi-model-review`](docs/multi-model-review.md) | Get independent reviews from multiple models, with overlapping findings combined and uncertainty made explicit. |

## See what you can make

These are illustrative examples made for this repository, not results from a real pull request. The guides show example requests, deliverables, and limits.

### Explain a change with `infographic`

Give readers a picture of what happens and why it matters, rather than asking them to reconstruct it from code. Create architecture diagrams, before-and-after comparisons, user journeys, and interactive simulations.

![Before-and-after diagram: a malformed settings file replaces saved preferences in the first version, but validation preserves the last valid settings in the second. Fictional example.](docs/examples/figures/infographic-comparison.png)

> Example request: "Explain why this settings change preserves the last valid configuration. Show the old and new behavior side by side, and export a PNG for my pull request."

[See the visual gallery, interactive example, and output formats →](docs/infographic.md)

### Make a pull request testable with `manual-test-harness`

Create a small test system, not just a checklist: isolated fixtures, a runner, readable scenario cards, evidence checks, and cleanup that previews what it will remove.

![Illustrative harness command walkthrough: list scenarios, read a scenario card, run after confirmation, verify persisted evidence, and preview cleanup.](docs/examples/figures/harness-commands.png)

> Example request: "Create a manual test harness for this pull request. Cover a valid settings update, malformed input, and persistence after restart. Automate the durable checks and leave the visible error message for me to inspect."

[See the harness layout, command reference, and full scenario card →](docs/manual-test-harness.md)

### Get independent perspectives with `multi-model-review`

Run independent model reviews against the same captured change while you build, test, and review it yourself. The report starts by assessing whether the pull request solves its stated problem and any linked issue, then explains defects with evidence, consequences, recommendations, and clear distinctions between reproduced problems and concerns inferred from code but not reproduced.

![Review workflow: the same diff goes to three independent model families; evidence is consolidated into one report, while the human retains the approval decision.](docs/examples/figures/review-workflow.png)

> Example request: explicitly invoke the `multi-model-review` skill with "Review my uncommitted changes."

[See an example finding, review deliverables, and requirements →](docs/multi-model-review.md)

## Install

This repository is private. You need read access to it, and Git must be able to sign in to GitHub without a prompt, for example after running `gh auth setup-git`.

Add the marketplace, browse its plugins, and install the ones you want:

```bash
copilot plugin marketplace add andyfeller/plugins
copilot plugin marketplace browse andyfeller
copilot plugin install <plugin>@andyfeller
```

To pick up new versions later:

```bash
copilot plugin marketplace update andyfeller
copilot plugin update <plugin>
```

## Layout

```text
.github/plugin/marketplace.json   Marketplace catalog
plugins/<plugin>/plugin.json      Plugin manifest
plugins/<plugin>/skills/<skill>/SKILL.md
```

## Add a plugin

1. Create `plugins/<plugin>/plugin.json` in the Copilot CLI plugin format:

   ```json
   {
     "name": "<plugin>",
     "description": "<what the plugin does>",
     "version": "0.1.0",
     "author": { "name": "Andy Feller" },
     "repository": "https://github.com/andyfeller/plugins",
     "license": "MIT"
   }
   ```

   Do not add an Agent Plugins `$schema`. Declaring one makes Copilot CLI validate skills against the portable Agent Skills format, which rejects Copilot-specific frontmatter such as `user-invocable` and `disable-model-invocation`.

2. Add each skill at `plugins/<plugin>/skills/<skill>/SKILL.md`.
3. Add an entry to the `plugins` array in `.github/plugin/marketplace.json`:

   ```json
   {
     "name": "<plugin>",
     "description": "<what the plugin does>",
     "version": "0.1.0",
     "source": "./plugins/<plugin>"
   }
   ```

4. Test the plugin without installing it:

   ```bash
   copilot --plugin-dir ./plugins/<plugin>
   ```

   Then run `/skills list` to confirm the skills loaded.

5. Bump the version in both `plugin.json` and `marketplace.json` whenever you change a plugin.

Before publishing a skill, remove local paths, session IDs, private repository names, and other personal or internal details.

## License

This repository is licensed under the [MIT License](LICENSE).

The [example sources and regeneration instructions](docs/examples/README.md) are included so the previews can be inspected and updated alongside the plugins.

## References

- [Creating a plugin for GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/plugins-creating)
- [Creating a plugin marketplace for GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/plugins-marketplace)
- [GitHub Copilot CLI plugin reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference)

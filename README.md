# Plugins

This repository is a GitHub Copilot CLI plugin marketplace for plugins I share.

## Plugins

| Plugin | Description |
| --- | --- |
| [`deadline-safe-seams`](plugins/deadline-safe-seams) | Keep deadline-driven implementations contained, removable, and compatible with long-term architecture. |
| [`infographic`](plugins/infographic) | Create evidence-backed infographics for GitHub discussions, pull requests, and issues. |
| [`manual-test-harness`](plugins/manual-test-harness) | Create safe, isolated manual testing harnesses for pull requests. |
| [`review-personal`](plugins/review-personal) | Run an independent three-model review and consolidate evidence-backed findings. |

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

1. Create `plugins/<plugin>/plugin.json`. For skills-only plugins, use the Agent Plugins 1.0 format:

   ```json
   {
     "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
     "name": "<plugin>",
     "description": "<what the plugin does>",
     "version": "0.1.0",
     "author": { "name": "Andy Feller" },
     "repository": "https://github.com/andyfeller/plugins",
     "license": "MIT"
   }
   ```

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

## References

- [Creating a plugin for GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/plugins-creating)
- [Creating a plugin marketplace for GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/plugins-marketplace)
- [GitHub Copilot CLI plugin reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference)

# Editable plugin examples

These previews show what a visitor can ask the plugins to create. All application scenarios, terminal output, and sample review findings are fictional. No production pull request was tested or reviewed to make them.

Open [showcase.html](showcase.html) locally for the visual gallery, or [simulation.html](simulation.html) for the frame-by-frame example. GitHub displays HTML as source; download the files or clone the repository to use the interactive pages.

## Sources and exports

| File | Role |
| --- | --- |
| `showcase.html` | Editable source for six SVG illustrations, with light and dark themes. |
| `render.py` | Builds the simulation from the plugin's own template and regenerates image exports. |
| `simulation.html` | Generated, self-contained interactive example; edit `render.py` or the upstream template instead. |
| `simulation.rules.mjs` | Checks the fictional count model, not production behavior. |
| `figures/*.svg` | Standalone editable copies of the gallery figures. |
| `figures/*.png` | README previews, exported in an explicit dark theme. The simulation preview is its final frame. |

The source snapshot is `andyfeller/plugins` at `06c94e8`, observed October 29, 2026. Plugin instructions establish the available capabilities; the settings scenarios are proposed examples, not evidence of an implementation.

## Regenerate

Use Python 3, Node.js 22 or later, `rsvg-convert`, and a local Chrome or Chromium. Nothing is downloaded or installed by the example script. The simulation exporter honors `CHROME` for a nonstandard browser path.

From the repository root:

```bash
python3 docs/examples/render.py
```

The script checks theme contrast and exports SVG/PNG using the plugin's existing tools. It stops on missing tools or failed exports. Both pages default to dark, matching the authoring preference when these examples were created; their theme buttons remember the reader's choice. Exports explicitly use dark so regeneration does not depend on a contributor's preferences.

For the interactive checks, save diagnostic screenshots outside the repository:

```bash
node plugins/infographic/skills/infographic/scripts/simulation.mjs verify \
  docs/examples/simulation.html \
  --rules docs/examples/simulation.rules.mjs \
  --out /tmp/plugin-simulation-verification
```

Inspect the light and dark pages, the exported images, and narrow layouts after changing the visuals. A successful export or passing model rule is not a visual inspection or proof of a real application's behavior.

These files are documentation assets, not changes to the installed plugins. Regenerating them does not publish anything, invoke reviewers, or run a product harness.
